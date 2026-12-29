#!/usr/bin/env bash
# Copies the end state and the logs out; the container keeps running.   usage: end_state.sh <container> <folder>
set -euo pipefail
C=$1 T=$2; H=/home/$(docker exec "$C" python3 -c "import json; print(json.load(open('/root/.desk/world/world.json')).get('user', 'edda'))"); mkdir -p "$T/home" "$T/shared"
docker exec "$C" tar -C "$H" -cf - --ignore-failed-read --exclude '.~lock*' Desktop Documents Downloads Pictures $(docker exec "$C" sh -c 'cd "$0" && find . -maxdepth 1 -type f ! -name ".*" -printf "%f\n"' "$H" | grep -v ' ' | tr '\n' ' ') | tar --warning=no-timestamp -C "$T/home" -xf - --no-same-owner
docker exec "$C" tar -C /shared -cf - --ignore-failed-read --exclude '.~lock*' documents | tar --warning=no-timestamp -C "$T/shared" -xf - --no-same-owner
docker exec "$C" tar -C /root/.desk/log -cf - . | tar -C "$T" -xf - --no-same-owner; mkdir -p "$T/sent"
