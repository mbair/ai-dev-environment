import Foundation

@main struct LegacyPreviewsTests {
    static func main() throws {
        let fm = FileManager.default
        let root = fm.temporaryDirectory.resolvingSymlinksInPath().appendingPathComponent("studio-previews-\(UUID().uuidString)")
        let reference = root.appendingPathComponent("Videok")
        func episode(_ name: String) throws -> URL {
            let folder = reference.appendingPathComponent(name)
            try fm.createDirectory(at: folder.appendingPathComponent("04-Elozetes"), withIntermediateDirectories: true)
            return folder
        }
        func url(_ folder: URL, _ version: String) -> URL {
            folder.appendingPathComponent("04-Elozetes/Szimi-Haul-v\(version).mp4")
        }
        func sample(_ folder: URL, _ version: String) throws {
            try Data([1]).write(to: url(folder, version), options: .withoutOverwriting)
        }
        let newest = try episode("2026-12-25")
        let empty = try episode("2026-12-24")
        let good = try episode("2026-12-23")
        let older = try episode("2024-02-29")
        let invalid = try episode("2026-02-29")
        let archive = try episode("A korábbi projekt")
        let hidden = try episode(".hidden")
        try Data().write(to: url(newest, "7"), options: .withoutOverwriting)
        for version in ["1", "5", "10", "0", "-1", "02", "+3", "9999999999999999999999", "8-copy", ""] {
            try sample(good, version)
        }
        try fm.createDirectory(at: url(good, "11"), withIntermediateDirectories: false)
        for p in [older, invalid, archive, hidden] { try sample(p, "1") }

        let outside = root.appendingPathComponent("other.mp4")
        try Data([42]).write(to: outside, options: .withoutOverwriting)
        try fm.createSymbolicLink(at: url(newest, "8"), withDestinationURL: outside)
        try fm.createSymbolicLink(at: url(good, "12"), withDestinationURL: outside)
        try fm.createSymbolicLink(at: url(good, "13"), withDestinationURL: root.appendingPathComponent("missing"))
        try fm.linkItem(at: outside, to: url(good, "14"))
        precondition(mkfifo(url(good, "15").path, 0o600) == 0)
        let projectLink = reference.appendingPathComponent("2026-12-26")
        try fm.createSymbolicLink(at: projectLink, withDestinationURL: good)
        let linkedSubfolder = reference.appendingPathComponent("2026-12-27")
        try fm.createDirectory(at: linkedSubfolder, withIntermediateDirectories: false)
        try fm.createSymbolicLink(at: linkedSubfolder.appendingPathComponent("04-Elozetes"),
                                  withDestinationURL: good.appendingPathComponent("04-Elozetes"))
        let referenceLink = root.appendingPathComponent("aliases")
        try fm.createSymbolicLink(at: referenceLink, withDestinationURL: reference)

        let files = LegacyPreviews.files(in: good)
        precondition(files.map(\.version) == [10, 5, 1])
        precondition(files[0].url.resolvingSymlinksInPath() == url(good, "10").resolvingSymlinksInPath())
        for p in [newest, empty, projectLink, linkedSubfolder, referenceLink.appendingPathComponent("2026-12-23")] {
            precondition(LegacyPreviews.files(in: p).isEmpty)
        }
        precondition(LegacyPreviews.folders(in: referenceLink).isEmpty)
        precondition(LegacyPreviews.projects(in: referenceLink).isEmpty)
        precondition(LegacyPreviews.projects(in: reference).map(\.lastPathComponent) == [good, older].map(\.lastPathComponent))
        precondition(LegacyPreviews.folders(in: reference).map(\.lastPathComponent) ==
                     [archive, newest, empty, good, invalid, older].map(\.lastPathComponent))
        try sample(empty, "1")
        precondition(LegacyPreviews.projects(in: reference).first?.lastPathComponent == empty.lastPathComponent)
        print("Legacy previews OK")
    }
}
