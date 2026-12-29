# opensky without its window, with Codex as its connection to the model. Nothing here that it could start: no browser, no terminal program, no clipboard tool.
FROM node:22-bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends xdotool ffmpeg ca-certificates && rm -rf /var/lib/apt/lists/* /usr/bin/xdg-open
ENV LANG=C.UTF-8
WORKDIR /agent
COPY src/package.json src/package-lock.json src/.npmrc /agent/
RUN npm ci --omit=dev --omit=optional --ignore-scripts --no-audit --no-fund && npm install -g --no-audit --no-fund @openai/codex@0.178.0 && npm cache clean --force
COPY src/app /agent/app
COPY run_agent.js codex.toml /agent/
