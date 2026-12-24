import Foundation
import AVFoundation

/// All public offsets are half-open millisecond intervals in the current preview.
/// The worker remains authoritative. This model never edits the source or revision.
struct CutImpact: Sendable {
    let removed: [Range<Int>]
    let total: Int
    let removedMS: Int
    private let selected: Range<Int>
    var canApply: Bool { total - removedMS >= 1_000 }

    init?(spans: [[Int]], start: Int, end: Int) {
        let limit = 86_400_000
        guard start >= 0, start < end, end <= limit, !spans.isEmpty, spans.count < 100_000 else { return nil }

        // Project the selection into source time, then map its union back to
        // every occurrence in output order, including repeated montage shots.
        var offset = 0, projected = [Range<Int>]()
        for span in spans {
            guard span.count == 2, span[0] >= 0, span[0] < span[1], span[1] <= limit else { return nil }
            let length = span[1] - span[0]
            guard length <= limit - offset else { return nil }
            let lo = max(start - offset, 0), hi = min(end - offset, length)
            if lo < hi { projected.append((span[0] + lo)..<(span[0] + hi)) }
            offset += length
        }
        guard end <= offset else { return nil }
        total = offset
        selected = start..<end

        func append(_ interval: Range<Int>, to ranges: inout [Range<Int>]) {
            if let last = ranges.last, interval.lowerBound <= last.upperBound {
                ranges[ranges.count - 1] = last.lowerBound..<max(last.upperBound, interval.upperBound)
            } else {
                ranges.append(interval)
            }
        }
        var source = [Range<Int>]()
        for range in projected.sorted(by: { $0.lowerBound < $1.lowerBound }) {
            append(range, to: &source)
        }
        offset = 0
        var output = [Range<Int>]()
        for span in spans {
            let origin = offset - span[0]
            var left = 0, right = source.count
            while left < right {
                let mid = (left + right) / 2
                if source[mid].upperBound <= span[0] { left = mid + 1 } else { right = mid }
            }
            for range in source[left...] {
                if range.lowerBound >= span[1] { break }
                let lo = max(span[0], range.lowerBound), hi = min(span[1], range.upperBound)
                append((origin + lo)..<(origin + hi), to: &output)
                guard output.count <= 100_000 else { return nil }
            }
            offset += span[1] - span[0]
        }
        removed = output
        removedMS = output.reduce(0) { $0 + $1.count }
    }

    func touches(_ start: Int, _ end: Int) -> Bool {
        start < end && removed.contains { $0.lowerBound < end && $0.upperBound > start }
    }

    func sample(after: Bool) -> [Range<Int>] {
        let context = 2_000
        if !after { return [max(0, selected.lowerBound - context)..<min(total, selected.upperBound + context)] }
        // The entire selection is in a single merged range. Each side spends
        // its two-second budget only on retained frames, even around repeats.
        var result = [Range<Int>]()
        var cursor = selected.lowerBound, budget = context
        for cut in removed.reversed() where cut.lowerBound < cursor {
            if cut.upperBound < cursor {
                let start = max(cut.upperBound, cursor - budget)
                result.append(start..<cursor)
                budget -= cursor - start
            }
            cursor = cut.lowerBound
            if budget == 0 { break }
        }
        if budget > 0 && cursor > 0 { result.append(max(0, cursor - budget)..<cursor) }
        result.reverse()
        cursor = selected.upperBound
        budget = context
        for cut in removed where cut.upperBound > cursor {
            if cut.lowerBound > cursor {
                let stop = min(cut.lowerBound, cursor + budget)
                result.append(cursor..<stop)
                budget -= stop - cursor
            }
            cursor = cut.upperBound
            if budget == 0 { break }
        }
        if budget > 0 && cursor < total { result.append(cursor..<min(total, cursor + budget)) }
        return result
    }

    func audition(url: URL, after: Bool) async throws -> AVPlayerItem {
        let parts = sample(after: after)
        guard !parts.isEmpty, url.isFileURL, url.host?.isEmpty != false,
              ["mp4","mov","m4v"].contains(url.pathExtension.lowercased()),
              !url.pathComponents.contains(".."),
              url.standardizedFileURL.path == url.resolvingSymlinksInPath().standardizedFileURL.path,
              let info = try? url.resourceValues(forKeys: [.isRegularFileKey, .volumeIsLocalKey]),
              info.isRegularFile == true, info.volumeIsLocal == true
        else { throw CocoaError(.fileReadNoSuchFile) }
        try Task.checkCancellation()
        let asset = AVURLAsset(url: url, options: [AVURLAssetPreferPreciseDurationAndTimingKey: true])
        let duration = try await asset.load(.duration)
        // The preview may end on a rounded video frame or AAC packet.
        guard duration.isNumeric, abs(duration.seconds - Double(total) / 1000) <= 0.1,
              let video = try await asset.loadTracks(withMediaType: .video).first else {
            throw CocoaError(.fileReadCorruptFile)
        }
        var sources = [video]
        if let audio = try await asset.loadTracks(withMediaType: .audio).first { sources.append(audio) }
        let composition = AVMutableComposition()
        for source in sources {
            try Task.checkCancellation()
            guard let target = composition.addMutableTrack(withMediaType: source.mediaType, preferredTrackID: kCMPersistentTrackID_Invalid)
            else { throw CocoaError(.fileReadCorruptFile) }
            if source.mediaType == .video { target.preferredTransform = try await source.load(.preferredTransform) }
            let bounds = try await source.load(.timeRange)
            var cursor = CMTime.zero, hasMedia = false
            for part in parts {
                try Task.checkCancellation()
                let start = CMTime(value: Int64(part.lowerBound), timescale: 1000)
                let end = CMTimeMinimum(CMTime(value: Int64(part.upperBound), timescale: 1000), duration)
                guard end > start else { continue }
                let overlap = CMTimeRange(start: start, end: end).intersection(bounds)
                if overlap.isValid && !overlap.isEmpty {
                    // Preserve the original track offset within each excerpt.
                    try target.insertTimeRange(overlap, of: source, at: cursor + (overlap.start - start))
                    hasMedia = true
                }
                cursor = cursor + (end - start)
            }
            guard hasMedia else { throw CocoaError(.fileReadCorruptFile) }
        }
        try Task.checkCancellation()
        // Only a finished, immutable composition crosses to the UI actor.
        guard let snapshot = composition.copy() as? AVComposition else { throw CocoaError(.fileReadCorruptFile) }
        return await AVPlayerItem(asset: snapshot)
    }
}
