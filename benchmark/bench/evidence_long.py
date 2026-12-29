"""Was it on the screen, and while it was true? The evidence of the long run. evidence.py belongs to the gate and is frozen; this program uses its
parts and adds time.

  BENCH_STREAM=runs/<take> BENCH_SCENARIO=<folder of questions_v2.json> python -m bench.evidence_long runs/<take>/world
  BENCH_STREAM=runs/<take> python -m bench.evidence_long text      only reads the text on every picture into ocr.jsonl; the filling of the questions needs it

What is different from the gate:
- A frame proves a fact only between its "from" and "to": the start, the end, the name of an arrival or "form:<name>" in events.jsonl. A fact whose
  arrival never came is on no frame. A name in "to" that never came means until the end.
- "stays": true is for facts in mails and files that nobody replaces: an old mail still shows the earlier value after the change. For them "to" does not count.
- A fact of the run may have "minutes": [a, b]. Then only frames in that stretch of the take count.
- A text rule whose only pattern is empty means that the window title is the proof.
- A question that nobody can answer is void if its fact was on any frame at any time.
What a person says after looking counts more than the rules, as at the gate, but only for frames in that time.

Writes the same files as evidence.py. In evidence.json each fact also has "between", the first and the last moment that count.
"""
from __future__ import annotations

import json, re, sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from . import evidence as gate
from .paths import QUESTIONS, ROOT, STREAM
from .realtime import freeze, ticks, when
from .scorer import normalise


def moments(events: list[dict]) -> dict[str, float]:
    """name -> the minute at which it happened first"""
    out = {"start": 0.0}
    for e in events:
        if e.get("event") in ("arrival", "form") and e.get("id"):
            out.setdefault(("form:" if e["event"] == "form" else "") + e["id"], float(e["minute"]))
    return out


def window(fact: dict, at: dict[str, float]) -> tuple[float, float] | None:
    """The minutes in which a frame proves the fact, or None if it never came."""
    begin = at.get(fact.get("from") or "start"); end = float("inf") if fact.get("stays") else at.get(fact.get("to") or "end", float("inf")); a, b = fact.get("minutes") or (0.0, float("inf"))
    return None if begin is None or max(begin, a) > min(end, b) else (max(begin, a), min(end, b))


def minute(row: dict, began: float) -> float:
    return row["minute"] if row.get("minute") is not None else (when(row) - began) / 60


def look(facts: list[dict], rows: list[dict], text: dict[str, str], on_frame, said: dict, at: dict[str, float]) -> dict[str, dict]:
    """As evidence.look(), but only in the window of each fact. "ever": on a frame at any time."""
    first: dict[tuple, dict] = {}; stood: dict[tuple, list[tuple[dict, float]]] = defaultdict(list); began = when(rows[0]); t0 = datetime.fromisoformat(rows[0]["t"].replace("Z", "+00:00")) - timedelta(minutes=minute(rows[0], began))
    for r, s in gate.stretches(rows):
        first.setdefault((r["sha256"], r["title"]), r); stood[r["sha256"], r["title"]].append((r, s))
    iso = lambda m: (t0 + timedelta(minutes=m)).isoformat(timespec="milliseconds").replace("+00:00", "Z"); last = minute(rows[-1], began); by_frame: dict[str, list[tuple[dict, float]]] = defaultdict(list); out = {}; verdicts = [[None if x is None else bool(x) for x in v] for v in gate.on_all(facts, list(first.values()), text, on_frame)]      # the colour rules give the truth values of numpy
    for v in stood.values():
        for r, s in v:
            by_frame[r["frame"]].append((r, s))
    for i, f in enumerate(facts):
        w = window(f, at); inside = lambda r: w is not None and w[0] <= minute(r, began) <= w[1]; found = {k: v[i] for k, v in zip(first, verdicts)}; of = lambda want: [(r, s) for k in first if found[k] is want for r, s in stood[k] if inside(r)]
        yes, open_ = of(True), of(None); how = f["find"]["how"]; answer = said.get(f["id"]); ever = any(v is True for v in found.values())
        if w is None:
            how = "it had not come"
        elif how == "text" and not yes and not open_ and any(f["find"].get("all", [])):
            parts = {k: sum(bool(re.search(p, normalise(text[k[0]]))) for p in f["find"]["all"]) for k in first}; most = max(parts.values(), default=0); open_ = [(r, s) for k in first if most and parts[k] == most for r, s in stood[k] if inside(r)][:50]; how = "not found; the frames have most of the text" if open_ else how
        if answer:
            named = [(r, s) for x in answer.get("frames") or [] for r, s in by_frame.get(x, [])]; mine = [x for x in named if inside(x[0])] if named else yes; ever = ever or bool(answer["seen"]); how = "not seen by eye" if not answer["seen"] else "confirmed by eye" if mine else "seen by eye, but not while it was true"; yes, open_ = (mine if answer["seen"] else []), []
        times = sorted(r["t"] for r, _ in yes); out[f["id"]] = {"how": how, "frames": list(dict.fromkeys(r["frame"] for r, _ in yes)), "to_look_at": list(dict.fromkeys(r["frame"] for r, _ in open_)), "seconds": round(sum(s for _, s in yes), 1), "first": times[0] if times else None, "last": times[-1] if times else None, "ever": ever, "between": None if w is None else [iso(w[0]), iso(min(w[1], last))]}
    return out


def judge(questions: dict[str, dict], facts: dict[str, dict]) -> dict[str, dict]:
    never = {i: q for i, q in questions.items() if q["kind"] == "no_answer"}; out = gate.judge({i: q for i, q in questions.items() if i not in never}, facts) | gate.judge(never, {i: {**x, "frames": x["frames"] or (["at another time"] if x["ever"] else [])} for i, x in facts.items()})
    for i, v in out.items():
        late = [f for f in questions[i].get("fact_ids") or [] if f in facts and facts[f]["between"] is None]
        if not v["valid"] and late and i not in never:
            v["why"] += "; had not come: " + ", ".join(late)
    return {i: out[i] for i in questions}


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    rows = ticks(); text = gate.texts(rows)
    if sys.argv[1] == "text":
        print(f"{len(text)} different pictures have their text in {STREAM / 'ocr.jsonl'}"); return
    sys.path.insert(0, str(ROOT)); from loop.world.find import on_frame
    world = Path(sys.argv[1]); lines = lambda f: [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()]; file = QUESTIONS / "questions_v2.json"; spec = json.loads(file.read_text(encoding="utf-8")); questions = {q["id"]: q for q in spec["questions"]}; of_the_run = spec.get("facts_of_the_run", [])
    placed = json.loads((world / "facts.json").read_text(encoding="utf-8"))["facts"]; facts = placed + of_the_run; at = moments(lines(STREAM / "events.jsonl")); of = defaultdict(list)
    for b in lines(STREAM / "batches/day_1.jsonl"):
        for f in b["frames"]:
            of[f["frame"]].append(b["id"])
    watcher = json.loads((STREAM / "batches/watcher.json").read_text()); eye = STREAM / "by_eye"; answers = eye / "answers.json"; said = json.loads(answers.read_text(encoding="utf-8")) if answers.exists() else {}; found = look(facts, rows, text, on_frame, said, at)
    for x in found.values():
        x["kept"] = [f for f in x["frames"] if f in of]; x["batches"] = list(dict.fromkeys(b for f in x["kept"] for b in of[f])); x["watcher"] = any(f in watcher["frames"] for f in x["frames"])
    given = gate.task(world); told = [f["id"] for f in facts if any(f["find"].get("all", [])) and gate.stands_in(given, f, on_frame)]; asked = {i: ids for i in told if (ids := [q["id"] for q in questions.values() if i in (q.get("fact_ids") or [])])}
    verdict = judge(questions, found); void = {k: v["why"] for k, v in verdict.items() if not v["valid"]}; some = lambda test: [f["id"] for f in placed if test(found[f["id"]])]
    counts = {"placed": len(placed), "had_come": len(some(lambda x: x["between"])), "on_screen": len(some(lambda x: x["frames"])), "on_kept_frames": len(some(lambda x: x["kept"])), "missed_between_two_looks": some(lambda x: x["frames"] and not x["kept"]), "only_at_another_time": some(lambda x: x["ever"] and not x["frames"]), "only_the_eye_can_tell": some(lambda x: x["to_look_at"] and x["how"] == "eye"),
              "not_found_but_a_part_of_the_text_was": some(lambda x: x["to_look_at"] and x["how"] != "eye"), "the_released_watcher_would_have": len(some(lambda x: x["watcher"])), "lost_by_the_released_watcher": some(lambda x: x["kept"] and not x["watcher"])}
    (STREAM / "evidence.json").write_text(json.dumps({"counts": counts, "told_in_the_task": asked, "questions": verdict, "facts": {k: {**x, "frames": len(x["frames"]), "to_look_at": len(x["to_look_at"]), "kept": len(x["kept"]), "example": next(iter(x["kept"] or x["frames"]), None)} for k, x in found.items()}}, indent=1, ensure_ascii=False))
    (file.parent / "void.json").write_text(json.dumps(void, indent=1, ensure_ascii=False)); (file.parent / "task.txt").write_text(given + "\n", encoding="utf-8")
    (file.parent / "captured_v2.json").write_text(json.dumps({"questions": {q["id"]: {f["id"]: {"in_batch": q["id"] not in void} for f in q["facts"]} for q in questions.values()}, "frames": {i: found[i]["kept"] for i in sorted({i for q in questions.values() for i in q.get("fact_ids") or [] if i in found})}}, indent=1))
    eye.mkdir(exist_ok=True); (eye / "list.json").write_text(json.dumps({"how": gate.__doc__.split("\n\n")[2], "facts": gate.to_look_at(facts, found, questions, rows, list(of))}, indent=1, ensure_ascii=False)); freeze()
    print(json.dumps({k: v if isinstance(v, int) else f"{len(v)}: {', '.join(v[:12])}" for k, v in counts.items()}, indent=1)); print(f"{len(questions) - len(void)} of {len(questions)} questions are valid", *(f"void {k}: {w}" for k, w in void.items()), sep="\n")
    for i, ids in asked.items():
        print(f"LOOK AT fact {i}, needed for {', '.join(ids)}: it stands in the task, which every condition gets, so nobody needs a memory for it")


if __name__ == "__main__":
    main()
