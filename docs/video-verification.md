# Video profile verification — 2026-12-03

## Production knowledge refresh — 2026-12-04

Profile 0.1.1 updates the existing `video-workflow` skill with five production references and three prompt/brief templates. Tool pins, installer behavior and skill count are unchanged. Creator identity, receipts, actual subtitles, account IDs, graphics and media remain outside this public repository.

Fresh checks on the updated checkout: all 18 repository tests passed under WSL; all 9 video tests passed with native Windows Python 3.12. Video integrity verified 313 files on both platforms. All relative Markdown links in the workflow skill resolve; `git diff --check` passed. Windows used the existing native test-runtime interpreter because a `py` launcher was not available on PATH.

The private creator package has its own checksum inventory and verifier. Those files, large original media and native project transfers are not GitHub repository content. Actual MacBook rendering, application login/connection, the subsequent experimental AI export and creator acceptance remain separate checks.

## Initial implementation evidence

Verified locally before the initial review branch was published:

- WSL / Python 3.12: 18 repository unit tests passed, including 9 video tests. The initial new test run failed because the video runner did not yet exist. Final coverage checks preview behavior, unchanged reinstall, backup of a changed skill, unrelated auth preservation, bundle tampering/extra resources, archive checksum and traversal rejection, paths containing spaces/accents, child executable lookup and actual branded Hungarian SRT/ASS export.
- Native Windows / Python 3.12: all 8 video tests passed. A fresh isolated venv installed the pinned direct dependencies; `pip check` passed. A real skill installation into a separate test destination fetched and verified the upstream Remotion archive.
- Native Windows doctor: 32/32 checks passed for Node 24, full FFmpeg/ffprobe and required filters, Python dependency imports/fingerprint, and 27 installed skill resource sets. The Windows executable lookup needed explicit resolution against the child PATH; passing a replacement PATH alone did not locate FFmpeg through CreateProcess.
- Real upstream archive installation and repeat installation passed on WSL; repeated Remotion and local skill copies were unchanged.
- Native Windows runner: synthetic Hungarian captions preserved `Őrölt` and `tűz`. An actual 1.8-second tone/silence/tone fixture shortened to 1.02 seconds with remapped word timing. The test did not edit or conform a picture timeline.
- Native Windows HyperFrames 0.10.10: the runner checked the separate portable Lidl comparison project successfully, including 64/64 contrast checks, craft checks and audio checks. This was a CLI project check, not a new export or a Desktop connection verdict.
- Video toolkits compiled successfully. The original engineering plugin inventory still verified (258 locked files). Bash setup preview ran without installing the engineering toolchain.
- The first clean GitHub checkout caught an ignored, empty `.env.example` that was present in the local integrity inventory but absent from Git. A new archive-membership regression test reproduced the failure; explicitly tracking that empty template fixes clean clones/archives while actual `.env` files remain excluded.

The new CI matrix covers the dependency-free video tests on Linux, Windows and macOS. Its result is separate from the local evidence above. No actual MacBook Air M4, full episode edit, Whisper model transcription, Canva account action, YouTube API call, Desktop sign-in or publishing action was tested by this change. The PowerShell wrapper is provided; local native verification invoked the Python entry point directly.

Primary Python versions are pinned; transitive dependencies remain target-platform resolution and are recorded after installation. Keep the existing source checkout, per-machine runtime and creator project separate. No live skill installation or desktop configuration was changed during this verification.
