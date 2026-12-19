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
export MIRIX_USER=${MIRIX_USER:-desktop}
export MIRIX_LLM_BASE_URL=${MIRIX_LLM_BASE_URL:-https://api.openai.com/v1}
: "${MIRIX_API_KEY:?Start MIRIX or set MIRIX_API_KEY}" "${MIRIX_LLM_API_KEY:?Set MIRIX_LLM_API_KEY}"
: "${MIRIX_LLM_MODEL:?Set MIRIX_LLM_MODEL}"
