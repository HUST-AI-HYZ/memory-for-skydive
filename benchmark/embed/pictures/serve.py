"""Qwen/Qwen3-VL-Embedding-2B behind two HTTP calls, for the picture search: a picture or a question becomes a vector.

It runs the makers' own class, Qwen3VLEmbedder from github.com/QwenLM/Qwen3-VL-Embedding at the commit in install.sh, with its defaults: pictures up
to 1,843,200 pixels are not made smaller, and they get no instruction of ours. A question gets the instruction of their retrieval example. One input
at a time, so that a vector does not depend on what else is in the queue. Nothing is kept here; the index is on the side of the caller.

  POST /vectors {"pictures": [base64 of a file, ...]} or {"questions": ["...", ...]}  ->  {"vectors": [base64 of float32, ...], "seconds": ...}
  GET  /about   ->  model, revision, code, instruction, card

Settings (environment): PICTURES_LISTEN (default 127.0.0.1:18421), PICTURES_LOG.
"""
import base64, io, json, os, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE / ".cache/code/src/models"))
import torch                                                                    # noqa: E402
from huggingface_hub import snapshot_download                                   # noqa: E402
from PIL import Image                                                           # noqa: E402
from qwen3_vl_embedding import Qwen3VLEmbedder                                  # noqa: E402

MODEL, REVISION = "Qwen/Qwen3-VL-Embedding-2B", "9f2f7e710d6d81056aa5c0a4f04764fec6bb7bda"
ASK = "Retrieve images or text relevant to the user's query."                   # README of the repository, "Quick Start"
torch.manual_seed(0); embedder = Qwen3VLEmbedder(snapshot_download(MODEL, revision=REVISION)); one = Lock(); log = open(os.environ.get("PICTURES_LOG", "/dev/null"), "a", buffering=1)
ABOUT = {"model": MODEL, "revision": REVISION, "code": (HERE / ".cache/code/COMMIT").read_text().strip(), "instruction_for_questions": ASK, "card": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu", "dtype": str(next(embedder.model.parameters()).dtype), "torch": torch.__version__}


def vectors(items: list[dict]) -> list[str]:
    out = []
    for x in items:
        with one:
            v = embedder.process([x])[0].float().cpu()
        out.append(base64.b64encode(v.numpy().astype("<f4").tobytes()).decode())
    return out


def items(body: dict) -> list[dict]:
    return [{"image": Image.open(io.BytesIO(base64.b64decode(p))).convert("RGB")} for p in body.get("pictures", [])] + [{"text": q, "instruction": ASK} for q in body.get("questions", [])] + body.get("raw", [])


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def say(self, code: int, what: dict) -> None:
        data = json.dumps(what).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_GET(self):  # noqa: N802
        self.say(200, ABOUT)

    def do_POST(self):  # noqa: N802
        t = time.time(); body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        try:
            got = items(body); out = vectors(got); took = round(time.time() - t, 3); log.write(json.dumps({"at": round(t, 3), "pictures": len(body.get("pictures", [])), "questions": len(body.get("questions", [])), "seconds": took}) + "\n"); self.say(200, {"vectors": out, "seconds": took})
        except Exception as e:  # noqa: BLE001 - the caller has to hear of it
            self.say(500, {"error": f"{type(e).__name__}: {e}"[:300]})

    def log_message(self, *_): ...


if __name__ == "__main__":
    host, port = os.environ.get("PICTURES_LISTEN", "127.0.0.1:18421").rsplit(":", 1); print(json.dumps(ABOUT), flush=True); ThreadingHTTPServer((host, int(port)), Handler).serve_forever()
