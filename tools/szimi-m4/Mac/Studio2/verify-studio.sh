#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
py="$PWD/.hang/bin/python"
"$py" Mac/Studio2/test_engine.py
"$py" Mac/Studio2/test_editorial.py
"$py" Mac/Studio2/test_multicam.py
"$py" Mac/test_cta.py
"$py" Mac/test_queue.py
"$py" Mac/test_service.py
"$py" Mac/test_ai_router.py
"$py" Mac/test_ai_usage.py
.local/tools/venv/bin/python Mac/test_ai_direct.py
.local/tools/venv/bin/python Mac/test_youtube.py
echo "Offline tesztek sikeresek. A natív média-, ImageCaptureCore-, élő eszköz- és UI-teszteket külön kell futtatni."
