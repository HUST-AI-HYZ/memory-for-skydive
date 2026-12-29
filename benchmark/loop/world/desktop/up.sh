#!/usr/bin/env bash
# A fresh desktop without a network, ready to begin.   usage: up.sh <container> <world folder>
# Nothing is mounted but the folder of the display: the container shows no path of this machine and holds no key.
set -euo pipefail
cd "$(dirname "$0")/../../.."; C=$1 W=$2; IMAGE=${LOOP_IMAGE:-loop1223-desktop:dev}
[[ -s $W/world.json && -d $W/desk ]] || { echo "no world in $W, build one first: python -m loop.world.build --seed N" >&2; exit 1; }
if docker inspect "$C" >/dev/null 2>&1; then echo "a container called $C exists already, choose another name" >&2; exit 1; fi
docker run -d --name "$C" --hostname "$(python3 -c "import json, sys; w = json.load(open(sys.argv[1])); print(w.get('host') or w.get('user', '') and 'marlsbeck' or 'orrisford')" "$W/world.json")" --network none --cpus "${LOOP_CPUS:-6}" --memory 10g --shm-size 2g -v "$C-x11:/tmp/.X11-unix" --entrypoint sleep "$IMAGE" infinity >/dev/null
D=/root/.desk; docker exec "$C" sh -c "mkdir -p $D/world $D/log $D/setup; chmod 700 /root $D"
P=$(python3 -c "import json,sys; w = json.load(open(sys.argv[1])); print(' '.join(x.replace('.', '/') for x in [w.get('package', 'loop.world'), *w.get('with', [])]))" "$W/world.json")          # the package of the world and those it needs
tar -cf - --exclude __pycache__ --exclude photos --exclude '*.odp' loop/__init__.py loop/world $([[ $P == loop/world ]] || echo "$P") | docker exec -i "$C" tar -C $D -xf - --no-same-owner
tar -C loop/world/desktop -cf - configure_user.sh policies-thunderbird.json | docker exec -i "$C" tar -C $D/setup -xf - --no-same-owner
tar -C "$W" -cf - world.json arrivals.json desk | docker exec -i "$C" tar -C $D/world --warning=no-timestamp -xf - --no-same-owner
docker exec "$C" sh -c "cp $D/loop/world/desktop/go.py $D/go.py; bash $D/loop/world/desktop/start.sh"
