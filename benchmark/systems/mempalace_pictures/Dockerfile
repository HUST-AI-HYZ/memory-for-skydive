# MemPalace as published, with its own extra "embeddinggemma2" for pictures (docs/embeddinggemma2.md), torch for the processor. Nothing of MemPalace is changed.
FROM ghcr.io/mempalace/mempalace:3.12.0@sha256:437d8579e047a404a93a93af12b72736a2e004672ccddbbf1145a8abf6b71095
USER root
RUN pip install --no-cache-dir uv && uv pip install --no-cache --python /app/.venv/bin/python torch torchvision --index-url https://download.pytorch.org/whl/cpu && uv pip install --no-cache --python /app/.venv/bin/python "sentence-transformers[image]>=6.1.0" "transformers>=5.19.0" "pillow>=12.3.0"
