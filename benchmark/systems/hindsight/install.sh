#!/usr/bin/env bash
# Hindsight needs nothing but its image (2 GB to fetch, 6.5 GB on disk). The digest is the one in compose.yml.
set -euo pipefail
cd "$(dirname "$0")"
image=$(sed -n 's/^ *image: //p' compose.yml)
docker pull -q "$image"
docker run --rm --entrypoint python "$image" -c 'import importlib.metadata as m; print("hindsight", m.version("hindsight-api-slim"), "is ready")'
