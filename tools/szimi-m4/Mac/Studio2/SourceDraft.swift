import Foundation
import Darwin

/// Only explicitly submitted source lists belong here. Loading is inert: no
/// volume mounting, media probing, project mutation or job submission.
struct SourceDraft: Codable, Equatable, Sendable {
    let projectID: String
    let paths: [String]
    let previousImportID: String?
}

struct SourceDraftStore: Sendable {
    let directory: URL
    private let folder = ".source-drafts"
    private let limit = 4 * 1024 * 1024
    private struct Envelope: Codable, Equatable {
        enum Phase: String, Codable { case submitted, cleared }
        let schema: Int
        let projectID: String
        let phase: Phase
        let draft: SourceDraft?
    }
    private enum Failure: LocalizedError {
        case invalid, access
        var errorDescription: String? {
            switch self {
            case .invalid: return "A mentett fájllista hiányos vagy másik projekthez tartozik."
            case .access: return "A fájllista helyi mappája nem érhető el biztonságosan."
            }
        }
    }

    private func validate(_ id: String) throws {
        let fields = id.split(separator: "-", omittingEmptySubsequences: false)
        guard fields.count == 3 || fields.count == 4,
              fields.prefix(3).map({ $0.utf8.count }) == [4,2,2],
              fields.prefix(3).allSatisfy({ $0.utf8.allSatisfy { (48...57).contains($0) } }),
              fields.count == 3 || (fields[3].utf8.count == 8 && fields[3].utf8.allSatisfy {
                  (48...57).contains($0) || (97...102).contains($0)
              }),
              let year = Int(fields[0]), year > 0, let month = Int(fields[1]), let day = Int(fields[2]),
              DateComponents(year: year, month: month, day: day).isValidDate(in: Calendar(identifier: .gregorian))
        else { throw Failure.invalid }
    }
    private func validate(_ record: SourceDraft) throws {
        guard !record.paths.isEmpty, record.paths.count <= 100_000 else { throw Failure.invalid }
        if let prior = record.previousImportID {
            guard (1...128).contains(prior.utf8.count),
                  prior.utf8.allSatisfy({ (48...57).contains($0) || (65...90).contains($0) ||
                      (97...122).contains($0) || $0 == 45 || $0 == 95 }) else { throw Failure.invalid }
        }
        let media: Set<String> = ["mov","mp4","m4v","mts","jpg","jpeg","png","heic","heif"]
        var seen = Set<String>()
        for path in record.paths {
            let parts = path.split(separator: "/", omittingEmptySubsequences: false)
            guard path.hasPrefix("/"), path.utf8.count <= 4096, !path.contains("\0"),
                  parts.dropFirst().allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." }),
                  let name = parts.last, !name.hasPrefix("."), let dot = name.lastIndex(of: "."),
                  media.contains(name[name.index(after: dot)...].lowercased()), seen.insert(path).inserted
            else { throw Failure.invalid }
        }
    }

    /// Pin the trusted root, then operate relative to the private directory,
    /// even if Finder renames a parent during a save. Only /var and /tmp are
    /// normalized for macOS. Other symlinks are refused on every component.
    private func openFolder(create: Bool) throws -> Int32? {
        guard directory.isFileURL, directory.host?.isEmpty != false, !directory.path.contains("\0"),
              !directory.pathComponents.contains("..") else { throw Failure.access }
        let raw = directory.path
        let local = raw.hasPrefix("/var/") || raw.hasPrefix("/tmp/") ? "/private" + raw : raw
        let flags = O_RDONLY | O_CLOEXEC | O_DIRECTORY
        let parent = open(local, flags | O_NOFOLLOW_ANY)
        guard parent >= 0 else { throw Failure.access }
        defer { close(parent) }
        if create && mkdirat(parent, folder, 0o700) != 0 && errno != EEXIST { throw Failure.access }
        let fd = openat(parent, folder, flags | O_NOFOLLOW)
        guard fd >= 0 else {
            if !create && errno == ENOENT { return nil }
            throw Failure.access
        }
        var info = stat()
        guard fstat(fd, &info) == 0, info.st_uid == geteuid(), info.st_mode & 0o7777 == 0o700 else {
            close(fd)
            throw Failure.access
        }
        return fd
    }

    private func read(_ id: String, in folder: Int32) throws -> Envelope? {
        let fd = openat(folder, id + ".json", O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
        guard fd >= 0 else {
            if errno == ENOENT { return nil }
            throw Failure.access
        }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        defer { try? handle.close() }
        var info = stat()
        guard fstat(fd, &info) == 0, info.st_mode & S_IFMT == S_IFREG,
              info.st_uid == geteuid(), info.st_mode & 0o7777 == 0o600, info.st_nlink == 1,
              info.st_size > 0, info.st_size <= limit,
              let data = try handle.read(upToCount: limit + 1), data.count == info.st_size,
              let value = try? JSONDecoder().decode(Envelope.self, from: data),
              value.schema == 1, value.projectID == id else { throw Failure.invalid }
        switch (value.phase, value.draft) {
        case (.cleared, nil): break
        case (.submitted, let record?):
            guard record.projectID == id else { throw Failure.invalid }
            try validate(record)
        default: throw Failure.invalid
        }
        return value
    }

    func load(_ projectID: String) throws -> SourceDraft? {
        try validate(projectID)
        guard let fd = try openFolder(create: false) else { return nil }
        defer { close(fd) }
        return try read(projectID, in: fd)?.draft
    }

    func save(_ record: SourceDraft) throws {
        try validate(record.projectID)
        try validate(record)
        try commit(Envelope(schema: 1, projectID: record.projectID, phase: .submitted, draft: record))
    }

    func clear(_ projectID: String) throws {
        try validate(projectID)
        try commit(Envelope(schema: 1, projectID: projectID, phase: .cleared, draft: nil))
    }

    private func commit(_ value: Envelope) throws {
        let data = try JSONEncoder().encode(value)
        guard data.count <= limit, let folder = try openFolder(create: true) else { throw Failure.access }
        defer { close(folder) }
        guard flock(folder, LOCK_EX) == 0 else { throw Failure.access }
        // Never replace a foreign schema, damaged file or linked destination.
        if try read(value.projectID, in: folder) == value { return }
        let temporary = "." + UUID().uuidString + ".pending"
        let fd = openat(folder, temporary, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0o600)
        guard fd >= 0 else { throw Failure.access }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        try handle.write(contentsOf: data)
        try handle.synchronize()
        try handle.close()
        guard renameat(folder, temporary, folder, value.projectID + ".json") == 0,
              fsync(folder) == 0 else { throw Failure.access }
    }
}
