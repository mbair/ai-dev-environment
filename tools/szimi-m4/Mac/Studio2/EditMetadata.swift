import Foundation

/// A title-first text file with an optional, contiguous block of chapter rows.
/// Keep the original separators so an edit never rewrites unrelated text.
struct EditMetadata: Equatable {
    struct Row: Identifiable, Equatable {
        let id = UUID()
        var timestamp: String
        var title: String
        fileprivate var gap: String?
        private var separator = " "

        init(timestamp: String, title: String) {
            self.timestamp = timestamp
            self.title = title
        }

        fileprivate init(line: Substring, gap: String) {
            let first = line.firstIndex { !$0.isWhitespace } ?? line.endIndex
            let end = line[first...].firstIndex(where: \.isWhitespace) ?? line.endIndex
            let name = line[end...].firstIndex { $0 != " " && $0 != "\t" } ?? line.endIndex
            self.init(timestamp: String(line[..<end]), title: String(line[name...]))
            self.gap = gap
            separator = String(line[end..<name])
        }

        fileprivate var line: String {
            timestamp + (separator.isEmpty && !title.isEmpty ? " " : separator) + title
        }

        var seconds: Int? {
            let fields = timestamp.split(separator: ":", omittingEmptySubsequences: false)
            guard fields.count == 2, fields[1].utf8.count == 2,
                  fields.allSatisfy({ $0.utf8.allSatisfy { (48...57).contains($0) } }),
                  let m = Int(fields[0]), let s = Int(fields[1]), s < 60,
                  m <= (Int.max - s) / 60 else { return nil }
            return m * 60 + s
        }
    }

    var title: String
    var intro: String
    var ending = ""
    var chapters: [Row] = []
    private(set) var structured = true
    private let newline: String
    private let hadTitleBreak: Bool
    private let suffix: String
    private var beforeChapters = ""
    private var afterChapters = ""

    // Include malformed time-like lines so they can be corrected instead of
    // silently disappearing from the list of chapters being checked.
    private static let timeLine = try! NSRegularExpression(pattern: #"(?m)^\h*(?:[+\-]?\d+\h*:|:\d)[^\r\n]*"#)
    private static func ranges(_ body: String) -> [Range<String.Index>] {
        timeLine.matches(in: body, range: NSRange(body.startIndex..., in: body))
            .compactMap { Range($0.range, in: body) }
    }

    init(_ raw: String) {
        let first = raw.firstIndex(where: \.isNewline) ?? raw.endIndex
        hadTitleBreak = first != raw.endIndex
        newline = hadTitleBreak ? String(raw[first]) : "\n"
        title = String(raw[..<first])
        let content = hadTitleBreak ? raw[raw.index(after: first)...] : raw[first...]
        let end = content.lastIndex { !$0.isNewline }.map { content.index(after: $0) } ?? content.startIndex
        suffix = String(content[end...])
        let body = String(content[..<end])
        intro = body
        let matches = Self.ranges(body)
        guard let start = matches.first?.lowerBound, let last = matches.last?.upperBound else { return }
        var previous = start
        for match in matches {
            let gap = body[previous..<match.lowerBound]
            guard gap.allSatisfy(\.isNewline) else {
                // A free-form description can put prose between chapter groups.
                // Keep it intact and let the caller edit the full text.
                structured = false
                chapters = []
                return
            }
            chapters.append(Row(line: body[match], gap: String(gap)))
            previous = match.upperBound
        }
        let left = body[..<start], right = body[last...]
        let introEnd = left.lastIndex { !$0.isNewline }.map { left.index(after: $0) } ?? left.startIndex
        let endingStart = right.firstIndex { !$0.isNewline } ?? right.endIndex
        intro = String(left[..<introEnd])
        beforeChapters = String(left[introEnd...])
        afterChapters = String(right[..<endingStart])
        ending = String(right[endingStart...])
    }

    private var body: String {
        var result = intro
        for (index, row) in chapters.enumerated() {
            if index == 0 {
                result += beforeChapters.isEmpty && !intro.isEmpty ? newline + newline : beforeChapters
            } else {
                let gap = row.gap ?? newline
                result += gap.isEmpty ? newline : gap
            }
            result += row.line
        }
        if !ending.isEmpty {
            result += afterChapters.isEmpty && !result.isEmpty ? newline + newline : afterChapters
            result += ending
        }
        return result + suffix
    }

    var raw: String {
        let text = body
        return title + (hadTitleBreak || !text.isEmpty ? newline : "") + text
    }

    // Python's uploader normalizes Windows newlines and strips outer whitespace.
    var bodyBytes: Int {
        body.replacingOccurrences(of: "\r\n", with: "\n")
            .trimmingCharacters(in: .whitespacesAndNewlines).utf8.count
    }

    func issue(duration: Double?) -> String? {
        let clean = title.trimmingCharacters(in: .whitespacesAndNewlines)
        if clean.isEmpty { return "Adj címet a videónak." }
        if title.contains(where: \.isNewline) { return "A cím egyetlen sor legyen." }
        if clean.unicodeScalars.count > 100 { return "Rövidítsd a címet legfeljebb 100 karakterre." }
        if body.contains(where: { $0.isNewline && $0 != "\n" && $0 != "\r" && $0 != "\r\n" }) {
            return "A leírásban használj egyszerű sortöréseket."
        }
        if (title + body).unicodeScalars.contains(where: { $0 == "<" || $0 == ">" }) {
            return "Távolítsd el a < és > jeleket az adatlapról."
        }
        if bodyBytes > 5000 { return "A leírás a fejezetekkel együtt legfeljebb 5000 bájt lehet." }
        if structured && (!Self.ranges(intro).isEmpty || !Self.ranges(ending).isEmpty) {
            return "Az időpontokat a Fejezeteknél add meg."
        }
        let rows = structured ? chapters : Self.ranges(intro).map { Row(line: intro[$0], gap: "") }
        var previous: Int?
        for (index, row) in rows.enumerated() {
            guard let seconds = row.seconds else { return "\(index + 1). fejezet – adj meg percet és másodpercet, például 01:05." }
            guard let first = row.title.first, !first.isWhitespace, !row.title.contains(where: \.isNewline) else {
                return "\(index + 1). fejezet – adj meg egysoros címet."
            }
            if let previous {
                if seconds - previous < 10 { return "\(index + 1). fejezet – az előző kezdete után legalább 10 másodperc kell." }
            } else if seconds != 0 { return "Az első fejezet kezdete 00:00 legyen." }
            previous = seconds
        }
        if bodyBytes == 0 { return "Írj leírást a videóhoz." }
        guard rows.count >= 3, let previous else { return "Legalább három fejezetet adj meg." }
        if let duration, !duration.isFinite || Double(previous) + 10 > duration {
            return "Az utolsó fejezet legalább 10 másodperccel a videó vége előtt kezdődjön."
        }
        return nil
    }
}
