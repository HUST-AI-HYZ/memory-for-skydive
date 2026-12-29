"""Where on a frame does a text stand? Runs inside the image that has Tesseract, called by evidence.py: jobs as JSON on standard
input, [{"frame", "all": [pattern, ...]}, ...], and for each of them the box [left, top, right, bottom] around the words, or null."""
import io, json, os, re, subprocess, sys, unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image


def box(job: dict) -> list | None:
    im = Image.open(Path("/s/frames") / job["frame"]).convert("L"); out = io.BytesIO(); im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(out, "PNG", compress_level=1)
    r = subprocess.run(["tesseract", "-", "-", "-l", "eng", "--psm", "3", "tsv"], input=out.getvalue(), capture_output=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"})
    text = ""; at = []; last = None
    for line in r.stdout.decode("utf-8", "replace").splitlines()[1:]:
        c = line.split("\t")
        if len(c) < 12 or not c[11].strip():
            continue
        word = re.sub("[‐-―−]", "-", unicodedata.normalize("NFKC", c[11])).lower(); text += "" if last is None else " " if c[1:5] == last else "\n"; last = c[1:5]
        x, y, w, h = (int(v) // 2 for v in c[6:10]); at.append((len(text), len(text) + len(word), x, y, x + w, y + h)); text += word
    found = [b for p in job["all"] if (m := re.search(p, text)) for a, z, *b in at if a < m.end() and z > m.start()]
    return [min(b[0] for b in found), min(b[1] for b in found), max(b[2] for b in found), max(b[3] for b in found)] if found else None


if __name__ == "__main__":
    with ThreadPoolExecutor(8) as pool:
        print(json.dumps(list(pool.map(box, json.load(sys.stdin)))))
