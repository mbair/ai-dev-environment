import Foundation
@main struct ReviewTimelineTests {
    static func main() async throws {
        typealias Mark = ReviewMark
        precondition(Mark.chapters("Title\n00:00 A\n00:12 B",duration:20).map(\.seconds)==[0,12])
        precondition(Mark.chapters("Title\n00:00 A\n00:10 B\n00:09 C",duration:20).isEmpty)
        precondition(Mark.chapters("Title\n00:00 A\n00:20 B",duration:20).isEmpty)
        precondition(Mark.cuts([[100,300],[300,900],[1500,2700]],duration:2).map(\.seconds)==[0.8])
        precondition(Mark.cuts([[0,500],[900,1000]],duration:4).isEmpty)
        precondition(Mark.cuts([[0,500],[]],duration:1).isEmpty)
        let mark = Mark(kind:.price,seconds:4,title:"Sample")
        precondition(Mark.checked([mark,mark,.init(kind:.price,seconds:.nan,title:"X")],duration:6)==[mark])
        let tmp = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let dir = tmp.appendingPathComponent("Munka/v8")
        try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
        let plan = #"{"fps":30,"length":900,"spans":[[20,320],[430,700]],"ctas":[60,870],"events":[[120,90],[880,30],[-1,80]]}"#
        try Data(plan.utf8).write(to:dir.appendingPathComponent("plan.json"),options:.withoutOverwriting)
        let (scenes,marks) = Mark.legacy(project:tmp,version:8,duration:30)
        precondition(scenes?.frames.count == 900)
        precondition(marks.filter{$0.kind == .subscribe}.map(\.seconds)==[2])
        precondition(marks.filter{$0.kind == .price}.map(\.seconds)==[4])
        precondition(marks.filter{$0.kind == .cut}.map(\.seconds)==[5,15,24])
        precondition(Mark.legacy(project:tmp,version:9,duration:30).1.isEmpty)
        precondition(Mark.legacy(project:tmp,version:8,duration:31).1.isEmpty)
        let tool=URL(fileURLWithPath:#filePath).deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent(".local/bin/ffmpeg")
        let sample = "lavfi.astats.Overall.Peak_level="
        precondition(ReviewWaveform.parse(sample+"-inf\n"+sample+"0",expected:2)==[0,1])
        precondition(ReviewWaveform.parse(sample+"nan",expected:1).isEmpty)
        precondition(ReviewWaveform.parse(sample+"0",expected:5).isEmpty)
        let missing = await ReviewWaveform.load(tmp.appendingPathComponent("missing.mp4"),tool:tool)
        precondition(missing.isEmpty)
        if let arg=CommandLine.arguments.dropFirst().first {
            let url=URL(fileURLWithPath:arg)
            let t=Date()
            let audio=await ReviewWaveform.load(url,tool:tool)
            guard audio.count > 0, audio.contains(where:{$0>0}),
                  audio.allSatisfy({$0.isFinite && $0 >= 0 && $0 <= 1}) else {throw CocoaError(.fileReadCorruptFile)}
            let t2=Date()
            let cached=await ReviewWaveform.load(url,tool:tool)
            precondition(audio==cached)
            print("Local peaks",audio.count,"nonzero",audio.filter{$0>0}.count,"seconds",t2.timeIntervalSince(t),"cached",Date().timeIntervalSince(t2))
        }
        print("Review timeline OK")
    }
}
