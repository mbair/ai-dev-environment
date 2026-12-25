import Foundation

@main struct StudioHealthChecks {
    static func main() async {
        let temp = FileManager.default.temporaryDirectory
        let missing = temp.appendingPathComponent(UUID().uuidString)
        let empty = await StudioHealth.inspect(root: missing, projects: missing)
        precondition(!empty.projectsReady && !empty.ffmpeg && !empty.whisper && !empty.whisperModel)
        precondition(!empty.remotion && !empty.visionOCR && !FileManager.default.fileExists(atPath: missing.path))
        precondition(!empty.cpu.isEmpty && empty.memoryBytes > 0)

        let check = await StudioHealth.inspect(root: missing, projects: temp)
        precondition(check.projectsReady)
        guard let total = check.diskTotalBytes, let free = check.diskFreeBytes else { fatalError("No disk information") }
        precondition(total > 0 && (0...total).contains(free))
        print("Studio health OK")
        if CommandLine.arguments.count == 3 {
            let local = await StudioHealth.inspect(root: URL(fileURLWithPath: CommandLine.arguments[1]),
                                                   projects: URL(fileURLWithPath: CommandLine.arguments[2]))
            print(local)
        }
    }
}
