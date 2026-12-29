#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.sh"
source "$ROOT/python.sh"
python=$(find_python)
exec "$python" "$ROOT/mirix-server/forget.py" "$@"
