#!/usr/bin/env bash
# Build loop1223-opensky:dev, or with another tag in AGENT_TAG: opensky at one commit, the version of Codex that it names itself (app/connector.js) and the runner.   usage: image.sh
# MEMORY_SEARCH=1 adds the function with which the agent searches the memory while it works; give that image a tag of its own.
set -euo pipefail
cd "$(dirname "$0")"
REPO=${OPENSKY_REPO:-../../../mirix/upstream/opensky} COMMIT=74d5ffc89b2e226566711c428eb3aff845706757     # github.com/saadkamal/opensky, release v0.9.11
B=$(mktemp -d); trap 'rm -rf "$B"' EXIT; mkdir "$B/src"
git -C "$REPO" archive $COMMIT app package.json package-lock.json .npmrc LICENSE | tar -xf - -C "$B/src"
PATCHES=none; if [ -n "${MEMORY_SEARCH:-}" ]; then git -C "$B/src" apply -p0 --no-index --whitespace=nowarn "$PWD/opensky-memory-search.patch"; PATCHES=memory_search; fi
git -C "$REPO" show $COMMIT:app/connector.js | grep -q 'version = "0.178.0"'; cp Dockerfile run_agent.js codex.toml "$B/"
docker build -q -t "loop1223-opensky:${AGENT_TAG:-dev}" --label agent.commit=$COMMIT --label "patches=$PATCHES; runner and settings $(cat run_agent.js codex.toml | sha256sum | cut -c1-16); codex 0.178.0" "$B"
