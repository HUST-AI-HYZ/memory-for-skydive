"""The index of the picture search behind a few HTTP calls; bench/systems/frame_search.py starts it. See systems/IMAGES.md.

It gets the kept frames of each batch and has each made into a vector by Qwen3-VL-Embedding-2B (embed/pictures/serve.py, at SYS_PICTURES); no
language model takes part. A question gives back every frame, best first, by the cosine of the vectors. Which of them are nearly the same picture as a
better one is said by a published rule for "the screen has not changed" (see same()). With SYS_SAME=plain nothing is said about that."""
import base64, json, os, sys, time, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import numpy as np
from PIL import Image

STORE = Path(os.environ["SYS_STORE"]); PICTURES = os.environ["SYS_PICTURES"]; PLAIN = os.environ.get("SYS_SAME") == "plain"
ENOUGH = 12                                                         # different pictures; the reader gets 3, or 6 in the check with 8,000 tokens
WAIT = (1, 2, 5, 10, 20, 30)                                        # seconds between tries if the way to the model is interrupted; that is our fault and must not look like a loss
STORE.mkdir(parents=True, exist_ok=True); FRAMES: list[dict] = []; VECTORS: list[np.ndarray] = []


def vectors(**what) -> list[np.ndarray]:
    for wait in (*WAIT, None):
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(PICTURES + "/vectors", json.dumps(what).encode(), {"Content-Type": "application/json"}), timeout=120) as r:
                return [np.frombuffer(base64.b64decode(v), "<f4") for v in json.loads(r.read())["vectors"]]
        except OSError as e:
            if wait is None or getattr(e, "code", 0) == 500:
                raise RuntimeError(f"no vectors from {PICTURES}: {e}") from e
            print(f"no answer from {PICTURES}, again in {wait} s: {e}", flush=True); time.sleep(wait)
    raise AssertionError


def add(frames: list[dict]) -> dict:
    for f in frames:
        v = vectors(pictures=[base64.b64encode(Path(f["path"]).read_bytes()).decode()])[0]; FRAMES.append(f); VECTORS.append(v)
    np.save(STORE / "vectors.npy", np.array(VECTORS)); (STORE / "frames.jsonl").write_text("".join(json.dumps({k: f[k] for k in ("n", "t")}) + "\n" for f in FRAMES)); return {}


# ---- "the screen has not changed": the rule and its numbers from streamembed/gate.py, StreamEmbed 0.3.4, Apache-2.0, (c) its authors.
# A block of 32 x 32 has changed if a value differs by more than 32 of 255. Two pictures are the same if at most 10% of the blocks that matter differ. A flat
# area, such as an empty page, counts once for each 3 x 3 tile and not with all its blocks.
BLOCK, TAU, DIFF, FRACTION, TILE = 32, 8, 32, 0.1, 3


def blocks(img: Image.Image) -> np.ndarray:
    a = np.asarray(img.convert("RGB")); h, w = a.shape[0] // BLOCK, a.shape[1] // BLOCK; return a[: h * BLOCK, : w * BLOCK].reshape(h, BLOCK, w, BLOCK, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, -1)


def differs(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return (np.maximum(a, b) - np.minimum(a, b)).max(-1)


def kept(b: np.ndarray) -> np.ndarray:
    """The blocks that matter: all that are not flat, and one for each flat area and tile that would otherwise have none."""
    h, w = b.shape[:2]; left, up = np.zeros((h, w), bool), np.zeros((h, w), bool); left[:, 1:] = differs(b[:, 1:], b[:, :-1]) <= TAU; up[1:] = differs(b[1:], b[:-1]) <= TAU; keep = ~(left | up); area = np.arange(h * w).reshape(h, w)
    while True:                                                     # flat blocks that touch get one number
        old = area.copy(); m = np.minimum(area[:, 1:], area[:, :-1]); area[:, 1:] = np.where(left[:, 1:], m, area[:, 1:]); area[:, :-1] = np.where(left[:, 1:], np.minimum(area[:, :-1], m), area[:, :-1])
        m = np.minimum(area[1:], area[:-1]); area[1:] = np.where(up[1:], m, area[1:]); area[:-1] = np.where(up[1:], np.minimum(area[:-1], m), area[:-1])
        if np.array_equal(area, old):
            break
    seen = {(area[y, x], y // TILE, x // TILE) for y, x in zip(*np.nonzero(keep))}
    for y in range(h):
        for x in range(w):
            if not keep[y, x] and (k := (area[y, x], y // TILE, x // TILE)) not in seen:
                seen.add(k); keep[y, x] = True
    return keep


def same(a: np.ndarray, b: np.ndarray) -> bool:
    return a.shape == b.shape and float((differs(a, b) > DIFF)[kept(a)].mean()) <= FRACTION


def search(question: str) -> dict:
    q = vectors(questions=[question])[0]; score = np.array(VECTORS) @ q if VECTORS else np.zeros(0); chosen: list[np.ndarray] = []; out = []
    for i in sorted(range(len(FRAMES)), key=lambda i: (-score[i], FRAMES[i]["n"])):
        if len(chosen) == ENOUGH or PLAIN and len(out) == ENOUGH:
            break
        row = {"n": FRAMES[i]["n"], "score": round(float(score[i]), 5), "repeats": False}; out.append(row)
        if not PLAIN:
            b = blocks(Image.open(FRAMES[i]["path"])); row["repeats"] = any(same(b, c) for c in chosen)
            if not row["repeats"]:
                chosen.append(b)
    return {"results": out, "frames": len(FRAMES)}


def everything() -> dict:
    return {"records": [], "frames": len(FRAMES), "index_bytes": sum(f.stat().st_size for f in STORE.glob("*") if f.name in ("vectors.npy", "frames.jsonl")), "picture_bytes": sum(Path(f["path"]).stat().st_size for f in FRAMES)}


class Handler(BaseHTTPRequestHandler):
    def answer(self, work) -> None:
        try:
            code, out = 200, work()
        except Exception as e:  # noqa: BLE001 - the runner has to hear of it
            import traceback; traceback.print_exc(); code, out = 500, {"error": f"{type(e).__name__}: {e}"}
        data = json.dumps(out).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_GET(self):  # noqa: N802
        self.answer(everything)

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
        self.answer({"/add": lambda: add(body["frames"]), "/search": lambda: search(body["question"]), "/drain": lambda: {}}[self.path])

    def log_message(self, *_): ...


if __name__ == "__main__":
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(PICTURES + "/about", timeout=30) as r:      # not there: better now than at the first picture
        about = r.read().decode(); print(about, flush=True); (STORE / "model.json").write_text(about)
    HTTPServer(("127.0.0.1", int(os.environ["SYS_PORT"])), Handler).serve_forever(); sys.exit()
