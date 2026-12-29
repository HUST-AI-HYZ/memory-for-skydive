"""Keyword search over text records: the simple baseline, done properly.

BM25 over passages. Words are matched whole and in parts (AB-12 also as "ab" and "12"), plural and verb endings are ignored,
and the stop words of the Snowball project (stopwords_en.txt) do not count in a question. Passages keep the time and window they come from. The same
screen seen again is stored once, with the time it was last and first seen, and a text that is being typed is stored in its
last form. The best passages are taken until the token cap is full; a passage that adds nothing to a better one is left out.
How they are shown is the same for all systems, see context.py.
"""
from __future__ import annotations

import math, re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from . import tokens
from .context import lay_out

PASSAGE_CHARS, OVERLAP_LINES, SAME = 1100, 2, 0.9


@dataclass
class Passage:
    text: str
    time: str                       # when it was last on the screen
    title: str = ""
    seen: list[str] = field(default_factory=list)
    words: Counter = field(default_factory=Counter)


def stem(w: str) -> str:
    if len(w) > 4 and w.isalpha():
        for end, put in (("ies", "y"), ("sses", "ss"), ("ing", ""), ("ed", ""), ("es", "e"), ("s", "")):
            if w.endswith(end) and len(w) - len(end) >= 3 and not (end == "s" and w.endswith("ss")):
                w = w[: -len(end)] + put
                break
        if len(w) > 4 and w.endswith("e"):
            w = w[:-1]
        if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "aeiouls":
            w = w[:-1]
    return w


def words(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9]+(?:[.'_/@:-][a-z0-9]+)*", text.lower()):
        parts = re.split(r"[.'_/@:-]", w)
        if len(parts) > 1:
            out.append(w)
        out += [stem(p) for p in parts if p]
    return out


STOP = {w for line in (Path(__file__).parent / "stopwords_en.txt").read_text(encoding="utf-8").splitlines() if not line.startswith("#") for w in words(line)}      # cut and stemmed like any other text


def passages(text: str) -> list[str]:
    lines = [x.rstrip() for x in text.splitlines() if x.strip()]; out, cur = [], []
    for line in lines:
        while len(line) > PASSAGE_CHARS:                    # one very long paragraph
            cut = line.rfind(" ", 0, PASSAGE_CHARS); cut = cut if cut > 200 else PASSAGE_CHARS
            cur.append(line[:cut]); line = line[cut:].lstrip()
            out.append("\n".join(cur)); cur = []
        if cur and sum(map(len, cur)) + len(line) > PASSAGE_CHARS:
            out.append("\n".join(cur)); cur = cur[-OVERLAP_LINES:]
        cur.append(line)
    if cur:
        out.append("\n".join(cur))
    return out


class Index:
    def __init__(self):
        self.items: list[Passage] = []

    def add(self, text: str, time: str, title: str = "") -> None:
        """Add one record. A passage that repeats one from the same window, or continues it (a mail being typed), takes its
        place; one that is part of what is already there only moves its time."""
        for text in passages(text):
            p = Passage(text, time, title, [time], Counter(words(text)))
            if not p.words:
                continue
            for q in reversed([q for q in self.items[-400:] if q.title == title]):
                if self._inside(q, p):
                    q.text, q.words = p.text, p.words
                elif not self._inside(p, q):
                    continue
                q.seen.append(time); q.time = time; break
            else:
                self.items.append(p)

    @staticmethod
    def _numbers(ws) -> set[str]:
        return {w for w in ws if any(c.isdigit() for c in w)}      # "$3.10" and "$3.40" are never the same passage

    @classmethod
    def _inside(cls, p: Passage, q: Passage) -> bool:
        """p adds next to nothing to q, for example the same page scrolled by a few lines."""
        have = p.words.keys(); return len(have & q.words.keys()) >= SAME * len(have) and cls._numbers(have) <= cls._numbers(q.words)

    def records(self) -> list[str]:
        return [f"[{p.time[:10]} {p.time[11:16]} UTC]\n{self.show(p)}" for p in self.items]

    @staticmethod
    def show(p: Passage) -> str:
        """The passage under its window, without the time when it was last seen: that line is the same for every system."""
        first = p.seen[0]; again = f" (first seen {first[:10]} {first[11:16]} UTC)" if first[:16] != p.time[:16] else ""
        return f"window: {p.title or 'desktop'}{again}\n{p.text}"

    @staticmethod
    def terms(question: str) -> list[str]:
        return [w for w in dict.fromkeys(words(question)) if w not in STOP]

    def rank(self, question: str) -> list[tuple[float, Passage]]:
        n = len(self.items) or 1; mean = sum(sum(p.words.values()) for p in self.items) / n or 1; df: Counter = Counter()
        for p in self.items:
            df.update(p.words.keys())
        terms = self.terms(question); out = []
        for p in self.items:
            size = sum(p.words.values()); s = 0.0; head = set(words(p.title))
            for w in terms:
                tf = p.words.get(w, 0) + (1 if w in head else 0)
                if tf:
                    s += math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5)) * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * size / mean))
            if s > 0:
                out.append((s, p))
        return sorted(out, key=lambda x: (-x[0], x[1].time))

    def choose(self, ranked: list[tuple[float, Passage]], limit: int = tokens.CAP) -> list[Passage]:
        """The best passages that fit into the cap, the best one first."""
        used, chosen = 0, []
        for s, p in ranked:
            if any(self._inside(p, q) for q in chosen):
                continue
            text = self.show(p); size = tokens.count(text) + 2
            if used + size > limit:
                if used > limit * 0.8:
                    break
                continue
            used += size; chosen.append(p)
        return chosen

    def search(self, question: str, limit: int = tokens.CAP) -> str:
        return lay_out([{"text": self.show(p), "time": p.time} for p in self.choose(self.rank(question), limit)], limit)[0]
