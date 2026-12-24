import Foundation

/// Shared by Studio 2 builds in one development workspace. No project names,
/// credentials, permissions or publication answers belong in this model.
struct StudioPreferences: Codable, Equatable, Sendable {
    var start = "resume"
    var autoPrepare = true
    var autoOpenReview = true
    var skipSeconds = 5
    var playbackRate: Double = 1
    var volume: Double = 1
    var captionSize = 14
    var followCaptions = true
    var showCaptions = true
    var showTimecodes = true
    var fullTextEditor = false
    var youtubeSignature = ""
    var importKind = "all"
    var includeSubfolders = true

    static let signatureByteLimit = 1200
    var signatureValid: Bool {
        youtubeSignature.utf8.count <= Self.signatureByteLimit
            && youtubeSignature.rangeOfCharacter(from: CharacterSet(charactersIn: "<>\0")) == nil
    }

    static let skips = [3, 5, 10, 15, 30]
    static let rates = [0.75, 1, 1.25, 1.5, 2]
    static let captionSizes = [12, 14, 16, 18]

    fileprivate var valid: Bool {
        signatureValid && ["resume", "latest", "sources"].contains(start)
            && ["all", "video", "photo"].contains(importKind)
            && Self.skips.contains(skipSeconds)
            && Self.rates.contains(playbackRate)
            && Self.captionSizes.contains(captionSize)
            && volume.isFinite && (0...1).contains(volume)
    }

    init() {}

    // New preferences get their own defaults when reading an older v1 file.
    init(from decoder: Decoder) throws {
        self.init()
        let c = try decoder.container(keyedBy: CodingKeys.self)
        func value<T: Decodable>(_ key: CodingKeys, _ fallback: T) throws -> T {
            try c.contains(key) ? c.decode(T.self, forKey: key) : fallback
        }
        start = try value(.start, start)
        autoPrepare = try value(.autoPrepare, autoPrepare)
        autoOpenReview = try value(.autoOpenReview, autoOpenReview)
        skipSeconds = try value(.skipSeconds, skipSeconds)
        playbackRate = try value(.playbackRate, playbackRate)
        volume = try value(.volume, volume)
        captionSize = try value(.captionSize, captionSize)
        followCaptions = try value(.followCaptions, followCaptions)
        showCaptions = try value(.showCaptions, showCaptions)
        showTimecodes = try value(.showTimecodes, showTimecodes)
        fullTextEditor = try value(.fullTextEditor, fullTextEditor)
        youtubeSignature = try value(.youtubeSignature, youtubeSignature)
        importKind = try value(.importKind, importKind)
        includeSubfolders = try value(.includeSubfolders, includeSubfolders)
        guard valid else { throw PreferenceError.invalid }
    }
}

private enum PreferenceError: String, LocalizedError {
    case unavailable = "A beállítások helyi mappája vagy fájlja nem érhető el biztonságosan."
    case invalid = "A mentett beállítások hibásak vagy másik verzióhoz tartoznak. A fájl változatlan maradt."
    case value = "Az egyik választott beállítás érvénytelen. Ellenőrizd az értékeket."
    case busy = "A beállítások mentése már folyamatban van. Próbáld újra."
    case changed = "A beállítások közben megváltoztak. Nyisd meg újra a Studiót a legutóbbi értékekhez."
    case save = "A mentés sikertelen. Ellenőrizd a tárhelyet és az írási jogosultságot."
    var errorDescription: String? { rawValue }
}

struct StudioPreferencesStore: Sendable {
    let directory: URL
    private static let name = "StudioPreferences-v1.json"
    private struct Record: Codable {
        let schema: Int
        let values: StudioPreferences
    }

    // Pin the existing workspace before touching the one settings file.
    private func openFolder() throws -> Int32 {
        guard directory.isFileURL, directory.host?.isEmpty != false,
              !directory.pathComponents.contains(".."), !directory.path.contains("\0") else {
            throw PreferenceError.unavailable
        }
        // macOS redirects these two system prefixes to /private.
        let path = directory.path
        let local = path.hasPrefix("/var/") || path.hasPrefix("/tmp/") ? "/private" + path : path
        let folder = open(local, O_RDONLY | O_CLOEXEC | O_DIRECTORY | O_NOFOLLOW_ANY)
        guard folder >= 0 else { throw PreferenceError.unavailable }
        return folder
    }

    private func read(in folder: Int32) throws -> StudioPreferences? {
        let fd = openat(folder, Self.name, O_RDONLY | O_NONBLOCK | O_CLOEXEC | O_NOFOLLOW)
        guard fd >= 0 else {
            if errno == ENOENT { return nil }
            throw PreferenceError.unavailable
        }
        let handle = FileHandle(fileDescriptor: fd)
        defer { try? handle.close() }
        var info = stat()
        let limit = 32 * 1024
        guard fstat(fd, &info) == 0, info.st_mode & S_IFMT == S_IFREG,
              info.st_nlink == 1, info.st_size <= limit else { throw PreferenceError.unavailable }
        guard let data = try? handle.read(upToCount: limit + 1), data.count == info.st_size,
              let record = try? JSONDecoder().decode(Record.self, from: data),
              record.schema == 1 else { throw PreferenceError.invalid }
        return record.values
    }

    func load() throws -> StudioPreferences {
        let folder = try openFolder()
        defer { close(folder) }
        return try read(in: folder) ?? StudioPreferences()
    }

    func save(_ value: StudioPreferences, expected: StudioPreferences? = nil) throws {
        guard value.valid else { throw PreferenceError.value }
        let folder = try openFolder()
        defer { close(folder) }
        guard flock(folder, LOCK_EX | LOCK_NB) == 0 else { throw PreferenceError.busy }
        let prior = try read(in: folder)
        if prior == value { return }
        if let expected, (prior ?? StudioPreferences()) != expected { throw PreferenceError.changed }
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let bytes = try encoder.encode(Record(schema: 1, values: value))
        let temporary = ".preferences-\(UUID().uuidString).pending"
        let fd = openat(folder, temporary, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0o600)
        guard fd >= 0 else { throw PreferenceError.save }
        let handle = FileHandle(fileDescriptor: fd)
        do {
            try handle.write(contentsOf: bytes)
            try handle.synchronize()
            try handle.close()
        } catch {
            try? handle.close()
            unlinkat(folder, temporary, 0)
            throw PreferenceError.save
        }
        do {
            guard try read(in: folder) == prior else { throw PreferenceError.busy }
            let flags = prior == nil ? UInt32(RENAME_EXCL) : 0
            guard renameatx_np(folder, temporary, folder, Self.name, flags) == 0 else {
                throw PreferenceError.save
            }
        } catch {
            unlinkat(folder, temporary, 0)
            throw error
        }
    }
}
