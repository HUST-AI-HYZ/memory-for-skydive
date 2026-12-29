#!/usr/bin/env bash
# MemPalace needs its image (1 GB on disk) and its embedding model (80 MB), which it would otherwise fetch at the first write.
# The digest is the one in compose.yml. The model goes to .cache in this folder; Chroma's own code fetches it and checks its SHA-256.
set -euo pipefail
cd "$(dirname "$0")"
image=$(sed -n 's/^ *image: //p' compose.yml)
docker pull -q "$image"
mkdir -p .cache/all-MiniLM-L6-v2
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/work -v "$PWD/.cache/all-MiniLM-L6-v2:/work/.cache/chroma/onnx_models/all-MiniLM-L6-v2" --entrypoint python "$image" -c '
import importlib.metadata as m
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2
print("mempalace", m.version("mempalace"), "is ready, its embeddings have", len(ONNXMiniLM_L6_V2()(["ready"])[0]), "dimensions")'
rm -f .cache/all-MiniLM-L6-v2/onnx.tar.gz
