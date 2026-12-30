"""No memory system: the text that OCR finds on the screenshots, cut into passages and searched by words and by meaning. A reference line.

Written on 29 December 2026 and fixed before any of its answers was seen. No language model reads or writes anything before the question.
  write   the lines of a screenshot that did not stand on the one before with the same window title, in passages of about 400 characters,
          each with its time and window title; the common embedding model turns them into vectors
  search  BM25 and cosine similarity, the two ranks joined by summing 1/(60 + rank); a passage is left out if a better one has 90 % of its words"""
from __future__ import annotations

import json, math, re
from collections import Counter

import httpx, numpy as np

from ..paths import STREAM
from ._pictures import Pictures
from .base import TextSystem

SIZE, SHOWN, SAME, K = 400, 150, .9, 60
words = lambda t: re.findall(r"\w+", t.lower())


class OcrSearch(Pictures, TextSystem):
    title = "Search in the OCR text, no memory system"
    unit = "batch"
    version = "1 (29 December 2026)"

    def __init__(self, *args):
        super().__init__(*args); self.project = ""; self.kept: list[dict] = []; self.vectors: list = []; self.last: dict[str, set[str]] = {}
        self.text = {r["sha256"]: r["text"] for r in map(json.loads, (STREAM / "ocr.jsonl").open(encoding="utf-8"))}
        self.sha = {f["frame"]: f["sha256"] for l in (STREAM / "batches" / "day_1.jsonl").open(encoding="utf-8") for f in json.loads(l)["frames"]}

    async def start(self) -> None:
        s = self.settings(); self.http = httpx.AsyncClient(base_url=s["SYS_EMBED_URL"], headers={"Authorization": "Bearer " + s["SYS_EMBED_KEY"]}, timeout=600, trust_env=False); self.model = s["SYS_EMBED_MODEL"]

    async def embed(self, texts: list[str]) -> np.ndarray:
        r = await self.http.post("/embeddings", json={"model": self.model, "input": texts}); r.raise_for_status()
        v = np.array([d["embedding"] for d in sorted(r.json()["data"], key=lambda d: d["index"])], dtype=np.float32); return v / np.linalg.norm(v, axis=1, keepdims=True)

    async def take_in(self, group, batch):
        new = []
        for s in group:
            lines = [l.strip() for l in self.text[self.sha[s["frame"]]].splitlines() if l.strip()]; before = self.last.get(s["title"], set()); self.last[s["title"]] = set(lines); part = ""
            for l in [*(l for l in lines if l not in before), None]:
                if part and (l is None or len(part) + len(l) > SIZE): new.append({"time": s["t"], "text": f"{s['title']}\n{part}"}); part = ""
                if l is not None: part += ("\n" if part else "") + l
        for i in range(0, len(new), 32): self.vectors.append(await self.embed([p["text"] for p in new[i:i + 32]]))
        self.kept += new; return None

    async def records(self) -> list[str]:
        return [f"[{p['time']}] {p['text']}" for p in self.kept]

    async def search(self, question: str) -> list[dict]:
        if getattr(self, "counted", 0) != len(self.kept):
            self.bags = [Counter(words(p["text"])) for p in self.kept]; self.df = Counter(w for b in self.bags for w in b); self.length = np.array([sum(b.values()) for b in self.bags]); self.all = np.vstack(self.vectors); self.counted = len(self.kept)
        n = len(self.kept); score = np.zeros(n); mean = self.length.mean()
        for w in set(words(question)):
            if d := self.df.get(w):
                tf = np.array([b.get(w, 0) for b in self.bags]); score += math.log(1 + (n - d + .5) / (d + .5)) * tf * 2.2 / (tf + 1.2 * (.25 + .75 * self.length / mean))
        near = self.all @ (await self.embed([question]))[0]; both = np.zeros(n)
        for v in (score, near):
            order = np.argsort(-v, kind="stable"); rank = np.empty(n); rank[order] = np.arange(1, n + 1); both += np.where(v > 0, 1 / (K + rank), 0)
        out, seen = [], []
        for i in np.argsort(-both, kind="stable"):
            own = set(self.bags[i])
            if own and any(len(own & o) >= SAME * len(own) for o in seen): continue
            out.append({**self.kept[i], "score": float(both[i])}); seen.append(own)
            if len(out) == SHOWN: break
        return out

    async def stop(self) -> None:
        if getattr(self, "http", None): await self.http.aclose()

    async def versions(self):
        return {"adapter": self.version, "passages": len(self.kept)}
