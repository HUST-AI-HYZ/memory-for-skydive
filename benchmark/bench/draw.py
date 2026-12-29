"""Which questions are asked if not all of them are: those for "everything read" and the 60 for the check with 8,000 tokens.

  python -m bench.draw <questions_v2.json> [<void.json>]      prints how many of each kind, and writes nothing

Fixed on 2026-12-23, before the questions of the long run were written: every kind gives the share that it has among all questions (largest
remainders), and within a kind the questions stand in the order of sha256("20261224:<use>:<id>"). Who comes first is asked. If a question is
void in the end, the next one of its kind takes its place, so the draw needs nobody to choose again.

Questions that belong together as a thread (part 2: a case, its twin, the rule) are drawn together or not at all, because a pair counts only whole; so
the number can be off by one or two. Threads of which a question is missing, and spares, are not drawn. Added on 2026-12-23, before any take of the long run.

"Everything read" is asked every pair, case and twin, and 11 questions of recall drawn as above: 51 if all twenty threads are there. It has to show for each
ability whether the answer needs more than finding the place, and five threads would not. Decided on the same day. Without threads it is 30, as before.
"""
from __future__ import annotations

import hashlib, json, sys
from collections import Counter, defaultdict
from pathlib import Path

from . import pairs

SEED = 20261224
USES = {"everything": 30, "check": 60}
RECALL = 11                                                # questions of recall for "everything read", next to all pairs


def shares(kinds: dict[str, int], n: int) -> dict[str, int]:
    """n places over the kinds, in proportion; what is left goes to the largest remainders, ties in the order of the names."""
    all_ = sum(kinds.values()); n = min(n, all_); exact = {k: n * v / all_ for k, v in kinds.items()}; out = {k: int(x) for k, x in exact.items()}
    for k in sorted(kinds, key=lambda k: (out[k] - exact[k], k))[: n - sum(out.values())]:
        out[k] += 1
    return out


def drawn(questions: dict[str, dict], use: str, n: int | None = None) -> list[str]:
    """The ids, in the order of the question file."""
    by: dict[str, list[str]] = defaultdict(list); members: dict[str, list[str]] = defaultdict(list)
    for i, q in questions.items():
        if q.get("role") in ("case", "twin", "rule"):
            members[q["thread"]].append(i)
    whole = {t: ids for t, ids in members.items() if {"case", "twin"} <= {questions[i]["role"] for i in ids}}; inside = {i for ids in members.values() for i in ids}
    for i, q in questions.items():
        if i not in inside and not q.get("spare"):
            by[q["kind"]].append(i)
    threads: dict[str, list[str]] = defaultdict(list)
    for t, ids in whole.items():
        if not questions[ids[0]].get("spare"):
            threads[questions[ids[0]]["kind"]].append(t)
    if threads and use == "everything":
        part1 = {k: v for k, v in by.items() if not any(questions[i].get("role") for i in v)}; places = shares({k: len(v) for k, v in part1.items()}, RECALL)
        chosen = {i for k, ids in part1.items() for i in sorted(ids, key=lambda i: hashlib.sha256(f"{SEED}:{use}:{i}".encode()).hexdigest())[: places[k]]} | {i for ts in threads.values() for t in ts for i in whole[t] if questions[i]["role"] != "rule"}
        if n is not None and len(chosen) > n:
            raise ValueError(f"everything read would be asked {len(chosen)} questions, and only {n} are allowed")
        return [i for i in questions if i in chosen]
    if threads:
        sizes = {k: sum(len(whole[t]) for t in ts) for k, ts in threads.items()}; first = lambda use_, xs: sorted(xs, key=lambda x: hashlib.sha256(f"{SEED}:{use_}:{x}".encode()).hexdigest())
        places = shares({**{k: len(v) for k, v in by.items()}, **sizes}, USES[use] if n is None else n); chosen = {i for k, ids in by.items() for i in first(use, ids)[: places[k]]}
        chosen |= {i for k, ts in threads.items() for t in first(use, ts)[: round(places[k] * len(ts) / sizes[k])] for i in whole[t]}; return [i for i in questions if i in chosen]
    places = shares({k: len(v) for k, v in by.items()}, USES[use] if n is None else n); chosen = {i for k, ids in by.items() for i in sorted(ids, key=lambda i: hashlib.sha256(f"{SEED}:{use}:{i}".encode()).hexdigest())[: places[k]]}; return [i for i in questions if i in chosen]


def main() -> None:
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    q = pairs.marked(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))); void = json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) == 3 else {}; q = {i: x for i, x in q.items() if i not in void}
    for use in USES:
        ids = drawn(q, use); print(f"{use}: {len(ids)} of {len(q)}", dict(Counter(q[i]["kind"] for i in ids)), "sha256 of the list", hashlib.sha256("\n".join(ids).encode()).hexdigest()[:12])


if __name__ == "__main__":
    main()
