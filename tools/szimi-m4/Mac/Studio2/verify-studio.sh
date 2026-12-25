#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ "$#" -eq 1 && "$1" == "--portable" ]]; then exec python3 Mac/Studio2/verify_portable.py; fi
py="$PWD/.hang/bin/python"
"$py" Mac/Studio2/test_reels_suggest.py
"$py" Mac/Studio2/test_reels_render.py
"$py" Mac/Studio2/test_reels.py
"$py" Mac/Studio2/test_engine.py
"$py" Mac/Studio2/test_restore.py
"$py" Mac/Studio2/test_verify_dock.py
"$py" Mac/Studio2/test_update_studio.py
"$py" Mac/Studio2/test_legacy_reference.py
"$py" Mac/Studio2/test_source_catalog.py
"$py" Mac/Studio2/test_asr_checkpoint.py
"$py" Mac/Studio2/test_editorial.py
"$py" Mac/Studio2/test_multicam.py
"$py" Mac/Studio2/test_picture_quality.py
"$py" Mac/Studio2/test_picture_timeline.py
"$py" Mac/Studio2/test_export_trial.py
"$py" Mac/Studio2/test_receipts.py
"$py" Mac/Studio2/test_package_trial.py
"$py" Mac/Studio2/test_delivery_trial.py
"$py" Mac/Studio2/test_delivery_simulation.py
"$py" Mac/Studio2/test_brand_trial.py
"$py" Mac/Studio2/test_audio_sync.py
"$py" Mac/Studio2/test_audio_ab.py
"$py" Mac/Studio2/test_audio_qc.py
"$py" Mac/Studio2/test_price_timeline.py
"$py" Mac/Studio2/test_price_suggest.py
"$py" Mac/Studio2/test_trial_approval.py
"$py" Mac/Studio2/test_review_brand.py
"$py" Mac/Studio2/test_master_plan.py
"$py" Mac/Studio2/test_brand_sections.py
"$py" Mac/Studio2/test_dispatch.py
"$py" Mac/Studio2/test_metadata_suggest.py
"$py" Mac/test_cta.py
"$py" Mac/test_queue.py
"$py" Mac/test_service.py
"$py" Mac/test_ai_router.py
"$py" Mac/test_ai_usage.py
.local/tools/venv/bin/python Mac/test_ai_direct.py
.local/tools/venv/bin/python Mac/test_youtube.py
.local/tools/venv/bin/python Mac/Studio2/test_youtube_adapter_dry_run.py
.local/tools/venv/bin/python Mac/Studio2/test_channel_delivery.py
.local/tools/venv/bin/python Mac/Studio2/test_project_storage.py
scene_tmp="$(mktemp -d "${TMPDIR:-/tmp}/studio-scenes-XXXXXX")"
swiftc -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library -module-cache-path "$scene_tmp/modules" Mac/Scenes.swift Mac/test-scenes-model.swift -o "$scene_tmp/test"
"$scene_tmp/test"
swiftc -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library -module-cache-path "$scene_tmp/modules" Mac/Studio2/WindowSession.swift Mac/Studio2/test-window-session.swift -o "$scene_tmp/window-test"
"$scene_tmp/window-test"
swiftc -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library -module-cache-path "$scene_tmp/modules" Mac/Studio2/PublishMetadata.swift Mac/Studio2/test-publish-metadata.swift -o "$scene_tmp/metadata-test"
"$scene_tmp/metadata-test"
swiftc -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library -module-cache-path "$scene_tmp/modules" Mac/Studio2/EditMetadata.swift Mac/Studio2/test-edit-metadata.swift -o "$scene_tmp/edit-metadata"
"$scene_tmp/edit-metadata"
swiftc -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library -module-cache-path "$scene_tmp/modules" Mac/Studio2/MetadataStore.swift Mac/Studio2/test-metadata-store.swift -o "$scene_tmp/metadata-store"
"$scene_tmp/metadata-store"
swiftc -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library -module-cache-path "$scene_tmp/modules" Mac/Scenes.swift Mac/Studio2/PublishMetadata.swift Mac/Studio2/ReviewTimeline.swift Mac/Studio2/test-review-timeline.swift -o "$scene_tmp/timeline-test"
"$scene_tmp/timeline-test"
swiftc -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library -module-cache-path "$scene_tmp/modules" Mac/Studio2/CutImpact.swift Mac/Studio2/test-cut-impact.swift -o "$scene_tmp/cut-test"
# A silent local test pattern exercises AVFoundation without access to user footage.
.local/bin/ffmpeg -nostdin -loglevel error -n -f lavfi -i color=gray:size=64x64:r=30:duration=6 -an -c:v libx264 -pix_fmt yuv420p "$scene_tmp/chart.mp4"
"$scene_tmp/cut-test" "$scene_tmp/chart.mp4"
for suite in youtube-review studio-preferences studio-options studio-health media-filter source-selection source-draft legacy-previews; do
  case "$suite" in
    youtube-review) sources=(YouTubeReview) ;;
    studio-preferences) sources=(StudioPreferences) ;;
    studio-options) sources=(StudioPreferences StudioOptions) ;;
    studio-health) sources=(StudioHealth) ;;
    media-filter) sources=(MediaFilter) ;;
    source-selection) sources=(MediaFilter SourceSelection) ;;
    source-draft) sources=(SourceDraft) ;;
    legacy-previews) sources=(LegacyPreviews) ;;
  esac
  files=()
  for src in "${sources[@]}"; do files+=("Mac/Studio2/$src.swift"); done
  swiftc -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library -module-cache-path "$scene_tmp/modules" "${files[@]}" "Mac/Studio2/test-$suite.swift" -o "$scene_tmp/$suite"
  "$scene_tmp/$suite"
done
"$py" Mac/Studio2/test_usb_bridge.py "$scene_tmp/media-filter" "$scene_tmp/chart.mp4"
bash Mac/Studio2/test-source-workflow.sh
if [[ "$#" -eq 3 && "$1" == "--legacy-v5" ]]; then
  "$py" Mac/Studio2/verify_legacy_reference.py "$2" "$3"
elif [[ "$#" -eq 0 ]]; then
  echo "G9 H kihagyva. Helyi v5 összehasonlításhoz add meg a --legacy-v5 kapcsolót, a projektet és az eredeti referenciafájlt."
else
  echo "Használat: bash Mac/verify-studio.sh [--legacy-v5 PROJEKT REFERENCIA]" >&2
  exit 2
fi
echo "Offline tesztek sikeresek. Külön natív próbák: test_worker.py (MLX/VideoToolbox/Vision/Chromium, izolált projekt), test-scenes.sh (régi AVPlayer/UI), ImageCaptureCore és élő eszközök."
