#!/usr/bin/env bash
# MemOS 2.0.36: the makers' server from the source of the release (it is not on PyPI, the newest there is 2.0.33), run as in their Dockerfile (PYTHONPATH=src) with the pinned packages of docker/requirements.txt.
# About 0.9 GB here and 1.2 GB for the images of the two databases. Everything stays in this folder.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p .cache/tmp .cache/src .cache/hf
export PIP_CACHE_DIR=${PIP_CACHE_DIR:-$PWD/.cache/pip} XDG_CACHE_HOME=$PWD/.cache HOME=$PWD/.cache TMPDIR=$PWD/.cache/tmp HF_HOME=$PWD/.cache/hf
[[ -f .cache/memos-2.0.36.tar.gz ]] || curl -sSfL -o .cache/memos-2.0.36.tar.gz https://github.com/MemTensor/MemOS/archive/refs/tags/v2.0.36.tar.gz
sha256sum -c --quiet source.sha256
[[ -d .cache/src/MemOS-2.0.36/src/memos ]] || tar xzf .cache/memos-2.0.36.tar.gz -C .cache/src
for p in patches/*.patch; do [[ -f $p ]] || continue; patch -d .cache/src/MemOS-2.0.36 -p1 -N -s --dry-run < "$p" > /dev/null 2>&1 && patch -d .cache/src/MemOS-2.0.36 -p1 -s < "$p"; done
touch .cache/src/MemOS-2.0.36/.env      # MemOS looks for a file .env in every folder above its code and lets it override the environment. The adapter switches that off, and the search would end at this empty one
[[ -x .venv/bin/python ]] || "${PYTHON:-python3.11}" -m venv .venv
.venv/bin/python -m pip install -q --disable-pip-version-check -r .cache/src/MemOS-2.0.36/docker/requirements.txt
.venv/bin/python -c 'from tokenizers import Tokenizer; Tokenizer.from_pretrained("gpt2")'      # its splitter counts with it; fetched here because the server runs offline
for image in $(sed -n 's/^ *image: //p' compose.yml); do docker image inspect "$image" > /dev/null 2>&1 || docker pull -q "$image"; done
PYTHON_DOTENV_DISABLED=1 MEMOS_BASE_PATH=.cache/tmp PYTHONPATH=.cache/src/MemOS-2.0.36/src .venv/bin/python -c 'import tomllib, memos; print("MemOS", tomllib.load(open(".cache/src/MemOS-2.0.36/pyproject.toml", "rb"))["project"]["version"], "is ready")'
