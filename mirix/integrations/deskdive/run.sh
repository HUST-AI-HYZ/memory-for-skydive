#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
if [[ $# != 1 || -z $1 ]]; then
    echo 'Usage: ./run.sh "one typed task" or ./run.sh --drain' >&2
    exit 2
fi
for name in MIRIX_URL MIRIX_API_KEY MIRIX_USER MIRIX_LLM_BASE_URL MIRIX_LLM_API_KEY MIRIX_LLM_MODEL; do
    if [[ -z ${!name:-} ]]; then
        echo "Export $name first." >&2
        exit 2
    fi
done
export PATH="$PWD/.local/venv/bin:$PATH"
export DESKDIVE_MIRIX_BRIDGE="$PWD/bridge.py"
"$DESKDIVE_MIRIX_BRIDGE" check
if [[ $1 == --drain ]]; then
    exec "$DESKDIVE_MIRIX_BRIDGE" drain
fi
status=0
.local/target/debug/deskdive run --text-only --config "${DESKDIVE_CONFIG:-deskdive.toml}" --prompt "$1" </dev/null || status=$?
"$DESKDIVE_MIRIX_BRIDGE" drain
exit "$status"
