import Foundation
import AVFoundation

struct ReviewMark: Equatable, Identifiable, Sendable {
    enum Kind: String, CaseIterable, Sendable {
        case chapter = "Fejezetek"
        case subscribe = "Feliratkozás"
        case price = "Árkártyák"
        case cut = "Vágások"
        case pricePlan = "Tervezett árak"
    }
    let kind: Kind
    let seconds: Double
    let title: String
    var id: String { "\(kind.rawValue)-\(seconds)" }

    static func checked(_ input: [Self], duration: Double) -> [Self] {
        guard duration.isFinite, duration > 0 else { return [] }
        var seen = Set<String>()
        return input.filter {
            $0.seconds.isFinite && $0.seconds >= 0 && $0.seconds < duration && seen.insert($0.id).inserted
        }.sorted { $0.seconds == $1.seconds ? $0.id < $1.id : $0.seconds < $1.seconds }
    }

    static func chapters(_ raw: String, duration: Double) -> [Self] {
        let entries = PublishMetadata(raw).chapters
        guard entries.first?.seconds == 0,
              entries.allSatisfy({ Double($0.seconds) < duration }),
              zip(entries,entries.dropFirst()).allSatisfy({ $0.seconds < $1.seconds }) else { return [] }
        return entries.map { Self(kind:.chapter, seconds:Double($0.seconds), title:$0.title) }
    }

    static func cuts(_ spans: [[Int]], duration: Double) -> [Self] {
        guard spans.count > 1, spans.count < 100_000, duration.isFinite else { return [] }
        var elapsed = 0, marks = [Self]()
        for (index, span) in spans.enumerated() {
            guard span.count == 2, span[0] >= 0, span[1] > span[0], span[1] <= 86_400_000 else { return [] }
            if index > 0, spans[index-1][1] != span[0] {
                marks.append(Self(kind:.cut, seconds:Double(elapsed)/1000, title:"Vágás \(marks.count+1)"))
            }
            elapsed += span[1] - span[0]
        }
        guard abs(Double(elapsed)/1000-duration) <= 0.1 else { return [] }
        return marks
    }

    private struct LegacyPlan: Decodable {
        let length: Int
        let fps: Int
        let cta: Int?
        let ctas: [Int]?
        let events: [[Int]]?
    }
    static func planURL(project: URL, version: Int) -> URL {
        let path = version <= 4 ? "Munka/v1/edit" + (version == 1 ? "" : String(version)) + ".json" : "Munka/v\(version)/plan.json"
        return project.appendingPathComponent(path)
    }
    static func legacy(project: URL, version: Int, duration: Double) -> (Scenes?, [Self]) {
        guard version > 0, duration.isFinite, duration >= 11, duration < 66_666 else { return (nil, []) }
        let count = Int((duration*30).rounded())
        let path = planURL(project: project, version: version).resolvingSymlinksInPath()
        guard path.path.hasPrefix(project.resolvingSymlinksInPath().path + "/"),
              let info = try? path.resourceValues(forKeys: [.fileSizeKey,.isRegularFileKey]),
              info.isRegularFile == true, let size=info.fileSize, size > 0, size < 4_000_000,
              let scenes = Scenes(project, version, count) else { return (nil, []) }
        var marks = [Self]()
        let frames = scenes.frames
        for index in frames.indices.dropFirst() where frames[index-1] != frames[index]-1 {
            let title = frames[index] == -330 ? "Intró" : (frames[index] == -180 ? "Zárókártya" : "Vágás \(marks.count+1)")
            marks.append(Self(kind:.cut,seconds:Double(index)/30,title:title))
        }
        guard let data=try? Data(contentsOf:path), let plan=try? JSONDecoder().decode(LegacyPlan.self,from:data),
              plan.fps == 30, plan.length == count else { return (scenes,marks) }
        let prompts = plan.ctas ?? plan.cta.map { [$0] } ?? []
        for (i,t) in prompts.enumerated() where t >= 0 && t <= count - 180 {
            marks.append(Self(kind:.subscribe,seconds:Double(t)/30,title:"Feliratkozás \(i+1)"))
        }
        for (i,event) in (plan.events ?? []).enumerated() {
            guard event.count == 2, event[0] >= 0, event[0] < count, event[1] > 0, event[1] <= count-event[0] else { continue }
            marks.append(Self(kind:.price,seconds:Double(event[0])/30,title:"Árkártya \(i+1)"))
        }
        return (scenes,checked(marks,duration:duration))
    }
}

/// Read the selected movie's real audio track. Keep just a small amplitude
/// envelope in memory, never export audio or wait for decoding on the UI thread.
enum ReviewWaveform {
    static let bins = 1536
    private static let cache: NSCache<NSString, NSArray> = {
        let store = NSCache<NSString, NSArray>()
        store.countLimit = 8
        return store
    }()
    private static func key(_ url: URL) -> NSString? {
        guard url.isFileURL,
              let a = try? FileManager.default.attributesOfItem(atPath:url.path),
              a[.type] as? FileAttributeType == .typeRegular,
              let size=a[.size] as? NSNumber, size.int64Value > 0,
              let modified=a[.modificationDate] as? Date else { return nil }
        return "\(url.path)|\(size)|\(modified.timeIntervalSince1970)|\(a[.systemFileNumber] ?? 0)" as NSString
    }
    static func load(_ file: URL, tool: URL) async -> [Float] {
        let job = Process()
        let work = Task.detached(priority:.utility) { await read(file, tool:tool, job:job) }
        return await withTaskCancellationHandler(operation:{ await work.value }, onCancel:{
            work.cancel()
            if job.isRunning { job.terminate() }
        })
    }

    static func parse(_ output:String, expected:Int) -> [Float] {
        let prefix="lavfi.astats.Overall.Peak_level="
        var peaks = [Float]()
        for line in output.split(whereSeparator: { $0.isNewline }) where line.hasPrefix(prefix) {
            let text = line.dropFirst(prefix.count)
            if text == "-inf" { peaks.append(0); continue }
            guard let db=Double(text), db.isFinite else { return [] }
            peaks.append(Float(pow(10,min(0,db)/20)))
        }
        // Never stretch a truncated read across a longer timeline.
        return expected > 0 && abs(peaks.count-expected) <= 1 ? peaks : []
    }

    private static func read(_ file: URL, tool: URL, job:Process) async -> [Float] {
        guard !Task.isCancelled, let identity = key(file) else { return [] }
        if let prior = cache.object(forKey:identity) as? [Float] { return prior }
        let asset = AVURLAsset(url:file)
        guard let seconds = try? await asset.load(.duration).seconds, seconds.isFinite, seconds > 0,
              seconds <= 86400, !Task.isCancelled, tool.isFileURL,
              FileManager.default.isExecutableFile(atPath:tool.path) else { return [] }
        let block = max(1,Int(ceil(seconds*8000/Double(bins))))
        let expected = Int(ceil(seconds*8000/Double(block)))
        // Read both channels. Only timestamped peak levels go to the pipe.
        let filter = "aresample=8000:async=1:first_pts=0,asetnsamples=n=\(block):p=1," +
            "astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=Peak_level," +
            "ametadata=mode=print:key=lavfi.astats.Overall.Peak_level:file=-"
        let pipe=Pipe()
        job.executableURL=tool
        job.arguments=["-nostdin","-loglevel","error","-protocol_whitelist","file","-i",file.path,
                       "-map","0:a:0","-vn","-sn","-dn","-t",String(seconds),"-af",filter,"-f","null","-"]
        job.standardInput=FileHandle.nullDevice
        job.standardOutput=pipe
        job.standardError=FileHandle.nullDevice
        do {
            try job.run()
            if Task.isCancelled && job.isRunning { job.terminate() }
            let bytes=try pipe.fileHandleForReading.readToEnd() ?? Data()
            job.waitUntilExit()
            guard job.terminationStatus==0, !Task.isCancelled, key(file)==identity else { return [] }
            let peaks=parse(String(decoding:bytes,as:UTF8.self),expected:expected)
            if !peaks.isEmpty { cache.setObject(peaks as NSArray,forKey:identity) }
            return peaks
        } catch {
            if job.isRunning { job.terminate() }
            return []
        }
    }
}
