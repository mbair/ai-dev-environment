# GPU preparation and rendering for Beauty by Szimi

Standing creator preference: use the NVIDIA GPU as effectively as possible for video preparation and final encoding while preserving the approved picture, editable Remotion components, source synchronization and dialogue mix. Optimize measured completion time. GPU utilization percentage alone is not a performance result.

## Permanent shared implementation

The portable repository/install copy is also bundled at `assets/gpu-rendering/` relative to this skill. Restore its Python helper, JSON profile and README into the permanent shared media workspace on a new computer; this requires no old episode directory. This package contains measurement JSON, while private comparison footage stays in the creator's local shared storage.

The reusable package is `D:\Szimi\Kozos\Rendering\Nvidia\`, independent of any episode directory. Read its `README.md` and `render-profile.json` when starting new Szimi render work. Reuse its parameterized `gpu_prepare.py` rather than depending on a disposable episode's build script. The package also retains the measured CPU/CUDA comparison outputs and JSON records under `validation/`. The underlying CUDA filter chain was checked on real footage; the newly extracted standalone CLI has not been separately executed. Validate its first use on a short source segment before a long job. Episode-specific cuts, camera offsets, crop/rotation choices and Remotion compositions stay in their own episode manifest; derive them from the new footage.

## Before starting a long job

1. Inspect source codec, pixel format, HDR transfer/primaries, frame cadence and display rotation with ffprobe. Inventory actual CUDA/OpenCL/NVENC support in the installed FFmpeg and NVIDIA driver. Select the NVIDIA device explicitly on machines with integrated AMD/Intel graphics as well.
2. Read current CPU load, NVIDIA GPU/encoder/decoder utilization, VRAM and free disk space. Confirm the full video filter chain, not only the encoder name. `-hwaccel cuda` followed by ordinary CPU resize/HDR filters can still be CPU bound.
3. Compare a short, identical real-footage segment with identical output dimensions, frame rate, quality, framing and color targets. Record elapsed time and return status for the current route and proposed route. Repeat only where a change or an unresolved measurement concern warrants it. Inspect the exported image, orientation and color before accepting a faster route. A tiny comparison under another running job is a local indication, not a whole-episode speed guarantee.

## Preferred preparation route on the RTX 3070

- Decode with `-hwaccel cuda -hwaccel_output_format cuda`.
- Resize on the GPU using `scale_cuda` with Lanczos interpolation, keeping ten-bit `p010le` for HDR sources. Download only after reducing the full camera frame to the dimensions actually required by the inset. Avoid downloading an entire 4K frame merely to resize it on the CPU.
- For the approved HLG look, retain the established conversion: BT.2020/HLG to linear light at `npl=100`, floating-point Hable tone mapping with `desat=0`, then BT.709 limited-range YUV420. Doing this on the reduced image was faster while maintaining the approved appearance. It is acceptable for this stage to remain on the CPU when the compared GPU implementation is slower or changes color.
- A tested chain is: `scale_cuda=<pre-rotation width>:<pre-rotation height>:format=p010le:interp_algo=lanczos,hwdownload,format=p010le,<verified rotation and crop>,fps=60,zscale=primariesin=bt2020:transferin=arib-std-b67:matrixin=bt2020nc:rangein=tv:primaries=bt2020:transfer=linear:matrix=bt2020nc:npl=100,format=gbrpf32le,tonemap=tonemap=hable:desat=0,zscale=primaries=bt709:transfer=bt709:matrix=bt709:range=tv,format=yuv420p`.
- Calculate dimensions and crop for each setup. Preserve the full useful worktop and products, excluding the sink only. Do not copy one episode's rotation or crop blindly.
- When handling rotation manually, use `-noautorotate -display_rotation:v:0 0` as input options, then apply the measured physical rotation in the filter. Inspect the final display matrix too: `-metadata rotate=0` alone did not reliably remove an inherited 180-degree matrix in the tested FFmpeg. A hidden matrix can rotate an otherwise correct encoded picture a second time.
- For SDR front footage that already matches the output orientation, keep resize/pixel-format conversion on CUDA and feed NVENC directly. Retain the separate, synchronized RØDE audio processing. Verify orientation before disabling automatic rotation.
- Encode with `h264_nvenc` and a measured preset/quality. Keep 60 fps for native 60 fps sources. Choose a delivery bitrate appropriate to the final resolution and image complexity; record it in the episode manifest. Use actual BT.709 conversion, not metadata relabeling of HDR pixels.

## Alternatives and final Remotion render

- `tonemap_opencl` is a candidate to compare, not an unconditional replacement. On the tested RTX laptop, a direct OpenCL Hable substitution produced a darker image and took longer on the short sample, so it was rejected. OpenCL initialization/kernel overhead and CPU/GPU transfers must be included in measurement.
- Keep Remotion's approved source components. Explicitly request `--hardware-acceleration=required` for NVIDIA encoding with a supported H.264 configuration and `--color-space=bt709`. Check that NVENC was actually selected. Hardware encoding does not automatically move Chromium layout, JavaScript, or every OffthreadVideo decoding step to CUDA.
- Benchmark browser GL/backend or concurrency changes before adopting them; do not claim a forced GL flag improves a real composition without evidence. Tune concurrency against RAM, VRAM and measured frame throughput. Four workers is an existing starting profile, not a universal optimum.

## Resuming and reporting

- Preserve finished, validated media segments and their source/time mapping. Resume only missing or interrupted pieces. Compare the time saved before discarding partially completed work; explain any restarted part plainly.
- Keep temporary pieces outside Remotion's public directory where possible so bundling does not copy gigabytes of unused media. Keep the final editable composition and required media available to the render.
- Large prepared media need a loading check before scheduling a long render. On Windows, a verified directory junction under `public` can let bundling forward the media directory instead of repeatedly copying tens of gigabytes. The OffthreadVideo proxy may still download a complete asset before extracting its first frame; allow a measured cold-load timeout and expose download progress. Use already tone-mapped SDR media with `toneMapped={false}` to avoid an unnecessary second conversion. Report preflight failure immediately in the shared state and propagate it to waiting jobs; never leave the status at “media ready” after the actual renderer exits with an error.
- Write FFmpeg `-progress` output and stage timestamps. Distinguish preparation, preflight, actual full render, audio finalization and output checks in user-facing status.
- After a pipeline change, check frame rate, duration, rotation, crop, color, camera synchronization and continuous dialogue during CTAs. Final checks must refer to the actual output. Never substitute GPU-load measurements for picture/sound quality checks.
