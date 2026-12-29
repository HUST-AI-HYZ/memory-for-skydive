"""Makes a normal run out of a round of questions that held stores were asked (hold.py), so that everything after the search goes the usual way: answers,
second opinion, blind rulings, tables. Asks nothing and changes nothing in the held run.

  python -m bench.round_to_run <held run> <round> <new run> [--questions loop]

The new run gets the config, the frozen transcripts and for each condition its store as it was written, and the contexts of the round. Then
  python -m bench.run --run <new run> --questions loop --natural-only --conditions <the held ones>,<references>,<searches>,read_all --reps 1
finds these contexts complete and asks only for answers; references, searches and everything read make their contexts as in every run, from the same
transcripts. The writing costs stay in the ledger of the held run."""
from __future__ import annotations

import argparse, json, shutil, sys
from pathlib import Path

from . import run, transcripts
from .paths import RUNS
from .question_set import SETS

STORE = ("store.jsonl", "store.jsonl.gz", "write_log.jsonl", "versions.json", "standing.json", "handover.json", "dream.json", "reflection.json")


def convert(held: Path, name: str, to: Path, questions: str) -> list[str]:
    qs = SETS[questions]; asked = {q["id"]: q["question"] for q in json.loads((held / "ask" / f"{name}.json").read_text(encoding="utf-8"))["questions"]}; wanted = {i: q[qs.wordings[qs.main]] for i, q in qs.load().items()}
    if asked != wanted:
        raise SystemExit(f"the round is not this question set: {len(asked)} asked, {len(wanted)} in the set, {sum(asked.get(i) == t for i, t in wanted.items())} the same")
    if to.exists():
        raise SystemExit(f"{to.name} is there already")
    done, lacking = [], []
    for place in sorted(p.parent for p in held.glob("*/r1/state.json")):
        got = place / "asked" / name; rows = run.lines(got / "contexts.jsonl") if (got / "state.json").exists() else []
        (done if {r["id"] for r in rows} == set(wanted) and len(rows) == len(wanted) else lacking).append(place)
    to.mkdir(parents=True); cfg = json.loads((held / "config.json").read_text())
    for k in ("questions_sha256", "only", "asked", "hold", "without", "limits_of", "alone", "wordings", "questions", "prompts", "prompt_texts"):       # these belong to the questions, and the first start writes them anew
        cfg.pop(k, None)
    (to / "config.json").write_text(json.dumps({**cfg, "questions": questions, "wordings": [qs.main], "prompts": run.prompts.fingerprint(qs.answer_prompt), "prompt_texts": {"transcribe": run.prompts.TRANSCRIBE, "answer": qs.answer_prompt, "judge": run.prompts.JUDGE, "empty": run.prompts.EMPTY}, "questions_sha256": run.sha(qs.file), "written_in": held.name, "round": name}, indent=1)); shutil.copyfile(qs.file, to / "questions_v2.json"); [shutil.copytree(held / transcripts.NAME, to / transcripts.NAME)] if (held / transcripts.NAME).exists() else None      # rows that look at the pictures themselves have none
    for place in done:
        new = to / place.parent.name / "r1"; new.mkdir(parents=True)
        for f in STORE:
            stem, dot, end = f.partition("."); later = sorted(x for x in place.glob(f"{stem}_before_*.{end}") if x.name.removeprefix(f"{stem}_before_").removesuffix(f".{end}") > name); one = later[0] if later else place / f      # the store was written on after this round
            if one.exists():
                shutil.copyfile(one, new / f)
        for f in (place / "asked" / name).iterdir():
            if f.name.startswith(("contexts.jsonl", "returned.jsonl")):
                shutil.copyfile(f, new / f.name)
        state = json.loads((place / "state.json").read_text()); state.pop("backup", None); (new / "state.json").write_text(json.dumps({**state, "state": "answering", "asked_in": f"{held.name}, round {name}", "changed_by_asking": json.loads((place / "asked" / name / "state.json").read_text())["changed_by_asking"]}, indent=1))
    if lacking:
        print("without complete contexts, left out: " + ", ".join(p.parent.name for p in lacking))
    return [p.parent.name for p in done]


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("held"); ap.add_argument("round"); ap.add_argument("name"); ap.add_argument("--questions", default="loop", choices=SETS); a = ap.parse_args()
    print("ready: " + ",".join(convert(RUNS / a.held, a.round, RUNS / a.name, a.questions))); return 0


if __name__ == "__main__":
    sys.exit(main())
