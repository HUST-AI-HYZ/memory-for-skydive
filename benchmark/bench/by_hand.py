"""The list for the rulings by hand, and what becomes of the rulings.

  python -m bench.by_hand list runs/<run>      after the second opinion: writes by_hand/list.md, once
  python -m bench.by_hand take runs/<run>      after by_hand/rulings.jsonl is written: sorts the rulings

Whoever rules gets key, question, right answer, rule in words and the answer given, the same on every line, and no verdict. Between the
disagreements there are 40 answers on which the rules and the second opinion agree, drawn at random: 20 that both call right and 20 that
both call wrong, or all if there are fewer of a kind. Every answer that the rules mark because they cannot tell which side it takes ("look", in the
questions beyond recall) is there too, whatever the second opinion says; it counts as wrong until it is ruled on, and its ruling counts. In the long run every answer to a question of recall (part 1) that the rules refuse is there
as well, also where the second opinion agrees, because the rules are a little too strict there; these rulings count, too. Every answer from correct facts that both call wrong is there as well. The list does
not say why a line is on it, only that there are such lines.

  by_hand/list.md, list.jsonl          what is to be ruled on
  by_hand/rulings.jsonl                written by hand: {"key", "verdict": "correct" or "incorrect", "reason", "by"}, and "true_extra": true
                                       if a true extra detail is the only reason for "incorrect"
  by_hand/rest.md, rest.jsonl          only if both were wrong together too often: all other answers on which they agree
  second_opinion/sample.json           the draw, with the verdicts. Not for whoever rules
  rulings.jsonl                        the rulings that count
  sample_rulings.jsonl                 the rulings on the 40. They only measure how often both are wrong together
  facts_rulings.jsonl                  those on the other answers from correct facts that both call wrong. They show what the strict wording costs
                                       at the narrowest mark. No random draw, so they belong neither to the 40 nor to the 3 below

With gpt-6.1-sol as the judge 60 are drawn, 30 of each kind, and the limit is 4 (see OTHERS). Everything below that says 40 and 3 is meant for the judge before.

Rule of 2026-12-23, written before any answer existed: the 40 change no score, because correcting only the drawn
ones would treat equal answers unequally. If both were wrong in 3 or more of them, everything else on which they agree is ruled on as
well, in the same way, before the gate is decided, and then all these rulings count.
"""
from __future__ import annotations

import hashlib, json, sys
from pathlib import Path

from . import opinion, question_set, trace

SEED, OF_A_KIND, TOO_MANY = 20261223, 20, 3
# judge -> (how many are drawn of each kind, from how many wrong with both on everything is ruled on). gpt-6.1-sol missed the measure for a judge twice by one answer and is stricter than the one before, so more is looked at
# (decided on 24 December 2026, before the round with pictures)
OTHERS = {"gpt-6.1-sol": (30, 4)}
FOLDER, DRAW, MEASURED, FACTS, CORRECT_FACTS = "by_hand", f"{opinion.FOLDER}/sample.json", "sample_rulings.jsonl", "facts_rulings.jsonl", "ideal_notes"
SHOWN = ("key", "id", "question", "reference", "rule_in_words", "answer")


def sizes(folder: Path) -> tuple[int, int]:
    """By the judge of this run. One table has one judge."""
    models = {r["model"] for r in opinion.opinions(folder).values()}
    if len(models) > 1:
        raise SystemExit(f"more than one judge in this run: {', '.join(sorted(models))}")
    return OTHERS.get(next(iter(models), ""), (OF_A_KIND, TOO_MANY))


def draw(keys: list[str], n: int = OF_A_KIND) -> list[str]:
    """The first ones in the order of a hash with the seed: the same on every machine."""
    return sorted(keys, key=lambda k: hashlib.sha256(f"{SEED}:{k}".encode()).hexdigest())[:n]


def write(folder: Path, name: str, rows: list[dict]) -> None:
    place = folder / FOLDER; place.mkdir(exist_ok=True); rows = [{f: r[f] for f in SHOWN} for r in rows]; quote = lambda text: "\n".join("> " + x for x in text.splitlines())
    (place / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    (place / f"{name}.md").write_text(f"# {len(rows)} answers to rule on\n\nDecide each one by the right answer and the rule, and write one line per key into `{FOLDER}/{opinion.RULINGS}`:\n`{{\"key\": \"...\", \"verdict\": \"correct\" or \"incorrect\", \"reason\": \"one sentence\", \"by\": \"...\"}}`\n\nThe rule in words decides, also where it refuses a true extra detail. If that is the only reason for \"incorrect\", add `\"true_extra\": true`; it changes no score.\n\n"
        "No verdict is shown on purpose. Some of these answers are here because two judges disagree about them, others were put in as a check. Please open nothing in `second_opinion/`.\n\n"
        + "\n".join(f"## {r['id']} · `{r['key']}`\n\n{r['question'][0]}\n\nRight answer: {r['reference']}\n\nRule: {r['rule_in_words']}\n\nAnswer given:\n\n{quote(r['answer'])}\n" for r in rows), encoding="utf-8")


def of_recall(folder: Path) -> set[str]:
    """The questions of which every refused answer is ruled on: part 1 of the long run. Decided on 24 December 2026, before any system had seen its take."""
    qset = question_set.of(json.loads((folder / "config.json").read_text()), folder); return {i for i, q in qset.load().items() if q.get("part") == 1} if question_set.long_run(qset.file) else set()


def compared(folder: Path) -> tuple[list[dict], int, int]:
    cfg = json.loads((folder / "config.json").read_text()); qset = question_set.of(cfg, folder); names = sorted({p.parent.parent.name for p in folder.glob("*/r*/answers.jsonl")}); return opinion.compared(folder, names, qset, qset.load())


def make_list(folder: Path) -> str:
    if (folder / DRAW).exists():
        raise SystemExit(f"{DRAW} exists: the sample is drawn once")
    rows, missing, unreadable = compared(folder); each, limit = sizes(folder); settled = opinion.rulings(folder); rows = [r for r in rows if r["key"] not in settled]      # bench/settled.py: the same answer, word for word, has its verdict from pass 1
    if missing:
        raise SystemExit(f"{missing} answers have no second opinion yet: first --second-opinion to its end")
    recall = of_recall(folder); refused = [r["key"] for r in rows if r["id"] in recall and r["by_the_rules"] == r["second_opinion"] == "incorrect"]; always = {r["key"] for r in rows if r["look"]} | set(refused)
    marked = [r["key"] for r in rows if r["look"]]; apart = [r["key"] for r in rows if r["by_the_rules"] != r["second_opinion"] or r["key"] in always]; agreed = {v: [r["key"] for r in rows if r["by_the_rules"] == r["second_opinion"] == v and r["key"] not in always] for v in ("correct", "incorrect")}; sample = {k: v for v, keys in agreed.items() for k in draw(keys, each)}
    given = opinion.different_answers(folder, [CORRECT_FACTS]); facts = [k for k in agreed["incorrect"] if k in given and k not in sample]; write(folder, "list", [r for r in rows if r["key"] in {*sample, *apart, *facts}])
    (folder / DRAW).write_text(json.dumps({"seed": SEED, **({"too_many": limit} if limit != TOO_MANY else {}), "disagreements": apart, **({"marked": marked} if marked else {}), **({"refused_in_part_1": refused} if refused else {}), "sample": sample, "rest": {k: v for v, keys in agreed.items() for k in keys if k not in sample}, "facts": facts, "no_readable_opinion": unreadable}, indent=1))
    return f"{len(apart)} disagreements" + (f" (among them {len(marked)} that the rules marked to be read by hand)" if marked else "") + (f" (among them {len(refused)} of part 1 that both call wrong and that are ruled on all the same)" if refused else "") + f" and a sample of {len(sample)} of {len(rows) - len(apart)} answers on which both agree, and {len(facts)} more from correct facts that both call wrong: {folder.name}/{FOLDER}/list.md" + (f". {unreadable} answers got no readable second opinion and are not on the list" if unreadable else "")


def state(folder: Path) -> dict | None:
    """What the sample has shown so far. None: not drawn yet."""
    if not (folder / DRAW).exists():
        return None
    d = json.loads((folder / DRAW).read_text()); said = {r["key"]: r["verdict"] for r in trace.read(folder / MEASURED)}; wrong = [k for k, v in d["sample"].items() if k in said and said[k] != v]; ruled = opinion.rulings(folder); of_facts = {r["key"]: r["verdict"] for r in trace.read(folder / FACTS)}; facts = list(of_facts.values()); all_of_them = len(wrong) >= d.get("too_many", TOO_MANY)
    return {"seed": d["seed"], "agreed": len(d["sample"]) + len(d["rest"]), "sample": len(d["sample"]), "ruled": len(said), "both_wrong": len(wrong), "called_right_but_wrong": sum(d["sample"][k] == "correct" for k in wrong), "called_wrong_but_right": sum(d["sample"][k] == "incorrect" for k in wrong), "all_ruled": all_of_them,
            "open": [k for k in d["disagreements"] if k not in ruled], "sample_open": len(d["sample"]) - len(said), "rest_open": sum(k not in ruled and k not in of_facts for k in d["rest"]) if all_of_them else 0, "no_readable_opinion": d["no_readable_opinion"],
            "facts": len(facts), "facts_right_by_hand": facts.count("correct")}


def take(folder: Path) -> str:
    if not (folder / DRAW).exists():
        raise SystemExit("first the list")
    d = json.loads((folder / DRAW).read_text()); most = d.get("too_many", TOO_MANY); said = opinion.rulings(folder, f"{FOLDER}/{opinion.RULINGS}"); listed = {r["key"] for n in ("list", "rest") for r in trace.read(folder / FOLDER / f"{n}.jsonl")}
    if strange := sorted(said.keys() - listed):
        raise SystemExit(f"{len(strange)} rulings on answers that are not on the list, the first is {strange[0]}")
    if left := sorted(listed - said.keys()):
        raise SystemExit(f"{len(left)} answers on the list have no ruling yet, the first is {left[0]}")
    (folder / FACTS).write_text("".join(json.dumps({**said[k], "correct_facts": True, "both_said": "incorrect"}, ensure_ascii=False) + "\n" for k in d["facts"]), encoding="utf-8")
    (folder / MEASURED).write_text("".join(json.dumps({**said[k], "sample": True, "both_said": v}, ensure_ascii=False) + "\n" for k, v in d["sample"].items()), encoding="utf-8"); wrong = sum(said[k]["verdict"] != v for k, v in d["sample"].items()); count = list(d["disagreements"])
    if wrong >= most:
        if d["rest"].keys() - said.keys():                    # what is ruled on already is not asked again
            write(folder, "rest", [r for r in compared(folder)[0] if r["key"] in d["rest"] and r["key"] not in said])
        if d["rest"].keys() <= said.keys():
            count += [*d["sample"], *d["rest"]]
    have = opinion.rulings(folder)
    if other := [k for k in count if k in have and have[k]["verdict"] != said[k]["verdict"]]:
        raise SystemExit(f"{opinion.RULINGS} already says something else about {other[0]}")
    with (folder / opinion.RULINGS).open("a", encoding="utf-8") as f:
        f.writelines(json.dumps(said[k], ensure_ascii=False) + "\n" for k in count if k not in have)
    left = len(d["rest"].keys() - said.keys()) if wrong >= most else 0
    return f"{len(d['disagreements'])} disagreements are settled. Both were wrong in {wrong} of the {len(d['sample'])} of the sample" + (f". That is {most} or more: rule on the {left} answers in {folder.name}/{FOLDER}/rest.md too, then take them in again" if left else f". That is {most} or more, and all answers on which they agree are ruled on" if wrong >= most else "; nothing more is ruled on")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("list", "take"):
        sys.exit(__doc__)
    print((make_list if sys.argv[1] == "list" else take)(Path(sys.argv[2])))
