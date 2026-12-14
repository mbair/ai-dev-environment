# Beauty by Szimi: confirmed video preferences

Read this for every Beauty by Szimi shopping haul or long-form video. These are standing creator choices; do not ask again unless the current request changes them. Project-specific overrides belong in that episode's handoff.

## Camera, edit and sound

- Synchronize every overlapping phone/camera recording. Prefer a visible and audible clap at each recording start/end; when no clap exists, use shared audio transients and visible actions. Check hand motion and lip sync near the start, middle and end of each continuous overlap. Resynchronize after camera stops/restarts and correct drift; phone file timestamps alone are not synchronization.
- Use the front-facing camera with the Rode VideoMic GO II as the primary speech audio when it is present and intelligible. Mute the overhead phone's audio unless an intentional, reviewed mix calls for it. Check the finished level and listen to a real sample; do not assume a filter or loudness number guarantees clear speech.
- Use the agreed persistent overhead inset when requested. Crop it to show the countertop and products only; exclude the sink. Verify the crop against actual footage from every setup.
- For the overhead inset, reuse [`assets/camera02/src/Camera02Frame.tsx`](../assets/camera02/src/Camera02Frame.tsx) as the fixed editable Remotion component. Its approved look is the warm, clearly pink cream/blush monitor panel, rounded frame, `02` badge, `KAMERA / FELÜLNÉZET` label, subtle pulsing red REC indicator, four focus corners and running timecode. Keep the approved colors, typography, spacing, ornament and motion identical between videos; adapt only panel width and source-footage aspect ratio, with the timecode offset reflecting the shot's timeline position. The visible frame must remain attached to the overhead image for every frame that image is shown. Follow the bundled [component README](../assets/camera02/README.md) for reuse.
- Keep natural product demonstrations and the requested episode length. Do not cut speech without applying the same time edits to linked picture and other synchronized cameras.
- Before a full render, prepare short real-footage samples that show synchronized movement, the final overhead crop, representative price graphics and any subscribe animation with its sound. Wait for feedback if a visual or mix choice is still unapproved. A previously approved sample or explicit instruction to proceed counts as approval; do not ask the creator to approve the same choice again.

## Hungarian speech and subtitles

- For Hungarian transcription, run local multilingual Whisper `large-v3` as the first pass, with word timings. The portable tool defaults to `small`, so explicitly select `large-v3`. Record the actual model and device used; never claim it ran locally if it did not.
- After transcription, the assistant proofreads the complete text against the available audio and flags uncertain wording. Correct product names, accents and punctuation without changing Szimi's meaning or making the spoken words agree with a receipt. A receipt is evidence for a price, not proof of what was said.
- When YouTube-switchable subtitles are requested, deliver a UTF-8 Hungarian `.srt` timed to the final picture. Do not burn dialogue subtitles into the master unless the creator explicitly asks. Re-export/check captions after any timeline change.

## Products, prices and graphics

- Treat the receipt or dated source document as the price source of truth. Match each shown item to its receipt line, quantity, unit and any item-specific Clubcard discount. Never invent or estimate an amount, discount, saving, product identity or claim. Leave a price off-screen if evidence is ambiguous and disclose that in the handoff.
- If Szimi says a different amount from the receipt, keep her original speech and show only the substantiated receipt amount with the label **„Blokk szerint”**. Do not add a competing spoken-price graphic.
- Use the approved cream/powder-pink palette, dark plum text, soft motion and rounded, generously sized cards. Reuse the existing editable channel source/template where available. Make product names and prices easy to read on a phone; check the longest name and amount over real footage, clear of the face, product and captions. Do not fall back to tiny bubbles or cover-up patches to hide layout defects.
- Use a price-card style already approved on real footage. If the current footage, crop or text needs a different treatment, compare short samples before applying it throughout the episode.

## Subscribe animation and production tools

- Use the bundled `assets/subscribe-szimi/` editable animation and its bundled click/chime by default when a subscribe prompt fits. Preserve its selected look, timing and sound; do not substitute a different bell or extract a rough crop from a sample video. Keep the overlay and its audio editable/separate where the chosen renderer supports it.
- Choose among the installed HyperFrames/Remotion sources and reviewed libraries using `creative-resources.md`; use a library only when it serves the shot. Preserve editable source and pinned runtime. Do not build an opaque one-off render when the shared, approved component fits.
- Keep a reviewable project and versioned exports. After rendering, inspect representative points throughout the video, every graphic's entry/hold/exit, camera sync, sound, subtitle timing and final duration. Fix the source composition and re-render instead of painting over a defect in the final master. Report only checks actually completed.
