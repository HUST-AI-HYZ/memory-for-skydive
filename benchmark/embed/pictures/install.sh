#!/usr/bin/env bash
# Qwen3-VL-Embedding-2B (Apache-2.0) with the makers' own code, for the picture search: about 13 GB in this folder, nothing outside.
# Needs Python 3.11 (PYTHON=...) and a GPU with 10 GB. Then: .venv/bin/python serve.py
set -euo pipefail
cd "$(dirname "$0")"
COMMIT=393e2978d27852b0d0230d6994f37f9c15bed73c
mkdir -p .cache/tmp
export HF_HOME="$PWD/.cache/hf" PIP_CACHE_DIR="$PWD/.cache/pip" XDG_CACHE_HOME="$PWD/.cache/xdg" TMPDIR="$PWD/.cache/tmp" HF_HUB_DISABLE_TELEMETRY=1
[[ -x .venv/bin/python ]] || "${PYTHON:-python3.11}" -m venv .venv
.venv/bin/pip install -q --disable-pip-version-check --no-cache-dir -r requirements.txt
[[ -d .cache/code/.git ]] || git clone -q https://github.com/QwenLM/Qwen3-VL-Embedding.git .cache/code
git -C .cache/code checkout -q "$COMMIT"; git -C .cache/code rev-parse HEAD >.cache/code/COMMIT
.venv/bin/python - <<'PY'
import re
from huggingface_hub import snapshot_download
model, revision = re.search(r'MODEL, REVISION = "([^"]+)", "([0-9a-f]{40})"', open("serve.py").read()).groups()
snapshot_download(model, revision=revision); print(model, revision[:7], "is ready")
PY
