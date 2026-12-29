#!/usr/bin/env bash
# Build loop1223-recorder:dev.   usage: image.sh
set -euo pipefail
cd "$(dirname "$0")"; docker build -q -t loop1223-recorder:dev - <Dockerfile
