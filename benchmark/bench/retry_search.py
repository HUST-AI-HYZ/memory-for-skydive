"""Searches that failed because of us (time limits at the shared embedding server) are asked again, before any answer is made:   python -m bench.retry_search <run folder with ask/ and <row>/r1> [round]
A search failed if it says so ("error", "partial") or gave back nothing. The rows still stand as they were written. The original contexts stay as first-contexts.jsonl. The same rule for every system."""
import json, os, sys, time
from pathlib import Path
R = Path(sys.argv[1]).resolve(); name = sys.argv[2] if len(sys.argv) > 2 else "1-questions"; read = lambda f: [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
bad = lambda x: bool(x.get("error") or x.get("partial") or not x["tokens"])
places = [p.parent for p in sorted(R.glob("*/r1/state.json")) if (p.parent / "asked" / name / "state.json").exists() and "makers_limit" not in str(p)]
left = {p: [x["id"] for x in read(p / "asked" / name / "contexts.jsonl") if bad(x)] for p in places}; left = {p: v for p, v in left.items() if v}
for turn in range(1, 6):
    if not left: break
    ids = sorted({i for v in left.values() for i in v}); print(time.strftime("%T"), "turn", turn, {p.parent.name: v for p, v in left.items()}, flush=True)
    said = json.loads((R / "ask" / f"{name}.json").read_text()); new = f"2-again{turn}"
    while any((p.resolve().parents[1] / "ask" / f"{new}.json").exists() for p in left): new += "x"
    for desk in {p.resolve().parents[1] / "ask" for p in left}:                  # a row that was written anew stands in a run of its own and is linked here
        tmp = desk / f".{new}"; tmp.write_text(json.dumps({**said, "questions": [q for q in said["questions"] if q["id"] in ids]}), encoding="utf-8"); os.replace(tmp, desk / f"{new}.json")
    for p in left:
        end = time.time() + 5400
        while not (p / "asked" / new / "state.json").exists():
            if time.time() > end: sys.exit(f"{p}: no answer to {new}")
            time.sleep(3)
        for kind in ("contexts", "returned"):
            f = p / "asked" / name / f"{kind}.jsonl"
            if not f.exists(): continue
            got = {x["id"]: x for x in read(p / "asked" / new / f"{kind}.jsonl")}; old = read(f); first = f.with_name(f"first-{kind}.jsonl"); first.exists() or first.write_bytes(f.read_bytes())
            good = {i for i in left[p] if i in got} if kind == "returned" else {i for i in left[p] if i in got and not bad(got[i])}
            t = f.with_name(f".{f.name}"); t.write_text("".join(json.dumps(({**got[x["id"]], "asked_again": new} if x["id"] in good else x), ensure_ascii=False) + "\n" for x in old), encoding="utf-8"); os.replace(t, f)
        s = p / "asked" / name / "state.json"; j = json.loads(s.read_text()); j.setdefault("failed_first", j.get("failed")); j["failed"] = sum(bad(x) for x in read(p / "asked" / name / "contexts.jsonl")); j["asked_again"] = j.get("asked_again", []) + [new]; s.write_text(json.dumps(j, indent=1))
    # empty three times without any complaint: then it has found nothing, and that is its own result
    left = {p: [x["id"] for x in read(p / "asked" / name / "contexts.jsonl") if bad(x) and (turn < 2 or x.get("error") or x.get("partial"))] for p in left}; left = {p: v for p, v in left.items() if v}
if left: sys.exit(f"still failing: { {str(p.parent.name): v for p, v in left.items()} }")
print(time.strftime("%T"), R.name, "every search gave something back:", ", ".join(p.parent.name for p in places))
