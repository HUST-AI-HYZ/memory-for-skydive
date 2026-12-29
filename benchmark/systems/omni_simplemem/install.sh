#!/usr/bin/env bash
# Omni-SimpleMem, the part of SimpleMem 0.3.0 for pictures (simplemem/multimodal), with all dependencies of the package. Without a card: torch for the processor. About 2.5 GB with its two models.
# The package is the release, unchanged; the repair of the row simplemem_repaired concerns the text part and is not in it.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p .cache/tmp .cache/hf
export PIP_CACHE_DIR=${PIP_CACHE_DIR:-$PWD/.cache/pip} XDG_CACHE_HOME=$PWD/.cache HOME=$PWD/.cache TMPDIR=$PWD/.cache/tmp HF_HOME=$PWD/.cache/hf
[[ -x .venv/bin/python ]] || "${PYTHON:-python3.11}" -m venv .venv
.venv/bin/python -m pip install -q --disable-pip-version-check torch torchvision --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple      # "+cpu" counts as newer than the same version with CUDA
.venv/bin/python -m pip install -q --disable-pip-version-check faiss-cpu "simplemem @ https://github.com/aiming-lab/SimpleMem/archive/refs/tags/v0.3.0.tar.gz"
# its two models: the one of its quick start for texts, its default for pictures
.venv/bin/python - <<'PY'
from sentence_transformers import SentenceTransformer
SentenceTransformer("all-MiniLM-L6-v2")
from simplemem.multimodal.utils.openvision_clip import load_openvision_clip_model
m = load_openvision_clip_model(model_name="UCSC-VLAA/openvision-vit-large-patch14-224", device="cpu"); print("picture model", m[2])
import simplemem; print("simplemem", simplemem.__version__, "is ready")
PY
