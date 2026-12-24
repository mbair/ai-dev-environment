import Foundation

/// These rules only affect navigation, preview and explicit local requests.
/// They cannot waive publication checks or make a trial uploadable.
extension StudioPreferences {
    func openingProject(previous: [String:String], projects: [String], legacy: [String]) -> (project: String?, legacy: String?) {
        if start != "latest" {
            if let id = previous["project"], projects.contains(id) { return (id, nil) }
            if let name = previous["legacy"], legacy.contains(name) { return (nil, name) }
        }
        if let latest = legacy.first { return (nil, latest) }
        return (projects.first, nil)
    }

    var importAction: String { autoPrepare ? "prepare" : "import" }

    func jump(from: Double, duration: Double, forward: Bool) -> Double {
        guard from.isFinite, duration.isFinite, duration > 0 else { return 0 }
        return min(duration, max(0, from + Double(forward ? skipSeconds : -skipSeconds)))
    }

    static func rateLabel(_ value: Double) -> String {
        String(format:"%g", value).replacingOccurrences(of: ".", with: ",") + "×"
    }

    /// Keep a creator's existing closing intact. Button inserts only on demand.
    static func appendingSignature(_ signature: String, to existing: String) -> String? {
        let snippet = signature.trimmingCharacters(in: .whitespacesAndNewlines)
        let text = existing.replacingOccurrences(of: "\r\n", with: "\n")
        let normalized = snippet.replacingOccurrences(of: "\r\n", with: "\n")
        guard !snippet.isEmpty, !text.contains(normalized) else { return nil }
        let separator = existing.contains("\r\n") ? "\r\n" : "\n"
        let gap = existing.isEmpty || existing.hasSuffix(separator + separator) ? "" :
            existing.hasSuffix(separator) ? separator : separator + separator
        return existing + gap + normalized.replacingOccurrences(of: "\n", with: separator)
    }
}

enum StudioTrial: String, CaseIterable {
    case graphics, hardware, branded, export
    var name: String {
        switch self {
        case .graphics: return "Grafikák és animációk"
        case .hardware: return "4K60 hardverpróba"
        case .branded: return "Arculatos próbavideó"
        case .export: return "4K technikai export"
        }
    }
    var duration: String {
        switch self {
        case .graphics: return "23 mp"
        case .hardware: return "5 mp"
        case .branded: return "49–79 mp"
        case .export: return "1–90 mp"
        }
    }
    func blocked(hasProject: Bool, working: Bool, videos: Int, seconds: Double?) -> String? {
        guard hasProject else { return "Válassz egy tesztprojektet." }
        guard !working else { return "Várd meg a futó feladat végét." }
        switch self {
        case .graphics: return nil
        case .hardware: return videos == 1 ? nil : "Egyetlen forrásvideóval próbáld."
        case .branded: return seconds.map { (49...79).contains($0) } == true ? nil : "49–79 mp-es előzetes kell hozzá."
        case .export: return seconds.map { (1...90).contains($0) } == true ? nil : "1–90 mp-es előzetes kell hozzá."
        }
    }
}
