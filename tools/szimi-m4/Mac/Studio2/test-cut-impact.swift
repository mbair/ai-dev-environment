import Foundation
import AVFoundation

@main struct CutImpactTests {
    static func main() async throws {
        for spans in [[], [[]], [[0]], [[0,2,3]], [[-1,5]], [[5,5]], [[8,3]], [[0,Int.max]], [[0,86_400_000],[0,1]]] {
            precondition(CutImpact(spans:spans,start:0,end:1) == nil)
        }
        let one = [[500,6500]]
        for (start,end) in [(0,0),(-1,500),(4,3),(500,6001),(Int.min,Int.max)] {
            precondition(CutImpact(spans:one,start:start,end:end) == nil)
        }
        let edge = CutImpact(spans:one,start:0,end:5000)!
        precondition(edge.canApply && edge.sample(after:true) == [5000..<6000])
        let tail = CutImpact(spans:one,start:999,end:6000)!
        precondition(!tail.canApply && tail.sample(after:true) == [0..<999])
        let empty = CutImpact(spans:[[0,700],[0,700]],start:0,end:700)!
        precondition(empty.removed == [0..<1400] && !empty.canApply && empty.sample(after:true).isEmpty)
        let crossing = CutImpact(spans:[[0,5000],[7000,10000]],start:4000,end:6000)!
        precondition(crossing.removed == [4000..<6000] && crossing.total == 8000)
        precondition(crossing.sample(after:false) == [2000..<8000])
        precondition(crossing.sample(after:true) == [2000..<4000,6000..<8000])

        // Same montage as engine.py's exclusion regression.
        let repeated = CutImpact(spans:[[4000,8000],[0,10000],[5000,7000]],start:1000,end:2500)!
        precondition(repeated.removed == [1000..<2500,9000..<10500,14000..<15500])
        precondition(repeated.total == 16000 && repeated.removedMS == 4500 && repeated.canApply)
        precondition(repeated.touches(999,1001) && repeated.touches(9500,9700) && repeated.touches(15499,15999))
        precondition(!repeated.touches(2500,9000) && !repeated.touches(2000,2000))
        let nearby = CutImpact(spans:Array(repeating:[0,1500],count:3),start:1750,end:2000)!
        precondition(nearby.sample(after:true) == [0..<250,500..<1750,2000..<3250,3500..<4250])

        // Enumerate every sub-selection of short overlapping, shuffled clips.
        // This reference projects each millisecond independently.
        for spans in [[[1,7],[0,4],[4,7],[1,5]],[[0,5],[0,5],[6,9],[5,7]]] {
            let frame = spans.flatMap { Array($0[0]..<$0[1]) }
            for start in frame.indices {
                for end in (start+1)...frame.count {
                    let edit = CutImpact(spans:spans,start:start,end:end)!
                    let exclude = Set(frame[start..<end])
                    let expected = frame.indices.filter { exclude.contains(frame[$0]) }
                    precondition(edit.removed.flatMap { Array($0) } == expected)
                    precondition(edit.removedMS == expected.count)
                    precondition(edit.sample(after:true).flatMap { Array($0) } == frame.indices.filter { !exclude.contains(frame[$0]) })
                    precondition(zip(edit.removed,edit.removed.dropFirst()).allSatisfy { $0.upperBound < $1.lowerBound })
                }
            }
        }
        let edit = CutImpact(spans:one,start:2500,end:3500)!
        do {
            _ = try await edit.audition(url:URL(string:"https://invalid.invalid/test.mp4")!,after:false)
            preconditionFailure("A non-file URL must be rejected before AVFoundation")
        } catch { }
        if let arg = CommandLine.arguments.dropFirst().first {
            try await composition(edit, url:URL(fileURLWithPath:arg))
        }
        print("Cut impact OK")
    }

    /// Optional six-second local fixture. No player, export or audio output.
    @MainActor static func composition(_ edit: CutImpact, url:URL) async throws {
        let input = AVURLAsset(url:url)
        let hasAudio = try await !input.loadTracks(withMediaType:.audio).isEmpty
        for after in [false,true] {
            let item = try await edit.audition(url:url,after:after)
            let duration = try await item.asset.load(.duration)
            let videos = try await item.asset.loadTracks(withMediaType:.video)
            let audio = try await item.asset.loadTracks(withMediaType:.audio)
            precondition(videos.count == 1 && audio.isEmpty == !hasAudio)
            precondition(abs(duration.seconds - (after ? 4 : 5)) < 0.001)
            let segments = try await videos[0].load(.segments)
            let times = segments.filter { !$0.isEmpty }.map { $0.timeMapping.source.start.seconds }
            precondition(times == (after ? [0.5,3.5] : [0.5]))
        }
        do {
            let mismatch = CutImpact(spans:[[0,9000]],start:1000,end:2000)!
            _ = try await mismatch.audition(url:url,after:true)
            preconditionFailure("A different-duration source must be rejected")
        } catch { }
        print("Cut composition OK")
    }
}
