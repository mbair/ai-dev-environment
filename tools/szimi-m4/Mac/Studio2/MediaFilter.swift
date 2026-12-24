import Foundation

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
