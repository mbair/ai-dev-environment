import Foundation

/// Discovery checks local files only. Playback and final export validation
/// still belong to AVFoundation and the publication preflight.
enum LegacyPreviews {
    private static let subfolder = "04-Elozetes"

    // macOS redirects these two system prefixes to /private. Do not resolve
    // other links, including a symlink anywhere above the preview directory.
    private static func openLocal(_ url: URL, directory: Bool) -> Int32 {
        guard url.isFileURL, url.host?.isEmpty != false, !url.pathComponents.contains(".."),
              !url.path.contains("\0") else { return -1 }
        let path = url.path
        let local = path.hasPrefix("/var/") || path.hasPrefix("/tmp/") ? "/private" + path : path
        return open(local, O_RDONLY | O_CLOEXEC | O_NOFOLLOW_ANY | O_NONBLOCK | (directory ? O_DIRECTORY : 0))
    }

    private static func contents(of folder: URL) -> [URL] {
        let fd = openLocal(folder, directory: true)
        guard fd >= 0 else { return [] }
        defer { close(fd) }
        guard (try? folder.resourceValues(forKeys: [.volumeIsLocalKey]).volumeIsLocal) == true else { return [] }
        return (try? FileManager.default.contentsOfDirectory(
            at: folder, includingPropertiesForKeys: nil, options: .skipsHiddenFiles
        )) ?? []
    }

    private static func dated(_ name: String) -> Bool {
        let parts = name.split(separator: "-", omittingEmptySubsequences: false)
        guard parts.map(\.utf8.count) == [4, 2, 2],
              parts.allSatisfy({ $0.utf8.allSatisfy { (48...57).contains($0) } }),
              let year = Int(parts[0]), year > 0, let month = Int(parts[1]), let day = Int(parts[2]) else {
            return false
        }
        return DateComponents(year: year, month: month, day: day).isValidDate(in: Calendar(identifier: .gregorian))
    }

    /// Keep a project accessible in the menu even when no render is ready.
    static func folders(in reference: URL) -> [URL] {
        contents(of: reference).filter { project in
            let fd = openLocal(project.appendingPathComponent(subfolder), directory: true)
            guard fd >= 0 else { return false }
            close(fd)
            return true
        }.sorted { $0.lastPathComponent > $1.lastPathComponent }
    }

    /// Only dated episodes with a readable preview are automatic launch targets.
    static func projects(in reference: URL) -> [URL] {
        folders(in: reference).filter { dated($0.lastPathComponent) && !files(in: $0).isEmpty }
    }

    static func files(in project: URL) -> [(version: Int, url: URL)] {
        let prefix = "Szimi-Haul-v", suffix = ".mp4"
        return contents(of: project.appendingPathComponent(subfolder)).compactMap { url -> (version: Int, url: URL)? in
            let name = url.lastPathComponent
            guard name.hasPrefix(prefix), name.hasSuffix(suffix),
                  let version = Int(name.dropFirst(prefix.count).dropLast(suffix.count)),
                  version > 0, name == "\(prefix)\(version)\(suffix)" else { return nil }
            let fd = openLocal(url, directory: false)
            guard fd >= 0 else { return nil }
            defer { close(fd) }
            var info = stat()
            guard fstat(fd, &info) == 0, info.st_mode & S_IFMT == S_IFREG,
                  info.st_size > 0, info.st_nlink == 1 else { return nil }
            return (version, url)
        }.sorted { $0.version > $1.version }
    }
}
