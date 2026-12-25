import Foundation
import Darwin

@main struct SourceDraftTests {
    static func check(_ ok: Bool, line: UInt = #line) {
        precondition(ok, "Source draft test failed at line \(line)")
    }
    static func reject(_ action: () throws -> Void, line: UInt = #line) {
        do { try action(); preconditionFailure("Accepted an invalid source draft at line \(line)") }
        catch { check(!error.localizedDescription.isEmpty, line: line) }
    }
    static func main() throws {
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent("source-draft-" + UUID().uuidString)
        let dev = root.appendingPathComponent("dev")
        try fm.createDirectory(at: dev, withIntermediateDirectories: true)
        let store = SourceDraftStore(directory: dev)
        let active = "2026-12-24-deadbeef", other = "2026-12-24"
        let paths = ["/Volumes/Olympus offline/DCIM/P1010231.MOV", "/offline/Blokk áruházi 1.HEIC"]
        let draft = SourceDraft(projectID: active, paths: paths, previousImportID: nil)
        let subfolder = dev.appendingPathComponent(".source-drafts")
        let file = subfolder.appendingPathComponent(active + ".json")
        let second = subfolder.appendingPathComponent(other + ".json")
        let prior = SourceDraft(projectID: other, paths: [paths[1]], previousImportID: "previous-1")
        check(try store.load(active) == nil)
        check(!fm.fileExists(atPath: subfolder.path))
        try store.save(draft)
        try store.save(prior)
        check(try SourceDraftStore(directory: dev).load(active) == draft)
        check(try store.load(other) == prior)
        func mode(_ url: URL) throws -> Int {
            let attributes = try fm.attributesOfItem(atPath: url.path)
            return (attributes[.posixPermissions] as? NSNumber)?.intValue ?? 0
        }
        check(try mode(subfolder) == 0o700)
        check(try mode(file) == 0o600)
        try store.clear(active)
        check(try store.load(active) == nil)
        check(try store.load(other) == prior)
        let marker = try String(contentsOf: file, encoding: .utf8)
        check(marker.contains("cleared") && !marker.contains("Olympus"))
        check(try mode(file) == 0o600)
        try store.save(draft)
        let contents = try Data(contentsOf: file)
        for id in ["", "../bad", "2026-02-31", active + "/../x", active + "\n", "2026-12-24-nohex123"] {
            reject { _ = try store.load(id) }
            reject { try store.clear(id) }
            reject { try store.save(SourceDraft(projectID:id,paths:paths,previousImportID:nil)) }
        }
        for bad in [[], ["clip.mp4"], ["file:///clip.mp4"], ["/"], ["/a\0.mp4"], ["/../clip.mp4"],
                    ["/a//clip.mp4"], ["/a/./clip.mp4"], ["/a/file.txt"], [paths[0],paths[0]]] {
            reject { try store.save(SourceDraft(projectID:active, paths:bad, previousImportID:nil)) }
        }
        reject { try store.save(SourceDraft(projectID:active, paths:paths, previousImportID:"../invalid")) }
        check(try Data(contentsOf:file) == contents)

        DispatchQueue.concurrentPerform(iterations: 8) { i in
            let candidate = SourceDraft(projectID:active, paths:["/missing/\(i).mp4"], previousImportID:"job-\(i)")
            try! store.save(candidate)
            let current = try! store.load(active)!
            check(current.projectID == active && current.paths.count == 1)
        }
        check(try store.load(other) == prior)
        check(try fm.contentsOfDirectory(atPath: subfolder.path).count == 2)

        let alias = root.appendingPathComponent("alias")
        try fm.createSymbolicLink(at:alias, withDestinationURL:dev)
        reject { try SourceDraftStore(directory:alias).save(draft) }
        let otherDev = root.appendingPathComponent("other")
        try fm.createDirectory(at:otherDev, withIntermediateDirectories:false)
        try fm.createSymbolicLink(at:otherDev.appendingPathComponent(".source-drafts"),withDestinationURL:subfolder)
        reject { _ = try SourceDraftStore(directory:otherDev).load(active) }
        reject { try SourceDraftStore(directory:otherDev).clear(active) }

        let old = try Data(contentsOf:second)
        let malformed = [Data("{".utf8), Data(), old, Data(repeating:32,count:4 * 1024 * 1024 + 1)]
        for bytes in malformed {
            try bytes.write(to:file)
            reject { _ = try store.load(active) }
            reject { try store.save(draft) }
            reject { try store.clear(active) }
            check(try Data(contentsOf:file) == bytes)
        }
        let document = try JSONSerialization.jsonObject(with: contents) as! [String:Any]
        for (field, bad) in [("schema",2 as Any),("phase","cleared"),("draft",["projectID":other,"paths":paths] as [String:Any]),
                             ("draft",["projectID":active,"paths":["/../a.mp4"]] as [String:Any])] {
            let corrupt = document.merging([field:bad]) { _,new in new }
            try JSONSerialization.data(withJSONObject:corrupt).write(to:file)
            reject { _ = try store.load(active) }
        }
        try contents.write(to:file)
        try fm.linkItem(at:file,to:root.appendingPathComponent("linked"))
        reject { _ = try store.load(active) }
        reject { try store.clear(active) }
        try fm.moveItem(at:file,to:root.appendingPathComponent("saved"))
        try fm.createSymbolicLink(at:file,withDestinationURL:second)
        reject { _ = try store.load(active) }
        reject { try store.save(draft) }
        check(try Data(contentsOf:second) == old)
        print("Source draft recovery, isolation, atomic writes and tombstones OK")
    }
}
