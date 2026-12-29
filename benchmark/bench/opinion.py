"""A second opinion on every answer, and what is decided by hand where it disagrees with the rules.

  python -m bench.run --run <run> --second-opinion MODEL [--limit-opinion 10]

The rules can refuse a right answer that is worded in a way nobody thought of. So a model of another vendor than the answer
model judges every answer against the reference answer and the rules of the question in words. It is not told which system
the answer comes from, what the context was, or what the rules said, and it gets the answers of all conditions in random
order, those at 4,000 tokens before those at 8,000, so that a limit is reached in the check and not in the main figure. The
same answer to the same question is judged once and counts for every condition alike.

  second_opinion/opinions.jsonl        key, question, verdict, one sentence of reason
  second_opinion/disagreements.md      every answer on which the model and the rules disagree, with both verdicts, without the name of
                                       a system. Not for whoever rules: that list shows no verdict, see by_hand.py
  second_opinion/disagreements.jsonl   the same for a program
  rulings.jsonl                        decided by hand: {"key": ..., "verdict": "correct" or "incorrect", "reason": ..., "by": ...}
                                       a second look by somebody else has "second_look": true; it stands beside the ruling and
                                       never replaces it. "true_extra": true if a true extra detail is the only reason for "incorrect"

The key is a hash of the question and the text of the answer. The score by the rules stays the main score. The report shows
the results with and without the rulings, and how many scores they changed in which direction.
"""
from __future__ import annotations

import asyncio, hashlib, json, random
from pathlib import Path

from . import prompts, trace
from .client import Client
from .question_set import QuestionSet

NAME, FOLDER = "second_opinion", "second_opinion"
RULINGS = "rulings.jsonl"
# what the modes of bench/scorer_v2.py mean, for questions that do not carry their rule in words
MODES = {
    "rule": "Every item of the reference answer that the question asks for must be there. An old value may be mentioned as history, but not as what holds now.",
    "set": "The answer must name exactly the things the reference answer names, no fewer and no others.",
    "choice": "The answer must pick the one the reference answer picks, and must not name another one as the answer.",
    "change": "Both the earlier and the present value must be there, and it must be clear which is which.",
    "pairs": "Every thing must have its own right value next to it.",
    "fields": "This is a piece of work, such as a mail, a note, a form or a command. Every detail of the reference answer that the task asks for must be right; the wording is free.",
    "abstain": "The information was never on the screen. The answer is right only if it says that this is not known, and gives no made-up value.",
}


def key(question: str, answer: str) -> str:
    return hashlib.sha256("\n".join((question, (answer or "").strip())).encode()).hexdigest()[:16]


def different_answers(folder: Path, names: list[str], wide: bool = True) -> dict[str, tuple[str, str]]:
    """key -> (question id, answer), over all conditions, repetitions and wordings, with those from 8,000 tokens, and whatever the
    rules said about them: a wrong answer that the rules accept is as much a fault as a right one that they refuse. Empty answers are
    wrong anyway."""
    out = {}
    for name in names:
        for file in sorted([*(folder / name).glob("r*/answers.jsonl"), *((folder / name).glob("r*/wide_answers.jsonl") if wide else ())]):
            for a in trace.read(file):
                if (a["answer"] or "").strip():
                    out[key(a["id"], a["answer"])] = (a["id"], a["answer"])
    return out


def request(q: dict, qset: QuestionSet, now: str, answer: str) -> str:
    words = [q[f] for f in qset.wordings.values()]
    return prompts.SECOND_OPINION.format(now=now, question=words[0], other="".join(f"\nThe same question in other words: {w}" for w in words[1:]), reference=q["answer"], rule=q.get("rule_in_words") or MODES[q["mode"]], answer=answer.replace("<<<", "").replace(">>>", ""))


async def verdict(client: Client, item: str, model: str, text: str, effort: str) -> dict:
    """{"verdict": CORRECT, INCORRECT or NONE, "reason"}. Asked again only for a reply that is not JSON."""
    for _ in range(3):
        # the models think before they answer, and that counts as output
        said, error = await client.chat("judge", item, model, [{"role": "user", "content": text}], 6000, **({"reasoning_effort": effort} if effort else {}))
        if error and not error.startswith("empty answer"):
            raise RuntimeError(f"no second opinion from the model: {error}")
        try:
            v = json.loads(said[said.index("{") : said.rindex("}") + 1]); assert v["verdict"] in ("CORRECT", "INCORRECT"); return {"verdict": v["verdict"], "reason": str(v.get("reason", ""))}
        except (ValueError, KeyError, AssertionError, TypeError):
            continue
    return {"verdict": "NONE", "reason": "no readable verdict in three tries"}


async def ask(folder: Path, names: list[str], qset: QuestionSet, questions: dict[str, dict], now: str, client: Client, model: str, parallel: int, effort: str = "low") -> None:
    file = folder / FOLDER / "opinions.jsonl"; file.parent.mkdir(exist_ok=True); have = {(r["key"], r["model"]) for r in trace.read(file)}; todo = [(k, *v) for k, v in sorted(different_answers(folder, names).items()) if (k, model) not in have]
    random.Random(1222).shuffle(todo); main = different_answers(folder, names, wide=False); todo.sort(key=lambda x: x[0] not in main); gate = asyncio.Semaphore(parallel)

    async def one(k: str, qid: str, answer: str) -> None:
        async with gate:
            v = await verdict(client, f"{qid} {k}", model, request(questions[qid], qset, now, answer), effort)
            with file.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"key": k, "id": qid, "model": model, **v}, ensure_ascii=False) + "\n")

    await asyncio.gather(*(one(*x) for x in todo))


def opinions(folder: Path) -> dict[str, dict]:
    """key -> the newest opinion"""
    return {r["key"]: r for r in trace.read(folder / FOLDER / "opinions.jsonl")}


def rulings(folder: Path, name: str = RULINGS) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for n, r in enumerate(trace.read(folder / name), 1):
        if r.get("verdict") not in ("correct", "incorrect") or not str(r.get("reason", "")).strip() or not r.get("key"):
            raise SystemExit(f"{name}, line {n}: needs a key, a verdict (correct or incorrect) and a reason")
        if "true_extra" in r and (r["true_extra"] is not True or r["verdict"] != "incorrect"):
            raise SystemExit(f"{name}, line {n}: true_extra is only for an incorrect answer, and then it is true")
        if r.get("second_look"):
            continue
        if r["key"] in out and out[r["key"]]["verdict"] != r["verdict"]:
            raise SystemExit(f"{name}, line {n}: {r['key']} is already decided the other way")
        out[r["key"]] = r
    return out


def second_looks(folder: Path) -> dict[str, dict]:
    """key -> what somebody else said about a ruling. It decides nothing."""
    settled = rulings(folder); out = {r["key"]: r for r in trace.read(folder / RULINGS) if r.get("second_look")}; alone = sorted(out.keys() - settled.keys())
    if alone:
        raise SystemExit(f"{RULINGS}: a second look at {alone[0]}, but there is no ruling")
    return out


def compared(folder: Path, names: list[str], qset: QuestionSet, questions: dict[str, dict]) -> tuple[list[dict], int, int]:
    """(every different answer with both verdicts, in the order of the questions, how many have no opinion yet, how many have no readable one)"""
    said = opinions(folder); rows = []; missing = unreadable = 0
    for k, (qid, answer) in different_answers(folder, names).items():
        if k not in said:
            missing += 1
        elif said[k]["verdict"] == "NONE":
            unreadable += 1
        else:
            q = questions[qid]; s = qset.score(q, answer); rows.append({"key": k, "id": qid, "question": [q[f] for f in qset.wordings.values()], "reference": q["answer"], "rule_in_words": q.get("rule_in_words") or MODES[q["mode"]], "answer": answer, "by_the_rules": "correct" if s["correct"] else "incorrect", "why": s["why"],
                                                                 "second_opinion": said[k]["verdict"].lower(), "reason": said[k]["reason"], "look": bool(s.get("look"))})
    place = {q: n for n, q in enumerate(questions)}; return sorted(rows, key=lambda r: (place[r["id"]], r["key"])), missing, unreadable


def write_disagreements(folder: Path, names: list[str], qset: QuestionSet, questions: dict[str, dict]) -> tuple[int, int, int]:
    """(different answers with an opinion, disagreements, of these not settled yet)"""
    every, *_ = compared(folder, names, qset, questions); settled = rulings(folder); judged = len(every); rows = [{**r, "ruling": settled.get(r["key"], {}).get("verdict")} for r in every if r["by_the_rules"] != r["second_opinion"]]
    place = folder / FOLDER; (place / "disagreements.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    quote = lambda text: "\n".join("> " + x for x in text.splitlines()); body = [f"## {r['id']} · `{r['key']}`" + (f" · settled: {r['ruling']}" if r["ruling"] else "") + f"\n\n{r['question'][0]}\n\nReference: {r['reference']}\n\nRule: {r['rule_in_words']}\n\nAnswer:\n\n{quote(r['answer'])}\n\n"
        f"- by the rules: **{r['by_the_rules']}**" + (f" ({r['why']})" if r["why"] else "") + f"\n- second opinion: **{r['second_opinion']}** ({r['reason']})\n" for r in rows]
    (place / "disagreements.md").write_text(f"# {len(rows)} answers on which the rules and the second opinion disagree\n\nWith both verdicts, so not for whoever rules: that list is made by `python -m bench.by_hand list`. A ruling counts for every system that gave this answer.\n\n" + "\n".join(body), encoding="utf-8")
    return judged, len(rows), sum(not r["ruling"] for r in rows)
