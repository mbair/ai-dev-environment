import Foundation

@main struct MetadataStoreTests {
    static func check(_ ok: Bool, line: UInt = #line) {
        precondition(ok, "MetadataStore test failed at line \(line)")
    }
    static func rejected(_ operation: () throws -> Void, line: UInt = #line) {
        do { try operation(); preconditionFailure("Unexpected success at line \(line)") }
        catch { check(!error.localizedDescription.isEmpty, line: line) }
    }
    static func main() throws {
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent("studio-meta-\(UUID().uuidString)")
        let project = root.appendingPathComponent("Videok/2026-12-23")
        let v5 = MetadataStore(project: project, version: 5)
        let v4 = MetadataStore(project: project, version: 4)
        try fm.createDirectory(at: project.appendingPathComponent("YouTube"), withIntermediateDirectories: true)
        let raw = "Árak 🎄\r\nElső szöveg\r\n\r\n00:00 Eleje\r\n#teszt\r\n"
        try Data(raw.utf8).write(to: v5.original, options: .withoutOverwriting)
        let base = try v5.load()
        check(base.text == raw && base.original == raw && !base.edited && v5.active == v5.original)
        check(v5.draft.path == root.appendingPathComponent("Meres/Studio2/YouTube-adatlapok/2026-12-23/v5.txt").path)
        let before = try v4.load()
        check(before.text.isEmpty && !before.edited)
        rejected { try v5.save("v4", expected: before) }
        let edited = try v5.save("Új\nLeírás", expected: base)
        check(edited.edited && v5.active == v5.draft && edited.original == raw)
        check(try v5.load() == edited)
        check(try v4.load() == before)
        rejected { try v5.save("Elavult változat", expected: base) }
        let restored = try v5.save(edited.original, expected: edited)
        check(restored.text == raw && restored.edited)
        check(try Data(contentsOf: v5.original) == Data(raw.utf8))
        check(try Data(contentsOf: v5.draft) == Data(raw.utf8))
        let files = try fm.contentsOfDirectory(at: v5.draft.deletingLastPathComponent(), includingPropertiesForKeys: nil)
        let history = files.filter { $0.lastPathComponent.hasSuffix(".previous.txt") }
        check(history.count == 1)
        check(try Data(contentsOf: history[0]) == Data(edited.text.utf8))
        check(try v5.save(raw, expected: restored) == restored)
        DispatchQueue.concurrentPerform(iterations: 8) { index in
            _ = try? v4.save("párhuzamos \(index)", expected: before)
        }
        let first = try v4.load()
        check(first.text.hasPrefix("párhuzamos ") && first.edited && first.original.isEmpty)
        check(!fm.fileExists(atPath: v4.original.path))
        // Original appeared after opening the editor.
        try Data("külső forrás".utf8).write(to: v4.original, options: .withoutOverwriting)
        rejected { try v4.save("ütközés", expected: first) }
        check(try v4.load().text == first.text)

        let v3 = MetadataStore(project: project, version: 3)
        try Data([0xff]).write(to: v3.draft, options: .withoutOverwriting)
        check(v3.active == v3.draft)
        rejected { _ = try v3.load() }
        let v2 = MetadataStore(project: project, version: 2)
        try fm.createSymbolicLink(at: v2.draft, withDestinationURL: v5.original)
        check(v2.active == v2.draft)
        rejected { _ = try v2.load() }
        let v1 = MetadataStore(project: project, version: 1)
        let empty = try v1.load()
        try fm.createSymbolicLink(at: v1.draft, withDestinationURL: v1.original)
        check(v1.active == v1.draft)
        rejected { _ = try v1.load() }
        rejected { try v1.save("ütközés", expected: empty) }
        check(!fm.fileExists(atPath: v1.original.path))
        let nextProject = root.appendingPathComponent("Videok/2026-12-24")
        try fm.createDirectory(at: nextProject, withIntermediateDirectories: true)
        let next = MetadataStore(project: nextProject, version: 5)
        let blank = try next.load()
        try fm.createSymbolicLink(at: next.draft.deletingLastPathComponent(), withDestinationURL: project)
        check(next.active == next.draft)
        rejected { _ = try next.load() }
        rejected { try next.save("Másik projekt", expected: blank) }
        check(!fm.fileExists(atPath: project.appendingPathComponent("v5.txt").path))
        rejected { _ = try MetadataStore(project: project, version: 0).load() }
        rejected { _ = try MetadataStore(project: project.deletingLastPathComponent(), version: 1).load() }
        print("Metadata store OK")
    }
}
