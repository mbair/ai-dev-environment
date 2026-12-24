import Foundation

@main struct StudioPreferencesTests {
    static func check(_ condition: Bool, line: UInt = #line) {
        precondition(condition, "StudioPreferences test failed at line \(line)")
    }

    static func rejected(_ action: () throws -> Void, line: UInt = #line) {
        do { try action(); preconditionFailure("Unexpected success at line \(line)") }
        catch { check(!error.localizedDescription.isEmpty, line: line) }
    }

    static func main() throws {
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent("studio-preferences-\(UUID().uuidString)")
        func workspace(_ name: String) throws -> StudioPreferencesStore {
            let folder = root.appendingPathComponent(name)
            try fm.createDirectory(at: folder, withIntermediateDirectories: true)
            return StudioPreferencesStore(directory: folder)
        }
        let name = "StudioPreferences-v1.json"
        let store = try workspace("dev")
        let file = store.directory.appendingPathComponent(name)
        let defaults = StudioPreferences()
        check(try store.load() == defaults)
        check(!fm.fileExists(atPath: file.path))
        check(defaults.start == "resume" && defaults.autoOpenReview && defaults.autoPrepare)
        check(defaults.skipSeconds == 5 && defaults.playbackRate == 1 && defaults.volume == 1)
        check(defaults.captionSize == 14 && defaults.followCaptions && defaults.showTimecodes)
        check(defaults.showCaptions && !defaults.fullTextEditor)
        check(defaults.youtubeSignature.isEmpty && defaults.signatureValid)
        check(defaults.importKind == "all" && defaults.includeSubfolders)

        var edited = defaults
        edited.start = "latest"
        edited.autoOpenReview = false
        edited.autoPrepare = false
        edited.skipSeconds = 15
        edited.playbackRate = 1.25
        edited.volume = 0.45
        edited.captionSize = 18
        edited.followCaptions = false
        edited.showCaptions = false
        edited.showTimecodes = false
        edited.fullTextEditor = true
        edited.youtubeSignature = "Jó szórakozást! 🌸\n\n#videó #bevásárlás"
        edited.importKind = "video"
        edited.includeSubfolders = false
        try store.save(edited)
        let prior = try Data(contentsOf: file)
        check(try StudioPreferencesStore(directory: store.directory).load() == edited)
        check(try workspace("separate").load() == defaults)
        try store.save(edited)
        check(try Data(contentsOf: file) == prior)

        func invalid(_ update: (inout StudioPreferences) -> Void) {
            var bad = edited
            update(&bad)
            rejected { try store.save(bad) }
        }
        invalid { $0.start = "other" }
        invalid { $0.importKind = "unsupported" }
        invalid { $0.skipSeconds = -5 }
        invalid { $0.playbackRate = 1.1 }
        invalid { $0.captionSize = 0 }
        invalid { $0.volume = -0.5 }
        invalid { $0.volume = 1.2 }
        invalid { $0.volume = .nan }
        invalid { $0.youtubeSignature = ">" }
        invalid { $0.youtubeSignature = "<" }
        invalid { $0.youtubeSignature = "abc\0def" }
        invalid { $0.youtubeSignature = String(repeating: "🌸", count: 300) + "a" }
        check(try Data(contentsOf: file) == prior)
        edited.youtubeSignature = String(repeating: "🌸", count: 300)
        edited.start = "sources"
        edited.importKind = "photo"
        edited.volume = 0
        try store.save(edited)
        check(try store.load() == edited)
        try store.save(defaults)
        check(try store.load() == defaults)
        check(try fm.contentsOfDirectory(atPath: store.directory.path) == [name])

        let partial = try workspace("first-version")
        try Data(#"{"schema":1,"values":{"skipSeconds":30}}"#.utf8)
            .write(to: partial.directory.appendingPathComponent(name), options: .withoutOverwriting)
        var expected = defaults
        expected.skipSeconds = 30
        check(try partial.load() == expected)

        for (index, text) in [
            "not JSON", #"{"schema":2,"values":{}}"#, #"{"values":{}}"#,
            #"{"schema":1,"values":{"volume":3}}"#, #"{"schema":1,"values":{"start":"invalid"}}"#,
            #"{"schema":1,"values":{"youtubeSignature":"<abc"}}"#,
            #"{"schema":1,"values":{"autoPrepare":null}}"#, String(repeating: " ", count: 40_000)
        ].enumerated() {
            let broken = try workspace("broken-\(index)")
            let location = broken.directory.appendingPathComponent(name)
            let bytes = Data(text.utf8)
            try bytes.write(to: location, options: .withoutOverwriting)
            rejected { _ = try broken.load() }
            rejected { try broken.save(edited) }
            check(try Data(contentsOf: location) == bytes)
        }

        let link = root.appendingPathComponent("alias")
        try fm.createSymbolicLink(at: link, withDestinationURL: store.directory)
        let alias = StudioPreferencesStore(directory: link)
        rejected { _ = try alias.load() }
        rejected { try alias.save(edited) }
        let indirect = try workspace("indirect")
        try fm.createSymbolicLink(at: indirect.directory.appendingPathComponent(name), withDestinationURL: file)
        rejected { _ = try indirect.load() }
        rejected { try indirect.save(edited) }
        check(try store.load() == defaults)
        let locked = open(store.directory.path, O_RDONLY | O_DIRECTORY | O_CLOEXEC)
        guard locked >= 0, flock(locked, LOCK_EX | LOCK_NB) == 0 else { preconditionFailure() }
        rejected { try store.save(edited) }
        close(locked)
        check(try store.load() == defaults)
        try store.save(edited,expected:defaults)
        rejected { try store.save(defaults,expected:defaults) }
        check(try store.load() == edited)
        try store.save(defaults,expected:edited)
        check(try store.load() == defaults)
        print("Studio preferences OK")
    }
}
