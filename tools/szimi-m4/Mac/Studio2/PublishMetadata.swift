import Foundation

/// A display-only projection of the title-first YouTube text file.
/// Validation, hashing and publication must continue to use the original file.
struct PublishMetadata: Equatable, Sendable {
    struct Chapter: Identifiable, Equatable, Sendable {
        let id: Int
        let timestamp: String
        let seconds: Int
        let title: String
    }

    let title: String
    let description: String
    let chapters: [Chapter]

    init(_ raw: String) {
        let lines = raw.split(omittingEmptySubsequences: false, whereSeparator: { $0.isNewline })
        title = lines.first?.trimmingCharacters(in: .whitespaces) ?? ""
        var prose: [String] = []
        var entries: [Chapter] = []
        var afterChapter = false
        for line in lines.dropFirst() {
            if let chapter = Self.chapter(line, id: entries.count) {
                entries.append(chapter)
                afterChapter = true
            } else {
                // Both sides of a removed chapter block may have paragraph separators.
                if afterChapter && line.isEmpty && prose.last == "" { continue }
                prose.append(String(line))
                afterChapter = false
            }
        }
        description = prose.joined(separator: "\n").trimmingCharacters(in: .newlines)
        chapters = entries
    }

    private static func chapter(_ line: Substring, id: Int) -> Chapter? {
        let parts = line.split(maxSplits: 1, whereSeparator: { $0 == " " || $0 == "\t" })
        guard parts.count == 2 else { return nil }
        let name = parts[1].trimmingCharacters(in: .whitespaces)
        let fields = parts[0].split(separator: ":", omittingEmptySubsequences: false)
        guard !name.isEmpty, fields.count == 2 || fields.count == 3 else { return nil }
        var seconds = 0
        for (index, field) in fields.enumerated() {
            guard field.utf8.allSatisfy({ (48...57).contains($0) }),
                  let value = Int(field),
                  index == 0 || (field.utf8.count == 2 && value < 60),
                  seconds <= (Int.max - value) / 60 else { return nil }
            seconds = seconds * 60 + value
        }
        return Chapter(id: id, timestamp: String(parts[0]), seconds: seconds, title: name)
    }
}
