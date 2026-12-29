#!/usr/bin/env bash
# usage: image.sh      builds loop1223-desktop:dev from the museum desktop
set -euo pipefail
cd "$(dirname "$0")"
docker build -q --build-arg "BASE=${LOOP_BASE:-portable}" -t "${LOOP_IMAGE:-loop1223-desktop:dev}" -t "${BENCH_OCR_IMAGE:-loop1223-ocr:dev}" .
