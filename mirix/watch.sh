#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/config.sh"
export MIRIX_USER="${WATCH_USER:-$MIRIX_USER-watch}"
echo "Memory panel: http://127.0.0.1:${PANEL_PORT:-29990} (Ctrl-C to stop)"
exec "$ROOT/.venv/bin/python" "$ROOT/native/mirix_watch.py"
