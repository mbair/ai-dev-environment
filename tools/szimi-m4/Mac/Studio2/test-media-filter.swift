import Foundation

@main struct MediaFilterTests {
    static func main() throws {
        for ext in ["MOV", "mp4", "m4v", "MTS"] {
            precondition(MediaFilter.category("Videó." + ext) == "video")
        }
        for ext in ["jpg", "JPEG", "png", "HEIC", "heif"] {
            precondition(MediaFilter.category("Blokk." + ext) == "photo")
        }
        for name in [".alma.jpg", "../x.mov", "a.txt", "a.mp4.zip", ""] {
            precondition(MediaFilter.category(name) == nil)
        }
        precondition(MediaFilter.matches("Áruház.HEIC", category: "photo", kind: "all", query: "áruház"))
        precondition(!MediaFilter.matches("IMG.MOV", category: "video", kind: "photo", query: "IMG"))
        precondition(!MediaFilter.matches("IMG.MOV", category: "video", kind: "video", query: "DSC"))
        precondition(MediaFilter.transferBudget(bytes: 1_000_000_000) == 5_000_000_000)
        for size: Int64 in [0, -1, .max] { precondition(MediaFilter.transferBudget(bytes: size) == nil) }
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent("media-\(UUID().uuidString)")
        func path(_ file: String) -> URL { root.appendingPathComponent(file) }
        for directory in ["DCIM", ".hidden", "App.app/Contents"] {
            try fm.createDirectory(at: path(directory), withIntermediateDirectories: true)
        }
        for file in ["v2.MOV", "v10.mp4", "a.PNG", "b.txt", ".dot.jpg", "DCIM/c.HEIC",
                     "DCIM/d.MTS", ".hidden/skipped.mov", "App.app/Contents/icon.jpg"] {
            try Data(file.utf8).write(to: path(file), options: .withoutOverwriting)
        }
        try fm.createSymbolicLink(at: path("linked"), withDestinationURL: path("DCIM"))
        try fm.createSymbolicLink(at: path("photo.jpg"), withDestinationURL: path("a.PNG"))
        try fm.linkItem(at: path("v10.mp4"), to: path("z-hardlink.mp4"))
        func scan(_ urls: [URL], _ kind: String = "all", _ recursive: Bool = true) -> [String] {
            MediaFilter.scan(urls, kind: kind, includeSubfolders: recursive).map(\.lastPathComponent)
        }
        precondition(scan([path("v10.mp4"), path("z-hardlink.mp4")]) == ["v10.mp4"])
        precondition(scan([root], "all", false).count == 3)
        precondition(scan([root], "video", false).count == 2)
        precondition(scan([root], "photo") == ["a.PNG", "c.HEIC"])
        precondition(scan([root, root, path("DCIM"), path("v2.MOV")]).count == 5)
        precondition(scan([path("DCIM/d.MTS")], "video", false) == ["d.MTS"])
        precondition(scan([path(".dot.jpg"), path("linked/c.HEIC"), path("photo.jpg"), path("App.app"),
                           path("linked"), path(".hidden"), path(".hidden/skipped.mov"),
                           path("App.app/Contents/icon.jpg"), path("none"), path("b.txt")]).isEmpty)
        precondition(scan([path("a.PNG")], "video").isEmpty)
        precondition(scan([root], "unknown").isEmpty)
        print("Media filter OK")
    }
}
