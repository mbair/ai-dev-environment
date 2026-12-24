#!/bin/bash
set -euo pipefail
exec /bin/bash "$(dirname "$0")/Studio2/verify-studio.sh" "$@"
