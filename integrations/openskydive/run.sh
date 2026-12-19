#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../../config.sh"
: "${MODEL_API_KEY:?Set MODEL_API_KEY}" "${MODEL:?Set MODEL}"
export OPENSKYDIVE_MIRIX_URL="$MIRIX_URL" OPENSKYDIVE_MIRIX_API_KEY="$MIRIX_API_KEY" OPENSKYDIVE_MIRIX_USER="$MIRIX_USER"
export OPENSKYDIVE_MIRIX_LLM_BASE_URL="$MIRIX_LLM_BASE_URL" OPENSKYDIVE_MIRIX_LLM_API_KEY="$MIRIX_LLM_API_KEY"
export OPENSKYDIVE_MIRIX_LLM_MODEL="$MIRIX_LLM_MODEL" OPENSKYDIVE_MIRIX_ROUTER="${ROUTER:-cue}"
export OPENSKYDIVE_MIRIX_TIME_SHIFT_HOURS="${TIME_SHIFT_HOURS:-0}" OPENSKYDIVE_MIRIX_READ="${READ:-fast}"
export OPENSKYDIVE_MIRIX_WRITE="${WRITE:-native}" OPENSKYDIVE_MIRIX_BATCH_WAIT="${BATCH_WAIT:-900}"
exec "$ROOT/.venv/bin/python" -m openskydive serve --host 127.0.0.1 --port "${PORT:-29998}" --provider openai \
  --base-url "${MODEL_BASE_URL:-https://api.openai.com/v1}" --api-key-env MODEL_API_KEY --model "$MODEL" --max-steps "${STEPS:-30}"
