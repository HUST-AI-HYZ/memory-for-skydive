#!/usr/bin/env bash
# MIRIX 2.0 (release naacl-2027-demo) with the patches of patches/series. About 3 GB of Docker images. Needs git and Docker.
set -euo pipefail
cd "$(dirname "$0")"
TAG=naacl-2027-demo; COMMIT=9077e4b229dd8f61c5703b431a97788c6b61acfb      # what the tag points to
mkdir -p .cache; export BUILDX_CONFIG="$PWD/.cache/buildx"
[[ -d .cache/src/.git ]] || git clone -q https://github.com/Mirix-AI/MIRIX.git .cache/src
git -C .cache/src -c advice.detachedHead=false checkout -q -f $COMMIT; git -C .cache/src clean -qfdx
docker build -q -t "bench-mirix-base:$TAG" .cache/src                       # the packages of the release, built with its own Dockerfile
docker pull -q ankane/pgvector:v0.5.1@sha256:d3a9d8ac27bb7e05e333ef25b634d2625adaa85336ab729954b9e94859bf6fa7
docker pull -q redis/redis-stack-server@sha256:798ab84d9f266936b034ab11c4d04a2b8e4b441884c5aa7d17ac951eefdf742a
while IFS= read -r patch; do git -C .cache/src apply --whitespace=nowarn "$PWD/patches/$patch"; done < patches/series
docker build -q --build-arg RELEASE="bench-mirix-base:$TAG" -f Dockerfile -t bench-mirix:1 .cache/src
echo "MIRIX is ready"
