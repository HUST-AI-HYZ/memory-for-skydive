#!/usr/bin/env bash
# The embedding server for all systems.   server.sh start [GPU number | cpu] | stop | status
# The first start makes embed/.venv and fetches the model into embed/.cache. It listens on 127.0.0.1 and on the docker bridge, port 18420.
# Without a number it takes a GPU that nobody uses, and it refuses one that is in use.
set -euo pipefail
cd "$(dirname "$0")"
HERE=$PWD
PORT=${EMBED_PORT:-18420}
BRIDGE=${EMBED_BRIDGE-172.17.0.1}
export HF_HOME=$HERE/.cache/hf CUDA_CACHE_PATH=$HERE/.cache/cuda      # nothing outside this folder
free() { [[ $(nvidia-smi -i "$1" --query-gpu=memory.used --format=csv,noheader,nounits) -lt 500 ]]; }
up() { curl -sf -m 3 "http://127.0.0.1:$PORT/v1/models" >/dev/null; }
running() { [[ -f pid ]] && [[ $(tr '\0' ' ' <"/proc/$(<pid)/cmdline" 2>/dev/null) == *"embed/serve.py"* ]]; }

case ${1:-} in
  start)
    if up; then echo "already running"; exit 0; fi
    gpu=${2:-}
    device=cuda
    if [[ $gpu == cpu ]]; then device=cpu; gpu=; elif [[ -z $gpu ]]; then
      for i in $(nvidia-smi --query-gpu=index --format=csv,noheader); do if free "$i"; then gpu=$i; break; fi; done
      : "${gpu:?no free GPU}"
    fi
    [[ $device == cpu ]] || free "$gpu" || { echo "GPU $gpu is in use" >&2; exit 1; }
    if [[ ! -x .venv/bin/python ]]; then python3.11 -m venv .venv; .venv/bin/pip install -q --no-cache-dir -r requirements.txt; fi
    CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=$gpu CUBLAS_WORKSPACE_CONFIG=:4096:8 HF_HUB_DISABLE_TELEMETRY=1 \
      EMBED_LISTEN="127.0.0.1:$PORT${BRIDGE:+,$BRIDGE:$PORT}" EMBED_LOG="$HERE/requests.jsonl" EMBED_DEVICE=$device \
      setsid nohup .venv/bin/python "$HERE/../embed/serve.py" >>server.log 2>&1 </dev/null &
    echo $! >pid
    for _ in $(seq 300); do
      if up; then echo "running on ${gpu:+GPU $gpu, }$device, port $PORT"; exit 0; fi
      running || { echo "it ended, see embed/server.log" >&2; exit 1; }
      sleep 1
    done
    echo "it does not answer, see embed/server.log" >&2; exit 1 ;;
  stop) if running; then kill "$(<pid)"; fi; rm -f pid ;;
  status) if up; then echo "running"; else echo "not running"; exit 1; fi ;;
  *) echo "usage: server.sh start [GPU | cpu] | stop | status" >&2; exit 2 ;;
esac
