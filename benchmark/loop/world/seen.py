"""Which of the placed facts are on the pictures of a walk (walk.py), and how many actions and minutes each job took.
usage: python -m loop.world.seen <walk folder> <world folder>      (needs ocr.jsonl next to the pictures: walk.sh makes it)"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path

from .find import on_frame


def main(walk: Path, world: Path) -> dict:
    rows = [json.loads(x) for x in (walk / "ticks.jsonl").read_text().splitlines()]; text = {r["sha256"]: r["text"] for r in map(json.loads, (walk / "ocr.jsonl").read_text().splitlines())}; F = json.loads((world / "facts.json").read_text())["facts"]; first: dict[str, dict] = {}
    for f in F:
        r = next((r for r in rows if on_frame(f, walk / r["frame"], text[r["sha256"]], r["title"])), None)
        if r: first[f["id"]] = {"frame": r["frame"], "minute": r["minute"], "job": r["job"]}
    steps = [json.loads(x) for x in (walk / "steps.jsonl").read_text().splitlines()]; jobs: dict = defaultdict(lambda: [0, 0.0, 0.0]); before = 0.0          # a pause of more than 15 seconds is waiting for a mail, not work
    for s in steps: jobs[s["job"]][0] += 1; jobs[s["job"]][2 if s["minute"] - before > 0.25 else 1] += s["minute"] - before; before = s["minute"]
    kinds = Counter(f["kind"] for f in F); seen = Counter(f["kind"] for f in F if f["id"] in first)
    return {"placed": len(F), "seen": len(first), "by_kind": {k: f"{seen[k]} of {n}" for k, n in kinds.items()}, "not_seen": {k: [f["id"] for f in F if f["kind"] == k and f["id"] not in first] for k in kinds}, "jobs": {k: {"actions": a, "minutes": round(m, 1), "waited": round(w, 1)} for k, (a, m, w) in jobs.items()}, "actions": len(steps), "pictures": len(rows), "first": first}


if __name__ == "__main__":
    r = main(Path(sys.argv[1]), Path(sys.argv[2])); (Path(sys.argv[1]) / "seen.json").write_text(json.dumps(r, indent=1)); print(json.dumps({k: x for k, x in r.items() if k != "first"}, indent=1))
