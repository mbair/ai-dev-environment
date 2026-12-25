# Approved opening card source

Use `src/TescoOpeningCard.tsx` as an overlay with `withBackground={false}`. It contains the approved cream/blush color tokens, balanced margins and vector Tesco logo beside the title. Adapt episode text and date labels in the source while preserving the established appearance. Default source canvas: 1920×1080 at 60 fps, 300 frames; scale the design canvas for other output sizes.

The original optional background is not bundled. Do not rely on an old opening-base.mp4: supply current footage underneath the overlay. Copy the three bundled motion SFX into public/sfx, or disable `withAudio` and mix those cues independently. Main dialogue must continue beneath the card.
