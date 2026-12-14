---
name: video-workflow
description: Prepare a portable creator video workspace or edit speech-led and shopping haul videos with captions, product-price cards and motion graphics; use for episode handoff, AI refinement, thumbnails or export troubleshooting.
---

# Portable video workflow

Find the local checkout of `mbair/ai-dev-environment` (ask for its path only if unavailable); keep it separate from the creator project. The entry point is `<checkout>/scripts/video.py`. Run it with Python 3.12. Read `<checkout>/docs/video-studio.md` for setup and limitations.

For Beauty by Szimi, read [beauty-by-szimi.md](references/beauty-by-szimi.md) before editing and follow its confirmed channel preferences. Editing requests enter here even when a generic `edit` skill was selected first. Read the relevant phase references below before performing that work; do not assume past conversation context is loaded.

Run commands from the creator project. Keep `brand/`, `research/`, `videos/`, `sfx/`, source footage and render outputs in that project. Never store creator assets, keys or sessions in the environment repository.

Translate upstream toolkit commands:
- `python tools/yt.py ...` → `python3.12 <checkout>/scripts/video.py run research yt.py ...`
- `python tools/transcribe.py ...` → `python3.12 <checkout>/scripts/video.py run edit transcribe.py ...`
- `python tools/edit_kit/build.py ...` → `python3.12 <checkout>/scripts/video.py run edit edit_kit/build.py ...`
- HyperFrames commands → `python3.12 <checkout>/scripts/video.py hyperframes ...`
On Windows use `py -3.12` in place of `python3.12`.
The runner preserves the current directory and resolves the installed toolchain without hard-coded drive letters. Select another project root with VIDEO_PROJECT_ROOT when needed.

Read the named tool's source/help before running it: some are positional scripts, not argparse CLIs. `tighten.py` operates on the current audio directory and changes the timebase. Preserve originals and apply its cuts to the picture as well. Never mistake tightened audio for a finished talking-head edit.

Use ChatCut for transcript-based episode assembly when selected by the user. Install its official Desktop app and bundled integration on each machine; do not copy credentials or assume its connection is working. Read the ChatCut skills supplied by that integration. Remotion and HyperFrames provide editable source and rendered graphics; importing a render into ChatCut does not make its source editable there.

Default speech language is Hungarian. For Hungarian transcription use local `large-v3` as the first pass; the portable tool itself defaults to `small`, so explicitly select `large-v3` with YTBE_WHISPER_MODEL or the selected transcriber. YTBE_LANGUAGE sets the language. The assistant proofreads the transcript and corrections; check Hungarian product names, accented words, prices and timings against available evidence. English script heuristics are not validated for Hungarian. Never fabricate a price, opinion or product claim.

Before editing, identify clips from the same recording session and synchronize overlapping camera angles and recorders using [multicam-sync.md](references/multicam-sync.md). Inspect footage and transcript, retain the requested episode length, and choose effects that support the speaker. Prepare captions, product-price graphics, restrained sound effects and platform-safe reframing. Show a short sample before applying a visual style throughout the episode. Keep audio intelligible; preserve useful pauses and product demonstrations.

Verify the exported picture and sound together. Check captions and prices, crop/safe areas, duration, audio levels and several frames across every overlay. Export a full-length master and separately edited vertical clips. Publishing requires user authorization.

## Production references

Read the relevant reference before that phase:
- Multiple cameras or recorders covering the same session: [multicam-sync.md](references/multicam-sync.md).
- Speech cut, B-roll and Hungarian captions: [speech-and-captions.md](references/speech-and-captions.md).
- Edit decisions, sound review and YouTube packaging: [editorial-review.md](references/editorial-review.md).
- Shopping hauls and multi-product presentations: [shopping-haul.md](references/shopping-haul.md).
- Receipt matching, product cards and animated overlays: [graphics-and-prices.md](references/graphics-and-prices.md).
- Generated music, sound effects or an AI improvement pass: [ai-refinement.md](references/ai-refinement.md).
- The approved Beauty by Szimi YouTube subscribe animation and sound: [subscribe-animation.md](references/subscribe-animation.md).
- The reusable Beauty by Szimi Camera 02 overhead inset: [Camera 02 component](assets/camera02/README.md).
- Render slowness, color, final QC, chapters or thumbnails: [delivery-and-troubleshooting.md](references/delivery-and-troubleshooting.md).
- Choosing reusable motion, handwriting, diagram and edit resources: [creative-resources.md](references/creative-resources.md).
- Continuing work on another computer: [handoff.md](references/handoff.md).

Start a new episode with [episode-brief.md](templates/episode-brief.md). Keep creator preferences in the creator project's `brand/` and `AGENTS.md`; these references supply the reusable process, not a particular creator's brand or account IDs. Finish by updating the episode handoff and recording which outputs were actually checked.
