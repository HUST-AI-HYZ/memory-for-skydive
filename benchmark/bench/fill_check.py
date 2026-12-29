"""Applies the check of the filled answers to a take, before anybody has answered.

  BENCH_STREAM=runs/<take> BENCH_SCENARIO=<folder of questions_v2.json> python -m bench.fill_check runs/<run>

The questions on what the agent did are filled by a program from the logs. A session that has connected no memory system derives the
same answers on its own from the record and writes <take>/fill_check.json:
  {"by": "...", "checked": ["T01", ...], "void": {"T10": "reason"}, "corrected": {"T05": {"why": "reason", "fields": {"answer": "..."}}}}
A void question is void for everybody. A corrected one gets the fields as they follow from the record; the file as it was filled stays
beside it as questions_as_filled.json. The reasons are published, so they name no answer.

Runs after bench.evidence, which writes void.json anew each time. Refuses if the run already has an answer: nobody may change a
question after seeing what it does. What was checked and changed goes into questions/checked.json, and without that file the scoring
does not go on.
"""
from __future__ import annotations

import hashlib, json, sys
from pathlib import Path

from .paths import QUESTIONS, STREAM
from .realtime import freeze

FIELDS = {"answer", "note", "wrong_note", "required", "facts", "fact_ids", "rule_in_words", "wrong", "before", "now", "items", "values", "expected_pairs", "order", "made_up", "absent"}


def apply(run: Path) -> dict:
    answered = [str(f) for f in run.glob("*/r*/*answers*.jsonl*") if f.stat().st_size]
    if answered:
        raise SystemExit(f"there are answers already ({answered[0]}), so no question may be changed")
    check = json.loads((STREAM / "fill_check.json").read_text(encoding="utf-8")); file = QUESTIONS / "questions_v2.json"; before = QUESTIONS / "questions_as_filled.json"; mark = QUESTIONS / "checked.json"; read = lambda f: json.loads(f.read_text(encoding="utf-8")); spec = read(before if before.exists() else file); by = {q["id"]: q for q in spec["questions"]}; void, right = check.get("void") or {}, check.get("corrected") or {}
    wrong = sorted({*check.get("checked", []), *void, *right} - by.keys()) + sorted(i for i in right if not {*right[i]["fields"]} <= FIELDS or not right[i].get("why")) + sorted(i for i in void if not void[i]) + sorted(void.keys() & right.keys()); open_ = sorted(i for i, q in by.items() if q["kind"] == "time" and i not in {*check.get("checked", []), *void, *right})
    if wrong or open_:
        raise SystemExit(f"fill_check.json is not complete: {', '.join(wrong) or 'nothing wrong'}; not checked: {', '.join(open_) or 'none'}")
    if right:
        if not before.exists():
            before.write_text(file.read_text(encoding="utf-8"), encoding="utf-8")
        for i, r in right.items():
            by[i].update(r["fields"])
        file.write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
    out = read(QUESTIONS / "void.json"); evidence = read(STREAM / "evidence.json")
    for i, why in void.items():
        out[i] = why = "the check of the filled answers: " + why; evidence["questions"][i] = {"valid": False, "why": why}
    (QUESTIONS / "void.json").write_text(json.dumps(out, indent=1, ensure_ascii=False)); (STREAM / "evidence.json").write_text(json.dumps(evidence, indent=1, ensure_ascii=False)); freeze()
    done = {"by": check["by"], "checked": sorted({*check.get("checked", []), *void, *right}), "void": void, "corrected": {i: r["why"] for i, r in right.items()}, "questions_sha256": hashlib.sha256(file.read_bytes()).hexdigest()}; mark.write_text(json.dumps(done, indent=1, ensure_ascii=False)); return {**done, "valid": len(by) - len(out)}


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    d = apply(Path(sys.argv[1])); print(f"{len(d['checked'])} questions checked by {d['by']}: {len(d['void'])} void, {len(d['corrected'])} corrected; {d['valid']} questions are valid", *(f"{i}: {w}" for i, w in {**d["void"], **d["corrected"]}.items()), sep="\n")


if __name__ == "__main__":
    main()
