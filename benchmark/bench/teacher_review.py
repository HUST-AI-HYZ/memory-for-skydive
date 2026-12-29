"""After bench.by_hand list, the teacher exam only: puts onto the blind list also
- every answer to PC1c, PD1c, PD4c, PF1, PF3, PF9 that the rules and the second opinion both call wrong,
- every answer to LF12 that both call right and that has neither "row" nor "series" in it.
The list says of no line why it is there. Prints counts only.
  python -m bench.teacher_review <run folder>     run from a checkout with bench/"""
import json, re, sys
from pathlib import Path
from bench import by_hand, opinion, report
REFUSED, TOLD = {"PC1c", "PD1c", "PD4c", "PF1", "PF3", "PF9"}, "LF12"
d = Path(sys.argv[1]); s = d / by_hand.DRAW; draw = json.loads(s.read_text()); assert not (d / by_hand.FOLDER / opinion.RULINGS).exists(), "rulings are there already"; assert "more" not in draw, "done already"
rows = by_hand.compared(d)[0]; settled = opinion.rulings(d); listed = {r["key"] for r in report.lines(d / by_hand.FOLDER / "list.jsonl")}
answers = {opinion.key(r["id"], r["answer"] or ""): r["answer"] or "" for f in d.glob("*/r*/answers.jsonl") for r in report.lines(f)}
both = lambda r, said: r["by_the_rules"] == r["second_opinion"] == said
more = [r["key"] for r in rows if r["key"] not in settled and r["key"] not in draw["disagreements"] and (r["id"] in REFUSED and both(r, "incorrect") or r["id"] == TOLD and both(r, "correct") and not re.search(r"\b(rows?|series)\b", answers[r["key"]], re.I))]
for k in more:
    draw["sample"].pop(k, None); draw["rest"].pop(k, None)
draw["disagreements"] += more; draw["more"] = more; by_hand.write(d, "list", [r for r in rows if r["key"] in listed | set(more)]); s.write_text(json.dumps(draw, indent=1))
print(len(more), "answers more; on the list now", len(listed | set(more)))
