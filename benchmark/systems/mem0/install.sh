#!/usr/bin/env bash
# Mem0 (Python library, open-source version) in its own environment. Needs python3.11 (3.10 to 3.12 work). About 0.6 GB.
# Everything stays in this folder: the environment in .venv, downloads in .cache.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .cache/tmp
export PIP_CACHE_DIR=${PIP_CACHE_DIR:-$PWD/.cache/pip} HF_HOME=$PWD/.cache/hf XDG_CACHE_HOME=$PWD/.cache HOME=$PWD/.cache TMPDIR=$PWD/.cache/tmp
PYTHON=${PYTHON:-python3.11}
[[ -x .venv/bin/python ]] || "$PYTHON" -m venv .venv
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt
# the word weights for the keyword search, so that nothing is fetched during a run
FASTEMBED_CACHE_PATH=$PWD/.cache/fastembed HF_HUB_DISABLE_TELEMETRY=1 MEM0_TELEMETRY=False MEM0_DIR=$PWD/.cache/mem0 .venv/bin/python - <<'PY'
import mem0, spacy
from fastembed import SparseTextEmbedding
list(SparseTextEmbedding(model_name="Qdrant/bm25").embed(["ready"])); spacy.load("en_core_web_sm")
print("mem0", mem0.__version__, "is ready")
PY
