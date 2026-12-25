import Foundation

/// Studio 2 drafts are separate from the read-only, title-first Haul files.
struct MetadataStore: Sendable {
    let project: URL
    let version: Int

    struct Snapshot: Equatable, Sendable {
        let original: String
        let text: String
        let edited: Bool
        // Match the exact bytes (including newlines and Unicode normalization),
        // file presence and version, even if the visible text looks identical.
        fileprivate let source: URL
        fileprivate let sourceData: Data?
        fileprivate let draftData: Data?
    }

    private struct Problem: LocalizedError {
        let errorDescription: String?
        init(_ text: String) { errorDescription = text }
    }

    private var root: URL { project.deletingLastPathComponent().deletingLastPathComponent() }
    private var directory: URL {
        root.appendingPathComponent("Meres/Studio2/YouTube-adatlapok")
            .appendingPathComponent(project.lastPathComponent)
    }
    private var file: String { "v\(version).txt" }
    var original: URL { project.appendingPathComponent("YouTube").appendingPathComponent(file) }
    var draft: URL { directory.appendingPathComponent(file) }

    /// Use load() for content. Only a definitely absent draft selects the original.
    var active: URL {
        let fd = open(localPath(draft), O_RDONLY | O_CLOEXEC | O_NONBLOCK | O_NOFOLLOW_ANY)
        guard fd >= 0 else { return errno == ENOENT ? original : draft }
        close(fd)
        return draft
    }

    private static let problem = Problem("Az adatlap nem érhető el biztonságosan. Ellenőrizd a mappát és a jogosultságokat.")
    private static let conflict = Problem("Az adatlap közben megváltozott. Másold ki a módosításaidat, majd nyisd meg újra.")
    private static let sizeLimit = 1024 * 1024

    // macOS exposes temporary sandbox directories under /var and /tmp.
    // Normalize only these OS aliases before refusing links on every component.
    private func localPath(_ url: URL) -> String {
        let path = url.path
        return path.hasPrefix("/var/") || path.hasPrefix("/tmp/") ? "/private" + path : path
    }

    private func validate() throws {
        guard project.isFileURL, project.host?.isEmpty != false, version > 0,
              !project.pathComponents.contains(".."), !project.path.contains("\0"),
              project.deletingLastPathComponent().lastPathComponent == "Videok",
              project.lastPathComponent.utf8.count == 10,
              project.lastPathComponent.range(of: #"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"#, options: .regularExpression) != nil
        else { throw Self.problem }
        let fd = open(localPath(project), O_RDONLY | O_CLOEXEC | O_DIRECTORY | O_NOFOLLOW_ANY)
        guard fd >= 0 else { throw Self.problem }
        close(fd)
    }

    private func read(_ url: URL) throws -> Data? {
        let fd = open(localPath(url), O_RDONLY | O_CLOEXEC | O_NONBLOCK | O_NOFOLLOW_ANY)
        guard fd >= 0 else {
            if errno == ENOENT { return nil }
            throw Self.problem
        }
        let handle = FileHandle(fileDescriptor: fd)
        defer { try? handle.close() }
        var info = stat()
        guard fstat(fd, &info) == 0, info.st_mode & S_IFMT == S_IFREG,
              info.st_nlink == 1, info.st_size <= Self.sizeLimit else { throw Self.problem }
        do {
            let data = try handle.read(upToCount: Self.sizeLimit + 1) ?? Data()
            guard data.count == info.st_size else { throw Self.conflict }
            return data
        } catch let error as Problem { throw error }
        catch { throw Self.problem }
    }

    func load() throws -> Snapshot {
        try validate()
        let source = try read(original)
        let saved = try read(draft)
        guard let initial = String(data: source ?? Data(), encoding: .utf8),
              let current = String(data: saved ?? source ?? Data(), encoding: .utf8) else {
            throw Problem("Az adatlap szövege nem olvasható UTF-8 formátumban.")
        }
        return Snapshot(original: initial, text: current, edited: saved != nil,
                        source: original, sourceData: source, draftData: saved)
    }

    /// Create only the sidecar directories. Pin each directory while opening its child.
    private func prepare() throws -> Int32 {
        var fd = open(localPath(root), O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW_ANY)
        guard fd >= 0 else { throw Self.problem }
        for name in directory.pathComponents.dropFirst(root.pathComponents.count) {
            guard mkdirat(fd, name, 0o700) == 0 || errno == EEXIST else {
                close(fd)
                throw Self.problem
            }
            let child = openat(fd, name, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
            close(fd)
            guard child >= 0 else { throw Self.problem }
            fd = child
        }
        return fd
    }

    private func write(_ data: Data, named name: String, in folder: Int32) throws {
        let fd = openat(folder, name, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0o600)
        guard fd >= 0 else { throw Self.problem }
        let handle = FileHandle(fileDescriptor: fd)
        do {
            try handle.write(contentsOf: data)
            try handle.synchronize()
            try handle.close()
        } catch {
            try? handle.close()
            throw Problem("A mentés sikertelen. Ellenőrizd a szabad helyet és a jogosultságokat.")
        }
    }

    @discardableResult
    func save(_ raw: String, expected: Snapshot) throws -> Snapshot {
        try validate()
        guard raw.utf8.count <= Self.sizeLimit else { throw Problem("Az adatlap túl nagy.") }
        guard expected.source == original else { throw Self.conflict }
        let folder = try prepare()
        defer { close(folder) }
        guard flock(folder, LOCK_EX | LOCK_NB) == 0 else { throw Self.conflict }
        guard try load() == expected else { throw Self.conflict }
        let data = Data(raw.utf8)
        if expected.draftData == data { return expected }

        // Immutable copies are created exclusively. A failed write never replaces
        // the currently selected file or any earlier draft.
        let token = UUID().uuidString
        let staging = ".v\(version)-\(token).pending"
        try write(data, named: staging, in: folder)
        if let prior = expected.draftData {
            try write(prior, named: "v\(version)-\(token).previous.txt", in: folder)
        }
        guard try load() == expected else { throw Self.conflict }
        let result = expected.edited
            ? renameat(folder, staging, folder, file)
            : renameatx_np(folder, staging, folder, file, UInt32(RENAME_EXCL))
        guard result == 0 else { throw Self.problem }
        return try load()
    }
}
