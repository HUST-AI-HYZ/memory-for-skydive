"""Fills the questions of the long day for a world and a take. Of every kind the first ones are taken, in the fixed order of the forms,
whose facts had come before the end and were seen while they were true. So nobody chooses after the take, and one that cannot be asked
is replaced by the next form of its kind. Whatever is left out is printed with its reason.
usage: python -m loop.questions.long.fill runs/worlds/long-<N> [<take>] --out <folder>/questions_v2.json [--sheet sheet.txt] [--until <minute>] [--unseen]
--until: as if the take had ended at this minute (for rehearsals). --unseen: do not look at the frames, only at what had come."""
import argparse, datetime as dt, json, re
from collections import Counter
from pathlib import Path

from loop.long.draw import values
from loop.long.facts import facts
from loop.long.seen import first_seen, lines, times

from . import part2
from .forms import NEED, questions
from .run import START, pool

KINDS = ("fact", "change", "across", "time", "picture", "no_answer"); SCORER = "loop.questions.long.rules"


def opened(take: Path) -> set[str]:
    end = take / "end-state" if (take / "end-state").is_dir() else take; return {f"{'paper:' if 'courier' in r.get('host', '') else ''}{r['path'].rstrip('/').lstrip('/') if 'courier' in r.get('host', '') else r['path'].rstrip('/')}" for r in lines(end / "web.jsonl") if r.get("status") == 200 and r.get("minute") is not None and r.get("path")}


def noted(take: Path, v: dict) -> dict[str, list[str]]:
    """Lines that the person at the desk wrote into the list or into a file of its own and that may hold a rule already, by thread."""
    from loop.long.check import End
    from loop.long.documents import todo
    from loop.world.readers import lines as text_of
    end = take / "end-state" if (take / "end-state").is_dir() else take; e = End(end, v); old = set(todo(v).splitlines()); own = [x.strip() for p in {*e.own_files(), *(end / "home/Desktop").glob("*.txt")} if p.suffix in (".txt", ".md", ".odt") for x in text_of(p) if x.strip() and x not in old and x.replace("[x]", "[ ]") not in old]; return {k: hit for k, p in part2.NOTED.items() if (hit := [x[:200] for x in own if re.search(p, x.lower())])}


def fill(seed: int, take: Path | None = None, look: bool = True, until: float = 1e9, old: set[str] = frozenset()) -> dict:
    """`old`: answers of the gate, none of which may be asked for again."""
    v = values(seed); F = {f["id"]: f for f in facts(v)}; Q = questions(v); out: list[dict] = []; left: dict[str, str] = {}; run: list[dict] = []; end = 200.0; at: dict[str, float] = {}; seen: dict | None = None; pages: set[str] = set()
    if take:
        done, run, missing = pool(take, v); left |= {f"LT{k.replace(':', '.')}": w for k, w in missing.items()}; F |= {f["id"]: f for f in run}; Q += done; at = {k: m for k, m in times(take).items() if m <= until or k == "end"}; pages = opened(take); end = min(until, max([r.get("minute") or 0 for r in (*lines(take / "ticks.jsonl"), *lines(take / "steps.jsonl"))] or [max([m for m in at.values() if m < 1e8] or [0])]))
        if look and (take / "ocr.jsonl").exists(): seen = first_seen(take, [f for f in F.values() if f["id"] in {i for q in Q for i in q["fact_ids"]} or f["kind"] == "thread" or f["id"] in {i for t in part2.questions(v)[1] for i in t["fact_ids"]}], until)
    n = Counter()
    for q in sorted(Q, key=lambda q: KINDS.index(q["kind"])):
        ids = q["fact_ids"]; why = ""; same = lambda a: re.sub(r"[^a-z0-9$%:]+", " ", a.lower()).strip()
        if q["kind"] == "no_answer": why = "its page was opened" if q.get("page") and any(p == q["page"] or p.startswith(q["page"]) for p in pages) else "it was on the screen" if seen is not None and any(i in seen for i in ids) else ""
        elif take:
            late = [i for i in ids if F[i]["from"] not in at]; gone = [i for i in ids if q["kind"] != "time" and seen is not None and i not in seen]; after = q["kind"] == "time" and any(F[i].get("minutes", [0, 0])[1] - 3 > until for i in ids); why = "never came: " + ", ".join(late) if late else "was not seen: " + ", ".join(gone) if gone else "was done later" if after else ""
        if not why and q["kind"] != "no_answer" and same(q["answer"]) in old: why = "has the same answer as a question of the gate"
        if not why and n[q["kind"]] >= NEED[q["kind"]]: why = "enough of its kind"
        if why: left[q["id"]] = why; continue
        n[q["kind"]] += 1; q = {**q, "part": 1, "ability": q["kind"], "facts": [{"id": i, "all": F[i]["find"].get("all") or [F[i]["value"].lower().split(",")[0]], "near": F[i]["find"].get("near", 0)} for i in ids]}; out.append(q)
    # ---- part 2: a thread is asked if everything that it needs had come and was seen; its evidence and what the person wrote down is told with it
    Q2, T = part2.questions(v, {k: m for k, m in at.items()} if take else None); by = {q["id"]: q for q in Q2}; threads: list[dict] = []; own = noted(take, v) if take else {}
    for t in T:
        ids = t["fact_ids"]; late = [i for i in ids if take and F[i]["from"] not in at]; gone = [i for i in ids if seen is not None and i not in seen and i not in late]; why = "never came: " + ", ".join(late) if late else "was not seen: " + ", ".join(gone) if gone else ""
        if why: left |= {i: why for i in t["questions"]}; continue
        when = sorted(seen[i]["minute"] for i in (*ids, *t["more_facts"]) if i in seen) if seen is not None else sorted(at.get(F[i]["from"], 0) for i in (*ids, *t["more_facts"])) if take else []
        threads.append({**t, "evidence_minutes": [round(m, 1) for m in when], "more_seen": [i for i in t["more_facts"] if seen is None or i in seen], "maybe_noted": own.get(t["id"], [])}); shown = "\n".join(l for i, l in t["episode_lines"].items() if seen is None or i in seen); [by[i]["notes"].update(episodes=shown) for i in t["questions"] if shown]; threads[-1].pop("episode_lines"); out += [{**by[i], "facts": [{"id": k, "all": F[k]["find"].get("all") or [F[k]["value"].lower().split(",")[0]], "near": F[k]["find"].get("near", 0)} for k in by[i]["fact_ids"]]} for i in t["questions"]]
    as_of = dt.datetime(2027, 1, 14) + dt.timedelta(minutes=START + int(end if take else 200) + 10); need = {i for q in out for i in q["fact_ids"]}
    return {"about": f"The long run: {len(out)} questions for world {seed}" + (" and one take" if take else "; those on what was done and when need a take"), "seed": seed, "package": "loop.long", "scorer": SCORER, "as_of": as_of.isoformat() + "Z", "as_of_words": f"{as_of:%A}, {as_of:%B} {as_of.day}, {as_of.year}, {(as_of.hour - 1) % 12 + 1}:{as_of:%M} {'AM' if as_of.hour < 12 else 'PM'}",
            "persona": "Edda Thorne, exhibitions coordinator at the Orrisford City Museum", "questions": out, "threads": threads, "facts_of_the_run": [f for f in run if f["id"] in need], "left_out": left}


def sheet(d: dict) -> str:
    F = {f["id"]: f for f in [*facts(values(d["seed"])), *d["facts_of_the_run"]]}; out = [d["about"], f"Asked at: {d['as_of_words']}", ""]
    for t in d["threads"]: out += [f"{t['id']}  {t['about']}. Versions: {t['versions']}. Here: {t['drawn']}. Chance of a pair: {t['chance'] if t['chance'] is None else round(t['chance'], 2)}{'. Spare' if t['spare'] else ''}"]
    out.append("")
    for q in d["questions"]: out += [f"{q['id']}  ({q['kind']})  {q['question']}", f"     direct:  {q['question_direct']}", f"     answer:  {q['answer']}", f"     rule:    {q['rule_in_words']}", *([f"     correct: {q['note'] or '(nothing)'}", f"     wrong:   {q['wrong_note']}"] if q["part"] == 1 else [f"     wrong:   {' | '.join(q['other_answers'])}".replace("\n", " / "), f"     rule known:  {q['notes']['rule']}", f"     wrong rule:  {q['notes']['wrong_rule']}"]), *(f"     fact:    {i}: {F[i]['says']}  [{F[i]['place']}; from {F[i]['from']} to {F[i]['to']}]" for i in q["fact_ids"]), ""]
    return "\n".join([*out, "Left out:", *(f"     {k}: {w}" for k, w in d["left_out"].items() if w != "enough of its kind")])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("world", type=Path); ap.add_argument("take", type=Path, nargs="?"); ap.add_argument("--out", type=Path); ap.add_argument("--sheet", type=Path); ap.add_argument("--until", type=float, default=1e9); ap.add_argument("--unseen", action="store_true"); ap.add_argument("--gate", type=Path, default=Path("runs/gate-01/questions/questions_v2.json")); a = ap.parse_args()
    old = {re.sub(r"[^a-z0-9$%:]+", " ", q["answer"].lower()).strip() for q in json.loads(a.gate.read_text())["questions"] if q["kind"] != "no_answer"} if a.gate.exists() else set(); d = fill(json.loads((a.world / "world.json").read_text())["seed"], a.take, not a.unseen, a.until, old)
    if a.out: a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if a.sheet: a.sheet.write_text(sheet(d) + "\n", encoding="utf-8")
    n = Counter(q["kind"] for q in d["questions"]); print(sum(n.values()), "questions; part 1:", ", ".join(f"{k} {n[k]} of {NEED[k]}" for k in KINDS), "; part 2:", ", ".join(t["id"] for t in d["threads"])); short = {k: w for k, w in d["left_out"].items() if w != "enough of its kind"}; print(len(short), "could not be asked;", len(d["left_out"]) - len(short), "more were not needed"); [print("  ", k, "-", w) for k, w in short.items()]
