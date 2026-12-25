import Foundation

@main struct MediaFilterTests {
    static func main() throws {
        if CommandLine.arguments.count==3 {
            let project=URL(fileURLWithPath:CommandLine.arguments[1]).standardizedFileURL
            let sample=URL(fileURLWithPath:CommandLine.arguments[2])
            let staging=USBStaging(session:project.appendingPathComponent("work/usb-"+UUID().uuidString))
            let attempt=try staging.begin()
            let folder=attempt.appendingPathComponent(UUID().uuidString)
            try FileManager.default.createDirectory(at:folder,withIntermediateDirectories:false)
            let file=folder.appendingPathComponent("IMG_0001.mp4")
            try FileManager.default.copyItem(at:sample,to:file)
            let size=try file.resourceValues(forKeys:[.fileSizeKey]).fileSize!
            try staging.record(file,bytes:Int64(size),position:1,total:2)
            let resumed=USBStaging(session:project.appendingPathComponent("work/usb-"+UUID().uuidString))
            let batches=resumed.list()
            guard batches.count==1,let first=batches.first else {throw CocoaError(.fileReadCorruptFile)}
            let recovered=try resumed.recover(first)
            // Directory enumeration can return /private/var for a /var URL.
            // Compare standard paths but pass the actual UI result to the worker.
            guard recovered.count==1,let saved=recovered.first,
                  saved.standardizedFileURL.path==file.standardizedFileURL.path else {throw CocoaError(.fileReadCorruptFile)}
            print(saved.path)
            return
        }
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
        try testRecovery(root)
        print("Media filter and simulated USB recovery OK")
    }

    static func testRecovery(_ root: URL) throws {
        func rejected(_ operation: () throws -> Void) {
            do { try operation(); preconditionFailure("Accepted an invalid USB copy") } catch { }
        }
        let fm = FileManager.default
        let root = root.standardizedFileURL
        func newSession(_ project: String) -> USBStaging {
            USBStaging(session: root.appendingPathComponent(project + "/work/usb-" + UUID().uuidString))
        }
        for project in ["first", "second", "redirected"] {
            try fm.createDirectory(at: root.appendingPathComponent(project), withIntermediateDirectories: false)
        }
        var token = USBRequestToken()
        let stale = token.begin()
        token.cancel()
        let fresh = token.begin()
        precondition(!token.consume(stale) && !token.consume(nil) && token.consume(fresh) && !token.consume(fresh))
        let original = newSession("first")
        let attempt = try original.begin()
        func staged(_ attempt: URL, _ text: String = "test") throws -> URL {
            let item = attempt.appendingPathComponent(UUID().uuidString)
            try fm.createDirectory(at: item, withIntermediateDirectories: false)
            let file = item.appendingPathComponent("IMG_0001.MOV")
            try Data(text.utf8).write(to: file, options: .withoutOverwriting)
            return file
        }
        let one = try staged(attempt), two = try staged(attempt, "next")
        let partial = try staged(attempt, "te")
        try original.record(one, bytes: 4, position: 1, total: 3)
        try original.record(two, bytes: 4, position: 2, total: 3)
        rejected { try original.record(partial, bytes: 4, position: 3, total: 3) }
        rejected { try original.record(one, bytes: 4, position: 1, total: 3) }
        try Data("{".utf8).write(to: partial.deletingLastPathComponent().appendingPathComponent(".studio-usb-v1.json"))
        let restarted = newSession("first")
        let groups = restarted.list()
        precondition(groups.count == 1 && groups[0].receipts.count == 2 && groups[0].receipts[0].total == 3)
        let recovered = try restarted.recover(groups[0])
        precondition(recovered.map { $0.standardizedFileURL.path } == [one.path, two.path])
        let other = newSession("second")
        precondition(other.list().isEmpty)
        rejected { _ = try other.recover(groups[0]) }
        rejected { try other.record(partial, bytes: 2, position: 1, total: 1) }
        let source = root.appendingPathComponent("first"), target = root.appendingPathComponent("second")
        let sd = root.appendingPathComponent("DCIM/c.HEIC")
        let nested = root.appendingPathComponent("DCIM/work/usb-photos")
        try fm.createDirectory(at: nested, withIntermediateDirectories: true)
        let ordinary = nested.appendingPathComponent("IMG_0037.HEIC")
        try fm.copyItem(at:sd,to:ordinary)
        let plain = try USBStaging.carry([sd,ordinary], from: source, to: target)
        precondition(plain == [sd,ordinary] && !fm.fileExists(atPath: target.appendingPathComponent("work").path))
        rejected { _ = try USBStaging.carry([one, partial], from: source, to: target) }
        rejected { _ = try USBStaging.carry([one], from: target, to: source) }
        rejected { _ = try USBStaging.carry([one], from: source, to: source) }
        rejected { _ = try USBStaging.carry([one], from: source, to: nested) }
        let alias = root.appendingPathComponent("alias")
        try fm.createSymbolicLink(at:alias, withDestinationURL:root)
        rejected { _ = try USBStaging.carry([one], from: source, to: alias.appendingPathComponent("second")) }
        let aliasFile = alias.appendingPathComponent(String(one.path.dropFirst(root.path.count + 1)))
        rejected { _ = try USBStaging.carry([aliasFile], from: source, to: target) }
        let isolated = root.appendingPathComponent("orphan")
        try fm.copyItem(at: one.deletingLastPathComponent(), to: isolated)
        rejected { _ = try USBStaging.carry([isolated.appendingPathComponent(one.lastPathComponent)], from: source, to: target) }
        precondition(!fm.fileExists(atPath: target.appendingPathComponent("work").path))
        let carried = try USBStaging.carry([recovered[1], sd, recovered[0]], from: source, to: target)
        precondition(carried.count == 3 && carried[1] == sd)
        let batch = other.list()
        precondition(batch.count == 1 && batch[0].receipts.count == 2)
        precondition(batch[0].receipts.allSatisfy { $0.project == "second" && $0.total == 2 })
        let copies = try other.recover(batch[0])
        precondition(copies.map { $0.standardizedFileURL.path } == [carried[0].path,carried[2].path])
        let expected = try [two,one].map { try Data(contentsOf: $0) }
        let actual = try copies.map { try Data(contentsOf: $0) }
        precondition(expected == actual)
        let subset = try USBStaging.carry([one], from: source, to: target)
        precondition(subset.count == 1 && subset[0] != carried[2] && other.list().count == 2)
        let retry = try restarted.begin()
        let complete = try staged(retry)
        try restarted.record(complete, bytes: 4, position: 1, total: 1)
        precondition(restarted.list().count == 2)
        try Data("fake".utf8).write(to: one)
        rejected { _ = try restarted.recover(groups[0]) }
        rejected { _ = try USBStaging.carry([two,one], from: source, to: target) }
        let stillValid = try other.recover(batch[0])
        precondition(stillValid.count == 2 && other.list().count == 2)
        let completeGroup = restarted.list().first { $0.id.standardizedFileURL.path == retry.path }!
        let good = try restarted.recover(completeGroup)
        precondition(good.count == 1 && good.first?.standardizedFileURL.path == complete.path)
        try fm.linkItem(at: complete, to: root.appendingPathComponent("unexpected-link.MOV"))
        rejected { _ = try restarted.recover(completeGroup) }
        try fm.createSymbolicLink(at: root.appendingPathComponent("redirected/work"), withDestinationURL: original.session.deletingLastPathComponent())
        let redirected = newSession("redirected")
        rejected { _ = try redirected.begin() }
        rejected { _ = try USBStaging.carry([two], from: source, to: root.appendingPathComponent("redirected")) }
        precondition(redirected.list().isEmpty)
        let link = retry.appendingPathComponent(UUID().uuidString)
        try fm.createSymbolicLink(at: link, withDestinationURL: one.deletingLastPathComponent())
        rejected { try restarted.record(link.appendingPathComponent(one.lastPathComponent), bytes: 4, position: 1, total: 1) }
    }
}
