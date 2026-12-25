import Foundation
import CryptoKit
import Darwin

/// The USB browser and local picker accept the same media formats.
enum MediaFilter {
    static let video: Set<String> = ["mov", "mp4", "m4v", "mts"]
    static let photo: Set<String> = ["jpg", "jpeg", "png", "heic", "heif"]

    static func category(_ name: String) -> String? {
        guard !name.hasPrefix("."), !name.contains("/") else { return nil }
        let ext = (name as NSString).pathExtension.lowercased()
        if video.contains(ext) { return "video" }
        if photo.contains(ext) { return "photo" }
        return nil
    }

    static func matches(_ name: String, category: String, kind: String, query: String) -> Bool {
        (kind == "all" || kind == category) && (query.isEmpty || name.localizedStandardContains(query))
    }

    // Refuse malformed camera sizes without overflowing the space reservation.
    static func transferBudget(bytes: Int64) -> Int64? {
        guard bytes > 0, bytes <= (Int64.max - 2_000_000_000) / 3 else { return nil }
        return bytes * 3 + 2_000_000_000
    }

    /// Called off the main thread. A directly selected file is subject to the same
    /// rules as a folder entry. Overlapping selections keep the first occurrence.
    static func scan(_ urls: [URL], kind: String, includeSubfolders: Bool) -> [URL] {
        let keys: Set<URLResourceKey> = [.isDirectoryKey, .isRegularFileKey, .isSymbolicLinkKey,
                                         .isHiddenKey, .isPackageKey, .fileResourceIdentifierKey]
        var files: [URL] = []
        var paths = Set<String>()
        var identities = Set<NSObject>()
        var checkedParents = Set<String>()
        var options: FileManager.DirectoryEnumerationOptions = [.skipsHiddenFiles, .skipsPackageDescendants]
        if !includeSubfolders { options.insert(.skipsSubdirectoryDescendants) }

        // A directly chosen descendant must not bypass a hidden/package boundary.
        // Top-level system directories such as /Volumes and /var can be hidden.
        func validParents(of url: URL) -> Bool {
            var parent = url.deletingLastPathComponent()
            var checked = [String]()
            while parent.pathComponents.count > 2 && !checkedParents.contains(parent.path) {
                guard let info = try? parent.resourceValues(forKeys: [.isHiddenKey, .isPackageKey]),
                      info.isHidden != true, info.isPackage != true else { return false }
                checked.append(parent.path)
                parent.deleteLastPathComponent()
            }
            checkedParents.formUnion(checked)
            return true
        }

        func include(_ file: URL, _ values: URLResourceValues) {
            guard values.isRegularFile == true, let type = category(file.lastPathComponent),
                  kind == "all" || type == kind, paths.insert(file.path).inserted else { return }
            if let identity = values.fileResourceIdentifier as? NSObject,
               !identities.insert(identity).inserted { return }
            files.append(file)
        }

        for selection in urls where selection.isFileURL {
            if Task.isCancelled { return [] }
            let url = selection.standardizedFileURL
            guard url.resolvingSymlinksInPath().standardizedFileURL.path == url.path, validParents(of: url),
                  let values = try? url.resourceValues(forKeys: keys),
                  values.isSymbolicLink == false, values.isHidden != true, values.isPackage != true else { continue }
            if values.isDirectory != true { include(url, values); continue }
            guard let entries = FileManager.default.enumerator(at: url, includingPropertiesForKeys: Array(keys),
                                                              options: options) else { continue }
            let start = files.count
            for case let file as URL in entries {
                if Task.isCancelled { return [] }
                guard let info = try? file.resourceValues(forKeys: keys), info.isSymbolicLink == false,
                      info.isHidden != true, info.isPackage != true else { entries.skipDescendants(); continue }
                include(file, info)
            }
            files[start...].sort { $0.path.localizedStandardCompare($1.path) == .orderedAscending }
        }
        return files
    }
}

// The same ICCameraFile object can be selected again after a failed transfer.
// Scope callback acceptance to one request, independent of object identity.
struct USBRequestToken {
    private var serial: UInt = 0
    private var pending: UInt?
    mutating func begin() -> UnsafeMutableRawPointer? {
        serial += 1
        pending = serial
        return UnsafeMutableRawPointer(bitPattern: serial)
    }
    mutating func cancel() { pending = nil }
    mutating func consume(_ context: UnsafeMutableRawPointer?) -> Bool {
        guard let context, pending == UInt(bitPattern: context) else { return false }
        cancel()
        return true
    }
}

/// Durable proof of *local* receipt, not of a checksum supplied by the device.
/// Only completed, explicitly selected media can receive a receipt. A failure
/// leaves the original and the staging directory untouched. Never scan DCIM.
struct USBStaging: Sendable {
    let session: URL
    private var work: URL { session.deletingLastPathComponent() }
    private var project: String { work.deletingLastPathComponent().lastPathComponent }
    private let marker = ".studio-usb-v1.json"
    private var fm: FileManager { FileManager.default }
    enum Failure: Error { case invalid }

    struct Receipt: Codable, Equatable, Sendable {
        let project, session, attempt, item, name: String
        let bytes: Int64
        let sha256: Data
        let position, total: Int
    }
    struct Batch: Identifiable, Sendable {
        let id: URL
        let date: Date
        let receipts: [Receipt]
    }
    private func named(_ url: URL, _ prefix: String = "") -> Bool {
        let name = url.lastPathComponent
        return name.hasPrefix(prefix) && UUID(uuidString: String(name.dropFirst(prefix.count))) != nil
    }
    private func directory(_ url: URL) -> Bool {
        guard url.isFileURL, url.standardizedFileURL.path == url.resolvingSymlinksInPath().standardizedFileURL.path,
              let info = try? url.resourceValues(forKeys: [.isDirectoryKey, .isSymbolicLinkKey])
        else { return false }
        return info.isDirectory == true && info.isSymbolicLink == false
    }

    func begin() throws -> URL {
        guard work.lastPathComponent == "work", named(session, "usb-"),
              directory(work.deletingLastPathComponent()) else { throw Failure.invalid }
        for folder in [work, session] {
            if !fm.fileExists(atPath: folder.path) {
                try fm.createDirectory(at: folder, withIntermediateDirectories: false)
            }
            guard directory(folder) else { throw Failure.invalid }
        }
        let attempt = session.appendingPathComponent("attempt-" + UUID().uuidString, isDirectory: true)
        try fm.createDirectory(at: attempt, withIntermediateDirectories: false)
        return attempt
    }

    /// Reject redirected paths, hard links and special files. No whole-clip allocation.
    private func checkedFile(_ url: URL, expected: Int64?) throws -> FileHandle {
        let raw = url.path
        let path = raw.hasPrefix("/var/") || raw.hasPrefix("/tmp/") ? "/private" + raw : raw
        let fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW_ANY | O_NONBLOCK)
        guard fd >= 0 else { throw Failure.invalid }
        var info = stat()
        guard fstat(fd, &info) == 0, info.st_mode & S_IFMT == S_IFREG,
              info.st_nlink == 1, info.st_size > 0,
              expected.map({ info.st_size == $0 }) ?? (info.st_size <= 8192) else {
            close(fd)
            throw Failure.invalid
        }
        return FileHandle(fileDescriptor: fd, closeOnDealloc: true)
    }
    private func digest(_ url: URL, bytes: Int64) throws -> Data {
        let handle = try checkedFile(url, expected: bytes)
        defer { try? handle.close() }
        var hash = SHA256()
        var count: Int64 = 0
        while let chunk = try handle.read(upToCount: 4 * 1024 * 1024), !chunk.isEmpty {
            try Task.checkCancellation()
            count += Int64(chunk.count)
            guard count <= bytes else { throw Failure.invalid }
            hash.update(data: chunk)
        }
        guard count == bytes else { throw Failure.invalid }
        return Data(hash.finalize())
    }

    func record(_ file: URL, bytes: Int64, position: Int, total: Int, expectedHash: Data? = nil) throws {
        let dir = file.deletingLastPathComponent(), attempt = dir.deletingLastPathComponent()
        guard position > 0, position <= total, MediaFilter.category(file.lastPathComponent) != nil,
              named(dir), named(attempt, "attempt-"), attempt.deletingLastPathComponent().path == session.path,
              directory(dir) else { throw Failure.invalid }
        let receipt = Receipt(project: project, session: session.lastPathComponent, attempt: attempt.lastPathComponent,
                              item: dir.lastPathComponent, name: file.lastPathComponent, bytes: bytes,
                              sha256: try digest(file, bytes: bytes), position: position, total: total)
        if let expectedHash, receipt.sha256 != expectedHash { throw Failure.invalid }
        let data = try JSONEncoder().encode(receipt)
        // A crash during this one-time write leaves an incomplete, rejected JSON.
        try data.write(to: dir.appendingPathComponent(marker), options: .withoutOverwriting)
    }
    private func read(_ dir: URL) throws -> Receipt {
        let attempt = dir.deletingLastPathComponent()
        let input = try checkedFile(dir.appendingPathComponent(marker), expected: nil)
        defer { try? input.close() }
        let data = try input.read(upToCount: 8193) ?? Data()
        let saved = try JSONDecoder().decode(Receipt.self, from: data)
        guard saved.project == project, saved.session == attempt.deletingLastPathComponent().lastPathComponent,
              saved.attempt == attempt.lastPathComponent, saved.item == dir.lastPathComponent,
              saved.position > 0, saved.position <= saved.total, saved.bytes > 0, saved.sha256.count == 32,
              MediaFilter.category(saved.name) != nil else { throw Failure.invalid }
        return saved
    }
    func list() -> [Batch] {
        func folders(_ parent: URL, _ prefix: String) -> [URL] {
            guard directory(parent), let children = try? fm.contentsOfDirectory(at: parent, includingPropertiesForKeys: nil,
                                                                                 options: .skipsHiddenFiles) else { return [] }
            return children.filter { named($0, prefix) && directory($0) }
        }
        guard work.lastPathComponent == "work", named(session, "usb-") else { return [] }
        var result: [Batch] = []
        for prior in folders(work, "usb-") {
            for attempt in folders(prior, "attempt-") {
                let receipts = folders(attempt, "").compactMap { try? read($0) }.sorted { $0.position < $1.position }
                guard let first = receipts.first, receipts.allSatisfy({ $0.total == first.total }),
                      Set(receipts.map(\.position)).count == receipts.count else { continue }
                let date = (try? attempt.resourceValues(forKeys: [.creationDateKey]))?.creationDate ?? .distantPast
                result.append(Batch(id: attempt, date: date, receipts: receipts))
            }
        }
        return result.sorted { $0.date > $1.date }
    }
    func recover(_ batch: Batch) throws -> [URL] {
        let attempt = batch.id, prior = attempt.deletingLastPathComponent()
        guard prior.deletingLastPathComponent().standardizedFileURL.path == work.standardizedFileURL.path, named(prior, "usb-"),
              named(attempt, "attempt-"), directory(attempt), !batch.receipts.isEmpty else { throw Failure.invalid }
        return try batch.receipts.map { saved in
            let dir = attempt.appendingPathComponent(saved.item, isDirectory: true)
            guard named(dir), try read(dir) == saved else { throw Failure.invalid }
            let url = dir.appendingPathComponent(saved.name)
            guard try digest(url, bytes: saved.bytes) == saved.sha256 else { throw Failure.invalid }
            return url
        }
    }

    /// Carry only selected, completed USB items into an explicitly created
    /// sibling project. A normal SD card/file selection keeps its original URLs.
    static func carry(_ urls: [URL], from sourceProject: URL, to targetProject: URL) throws -> [URL] {
        let target = USBStaging(session: targetProject.appendingPathComponent("work/usb-" + UUID().uuidString))
        var copies = [(index: Int, receipt: Receipt)]()
        func localInfo(_ url: URL, directory: Bool) throws -> stat {
            guard url.isFileURL, url.host?.isEmpty != false, !url.pathComponents.contains(".."),
                  !url.path.contains("\0") else { throw Failure.invalid }
            let raw = url.path
            let path = raw.hasPrefix("/var/") || raw.hasPrefix("/tmp/") ? "/private" + raw : raw
            let fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW_ANY | O_NONBLOCK | (directory ? O_DIRECTORY : 0))
            guard fd >= 0 else { throw Failure.invalid }
            defer { close(fd) }
            var info = stat()
            guard fstat(fd, &info) == 0, info.st_mode & S_IFMT == (directory ? S_IFDIR : S_IFREG) else {
                throw Failure.invalid
            }
            return info
        }
        // Validate the entire input before creating a staging directory. A
        // marker outside an expected session is not an ordinary local import.
        for (index, file) in urls.enumerated() {
            try Task.checkCancellation()
            let info = try localInfo(file, directory: false)
            let dir = file.deletingLastPathComponent()
            let components = dir.standardizedFileURL.pathComponents
            let root = sourceProject.standardizedFileURL.pathComponents
            let staged = components.indices.dropLast().contains { index in
                let part = components[index + 1]
                guard components[index].lowercased() == "work", part.lowercased().hasPrefix("usb-") else { return false }
                // Other media folders may legitimately be named work/usb-photos.
                return (index == root.count && components.starts(with: root))
                    || UUID(uuidString: String(part.dropFirst(4))) != nil
            }
            if !staged {
                var markerInfo = stat()
                guard lstat(dir.appendingPathComponent(target.marker).path, &markerInfo) == -1, errno == ENOENT
                else { throw Failure.invalid }
                continue
            }
            let attempt = dir.deletingLastPathComponent()
            let original = USBStaging(session: attempt.deletingLastPathComponent())
            guard info.st_nlink == 1, original.work.lastPathComponent == "work",
                  original.work.deletingLastPathComponent().standardizedFileURL.path == sourceProject.standardizedFileURL.path,
                  original.named(original.session, "usb-"), original.named(attempt, "attempt-"), original.named(dir)
            else { throw Failure.invalid }
            let saved = try original.read(dir)
            guard saved.name == file.lastPathComponent, saved.bytes == info.st_size,
                  try original.digest(file, bytes: saved.bytes) == saved.sha256 else { throw Failure.invalid }
            copies.append((index, saved))
        }
        guard !copies.isEmpty else { return urls }
        let from = try localInfo(sourceProject, directory: true)
        let to = try localInfo(targetProject, directory: true)
        guard sourceProject.deletingLastPathComponent().standardizedFileURL.path ==
                targetProject.deletingLastPathComponent().standardizedFileURL.path,
              from.st_dev == to.st_dev, from.st_ino != to.st_ino else { throw Failure.invalid }

        var result = urls
        let attempt = try target.begin()
        for (offset, copy) in copies.enumerated() {
            try Task.checkCancellation()
            let dir = attempt.appendingPathComponent(UUID().uuidString, isDirectory: true)
            try target.fm.createDirectory(at: dir, withIntermediateDirectories: false)
            let file = dir.appendingPathComponent(copy.receipt.name)
            try target.fm.copyItem(at: urls[copy.index], to: file)
            try target.record(file, bytes: copy.receipt.bytes, position: offset + 1,
                              total: copies.count, expectedHash: copy.receipt.sha256)
            result[copy.index] = file
        }
        return result
    }
}
