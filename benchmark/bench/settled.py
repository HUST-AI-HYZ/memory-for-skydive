"""An answer that is word for word one of pass 1 keeps the final verdict that it has there, whether that came from a ruling or from the rules and the second opinion together. Otherwise the same sentence could be right in one table and wrong in the other.

  python -m bench.settled <run of pass 1> <new run>      after the answers of the new run, before its second opinion and its blind list

Writes them into rulings.jsonl of the new run, "by": SAME. by_hand.py leaves them off the list. Only for questions that are the same in both runs, with question, right answer and rule."""
from __future__ import annotations

import json, sys
from pathlib import Path

from . import opinion, question_set, report

SAME = "pass 1, word for word the same answer"


def verdicts(run_folder: Path) -> dict[str, tuple[str, str]]:
    """key of the answer -> (question, final verdict)"""
    run = report.load(run_folder); out: dict[str, tuple[str, str]] = {}
    for r in run.rows:
        if r["wording"] == run.qset.main:
            key = opinion.key(r["id"], r["answer"] or ""); said = "correct" if report.with_ruling(r) else "incorrect"
            if out.setdefault(key, (r["id"], said))[1] != said:
                raise SystemExit(f"{run_folder.name} has two verdicts for {key}")
    return out


def settle(first: Path, new: Path) -> dict:
    if (new / opinion.RULINGS).exists() or (new / opinion.FOLDER).exists():
        raise SystemExit(f"{new.name} has rulings or a second opinion already")
    old = verdicts(first); of = lambda folder: question_set.of(json.loads((folder / "config.json").read_text()), folder).load(); a, b = of(first), of(new); same = {i for i in a.keys() & b.keys() if all(a[i].get(f) == b[i].get(f) for f in ("question", "answer", "rule_in_words"))}; mine: dict[str, set[str]] = {}; n = 0
    for f in sorted(new.glob("*/r*/answers.jsonl")):
        for r in report.lines(f):
            if r["wording"] == "natural" and (r["answer"] or "").strip():      # an empty answer is wrong anyway
                n += 1; mine.setdefault(opinion.key(r["id"], r["answer"] or ""), set()).add(f.parent.parent.name)
    keep = {k: old[k] for k in mine if k in old and old[k][0] in same}
    (new / opinion.RULINGS).write_text("".join(json.dumps({"key": k, "verdict": v, "reason": "the final verdict of pass 1", "by": SAME}) + "\n" for k, (_, v) in sorted(keep.items())), encoding="utf-8")
    return {"answers": n, "different": len(mine), "kept from pass 1": len(keep), "answers with them": sum(len(mine[k]) for k in keep), "questions that are the same": len(same)}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(json.dumps(settle(Path(sys.argv[1]), Path(sys.argv[2]))))
