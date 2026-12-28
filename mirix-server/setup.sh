#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
source ./python.sh
python=$(find_python)
case ${1:-up} in
  up|down|mend) ;;
  *) echo 'Usage: mirix-server/setup.sh [up|down|mend]' >&2; exit 2 ;;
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
  "$python" - <<'PY'
import secrets
with open('.local/server.env', 'x', encoding='ascii') as output:
    for name in ('MIRIX_PG_PASSWORD', 'MIRIX_REDIS_PASSWORD', 'MIRIX_JWT_SECRET_KEY'):
        output.write(f'{name}={secrets.token_hex(32)}\n')
PY
fi
compose=(docker compose -p mirix-for-skydive --env-file "$PWD/.local/server.env"
         -f "$repo/docker-compose.yml" -f "$PWD/mirix-server/override.yml")
embed=${MIRIX_EMBED_MODEL:-}
if [[ -n $embed ]]; then
  if [[ -z ${MIRIX_EMBED_BASE_URL:-} ]]; then  # the writer's endpoint; its key goes to no other address
    MIRIX_EMBED_BASE_URL=${MIRIX_LLM_BASE_URL:-${MODEL_BASE_URL:-https://api.openai.com/v1}}
    MIRIX_EMBED_API_KEY=${MIRIX_EMBED_API_KEY:-${MIRIX_LLM_API_KEY:-${MODEL_API_KEY:-}}}
  fi
  export MIRIX_EMBED_MODEL MIRIX_EMBED_BASE_URL MIRIX_EMBED_API_KEY=${MIRIX_EMBED_API_KEY:-}
  compose+=(-f "$PWD/mirix-server/embeddings.yml")
fi
if [[ "${MIRIX_LLM_BASE_URL:-} ${MIRIX_EMBED_BASE_URL:-}" == *://host.docker.internal:* ]]; then
  compose+=(-f "$PWD/mirix-server/host.yml")
fi
if [[ ${1:-up} == down ]]; then
  "${compose[@]}" down
  exit
elif [[ ${1:-up} == mend ]]; then
  exec "${compose[@]}" exec -T mirix_api python - < mirix-server/mend.py
fi
patch_mirix() {  # the patch, and 0 to leave it out or take it back
  local patch=$PWD/mirix-server/$1
  if git -C "$repo" apply --reverse --check "$patch" 2>/dev/null; then
    if [[ $2 == 0 ]]; then git -C "$repo" apply --reverse "$patch"; fi
  elif [[ $2 != 0 ]]; then
    git -C "$repo" apply --check "$patch"
    git -C "$repo" apply "$patch"
  fi
}
if [[ -n $embed && ${RANKED_PATCH:-1} == 0 ]]; then
  echo 'MIRIX_EMBED_MODEL needs the ranked search. Remove RANKED_PATCH=0 or MIRIX_EMBED_MODEL.' >&2
  exit 2
fi
patch_mirix mirix-embeddings.patch 0  # first, because it changes files of the ranked search
patch_mirix mirix-search-content.patch "${SEARCH_PATCH:-1}"
patch_mirix mirix-images-in-use.patch "${IMAGE_PATCH:-1}"
patch_mirix mirix-ranked-search.patch "${RANKED_PATCH:-1}"
if [[ -n $embed ]]; then patch_mirix mirix-embeddings.patch 1; fi
# umask 077 keeps the secrets private, but containers with other user IDs read MIRIX's public source.
chmod -R go+rX "$repo"

db() { "${compose[@]}" exec -T mirix_db "$@"; }
"${compose[@]}" up -d --wait mirix_db
# Until Postgres has finished its first start it answers on its socket only, not over TCP.
db sh -c 'until pg_isready -q -h 127.0.0.1; do sleep 1; done'
if ! db sh -c 'PGPASSWORD=$POSTGRES_PASSWORD psql -h "$(hostname -i)" -U mirix -d mirix -c "select 1"' >/dev/null 2>&1; then
  cat >&2 <<'MSG'
The database volume belongs to an earlier install with a different password. To keep its memories, copy
.local/server.env and .local/credentials from that install into this checkout and run this script again.
To start over instead, run the following. It deletes every stored memory and screenshot:
  ./mirix-server/setup.sh down
  docker volume rm mirix-for-skydive_database mirix-for-skydive_cache mirix-for-skydive_memory
  rm -f .local/credentials/api-key
  ./mirix-server/setup.sh
MSG
  exit 1
fi
# Postgres runs init.sql only on an empty volume, so an attempt that failed there is never repeated by itself.
if [[ -z $(db psql -U mirix -d mirix -Atc "select 1 from pg_extension where extname = 'vector'") ]]; then
  echo 'Finishing a database setup that stopped halfway. Nothing is deleted.'
  db psql -q -v ON_ERROR_STOP=1 -U mirix -d mirix <"$repo/init.sql" >/dev/null
fi
"${compose[@]}" up -d --build --wait mirix_api
if [[ ! -s .local/credentials/api-key ]]; then
  "${compose[@]}" run --rm --no-deps -T --user "$(id -u):$(id -g)" \
    -e HOME=/tmp -e MIRIX_DIR=/tmp/mirix -e MIRIX_IMAGES_DIR=/tmp/mirix/images \
    -v "$PWD/.local/credentials:/credentials" mirix_api python - < mirix-server/make_api_key.py
fi
test -s .local/credentials/api-key
if [[ -n $embed ]]; then
  "${compose[@]}" exec -T mirix_api python -m mirix.services.ranked_vectors 2>/dev/null | grep '^Embeddings:' || true
else  # what an earlier setup with embeddings has left
  db psql -q -U mirix -d mirix -c 'set client_min_messages = warning' -c 'drop table if exists ranked_vectors'
fi
echo 'MIRIX is ready. Launchers read the private key from .local/credentials/api-key.'
