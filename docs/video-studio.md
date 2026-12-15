# Portable video studio — Windows and macOS

This separate profile installs 27 top-level video skills, the research/edit Python toolkit and a pinned HyperFrames launcher. It does not install the engineering profile or change its executable pins, MCP definitions, hooks or user configuration. Keep this checkout on disk: the tool runner reads its source files here.

The bundle includes 11 research skills, 3 editing/design skills, 6 HyperFrames skills, 6 directly downloaded Remotion skills and the `video-workflow` guide. ChatCut's Desktop integration supplies its own skills; reinstall/connect the official application on each machine rather than copying an account plugin cache.

The `video-workflow` skill also carries the creator-approved Beauty by Szimi subscribe animation source and its click/chime audio, as requested for cross-machine use. Applying the profile copies these assets with the skill; no footage or private sample video is included.

Its creative-resource guide maps ten reviewed libraries to suitable video scenes and records license/runtime cautions. The skill applies selected ideas and assets only when they fit the edit; it does not install conflicting renderers or unrelated toolchains. This guidance travels with the video profile to macOS and Windows.

## Production knowledge update — 2026-12-04

The installed `video-workflow` skill now carries production references for Hungarian speech/caption review, receipt-to-product matching, animated graphics, experimental AI music/refinement, render diagnosis, final publishing assets and cross-machine handoff. Its templates supply a new-episode brief, a scoped ChatCut improvement prompt and an identity-preserving thumbnail brief. This changes guidance, not the pinned tool versions or the count of installed skills.

Start the next episode from that skill and the creator project's current `AGENTS.md`/handoff. Creator-specific approved colors, other graphic sources, receipts, subtitle corrections, thumbnail references and episode state belong to the separate private project package. The approved reusable subscribe animation is the requested exception and is included in the shared skill. A package manifest lists exactly which files are included; raw videos and a full native application timeline may require separate transfer/export.

## MacBook Air M4

Install Codex Desktop, ChatCut Desktop and optionally HyperFrames Desktop from their official sources. Sign in separately on this Mac. A ChatCut subscription does not provision the local Desktop connection automatically.

With Homebrew already installed, prepare native Apple Silicon tools:

```bash
brew install python@3.12 node@24 ffmpeg
git clone https://github.com/mbair/ai-dev-environment.git
cd ai-dev-environment
# Until the PR is merged:
git checkout codex/portable-video-studio
bash scripts/setup-video.sh             # preview; no downloads or skill changes
bash scripts/setup-video.sh --apply     # isolated dependencies, backups, skill copies
python3.12 scripts/video.py doctor
```

If Homebrew is absent, install it using its official instructions first. The installer does not execute a remote bootstrap script or silently install global applications. Use native macOS Python/Node, not a copied Windows venv or `node_modules`. If Node is not on PATH, the runner also checks Homebrew's standard `node@24/bin` locations. Set `VIDEO_PYTHON` for a nonstandard Python 3.12 executable.

Open a new Codex chat after installing. Skills go to `~/.agents/skills`, a user scope supported by [official OpenAI documentation](https://developers.openai.com/codex/skills/). Do not also install the same names through another plugin/symlink location: duplicate names can both appear.

## Native Windows

Prerequisites: Python 3.12, Node 24, full FFmpeg and Git. Existing suitable installations are reused; the profile does not upgrade global executables. From a native PowerShell checkout:

```powershell
git clone https://github.com/mbair/ai-dev-environment.git
cd ai-dev-environment
git checkout codex/portable-video-studio
powershell -File scripts/setup-video.ps1
powershell -File scripts/setup-video.ps1 -Apply
py -3.12 scripts/video.py doctor
```

If Python has no `py` launcher, pass `-Python 'C:\path\to\python.exe'`. This does not bypass execution policy. The runner can find a standard full Gyan FFmpeg WinGet installation; otherwise set `MBAIR_VIDEO_FFMPEG_BIN` to the directory containing full `ffmpeg` and `ffprobe`, and `MBAIR_VIDEO_NODE_BIN` for a nonstandard Node directory. Remotion's minimal bundled FFmpeg is insufficient for the audio/contact-sheet tools.

WSL can run the Python installer/tests, but its Linux Python/Node do not verify Windows Desktop integrations. Install the profile with native Windows Python when the consuming Codex app runs on Windows. Do not copy a Linux venv to Windows or macOS.

## Commands and project separation

From any creator project, use the absolute path to the checkout's runner:

```bash
python3.12 /path/to/ai-dev-environment/scripts/video.py run research yt.py video VIDEO_ID
python3.12 /path/to/ai-dev-environment/scripts/video.py run edit edit_kit/new_video.py videos/episode
# In that episode's audio directory, after placing voice.mp3:
python3.12 /path/to/ai-dev-environment/scripts/video.py run edit transcribe.py voice.mp3
python3.12 /path/to/ai-dev-environment/scripts/video.py run edit captions.py words.json captions
python3.12 /path/to/ai-dev-environment/scripts/video.py hyperframes check --json
```

Read each tool's usage before invocation. `captions.py` takes the word JSON path and output basename as arguments. The runner preserves the working directory. Brand and research outputs use the creator project root (`VIDEO_PROJECT_ROOT`, defaults to the current directory), not the verified environment repository. Set that variable to the creator root when running from a nested directory. Keep source footage, receipt images, fonts, licensed music, `.env`, renders and `brand/` in the creator project and its own backup. The approved subscribe CTA is the only Szimi-specific graphic bundled in this profile, at the creator's request for cross-machine use.

Language defaults: `YTBE_LANGUAGE=hu`, `YTBE_WHISPER_MODEL=small` (multilingual, CPU/int8). The first transcription downloads the model. Apple Silicon GPU acceleration is not configured. Override either variable explicitly for another language/model. `yt.py` transcript commands have their own language flag: pass `--lang hu`. The upstream English script checker and English number dictionary are not validated for Hungarian. Review accents, product names, prices and transcript timing.

`tighten.py` changes the audio timebase. Preserve originals and apply the same cuts to the picture; this profile does not automatically conform a ChatCut/Resolve timeline. It does not detect every editorial decision or publish an episode unattended. Review a short style sample and the finished master. Extract vertical clips separately with safe framing and captions.

## Isolation, integrity and updates

- `install` and `tools` preview by default. `--apply` is required for writes/downloads. Existing differing skill folders or symlinks are moved to a timestamped sibling `video-backups/`; identical installs are unchanged. Restore a backup only after moving the replacement out of the way. No automatic rollback of a partly completed multi-skill copy is promised.
- `video/files.lock.json` covers vendored resources. `python3.12 scripts/video.py verify` fails on changed, missing or extra files. Windows clones preserve the exact bundle bytes via `.gitattributes`. Remotion is not redistributed here: the installer verifies the SHA-256 of a pinned upstream archive before copying its skills. Preview and doctor do not fetch it. A damaged cached archive fails closed; remove that single cached zip and reinstall to download again.
- Python dependencies use a dedicated per-machine venv under `~/Library/Application Support/mbair-video` on Mac, `%LOCALAPPDATA%/mbair-video` on Windows, or `~/.local/share/mbair-video` on Linux. Override with `MBAIR_VIDEO_RUNTIME` or the runner's `--runtime` option **before** its subcommand. `--dest` likewise precedes the subcommand. Do not copy this runtime between OSes.
- Direct Python dependency versions are pinned; transitive packages are resolved for the target OS and recorded in `resolved-requirements.txt`. This is not a fully locked, byte-identical Python dependency graph. Pip is directed only to PyPI, without changing global pip configuration. Network access is required for initial packages and the external skill archive.
- HyperFrames CLI is fixed at 0.10.10. The launcher can download that exact npm release and its platform/browser dependencies on first use; it does not select latest. Use the runner, or explicitly pass `--cli-version 0.10.10` to the upstream launcher. Telemetry/update checks are disabled in runner subprocesses. Existing Remotion projects should retain their own `package-lock.json` and use `npm ci`; the profile does not install a global Remotion CLI.
- Versions, upstream revisions, modifications and licenses are listed in `video/profile.json` and `video/licenses/`; the research toolkit also retains `LICENSE-varg`. Intentional updates require source/license review, lock refresh, tests and a reviewed PR. Do not run automatic daily updates on the production setup.
- No API keys, auth sessions, Codex full configuration, cloud cookies or project media are synchronized. YouTube statistics need a separately configured `YOUTUBE_API_KEY`; Canva workflows need a connection. Desktop checks, account sign-in and actual rendering remain per-machine tasks.

## Verification

```bash
python3.12 scripts/video.py verify
python3.12 -m unittest discover -s tests
python3.12 scripts/video.py doctor
```

Doctor reports missing prerequisites or differing installed resources with a nonzero exit code. It checks full FFmpeg filters, Node major, Python imports and installed skill hashes, but does not claim that Desktop apps are connected, a complete episode was edited, or M4 rendering was validated. The GitHub workflow runs dependency-free profile tests on Linux, Windows and macOS; CI does not install Desktop apps or test a complete video pipeline.

## Reusable Szimi render assets — 2026-12-14

The video-workflow bundle now includes the NVIDIA/CUDA preparation helper and render profile, hanging price tag, opening and closing card sources, Camera 02 frame, motion cues and a reusable publication checklist. The standing speech-under-CTA and delayed-inset synchronization rules travel with the skill. GPU comparison records include JSON only; private footage is not stored in this repository. On a new machine, read `video/skills/video-workflow/assets/gpu-rendering/README.md` and restore the reusable helper/settings into the creator shared Rendering/Nvidia directory. Rotation, crop, timing and GPU support still require validation for the new setup. The helper is an extraction of the measured filter chain; the standalone CLI has not been separately executed.

## YouTube thumbnails

The portable profile includes ContentFries/youtube-thumbnails at revision af591db4b143bb87032d6c7f23105da095826fdd, MIT. Its original instructions and license are in video/skills/youtube-thumbnails. Use it with the available image-generation tool for three distinct concepts, preserving the creator's identity and truthfully representing the video. Keep private reference photos and finished images in the creator project, not this repository. Apply the video profile on each machine; start a new session to load the skill.
