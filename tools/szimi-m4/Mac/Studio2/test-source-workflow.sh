#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
source Mac/Studio2/studio-sources.sh
work="$(mktemp -d "${TMPDIR:-/tmp}/studio-flow-XXXXXXXX")"
for i in 1 2 3; do
  .local/bin/ffmpeg -nostdin -loglevel error -n -f lavfi -i "color=gray:size=64x64:r=30:duration=$i" -an -c:v libx264 -pix_fmt yuv420p "$work/$i.mp4"
done
swiftc -D STUDIO_SOURCE_TEST -target arm64-apple-macos14.0 -swift-version 5 -parse-as-library \
  -module-cache-path "$work/modules" "${studio_sources[@]}" Mac/Studio2/test-source-workflow.swift -o "$work/workflow"
"$work/workflow" "$work/1.mp4" "$work/2.mp4" "$work/3.mp4"
