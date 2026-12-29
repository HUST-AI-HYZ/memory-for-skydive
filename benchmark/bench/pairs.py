"""Count part 2 (beyond recall) the same way in every scene.

A thread is a new case and its twin, whose answers are opposite. It is won only if both are right, so neither "always apply" nor "never apply" wins
one. The main figure is the share of threads won, without spares. The question about the rule itself, which tells that there is a rule, and single
questions (role "single" or "whole": complete sets, whole days) stand next to it as shares of their own and are never added to it: a single question
can be guessed at another rate than a pair. Plain recall is no part of it."""
from __future__ import annotations

from collections import defaultdict
from typing import Any


def marked(spec: dict) -> dict[str, dict]:
    """The questions of a file by id, in its order. The long run marks its spares only in the list of the threads; here each question of one says so."""
    spare = {i for t in spec.get("threads", []) if t.get("spare") for i in t["questions"]}; return {q["id"]: {**q, "spare": True} if q["id"] in spare else q for q in spec["questions"]}


def count(right: dict[str, bool], questions: dict[str, dict]) -> dict[str, Any]:
    """right: question id -> correct. {"pairs": [won, of], "rule", "single", "by_ability": {...}}; a thread with an unanswered half is not counted."""
    halves: dict[tuple[str, str], dict[str, bool]] = defaultdict(dict); by: dict[str, dict[str, list[int]]] = {}; of = lambda q: q.get("ability") or q["kind"]
    row = lambda name: by.setdefault(name, {k: [0, 0] for k in ("pairs", "case", "twin", "rule", "single")})
    for i, ok in right.items():
        q = questions[i]
        if q.get("spare") or not q.get("role") or q["kind"] == "recall":
            continue
        role = q["role"] if q["role"] in ("case", "twin", "rule") else "single"; r = row(of(q))[role]; r[0] += bool(ok); r[1] += 1
        if role in ("case", "twin"):
            halves[of(q), q["thread"]][role] = bool(ok)
    for (name, _), t in halves.items():
        if len(t) == 2:
            r = row(name)["pairs"]; r[0] += all(t.values()); r[1] += 1
    return {**{k: [sum(r[k][j] for r in by.values()) for j in (0, 1)] for k in ("pairs", "rule", "single")}, "by_ability": dict(sorted(by.items()))}


def won(right: dict[str, bool], questions: dict[str, dict]) -> dict[str, bool]:
    """thread -> whether both of its halves are right, spares too."""
    halves: dict[str, dict[str, bool]] = defaultdict(dict)
    for i, ok in right.items():
        if questions[i].get("role") in ("case", "twin"):
            halves[questions[i]["thread"]][questions[i]["role"]] = bool(ok)
    return {t: all(h.values()) for t, h in halves.items() if len(h) == 2}
