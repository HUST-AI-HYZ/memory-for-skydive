#!/usr/bin/env python3
"""Read the text of every distinct frame with Tesseract (local, no model call). Runs in the recorder image.
Usage: ocr.py <stream dir> [processes]     writes <stream dir>/ocr.jsonl: one line per distinct image, {"sha256", "text"}"""
import io, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

S = Path(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 12
ENV = {**os.environ, "OMP_THREAD_LIMIT": "1"}


def png(g: np.ndarray) -> bytes:
    im = Image.fromarray(g); out = io.BytesIO(); im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(out, "PNG", compress_level=1); return out.getvalue()


def split(path: Path) -> list[tuple[str, bytes]]:
    """The picture at twice its size, in gray. A dark window such as a terminal is cut out, turned to dark on light and
    read line by line; the rest is read with page segmentation."""
    g = np.asarray(Image.open(path).convert("L")).copy(); h, w = g.shape; b = 8; top = 32
    g[:top] = 255                                         # the panel with the clock and the list of windows; both are recorded separately
    dark = np.median(g[: h // b * b, : w // b * b].reshape(h // b, b, w // b, b).swapaxes(1, 2).reshape(h // b, w // b, -1), axis=2) < 60
    dark[: top // b] = False; ys = np.where(dark.mean(axis=1) > 0.25)[0]
    if len(ys) > 20:
        xs = np.where(dark[ys[0] : ys[-1] + 1].mean(axis=0) > 0.6)[0]
        if len(xs) > 30:
            y0, y1, x0, x1 = ys[0] * b, (ys[-1] + 1) * b, max(0, xs[0] * b - 6), min(w, (xs[-1] + 1) * b + 6)
            term = 255 - g[y0:y1, x0:x1]; g[y0:y1, x0:x1] = 255
            return [("3", png(g)), ("6", png(term))]
    return [("3", png(g))]


def read(job: tuple[str, str]) -> dict:
    sha, name = job; text = []
    for mode, picture in split(S / "frames" / name):
        r = subprocess.run(["tesseract", "-", "-", "-l", "eng", "--psm", mode, "-c", "preserve_interword_spaces=1"], input=picture, capture_output=True, env=ENV)
        text += [re.sub(r" {3,}", "   ", x.rstrip()) for x in r.stdout.decode("utf-8", "replace").splitlines() if x.strip()]
    return {"sha256": sha, "text": "\n".join(text)}


jobs = {}
for f in sorted(S.glob("ticks*.jsonl")):
    for line in f.read_text().splitlines():
        r = json.loads(line); jobs.setdefault(r["sha256"], r["frame"].removeprefix("frames/"))
out = S / "ocr.jsonl"; done = {}
if out.exists():
    done = {r["sha256"]: r for r in map(json.loads, out.read_text().splitlines()) if r["sha256"] in jobs}
todo = [(s, n) for s, n in jobs.items() if s not in done]
with ThreadPoolExecutor(N) as ex:
    for i, r in enumerate(ex.map(read, todo), 1):
        done[r["sha256"]] = r
        if i % 500 == 0:
            print(i, "of", len(todo), flush=True)
out.write_text("".join(json.dumps(done[s]) + "\n" for s in jobs))
print(len(jobs), "distinct images;", subprocess.run(["tesseract", "--version"], capture_output=True, text=True).stdout.split("\n")[0])
