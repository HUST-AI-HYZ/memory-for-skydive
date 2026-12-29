#!/usr/bin/env bash
# EverOS (Python package with its own server) in its own environment. Needs python3.12 or newer. About 0.6 GB.
# Everything stays in this folder: the environment in .venv, downloads in .cache. The versions are those of the project's own uv.lock.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .cache/tmp
export PIP_CACHE_DIR=${PIP_CACHE_DIR:-$PWD/.cache/pip} XDG_CACHE_HOME=$PWD/.cache HOME=$PWD/.cache TMPDIR=$PWD/.cache/tmp
PYTHON=${PYTHON:-python3.12}
[[ -x .venv/bin/python ]] || "$PYTHON" -m venv .venv
# only jieba has no ready package; it is plain Python
.venv/bin/python -m pip install -q --disable-pip-version-check --only-binary=:all: --no-binary jieba -r requirements.txt
.venv/bin/python -c 'import importlib.metadata as m, everos; print("everos", m.version("everos"), "is ready")'
