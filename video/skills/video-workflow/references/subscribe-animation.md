# Beauty by Szimi subscribe animation

The creator approved `assets/subscribe-szimi/` as the default YouTube subscribe CTA for Beauty by Szimi. It contains an editable Remotion component and the original click and chime sound effects used for the selected `youtube-csilingeles-szinkron.mp4` look. The source footage and the complete sample video are intentionally not bundled.

## Use

- Use the approved animation for all spoken subscribe and bell prompts in long-form videos and clips. Keep it as a separate graphic/audio layer so it can be adjusted or removed.
- Preserve the selected styling, Hungarian button labels, click timing and chime timing. Do not replace the sound or retime it without the creator asking.
- The project is 1920×1080 at 30 fps and 6 seconds long. It renders a transparent background; the sound effects are placed in the Remotion timeline.
- In a Remotion project, copy `src/SubscribeOverlay.tsx` to the project's source tree and the two MP3s into `public/szimi-subscribe/`. Register the exported `SubscribeOverlay` as a 180-frame composition, then render with the project's pinned Remotion 4.0.548 CLI and a VP9 alpha-capable codec (`--codec=vp9 --pixel-format=yuva420p`). Keep the render's alpha channel when importing it as an overlay.
- When compositing this VP9 WebM with FFmpeg, force the `libvpx-vp9` decoder on that input (`-c:v libvpx-vp9` before its `-i`). FFmpeg's native VP9 decoder drops WebM alpha and turns the transparent area black; confirm the result has no black rectangle.
- For a project that already has the matching Remotion setup, start from `assets/subscribe-szimi/README.md`. The environment installer copies this full asset directory along with the skill, so the same source and sounds are available after installing the shared profile on macOS.

The MP3s are copies of the shared skill's `media-use/audio/assets/sfx/click.mp3` and `chime.mp3`; their Pixabay license and source notes are documented in that skill's `CREDITS.md`. The creator's chosen sample has precedence over older feedback about alternative chimes or timing experiments.

## Frequency for long-form videos

Use the approved animation at least twice in each long-form video, at separated points that do not interrupt a product demonstration. For videos 30 minutes or longer, use at least three appearances. Keep the click and chime paired with each appearance and verify all scheduled instances in the final timeline.

## Mandatory subscribe coverage • 2026-12-23

Beauty by Szimi long-form YouTube edits require at least two separated appearances of the approved six-second subscribe animation, or at least three for 30 minutes and up. Cover every spoken subscription or notification-bell prompt, including in shorter edits. Use edited word times and listen for prompts missed by ASR. A single visible instance can cover consecutive mentions. Add non-overlapping instances at clear moments when needed, including an early reminder if prompts are clustered at the end. Preserve the Hungarian design and original click and chime. Verify the actual rendered picture, uninterrupted speech, effects and prompt coverage before handing off any preview or export.
