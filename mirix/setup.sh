#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
case ${1:-agent} in
  agent) exec ./integrations/openskydive/setup.sh ;;
  watch) ;;
  *) echo 'Usage: ./setup.sh [agent|watch]' >&2; exit 2 ;;
esac
source ./python.sh
python=$(find_python)
if [[ ${OFFLINE:-0} == 1 ]]; then
  "$python" -m venv --system-site-packages .venv
  export PIP_NO_INDEX=1 PIP_NO_BUILD_ISOLATION=0
else
  "$python" -m venv .venv
fi
.venv/bin/python -m pip install 'aiohttp>=3.9' 'Pillow>=10.1'
