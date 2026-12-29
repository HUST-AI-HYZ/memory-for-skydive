"""Which facts of the long world are on the pictures of a walk or a take, only between their beginning and their end, and how many
actions and minutes each job took.   usage: python -m loop.long.seen <walk or take> <world folder>      (needs ocr.jsonl)"""
import json, multiprocessing, sys
from collections import Counter, defaultdict
from pathlib import Path

from loop.world.find import on_frame

lines = lambda p: [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def times(take: Path) -> dict[str, float]:
    """When something came or was done, in minutes: arrivals by their name, forms as form:<name>."""
    out: dict[str, float] = {"start": 0.0, "end": 1e9}
    for e in lines(next(p for p in (take / "end-state/events.jsonl", take / "events.jsonl") if p.exists())):
        if e["event"] in ("arrival", "form"): out.setdefault(e["id"] if e["event"] == "arrival" else f"form:{e['id']}", e["minute"])
    return out


def first_seen(take: Path, facts: list[dict], until: float = 1e9) -> dict[str, dict]:
    """The first picture of each fact while it was true. A picture may show for a while what has just changed; half a minute is allowed."""
    rows = [r for r in lines(take / "ticks.jsonl") if r.get("minute") is not None and r["minute"] <= until and r.get("frame")]; text = {r["sha256"]: r["text"] for r in lines(take / "ocr.jsonl")}; at = times(take); new: list[dict] = []; known: set = set()
    for r in rows:
        k = (r["sha256"], r.get("title"))
        if k not in known or r["minute"] in at.values(): known.add(k); new.append(r)
    global WORK
    WORK = take, new, text, [(f, *(max(x, m) for x, m in zip((at.get(f["from"], 1e9),), (f.get("minutes", [0])[0],))), min(1e9 if f.get("stays") else at.get(f["to"], 1e9) + 0.5, f.get("minutes", [0, 1e9])[1])) for f in facts]
    if len(new) * len(facts) < 40000: got = map(look, range(len(facts)))
    else:
        with multiprocessing.get_context("fork").Pool(12) as pool: got = pool.map(look, range(len(facts)), chunksize=3)
    return {f["id"]: g for f, g in zip(facts, got) if g}


WORK: tuple = ()


def look(i: int) -> dict | None:
    """The first picture of one fact between its beginning and its end."""
    take, new, text, facts = WORK; f, a, b = facts[i]; r = next((r for r in new if a <= r["minute"] <= b and on_frame(f, take / r["frame"], text.get(r["sha256"], ""), r.get("title") or "")), None); return {"frame": r["frame"], "minute": r["minute"]} if r else None


def main(walk: Path, world: Path) -> dict:
    F = json.loads((world / "facts.json").read_text())["facts"]; first = first_seen(walk, F); steps = lines(walk / "steps.jsonl"); jobs: dict = defaultdict(lambda: [0, 0.0, 0.0]); before = 0.0
    for s in steps:
        if "job" in s: jobs[s["job"]][0] += 1; jobs[s["job"]][2 if s["minute"] - before > 0.25 else 1] += s["minute"] - before; before = s["minute"]
    kinds = Counter(f["kind"] for f in F); seen = Counter(f["kind"] for f in F if f["id"] in first); share = lambda m: f"{sum(x['minute'] <= m for x in first.values())} of {len(first)}"
    return {"placed": len(F), "seen": len(first), "by_kind": {k: f"{seen[k]} of {n}" for k, n in kinds.items()}, "seen_until": {m: share(m) for m in (60, 90, 120, 130, 150)}, "not_seen": {k: [f["id"] for f in F if f["kind"] == k and f["id"] not in first] for k in kinds}, "jobs": {k: {"actions": a, "minutes": round(m, 1), "waited": round(w, 1)} for k, (a, m, w) in jobs.items()}, "actions": len(steps), "first": first}


if __name__ == "__main__":
    r = main(Path(sys.argv[1]), Path(sys.argv[2])); (Path(sys.argv[1]) / "seen.json").write_text(json.dumps(r, indent=1)); print(json.dumps({k: x for k, x in r.items() if k != "first"}, indent=1))
