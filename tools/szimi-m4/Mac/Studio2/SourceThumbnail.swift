import SwiftUI
import Combine
import AVFoundation
import ImageIO
import Darwin

/// A list row can be reused for a different source before its first read completes.
struct SourceThumbnail: View {
    let url: URL
    let decoder: URL
    @StateObject private var model = SourceThumbnailModel()

    var body: some View {
        let video = MediaFilter.category(url.lastPathComponent) == "video"
        ZStack(alignment: .bottomTrailing) {
            RoundedRectangle(cornerRadius: 6).fill(StudioPalette.secondarySurface)
                .overlay {
                    Image(systemName: video ? "film" : "photo")
                        .font(.system(size: 16)).foregroundStyle(StudioPalette.rose)
                }
            if let result = model.result, result.url == url {
                Image(decorative: result.image, scale: 2)
                    .resizable().scaledToFill().frame(width: 54, height: 36)
                if let duration = result.duration {
                    Text(duration).font(.system(size: 9, weight: .semibold)).monospacedDigit()
                        .foregroundStyle(.white).padding(.horizontal, 3).padding(.vertical, 1)
                        .background(.black.opacity(0.73), in: RoundedRectangle(cornerRadius: 3))
                        .padding(2)
                }
            }
        }
        .frame(width: 54, height: 36)
        .clipShape(RoundedRectangle(cornerRadius: 6))
        .accessibilityHidden(true)
        .allowsHitTesting(false)
        .task(id: url) { await model.load(url, video: video, decoder: decoder) }
    }
}

@MainActor private final class SourceThumbnailModel: ObservableObject {
    @Published var result: SourceThumb?
    func load(_ url: URL, video: Bool, decoder: URL) async {
        if result?.url != url { result = nil }
        let fresh = await SourceThumbnailStore.shared.fetch(url, video: video, decoder: decoder)
        guard !Task.isCancelled else { return }
        result = fresh
    }
}

private final class SourceThumb: Sendable {
    let url: URL
    let image: CGImage
    let duration: String?
    init(_ url: URL, image: CGImage, duration: String? = nil) {
        self.url = url
        self.image = image
        self.duration = duration
    }
}

/// File probes, still decoding and video frame extraction all run off the main
/// actor. Keep at most two asynchronous decoders and a small memory-only cache.
private actor SourceThumbnailStore {
    static let shared = SourceThumbnailStore()
    private let cache = NSCache<NSString, SourceThumb>()
    private var running = 0
    private var waiting: [CheckedContinuation<Void, Never>] = []

    init() {
        cache.countLimit = 160
        cache.totalCostLimit = 12 * 1024 * 1024
    }

    private func key(_ url: URL) -> NSString? {
        guard url.isFileURL, (url.host ?? "").isEmpty,
              let info = try? url.resourceValues(forKeys: [.volumeIsLocalKey, .isUbiquitousItemKey]),
              info.volumeIsLocal == true, info.isUbiquitousItem != true else { return nil }
        var s = stat()
        guard lstat(url.path, &s) == 0, s.st_mode & S_IFMT == S_IFREG, s.st_size > 0 else { return nil }
        let stamp = "\(s.st_mtimespec.tv_sec).\(s.st_mtimespec.tv_nsec):\(s.st_ctimespec.tv_sec).\(s.st_ctimespec.tv_nsec)"
        return "\(s.st_dev):\(s.st_ino):\(s.st_size):\(stamp):\(url.path)" as NSString
    }

    func fetch(_ url: URL, video: Bool, decoder: URL) async -> SourceThumb? {
        guard !Task.isCancelled else { return nil }
        if running < 2 { running += 1 }
        else { await withCheckedContinuation { waiting.append($0) } }
        defer {
            if waiting.isEmpty { running -= 1 }
            else { waiting.removeFirst().resume() }
        }
        guard !Task.isCancelled, let identity = key(url) else { return nil }
        if let hit = cache.object(forKey: identity) { return hit }
        let item: SourceThumb?
        if video { item = await videoFrame(url,decoder) }
        else { item = still(url) }
        guard let item, !Task.isCancelled, key(url) == identity else { return nil }
        cache.setObject(item, forKey: identity, cost: item.image.bytesPerRow * item.image.height)
        return item
    }

    private func still(_ url: URL) -> SourceThumb? {
        let options: [CFString: Any] = [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceCreateThumbnailWithTransform: true,
            kCGImageSourceShouldCacheImmediately: true,
            kCGImageSourceThumbnailMaxPixelSize: 192
        ]
        guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
              let image = CGImageSourceCreateThumbnailAtIndex(source, 0, options as CFDictionary)
        else { return nil }
        return SourceThumb(url, image: image)
    }

    // AVFoundation can read the duration yet refuse MOV stills in a restricted
    // session. Decode one local frame directly into a pipe, with no temp files.
    private nonisolated static func fallback(_ file:URL,_ tool:URL) async -> CGImage? {
        let task=Process()
        let pipe=Pipe()
        task.executableURL=tool
        task.arguments=["-nostdin","-loglevel","error","-timelimit","8","-protocol_whitelist","file",
                        "-format_whitelist","mov,mp4,m4a,3gp,3g2,mj2,mpegts","-threads","2","-i",file.path,
                        "-map","0:v:0","-frames:v","1","-vf","scale=192:192:force_original_aspect_ratio=decrease",
                        "-threads","1","-c:v","png","-f","image2pipe","-"]
        task.standardInput=FileHandle.nullDevice
        task.standardOutput=pipe
        task.standardError=FileHandle.nullDevice
        return await withTaskCancellationHandler {
            guard !Task.isCancelled,tool.isFileURL,FileManager.default.isExecutableFile(atPath:tool.path) else{return nil}
            do {
                try task.run()
                if Task.isCancelled && task.isRunning {task.terminate()}
                let data=try pipe.fileHandleForReading.readToEnd() ?? Data()
                task.waitUntilExit()
                guard !Task.isCancelled,task.terminationStatus==0,
                      let src=CGImageSourceCreateWithData(data as CFData,nil) else{return nil}
                return CGImageSourceCreateImageAtIndex(src,0,nil)
            } catch {
                if task.isRunning {task.terminate()}
                return nil
            }
        } onCancel: {if task.isRunning {task.terminate()}}
    }
    private func videoFrame(_ url: URL,_ decoder:URL) async -> SourceThumb? {
        let asset = AVURLAsset(url: url, options: [
            AVURLAssetReferenceRestrictionsKey: AVAssetReferenceRestrictions.forbidAll.rawValue
        ])
        let generator = AVAssetImageGenerator(asset: asset)
        generator.appliesPreferredTrackTransform = true
        generator.maximumSize = CGSize(width: 192, height: 192)
        return await withTaskCancellationHandler {
            guard !Task.isCancelled else{return nil}
            let image:CGImage?
            if let frame=try? await generator.image(at:.zero) {image=frame.image}
            else {image=await Self.fallback(url,decoder)}
            guard let image,!Task.isCancelled else{return nil}
            var label: String?
            if let time = try? await asset.load(.duration), time.seconds.isFinite,
               time.seconds >= 1, time.seconds < 36000 {
                let t = Int(time.seconds.rounded())
                label = t < 3600 ? String(format: "%d:%02d", t / 60, t % 60)
                                 : String(format: "%d:%02d:%02d", t / 3600, t / 60 % 60, t % 60)
            }
            return SourceThumb(url, image: image, duration: label)
        } onCancel: {
            generator.cancelAllCGImageGeneration()
            asset.cancelLoading()
        }
    }
}
