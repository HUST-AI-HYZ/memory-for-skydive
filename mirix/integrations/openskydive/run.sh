#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../../config.sh"
: "${MODEL_API_KEY:?Set MODEL_API_KEY}" "${MODEL:?Set MODEL}"
openskydive_config
exec "$ROOT/.venv/bin/python" -m openskydive serve --host 127.0.0.1 --port "${PORT:-29998}" --provider openai \
  --base-url "$MODEL_BASE_URL" --api-key-env MODEL_API_KEY --model "$MODEL" --max-steps "${STEPS:-30}" "$@"
