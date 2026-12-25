import Foundation

@main struct PublishMetadataTests {
    static func main() {
        let raw = "Árak 🎄\r\nElső sor\r\n\r\nMásodik sor\r\n\r\n00:00 Kezdés\r\n1:05\tdm\r\n1:02:03  Vége ❤️\r\n\r\nSzimi\r\n\r\n#tesco #dmhaul\r\n"
        let data = PublishMetadata(raw)
        precondition(data.title == "Árak 🎄")
        precondition(data.description == "Első sor\n\nMásodik sor\n\nSzimi\n\n#tesco #dmhaul")
        precondition(data.chapters.map(\.seconds) == [0, 65, 3723])
        precondition(data.chapters.map(\.timestamp) == ["00:00", "1:05", "1:02:03"])
        precondition(data.chapters.map(\.title) == ["Kezdés", "dm", "Vége ❤️"])
        let invalid = ["00:60 Egy", "1:60:00 Kettő", "Ár 10:03", "1:2 Rövid", "00:00", "10:00  ",
                       "-1:23 Hibás", "1::20 Nem", ":02 Nem", "1:20:30:45 Nem", "10:00-kor indul",
                       "99999999999999999999:00 Nem", String(Int.max) + ":00 Nem"].joined(separator: "\n")
        let plain = PublishMetadata("Videó\n" + invalid)
        precondition(plain.chapters.isEmpty && plain.description == invalid)
        let repeated = PublishMetadata("Cím\n00:00 Egy\n00:00 Kettő\nMegmarad\n00:12 Három")
        precondition(repeated.chapters.map(\.id) == [0, 1, 2] && repeated.description == "Megmarad")
        precondition(PublishMetadata("").chapters.isEmpty && PublishMetadata("").title.isEmpty)
        precondition(PublishMetadata("Csak cím").description.isEmpty)
        precondition(PublishMetadata("\nLeírás").description == "Leírás")
        print("Publish metadata display OK")
    }
}
