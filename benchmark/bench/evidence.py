"""Was it on the screen? Every fact that a question needs must be on at least one frame that the memories got. Otherwise the
question is void for everybody, whatever a system answers.

  BENCH_STREAM=runs/<take> BENCH_SCENARIO=<folder of questions_v2.json> python -m bench.evidence runs/worlds/<N>

A fact is found on a frame by the rule that its author wrote before the run (loop/world/find.py): by the text that a local
program recognises, by a rule for colours, or not at all; then a person has to look, also when only a part of the text was found. For the facts of the questions the program
writes <take>/by_eye/list.json with frames, the place on the frame and the value. What the person says goes into
<take>/by_eye/answers.json, and it counts more than the rules: {"<fact>": {"seen": true, "frames": ["000123.jpg"], "by": "...",
"note": "..."}}. After that the program has to run again.

The task of the agent with its list of jobs is told in every condition. If a fact that a question needs stands in it, the program
says so. A question whose answer is that nobody can know it is void if its facts are on any recorded frame, kept or not.

Writes <take>/evidence.json, and next to the questions void.json, which the runner obeys, task.txt with what the agent was told,
and captured_v2.json for the report.
"""
from __future__ import annotations

import json, multiprocessing, os, re, subprocess, sys
from collections import defaultdict
from pathlib import Path

from .paths import QUESTIONS, ROOT, STREAM
from .realtime import freeze, ticks, when
from .scorer import normalise
from .search import STOP, words

IMAGE = os.environ.get("BENCH_OCR_IMAGE", "loop1223-ocr:dev")
FRAMES_TO_SHOW = 6
WORK: tuple = ()                                            # what the processes of on_all() work on


def in_image(script: str, *args: str, given: str | None = None) -> str:
    """Runs a program where Tesseract is. No network, only the recording and our own files."""
    r = subprocess.run(["docker", "run", "--rm", "-i", "--name", f"loop1223-ocr-{os.getpid()}", "--network", "none", "--cpus", "12", "--user", f"{os.getuid()}:{os.getgid()}", "-v", f"{ROOT}/bench:/bench:ro", "-v", f"{STREAM.resolve()}:/s", "--entrypoint", "python3", IMAGE, script, *args], input=given, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])
    return r.stdout


def texts(rows: list[dict]) -> dict[str, str]:
    """hash -> recognised text, for every recorded picture. What is there is not read again."""
    file = STREAM / "ocr.jsonl"; have = lambda: {r["sha256"]: r["text"] for r in map(json.loads, file.read_text(encoding="utf-8").splitlines())} if file.exists() else {}
    if not {r["sha256"] for r in rows} <= have().keys():
        print(in_image("/bench/ocr.py", "/s", "12").strip().splitlines()[-1], flush=True)
    return have()


def stretches(rows: list[dict]) -> list[tuple[dict, float]]:
    """Each look and how many seconds it stood until the next one."""
    return [(r, when(n) - when(r)) for r, n in zip(rows, rows[1:])] + [(rows[-1], 0.0)]


def on_one(job: tuple) -> list:
    """All facts on one frame."""
    r, text = job; facts, find = WORK; return [find(f, STREAM / "frames" / r["frame"], text, r["title"]) for f in facts]


def on_all(facts: list[dict], frames: list[dict], text: dict[str, str], find) -> list[list]:
    """For every frame what the rules say to every fact. The colour rules open the picture each time, so several cores share it."""
    global WORK
    WORK = facts, find; jobs = [(r, text[r["sha256"]]) for r in frames]
    if len(jobs) < 50:
        return [on_one(j) for j in jobs]
    with multiprocessing.get_context("fork").Pool(12) as pool:
        return pool.map(on_one, jobs, chunksize=4)


def look(facts: list[dict], rows: list[dict], text: dict[str, str], on_frame, said: dict) -> dict[str, dict]:
    """For every fact the frames on which it is, and the frames on which a person has to look for it."""
    first: dict[tuple, dict] = {}; time: dict[str, float] = defaultdict(float); shown: dict[str, list[str]] = defaultdict(list)
    for r, s in stretches(rows):
        first.setdefault((r["sha256"], r["title"]), r); time[r["frame"]] += s; shown[r["frame"]].append(r["t"])
    out = {}; said_of = on_all(facts, list(first.values()), text, on_frame)
    for i, f in enumerate(facts):
        found = {k: s[i] for k, s in zip(first, said_of)}; yes = [r["frame"] for k, r in first.items() if found[k]]; open_ = [r["frame"] for k, r in first.items() if found[k] is None]
        answer = said.get(f["id"]); how = f["find"]["how"]
        if how == "text" and not yes and not open_:            # the text recognition may have misread a letter: where most of it is
            parts = {k: sum(bool(re.search(p, normalise(text[k[0]]))) for p in f["find"]["all"]) for k in first}; most = max(parts.values(), default=0)
            open_ = [r["frame"] for k, r in first.items() if most and parts[k] == most][:50]; how = "not found; the frames have most of the text" if open_ else how
        if answer:
            yes, open_, how = (list(answer.get("frames") or yes) if answer["seen"] else []), [], "confirmed by eye" if answer["seen"] else "not seen by eye"
        yes, open_ = list(dict.fromkeys(yes)), list(dict.fromkeys(open_)); at = sorted(t for x in yes for t in shown.get(x, []))
        out[f["id"]] = {"how": how, "frames": yes, "to_look_at": open_, "seconds": round(sum(time[x] for x in yes), 1), "first": at[0] if at else None, "last": at[-1] if at else None}
    return out


def judge(questions: dict[str, dict], facts: dict[str, dict]) -> dict[str, dict]:
    """question -> valid or not, and why not"""
    out = {}
    for q in questions.values():
        ids = q.get("fact_ids") or []; unknown = [i for i in ids if i not in facts]; why = ""
        if unknown:
            why = "there is no such fact: " + ", ".join(unknown)
        elif q["kind"] == "no_answer":
            seen = [i for i in ids if facts[i]["frames"]]; why = "it was on the screen: " + ", ".join(seen) if seen else ""
        elif not ids:
            why = "it names no fact, so nothing can be checked"
        else:
            lost = [i for i in ids if not facts[i]["kept"]]
            if lost:
                why = "on no frame that the memories got: " + ", ".join(i + (" (has to be looked at)" if facts[i]["to_look_at"] else " (was on the screen, but on no kept frame)" if facts[i]["frames"] else "") for i in lost)
        out[q["id"]] = {"valid": not why, **({"why": why} if why else {})}
    return out


def to_look_at(facts: list[dict], found: dict[str, dict], questions: dict[str, dict], rows: list[dict], kept: list[str]) -> list[dict]:
    """The facts of the questions, each with a few frames, the ones that stood longest first."""
    time: dict[str, float] = defaultdict(float); info = {}; needed = defaultdict(list); jobs = []; out = []; order = {f: i for i, f in enumerate(kept)}
    for r, s in stretches(rows):
        time[r["frame"]] += s; info.setdefault(r["frame"], r)
    for q in questions.values():
        for i in q.get("fact_ids") or []:
            needed[i].append(q["id"])
    for f in facts:
        if f["id"] not in needed:
            continue
        x = found[f["id"]]; pool = [n for n in (x["frames"] or x["to_look_at"]) if n in order] or x["frames"]; best = sorted(sorted(pool, key=lambda n: -time[n])[:FRAMES_TO_SHOW])
        shown = [{"frame": n, "t": info[n]["t"], "title": info[n]["title"], "seconds": round(time[n], 1)} for n in best]; jobs += [(s, {"frame": s["frame"], "all": f["find"].get("all", [])}) for s in shown if f["find"]["how"] == "text"]
        out.append({"fact": f["id"], "value": f["value"], "says": f.get("says", ""), "place": f.get("place", ""), "found_by": x["how"], "for_questions": needed[f["id"]], "frames": shown})
    if jobs:
        for (s, _), box in zip(jobs, json.loads(in_image("/bench/where.py", given=json.dumps([j for _, j in jobs])))):
            s["box"] = box
    return out


def task(world: Path) -> str:
    """What the agent was told, and the list of jobs as it lay on the desktop. Every condition gets it with the question."""
    jobs = json.loads((world / "jobs.json").read_text(encoding="utf-8"))["jobs"]; return json.loads((world / "world.json").read_text(encoding="utf-8"))["instruction"].strip() + "\nThe list on the desktop at the beginning:\n" + "\n".join(f"- {j['line']}" for j in jobs if j.get("line"))


def stands_in(text: str, fact: dict, on_frame) -> bool:
    """Does the task tell this fact? Its rule must find it there, whatever the window; and because some rules rest on the title of
    the window alone, at least half of the words and numbers of its value must be there too."""
    have = set(words(text)); value = [w for w in words(str(fact["value"])) if w not in STOP]
    return fact["find"]["how"] == "text" and bool(value) and 2 * sum(w in have for w in value) >= len(value) and bool(on_frame({**fact, "find": {**fact["find"], "title": None}}, None, text, ""))


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.path.insert(0, str(ROOT)); from loop.world.find import on_frame
    file = QUESTIONS / "questions_v2.json"; spec = json.loads(file.read_text(encoding="utf-8")); questions = {q["id"]: q for q in spec["questions"]}; facts = json.loads((Path(sys.argv[1]) / "facts.json").read_text(encoding="utf-8"))["facts"] + spec.get("facts_of_the_run", [])
    rows = ticks(); text = texts(rows); batches = [json.loads(b) for b in (STREAM / "batches" / "day_1.jsonl").read_text(encoding="utf-8").splitlines()]; of = defaultdict(list)
    for b in batches:
        for f in b["frames"]:
            of[f["frame"]].append(b["id"])
    watcher = json.loads((STREAM / "batches" / "watcher.json").read_text()); eye = STREAM / "by_eye"; answers = eye / "answers.json"; said = json.loads(answers.read_text(encoding="utf-8")) if answers.exists() else {}
    found = look(facts, rows, text, on_frame, said)
    for x in found.values():
        x["kept"] = [f for f in x["frames"] if f in of]; x["batches"] = list(dict.fromkeys(b for f in x["kept"] for b in of[f])); x["watcher"] = any(f in watcher["frames"] for f in x["frames"])
    given = task(Path(sys.argv[1])); told = [f["id"] for f in facts if stands_in(given, f, on_frame)]; asked = {i: [q["id"] for q in questions.values() if i in (q.get("fact_ids") or [])] for i in told}
    verdict = judge(questions, found); void = {k: v["why"] for k, v in verdict.items() if not v["valid"]}; placed = [f["id"] for f in facts if f not in spec.get("facts_of_the_run", [])]; some = lambda test: [i for i in placed if test(found[i])]
    counts = {"placed": len(placed), "on_screen": len(some(lambda x: x["frames"])), "on_kept_frames": len(some(lambda x: x["kept"])), "missed_between_two_looks": some(lambda x: x["frames"] and not x["kept"]), "only_the_eye_can_tell": some(lambda x: x["to_look_at"] and not x["frames"] and x["how"] == "eye"), "not_found_but_a_part_of_the_text_was": some(lambda x: x["to_look_at"] and not x["frames"] and x["how"] != "eye"),
              "the_released_watcher_would_have": len(some(lambda x: x["watcher"])), "lost_by_the_released_watcher": some(lambda x: x["kept"] and not x["watcher"])}
    (STREAM / "evidence.json").write_text(json.dumps({"counts": counts, "told_in_the_task": asked, "questions": verdict, "facts": {k: {**x, "frames": len(x["frames"]), "to_look_at": len(x["to_look_at"]), "kept": len(x["kept"]), "example": next(iter(x["kept"] or x["frames"]), None)} for k, x in found.items()}}, indent=1, ensure_ascii=False))
    (file.parent / "void.json").write_text(json.dumps(void, indent=1, ensure_ascii=False)); (file.parent / "captured_v2.json").write_text(json.dumps({"questions": {q["id"]: {f["id"]: {"in_batch": q["id"] not in void} for f in q["facts"]} for q in questions.values()}, "frames": {i: found[i]["kept"] for i in sorted({i for q in questions.values() for i in q.get("fact_ids") or [] if i in found})}}, indent=1))
    (file.parent / "task.txt").write_text(given + "\n", encoding="utf-8"); eye.mkdir(exist_ok=True); (eye / "list.json").write_text(json.dumps({"how": __doc__.split("\n\n")[2], "facts": to_look_at(facts, found, questions, rows, list(of))}, indent=1, ensure_ascii=False)); freeze()
    print(json.dumps({k: v if isinstance(v, int) else f"{len(v)}: {', '.join(v[:12])}" for k, v in counts.items()}, indent=1)); print(f"{len(questions) - len(void)} of {len(questions)} questions are valid", *(f"void {k}: {w}" for k, w in void.items()), sep="\n")
    for i, ids in asked.items():
        if ids:
            print(f"LOOK AT fact {i}, needed for {', '.join(ids)}: it stands in the task, which every condition gets, so nobody needs a memory for it")


if __name__ == "__main__":
    main()
