import Foundation

@main struct EditMetadataTests {
    private static func identical(_ a: String, _ b: String) {
        precondition(a.utf8.elementsEqual(b.utf8), "A szerkesztés megváltoztatta a szöveg másik részét.")
    }

    static func main() throws {
        let initial = "Cím 🎄\r\nElső sor\r\n\r\nKérdés?\r\n\r\n00:00  Kezdés\r\n0:10\tdm\r\n01:00 Vége\r\n\r\nSzimi ❤️\r\n\r\n#tesco #dmhaul\r\n"
        for raw in ["", "Cím", "Cím\n", "\n\n", "A\n\n0:00 A\n", initial,
                    "Cím\nLeírás\r\n00:00 A\n00:11 B\n\n00:25 C\rZárás\n\n"] {
            identical(EditMetadata(raw).raw, raw)
        }
        var model = EditMetadata(initial)
        precondition(model.bodyBytes == initial.replacingOccurrences(of: "\r\n", with: "\n").split(separator: "\n", maxSplits: 1)[1].trimmingCharacters(in: .whitespacesAndNewlines).utf8.count)
        precondition(model.structured && model.chapters.map(\.seconds) == [0, 10, 60])
        precondition(model.intro == "Első sor\r\n\r\nKérdés?" && model.ending == "Szimi ❤️\r\n\r\n#tesco #dmhaul")
        precondition(model.issue(duration: 70) == nil && model.issue(duration: 69.99) != nil)
        model.title = "Új cím"
        model.intro = "Rövid bevezetés"
        model.chapters[1].timestamp = "00:20"
        model.chapters[1].title = "Vásárlás"
        model.ending = "Köszönöm!\r\n#haul"
        identical(model.raw, "Új cím\r\nRövid bevezetés\r\n\r\n00:00  Kezdés\r\n00:20\tVásárlás\r\n01:00 Vége\r\n\r\nKöszönöm!\r\n#haul\r\n")
        let originalIDs = model.chapters.map(\.id)
        model.chapters.insert(.init(timestamp: "00:40", title: "Új sor"), at: 2)
        precondition(model.raw.contains("Vásárlás\r\n00:40 Új sor\r\n01:00"))
        model.chapters.remove(at: 2)
        precondition(model.chapters.map(\.id) == originalIDs)
        model.chapters[0].title = ""
        precondition(model.issue(duration: nil) != nil)
        let valid = "00:00 A\n0:10 B\n00:20 C"
        let prose = "Cím\n00:00 A\nKöztes szöveg\n0:10 B\n00:20 C\nSzimi"
        let mixed = EditMetadata(prose)
        precondition(!mixed.structured && mixed.issue(duration: nil) == nil)
        identical(mixed.raw, prose)
        var empty = EditMetadata("")
        precondition(empty.issue(duration: nil) != nil)
        empty.title = "Cím"
        precondition(empty.issue(duration: nil) != nil)
        empty.intro = "Bevezetés"
        empty.chapters = [.init(timestamp: "00:00", title: "A"), .init(timestamp: "0:10", title: "B"),
                          .init(timestamp: "00:20", title: "C")]
        empty.ending = "#haul"
        identical(empty.raw, "Cím\nBevezetés\n\n"+valid+"\n\n#haul")
        precondition(empty.issue(duration: 30) == nil)
        empty.intro = "00:99 Érvénytelen"
        precondition(empty.issue(duration: nil) != nil)
        for extra in ["1:05", "1:05   ", "00:60 Egy", "1:60:00 Kettő", "1:02:03 Kettő", "1:2 Rövid", "0:29 Túl korai",
                      "0:20 Ismétlés", "0:00 Hátra", " 1:55 Rossz", "-1:23 Hibás", "1::20 Nem", ":02 Nem", "1:20:30:45 Nem",
                      "99999999999999999999:00 Nem", String(Int.max) + ":00 Nem"] {
            let raw = "Cím\n"+valid+"\n"+extra
            identical(EditMetadata(raw).raw, raw)
            precondition(EditMetadata(raw).issue(duration: nil) != nil, extra)
        }
        for text in ["\n"+valid, "Cím\n0:00 A\n0:10 B", "Cím\n00:01 A\n00:11 B\n00:21 Vége", "A<\n"+valid, "Cím\n"+valid+"\n>"] {
            precondition(EditMetadata(text).issue(duration: nil) != nil)
        }
        var limits = EditMetadata(String(repeating: "e\u{301}", count: 50)+"\n"+valid)
        precondition(limits.issue(duration: nil) == nil)
        limits.title += "a"
        precondition(limits.issue(duration: nil) != nil)
        limits.title = "Cím"
        limits.ending = String(repeating: "á", count: 100)
        limits.ending += String(repeating: "x", count: 5000 - limits.bodyBytes)
        precondition(limits.bodyBytes == 5000 && limits.issue(duration: nil) == nil)
        limits.ending += "x"
        precondition(limits.issue(duration: nil) != nil)
        // Optional read-only smoke test. Never require real footage in the suite.
        if let file = CommandLine.arguments.dropFirst().first {
            let raw = try String(contentsOfFile: file, encoding: .utf8)
            var v5 = EditMetadata(raw)
            identical(v5.raw, raw)
            precondition(v5.structured && v5.chapters.count == 9 && v5.issue(duration: 1082.5) == nil)
            v5.title = "Próba"
            identical(v5.raw, "Próba" + raw.drop(while: { !$0.isNewline }))
            print("Haul v5 roundtrip OK")
        }
        print("Metadata editor OK")
    }
}
