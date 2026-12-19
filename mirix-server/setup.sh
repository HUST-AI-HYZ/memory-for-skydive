#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
case ${1:-up} in
  up|down) ;;
  *) echo 'Usage: mirix-server/setup.sh [up|down]' >&2; exit 2 ;;
esac
if [[ -f .env ]]; then source ./.env; fi
unset OPENAI_API_KEY OPENAI_API_BASE ANTHROPIC_API_KEY GEMINI_API_KEY AZURE_API_KEY GROQ_API_KEY TOGETHER_API_KEY
pin=df4dacd7f8f5f27404da806c9aadbb5bd3514454
repo=$PWD/.local/mirix
mkdir -p .local/credentials
if [[ ! -d $repo/.git ]]; then
  if git -C upstream/MIRIX rev-parse -q --verify "$pin^{commit}" >/dev/null 2>&1; then
    # The pinned submodule (original MIRIX). It is copied, never patched in place.
    git clone --no-checkout upstream/MIRIX "$repo"
  else
    git clone --no-checkout https://github.com/Mirix-AI/MIRIX.git "$repo"
  fi
  git -C "$repo" checkout --detach "$pin"
fi
[[ $(git -C "$repo" rev-parse HEAD) == "$pin" ]] || { echo 'Unexpected MIRIX revision' >&2; exit 1; }
if [[ ! -f .local/server.env ]]; then
  "${PYTHON:-python3.11}" - <<'PY'
import secrets
with open('.local/server.env', 'x', encoding='ascii') as output:
    for name in ('MIRIX_PG_PASSWORD', 'MIRIX_REDIS_PASSWORD', 'MIRIX_JWT_SECRET_KEY'):
        output.write(f'{name}={secrets.token_hex(32)}\n')
PY
fi
compose=(docker compose -p mirix-for-skydive --env-file "$PWD/.local/server.env"
         -f "$repo/docker-compose.yml" -f "$PWD/mirix-server/override.yml")
if [[ ${MIRIX_LLM_BASE_URL:-} == *://host.docker.internal:* ]]; then
  compose+=(-f "$PWD/mirix-server/host.yml")
fi
if [[ ${1:-up} == down ]]; then
  "${compose[@]}" down
  exit
fi
patch=$PWD/mirix-server/mirix-search-content.patch
if git -C "$repo" apply --reverse --check "$patch" 2>/dev/null; then
  if [[ ${SEARCH_PATCH:-1} == 0 ]]; then git -C "$repo" apply --reverse "$patch"; fi
elif [[ ${SEARCH_PATCH:-1} != 0 ]]; then
  git -C "$repo" apply --check "$patch"
  git -C "$repo" apply "$patch"
fi
"${compose[@]}" up -d --build --wait mirix_api
if [[ ! -s .local/credentials/api-key ]]; then
  "${compose[@]}" run --rm --no-deps -T --user "$(id -u):$(id -g)" \
    -e HOME=/tmp -e MIRIX_DIR=/tmp/mirix -e MIRIX_IMAGES_DIR=/tmp/mirix/images \
    -v "$PWD/.local/credentials:/credentials" mirix_api python - < mirix-server/make_api_key.py
fi
test -s .local/credentials/api-key
echo 'MIRIX is ready. Launchers read the private key from .local/credentials/api-key.'
