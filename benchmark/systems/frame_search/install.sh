#!/usr/bin/env bash
# The index of the picture search: two small packages in an environment of its own. The model is in embed/pictures (install.sh there).
set -euo pipefail
cd "$(dirname "$0")"
[[ -x .venv/bin/python ]] || "${PYTHON:-python3.11}" -m venv .venv
.venv/bin/python -m pip install -q --disable-pip-version-check --no-cache-dir -r requirements.txt
echo "the picture search is ready; it needs embed/pictures/serve.py running (BENCH_PICTURES, default http://127.0.0.1:18421)"
