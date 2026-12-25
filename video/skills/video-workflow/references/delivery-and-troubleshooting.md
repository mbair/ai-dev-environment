# Delivery and troubleshooting

## Slow or unresponsive work

Identify the current stage: agent reasoning, remote generation, local preview, upload/download or local render. Collect job status and progress over time, plus CPU/GPU/memory/disk activity for local work. Process responsiveness and a rising CPU counter establish activity only; neither proves useful progress or successful completion. A UI message such as `worked ... / waited ...` alone does not establish whether the machine, queue, API or orchestration caused the delay.

Preserve the application/task transport while its job is active. Use bounded polling and the tool's documented completion mechanism; keep long jobs resumable. Investigate reported errors before restarting or resubmitting. Avoid duplicate paid generation. Do not copy process IDs, suspend/resume tricks or hard-coded timeout values from an old episode as a routine recipe.

For performance comparison, use the same project segment, effects, output codec/resolution/frame rate and power mode on both computers. Compare elapsed time and quality. Apple Silicon media acceleration can help supported video work but does not accelerate remote reasoning/queues; actual renderer and codec support must be observed. Preview proxies/lower preview quality can help without lowering the final delivery specification.

## Final quality checks

Use the picture, sound and packaging checks in [editorial-review.md](editorial-review.md). Record what was actually observed, measured or remains unchecked.

Record width, height, frame rate, frame count, duration, codec, color transfer/primaries/range and audio layout from the delivered file. Decode the complete final video and audio where practical. Check unintended black intervals, missing assets/fonts, representative overlay states, captions and lips/speech sync, cuts and the ending. Measure integrated loudness and true peak. Keep the tested native export and final-file identity in the handoff.

Color labels are not a color conversion. Inspect iPhone HDR/SDR metadata before editing. Tone mapping needs an actual conversion; do not relabel HDR as SDR. A stream-copy metadata repair is only appropriate for independently confirmed SDR pixels with wrong labels. Codec bitstream filters used to repair one malformed export are a targeted fix, not a default render chain. After a repair, validate the full output again.

## Publishing pack

Deliver the master, separate UTF-8 SRT, source graphics, title/description, chapters, thumbnail and a manifest. Chapters must follow the delivered cut: begin with 00:00, use ascending times, at least three chapters and at least ten seconds each under current YouTube rules; verify current rules at https://support.google.com/youtube/answer/9884579 . Automatic extraction from captions produces candidates requiring editorial review.

Create a thumbnail from a genuine frame, with a short factual curiosity hook. If the creator requires an unchanged face, preserve the photographic face and expression; generative identity similarity is not a guarantee of unchanged pixels. Prefer an original-photo composite with generated graphics outside the protected face, or disclose the remaining uncertainty and obtain visual review. Avoid invented reactions or products. Check legibility at phone size, final crop and the current upload file-size requirements. Price-reveal timing in the video and the thumbnail hook are separate editorial choices.

Keep file existence, technical QC, creator approval and publication as separate statuses. Never claim that publishing or upload completed from the existence of a local MP4.
