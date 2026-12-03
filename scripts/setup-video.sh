#!/usr/bin/env bash
# Native macOS/Linux. Does not install global packages, apps or credentials.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
video_python="${VIDEO_PYTHON:-python3.12}"
if ! command -v "$video_python" >/dev/null 2>&1; then
  echo 'Python 3.12 missing. macOS with Homebrew: brew install python@3.12 node@24 ffmpeg' >&2
  exit 1
fi
if [[ $# -gt 1 || ( $# -eq 1 && "$1" != '--apply' ) ]]; then
  echo 'Usage: bash scripts/setup-video.sh [--apply]' >&2
  exit 2
fi
"$video_python" "$root/scripts/video.py" verify
"$video_python" "$root/scripts/video.py" tools "$@"
"$video_python" "$root/scripts/video.py" install "$@"
echo 'Keep this checkout: the tool runner reads its verified source files here.'
echo 'Next: python3.12 scripts/video.py doctor; then open a new Codex chat.'
