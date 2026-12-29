#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: ./run.sh [agent] [task or options]
  freefall "task" [options]   Typed planner (dry-run by default)
  deskdive "task" | --drain   One typed task or finish pending writes
  opensky ["task"] [options]  Typed CLI (interactive without a task)
  open-skydive [options]      WebSocket brain on port 28300
  openskydive [options]       Web console on port 29998 (default)
USAGE
}

root=$(cd "$(dirname "$0")" && pwd -P)
case ${1:-} in
  -h|--help) usage; exit 0 ;;
  freefall|open-skydive|deskdive|opensky|openskydive)
    agent=$1
    shift
    export ROUTER=${ROUTER:-always} ;;
  ''|-*) agent=openskydive ;;
  *) usage >&2; exit 2 ;;
esac
if [[ ($agent == freefall || $agent == deskdive) && $# == 0 ]]; then
  usage >&2
  exit 2
fi

dir=$root/integrations/$agent
case $agent in
  openskydive) entry=$root/.venv/bin/openskydive ;;
  open-skydive) entry=$dir/.venv/bin/openskydive ;;
  freefall)
    bin=$dir/.local/venv/bin
    case $OSTYPE in msys*|cygwin*) bin=$dir/.local/venv/Scripts ;; esac
    entry=$bin/freefall ;;
  deskdive) entry=$dir/.local/target/debug/deskdive ;;
  opensky) entry=$dir/.local/opensky/bin/opensky-cli.js ;;
esac
if [[ ! -f $entry && ! -f $entry.exe ]]; then
  echo "Installing $agent on first use. This may take a few minutes..." >&2
  if ! output=$("$dir/setup.sh" 2>&1); then
    printf '%s\n' "$output" >&2
    exit 1
  fi
  unset output
fi
if [[ $agent == openskydive ]]; then
  exec "$dir/run.sh" "$@"
fi

default_mirix_user=$agent
source "$root/config.sh"
: "${MODEL_API_KEY:?Set MODEL_API_KEY}" "${MODEL:?Set MODEL}"
export MIRIX_ROUTER=${MIRIX_ROUTER:-$ROUTER} MIRIX_READ=${MIRIX_READ:-${READ:-fast}}
export MIRIX_TIME_SHIFT_HOURS=${MIRIX_TIME_SHIFT_HOURS:-${TIME_SHIFT_HOURS:-0}}
case $agent in
  freefall)
    export FREEFALL_OPENAI_COMPATIBLE_BASE_URL="$MODEL_BASE_URL" OPENAI_COMPATIBLE_API_KEY="$MODEL_API_KEY"
    if [[ $# -gt 0 && $1 != -* ]]; then set -- --text "$@"; fi
    exec "$bin/python" "$dir/launch.py" run --provider "openai-compatible:$MODEL" --decider local --mirix "$@" ;;
  open-skydive)
    openskydive_config
    export OPENSKYDIVE_OPENAI_COMPATIBLE_BASE_URL="$MODEL_BASE_URL" OPENAI_COMPATIBLE_API_KEY="$MODEL_API_KEY"
    exec "$entry" serve --host 127.0.0.1 --port "${PORT:-28300}" --provider "openai-compatible:$MODEL" --decider local "$@" ;;
  deskdive)
    export OPENAI_API_KEY="$MODEL_API_KEY"
    shopt -s nocasematch
    if [[ $# == 1 && $1 =~ ^[[:space:]]*remember[[:space:]:] ]]; then
      set -- "Task: $1"
    fi
    if [[ -z ${DESKDIVE_CONFIG:-} ]]; then
      DESKDIVE_CONFIG=$(mktemp "$dir/.local/run.XXXXXXXX.toml")
      export DESKDIVE_CONFIG
      trap 'rm -f -- "$DESKDIVE_CONFIG"' EXIT
      "$dir/.local/venv/bin/python" - "$dir/deskdive.example.toml" >"$DESKDIVE_CONFIG" <<'PY'
import json, os, sys
fields = {"endpoint": "MODEL_BASE_URL", "model": "MODEL"}
for line in open(sys.argv[1]):
    field = line.partition(" =")[0]
    if field in fields:
        print(field, "=", json.dumps(os.environ[fields[field]], ensure_ascii=False))
    else:
        print(line, end="")
    if line.strip() == "[control]":
        print('execution_mode = "dry_run"')
PY
    fi
    "$dir/run.sh" "$@" ;;
  opensky)
    export OPENSKY_CUSTOM_BASE_URL="$MODEL_BASE_URL" OPENSKY_CUSTOM_API_KEY="$MODEL_API_KEY" OPENSKY_MIRIX=1
    exec node "$entry" --provider custom --model "$MODEL" "$@" ;;
esac
