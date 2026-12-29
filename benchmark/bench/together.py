"""Several runs with the same questions are judged as one: one second opinion and one blind list for each different answer, whichever row gave it. Otherwise the same answer could be ruled on twice, and differently.

  python -m bench.together gather <new run> <run>...      after the answers of all of them. Makes a run that holds only their answers, each row under <run>.<row>
      then, on the new run: bench.settled (only for the 111), bench.run --second-opinion, bench.by_hand list, the rulings, bench.by_hand take
  python -m bench.together spread <new run>                gives every run the opinions and rulings on its own answers

Nothing is asked here. A run that has opinions or rulings of its own already is refused."""
from __future__ import annotations

import json, shutil, sys
from pathlib import Path

from . import opinion, question_set
from .paths import RUNS
from .report import lines

LIST = "together.json"


def keys_of(folder: Path) -> set[str]:
    return {opinion.key(r["id"], r["answer"]) for f in folder.glob("*/r*/answers.jsonl") for r in lines(f)}


def gather(to: Path, runs: list[Path]) -> dict:
    if to.exists():
        raise SystemExit(f"{to.name} is there already")
    first = (runs[0] / "questions_v2.json").read_bytes(); n = 0
    for r in runs:
        out = [set(json.loads((x / "void.json").read_text())) for x in (runs[0], r)]
        if (r / "questions_v2.json").read_bytes() != first or not out[0] <= out[1]:      # one may ask fewer, for example only those that can be guessed
            raise SystemExit(f"{r.name} has other questions than {runs[0].name}")
        if (r / opinion.FOLDER).exists() or (r / opinion.RULINGS).exists():
            raise SystemExit(f"{r.name} has opinions or rulings already")
    to.mkdir(); cfg = json.loads((runs[0] / "config.json").read_text()); (to / "config.json").write_text(json.dumps(cfg, indent=1)); (to / LIST).write_text(json.dumps([r.name for r in runs]))
    for f in ("questions_v2.json", "void.json", "captured_v2.json", "task.txt"):
        if (runs[0] / f).exists():
            shutil.copyfile(runs[0] / f, to / f)
    for r in runs:
        for f in sorted(r.glob("*/r*/answers.jsonl")):
            place = to / f"{r.name}.{f.parent.parent.name}" / f.parent.name; place.mkdir(parents=True); shutil.copyfile(f, place / f.name); n += len(lines(f))
            if (f.parent / "contexts.jsonl").exists():     # the report that comes after the second opinion wants them
                shutil.copyfile(f.parent / "contexts.jsonl", place / "contexts.jsonl")
    return {"runs": len(runs), "rows": len(list(to.glob("*/r*/answers.jsonl"))), "answers": n, "different": len(keys_of(to))}


def spread(of: Path) -> dict:
    said, ruled = lines(of / opinion.FOLDER / "opinions.jsonl"), lines(of / opinion.RULINGS); out = {}
    for name in json.loads((of / LIST).read_text()):
        r = of.parent / name; mine = keys_of(r); (r / opinion.FOLDER).mkdir(exist_ok=True)
        for file, rows in ((r / opinion.FOLDER / "opinions.jsonl", said), (r / opinion.RULINGS, ruled)):
            file.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows if x["key"] in mine), encoding="utf-8")
        q = question_set.of(json.loads((r / "config.json").read_text()), r); names = sorted({p.parent.parent.name for p in r.glob("*/r*/answers.jsonl")}); judged, apart, left = opinion.write_disagreements(r, names, q, q.load())
        out[name] = {"judged": judged, "disagreements": apart, "not settled": left}
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("gather", "spread") or (sys.argv[1] == "gather") != (len(sys.argv) > 3):
        sys.exit(__doc__)
    print(json.dumps(gather(RUNS / sys.argv[2], [RUNS / x for x in sys.argv[3:]]) if sys.argv[1] == "gather" else spread(RUNS / sys.argv[2])))
