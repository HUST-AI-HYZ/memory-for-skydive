#!/usr/bin/env bash
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
umask 077
if [[ -f $ROOT/.env ]]; then
  set -a
  source "$ROOT/.env"
  set +a
fi
export MIRIX_URL=${MIRIX_URL:-http://127.0.0.1:8531}
if [[ ${MIRIX_URL%/} == http://127.0.0.1:8531 && -z ${MIRIX_API_KEY:-} && -f $ROOT/.local/credentials/api-key ]]; then
  MIRIX_API_KEY=$(<"$ROOT/.local/credentials/api-key")
fi
export MIRIX_API_KEY
export MIRIX_USER=${MIRIX_USER:-${default_mirix_user:-desktop}}
export MODEL_BASE_URL=${MODEL_BASE_URL:-https://api.openai.com/v1}
export MIRIX_LLM_BASE_URL=${MIRIX_LLM_BASE_URL:-$MODEL_BASE_URL}
export MIRIX_LLM_API_KEY=${MIRIX_LLM_API_KEY:-${MODEL_API_KEY:-}}
export MIRIX_LLM_MODEL=${MIRIX_LLM_MODEL:-${MODEL:-}}
: "${MIRIX_API_KEY:?Start MIRIX or set MIRIX_API_KEY}"
: "${MIRIX_LLM_API_KEY:?Set MODEL_API_KEY or MIRIX_LLM_API_KEY}" "${MIRIX_LLM_MODEL:?Set MODEL or MIRIX_LLM_MODEL}"
# Only the bundled server follows .env. The agents of a server you run yourself are never changed.
if [[ -f $ROOT/.local/credentials/api-key && $MIRIX_API_KEY == "$(<"$ROOT/.local/credentials/api-key")" ]]; then
  source "$ROOT/python.sh"
  "$(find_python)" "$ROOT/mirix-server/sync_writer.py" || true
fi

openskydive_config() {
  export OPENSKYDIVE_MIRIX_URL="$MIRIX_URL" OPENSKYDIVE_MIRIX_API_KEY="$MIRIX_API_KEY" OPENSKYDIVE_MIRIX_USER="$MIRIX_USER"
  export OPENSKYDIVE_MIRIX_LLM_BASE_URL="$MIRIX_LLM_BASE_URL" OPENSKYDIVE_MIRIX_LLM_API_KEY="$MIRIX_LLM_API_KEY"
  export OPENSKYDIVE_MIRIX_LLM_MODEL="$MIRIX_LLM_MODEL" OPENSKYDIVE_MIRIX_ROUTER="${ROUTER:-cue}"
  export OPENSKYDIVE_MIRIX_TIME_SHIFT_HOURS="${TIME_SHIFT_HOURS:-0}" OPENSKYDIVE_MIRIX_READ="${READ:-fast}"
  export OPENSKYDIVE_MIRIX_WRITE="${WRITE:-native}" OPENSKYDIVE_MIRIX_BATCH_WAIT="${BATCH_WAIT:-900}"
}
