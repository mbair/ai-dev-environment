import Foundation
import Metal
import VideoToolbox

/// A read-only local inventory. Presence checks do not certify a render or run tools.
struct StudioHealth: Sendable {
    let diskFreeBytes: Int64?
    let diskTotalBytes: Int64?
    let cpu: String
    let memoryBytes: Int64
    let metalDevice: String?
    let hardwareHEVC: Bool?
    let hardwareHEVCDecode: Bool
    let ffmpeg: Bool
    let whisper: Bool
    let whisperModel: Bool
    let remotion: Bool
    let chromium: Bool
    let visionOCR: Bool
    let projectsReady: Bool

    static func inspect(root: URL, projects: URL) async -> StudioHealth {
        await Task.detached(priority: .utility) {
            let fm = FileManager.default
            let flags = try? projects.resourceValues(forKeys: [.isDirectoryKey, .volumeAvailableCapacityKey, .volumeTotalCapacityKey])
            let ready = flags?.isDirectory == true && fm.isReadableFile(atPath: projects.path)
                && fm.isWritableFile(atPath: projects.path) && fm.isExecutableFile(atPath: projects.path)
            func regular(_ url: URL, minimumBytes: Int = 1) -> Bool {
                guard let info = try? url.resourceValues(forKeys: [.isRegularFileKey, .fileSizeKey]),
                      info.isRegularFile == true, (info.fileSize ?? 0) >= minimumBytes else { return false }
                return fm.isReadableFile(atPath: url.path)
            }
            func executable(_ url: URL) -> Bool {
                regular(url.resolvingSymlinksInPath()) && fm.isExecutableFile(atPath: url.path)
            }
            func installed(_ path: String) -> Bool { executable(root.appendingPathComponent(path)) }
            func exists(_ path: String) -> Bool { regular(root.appendingPathComponent(path)) }

            // Match the exact runtime paths used by engine.py, mlx_job.py and brand_trial.py.
            // Check the model's dimensions and file size without mapping the weights.
            let site = ".hang/lib/python3.12/site-packages"
            let model = root.appendingPathComponent(".local/model")
            let config = model.appendingPathComponent("config.json")
            var largeV3 = false
            if regular(config), let size = try? config.resourceValues(forKeys: [.fileSizeKey]).fileSize,
               size <= 32_768, let bytes = try? Data(contentsOf: config),
               let shape = try? JSONSerialization.jsonObject(with: bytes) as? [String: Any] {
                largeV3 = shape["n_mels"] as? Int == 128 && shape["n_audio_layer"] as? Int == 32
                    && shape["n_text_layer"] as? Int == 32 && shape["n_audio_state"] as? Int == 1280
                    && regular(model.appendingPathComponent("weights.npz"), minimumBytes: 3_000_000_000)
            }
            return StudioHealth(
                diskFreeBytes: flags?.volumeAvailableCapacity.map { Int64($0) },
                diskTotalBytes: flags?.volumeTotalCapacity.map { Int64($0) },
                cpu: cpuName(), memoryBytes: Int64(ProcessInfo.processInfo.physicalMemory),
                metalDevice: MTLCreateSystemDefaultDevice()?.name,
                hardwareHEVC: hevcEncoder(), hardwareHEVCDecode: VTIsHardwareDecodeSupported(kCMVideoCodecType_HEVC),
                ffmpeg: installed(".local/bin/ffmpeg") && installed(".local/bin/ffprobe")
                    && installed("Remotion/node_modules/@remotion/compositor-darwin-arm64/ffprobe"),
                whisper: installed(".hang/bin/python") && exists("Mac/mlx_job.py")
                    && exists("\(site)/mlx_whisper/transcribe.py") && exists("\(site)/mlx/core.cpython-312-darwin.so"),
                whisperModel: largeV3,
                remotion: installed(".local/bin/node") && exists("Remotion/node_modules/@remotion/cli/remotion-cli.js"),
                chromium: executable(URL(fileURLWithPath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")),
                visionOCR: installed(".local/bin/vision-ocr"), projectsReady: ready
            )
        }.value
    }

    private static func cpuName() -> String {
        var length = 0
        let key = "machdep.cpu.brand_string"
        guard sysctlbyname(key, nil, &length, nil, 0) == 0, (1...1024).contains(length) else { return "Mac" }
        var name = [CChar](repeating: 0, count: length + 1)
        guard sysctlbyname(key, &name, &length, nil, 0) == 0 else { return "Mac" }
        return String(cString: name)
    }

    private static func hevcEncoder() -> Bool? {
        var list: CFArray?
        guard VTCopyVideoEncoderList(nil, &list) == noErr, let encoders = list as? [[String: Any]] else { return nil }
        var unknown = false
        for encoder in encoders where (encoder[kVTVideoEncoderList_CodecType as String] as? NSNumber)?.uint32Value == kCMVideoCodecType_HEVC {
            // The acceleration flag is optional. Its absence is not evidence of software-only encoding.
            guard let hardware = encoder[kVTVideoEncoderList_IsHardwareAccelerated as String] as? Bool else {
                unknown = true
                continue
            }
            if hardware { return true }
        }
        return unknown ? nil : false
    }
}
