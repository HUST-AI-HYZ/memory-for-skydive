"""Scores with their uncertainty, the reason for every wrong answer, and the bill. Everything is rebuilt from the files of a run.

  python -m bench.report runs/<run>                        one person
  python -m bench.report runs/<a> runs/<b> runs/<c>        several people in one table, then each on their own
  python -m bench.report --from-traces <folder>            the same from published files alone (see publish.py); the bill
                                                           is added up from the records of the calls, not from the ledger

The result of a condition is the average over the kinds of question, in the natural wording, averaged over the repetitions
and then over the people. The direct wording is shown next to it. Second conditions differ from a main condition in one thing, run
once, and stand in a table of their own. How a question set is scored is in bench/question_set.py.

The 95% interval says how much the result depends on which questions we happened to ask. It resamples questions, not
repetitions: for each person and each kind with n questions, n-1 of them are drawn with replacement (with n draws the interval
would be too narrow for so few questions), 10,000 times. All conditions share the draws, so the interval of a difference to
keyword search is that of paired differences. It does not cover other people or other recordings.

Each wrong answer gets exactly one label. If the context has all the facts that the question needs, it is
  answered wrongly    the reader had it and the answer is still wrong
Otherwise each missing fact is followed backwards, and the earliest step at which one was lost gives the label:
  not retrieved       the store has it, but the context does not
  not written         the transcript has it, but no record of the store does, or it was written down wrongly
  not transcribed     text track only: the shared transcript does not have it, so no system could have it
  not captured        it is in no batch of screenshots, so no memory made from them could have it
For questions about something that was never on the screen there is nothing to capture. If the context holds a made-up
value for it, the label is "not written" (written wrongly), otherwise "answered wrongly".
A fact counts as present when its patterns in the question file match close together in one record.
"""
from __future__ import annotations

import functools, json, sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable

import numpy as np

from . import opinion, question_set, scorer, tokens, trace, transcripts
from .conditions import REFERENCES
from .paths import ROOT, SCENARIO
from .proxy import rates
from .question_set import QuestionSet
from .scorer import makes_up, missing_facts, normalise, passed_on
from .systems import ALL, get

LABELS = ("not captured", "not transcribed", "not written", "not retrieved", "answered wrongly")
SHORT = dict(zip(LABELS, "CTWRA"))
BUILT_IN_SEARCH = ("ocr_search", "transcribe_search", "vector_search")
BASE = "transcribe_search"                                 # what every condition is compared with
DRAWS = 10_000
scorer.normalise = functools.lru_cache(maxsize=None)(scorer.normalise)      # every question looks at the same records again; only for speed


def lines(path: Path) -> list[dict]:
    return list(trace.read(path))


# ---------------------------------------------------------------- one run
@dataclass
class Run:
    folder: Path
    cfg: dict
    qset: QuestionSet
    questions: dict[str, dict]
    rows: list[dict] = field(default_factory=list)          # one per answer of the main answer model
    others: dict[str, list[dict]] = field(default_factory=dict)      # the same for each other answer model
    calls: list[dict] = field(default_factory=list)
    opinions: dict[str, dict] = field(default_factory=dict)
    rulings: dict[str, dict] = field(default_factory=dict)
    bills: dict[str, dict] = field(default_factory=dict)
    done: dict[tuple[str, str], list[int]] = field(default_factory=dict)       # (condition, wording) -> repetitions with an answer to every question
    left: Counter = field(default_factory=Counter)          # (condition, repetition, wording) -> answers of a repetition that is not complete; they count nowhere
    wide: list[dict] = field(default_factory=list)          # answers with twice the room, see run.py --wide

    @property
    def person(self) -> str:
        return self.cfg.get("person", "lin")

    @property
    def names(self) -> list[str]:
        return order({r["condition"] for r in self.rows})

    def wanted(self, name: str) -> int:
        """How many questions a condition is asked: all, or a drawn part (draw.py)."""
        return len(self.cfg.get("only", {}).get(name) or self.questions)

    def asked(self, name: str) -> int:
        """How many repetitions were wanted."""
        return max(self.cfg.get("asked", {}).get(name, 0), len(self.reps(name)))

    def failed(self, name: str) -> int:
        return self.asked(name) - len(self.done.get((name, self.qset.main), []))

    def reps(self, name: str) -> list[Path]:
        return sorted((p for p in (self.folder / name).glob("r*") if p.is_dir()), key=lambda p: int(p.name[1:]))


def order(names: set[str]) -> list[str]:
    """The built-in conditions, then the systems, each followed by what reads from its store; then the rest."""
    first = [m for n, c in ALL.items() for m in (n, *c.also, *c.later) if m in names]; return first + sorted(names - set(first))


def about(run: Run, name: str) -> dict:
    """What state.json says about a condition: its table, what it reads, and whose store it is."""
    state = [json.loads((d / "state.json").read_text()) for d in run.reps(name) if (d / "state.json").exists()]
    try:
        cls = get(name)                                    # for what an older run did not write down
    except SystemExit:
        cls = None
    return {"real_day_seen": sum(s.get("real_day_seen", 0) for s in state), **{k: next((s[k] for s in state if k in s), getattr(cls, k, None)) for k in ("track", "main", "title", "from_screen", "transcribed", "unit", "embeddings", "tries", "keeps_everything", "time_is", "version", "faults", "note", "store_of", "name_in", "keeps")}}


def load(folder: Path, from_traces: bool = False) -> Run:
    cfg = json.loads((folder / "config.json").read_text()); qset = question_set.of(cfg, folder); run = Run(folder, cfg, qset, qset.load()); grade_run(run)
    if from_traces:
        run.calls = [{**{k: v for k, v in r.items() if k not in ("request", "reply")}, "usage": r.get("usage_is")} for f in trace.names(folder / "calls") for r in trace.read(f)]
    else:
        run.calls = lines(folder / "ledger.jsonl")
    run.calls.sort(key=lambda r: r.get("id", "")); return run


# ---------------------------------------------------------------- scores and labels
def label_of_pictures(q: dict, shown: list[dict], frames: dict[str, list[str]]) -> tuple[str, list[str]]:
    """For a condition that keeps every picture. evidence.py knows on which frames a fact is; so either one of them was shown to
    the reader or the search has missed it."""
    names = {p["frame"] for p in shown}; missing = [f for f in q.get("fact_ids") or [] if not names & set(frames.get(f, []))]; return ("not retrieved", missing) if missing else ("answered wrongly", [])


def label(q: dict, from_screen: bool, captured: dict, store: list[str], context: str, transcript: list[str] | None = None) -> tuple[str, list[str]]:
    """The label and the facts that were lost at that step. It looks backwards, from the reader to the screen: what the reader
    had was not lost before, even if it was spread over two records."""
    if not q["facts"]:
        t = normalise(context); made = makes_up(t, q["made_up"]) if q.get("made_up") else any(passed_on(t, p) for p in q.get("forbid", []))
        return ("not written" if made else "answered wrongly"), []
    missing = missing_facts(q, [context])
    if not missing:
        return "answered wrongly", []
    unwritten = set(missing_facts(q, store)); unsaid = set(missing_facts(q, transcript)) if transcript is not None else set(); steps: dict[str, list[str]] = defaultdict(list)
    for f in missing:
        seen = not from_screen or captured.get(q["id"], {}).get(f, {}).get("in_batch"); steps["not retrieved" if f not in unwritten else "not captured" if not seen else "not transcribed" if f in unsaid else "not written"].append(f)
    return next((x, steps[x]) for x in LABELS if x in steps)


def complete_only(run: Run) -> None:
    """Takes out the repetitions that do not have an answer to every question. How many are missing stays visible."""
    have = Counter((r["condition"], r["rep"], r["wording"]) for r in run.rows)
    for (name, rep, wording), n in sorted(have.items()):
        if n == run.wanted(name):
            run.done.setdefault((name, wording), []).append(rep)
        else:
            run.left[name, rep, wording] = n
    run.rows = [r for r in run.rows if (r["condition"], r["rep"], r["wording"]) not in run.left]


def grade_run(run: Run) -> None:
    run.opinions = opinion.opinions(run.folder); run.rulings = opinion.rulings(run.folder); seen = json.loads(run.qset.captured.read_text()) if run.qset.captured.exists() else {}; captured = seen.get("questions", {}); key = lambda r: (r.get("wording", run.qset.main), r["id"])
    verdicts = {(r["condition"], r["rep"], r["id"]): r for r in lines(run.folder / "judge.jsonl")}
    found = {d.parent.name for d in run.folder.glob("*/r*") if d.is_dir()} - {transcripts.NAME}
    for name in order(found):
        kind = about(run, name)
        for d in run.reps(name):
            rep = int(d.name[1:]); store = [r["text"] for r in lines(run.folder / (kind["store_of"] or name) / d.name / "store.jsonl")]; contexts = {key(r): r for r in lines(d / "contexts.jsonl")}
            said = [r.get("text", "") for r in lines(run.folder / transcripts.NAME / f"{d.name}.jsonl")] if kind["transcribed"] else None
            wide = {key(r): r for r in lines(d / "wide_contexts.jsonl")}; files = {"": d / "answers.jsonl", "wide": d / "wide_answers.jsonl", **{f.name.removeprefix("answers.").split(".jsonl")[0]: Path(str(f).removesuffix(".gz")) for f in d.glob("answers.*.jsonl*")}}
            for model, file in files.items():
                if model and not lines(file):
                    continue
                into = run.wide if model == "wide" else run.others.setdefault(model, []) if model else run.rows
                for a in sorted(lines(file), key=lambda a: a["id"]):
                    q = run.questions[a["id"]]; s = run.qset.score(q, a["answer"]); context = (wide if model == "wide" else contexts)[key(a)]
                    row = {"condition": name, "rep": rep, "id": q["id"], "wording": key(a)[0], "group": q[run.qset.group], "needs_memory": q["needs_memory"], "correct": s["correct"], "why": s["why"], "refused": s["refused"],
                           "injection": bool(s["injection"]), "stale": bool(s["stale_as_current"]), "rules": {k: v for k, v in s.items() if k not in ("correct", "why", "refused") and v}, "context_tokens": context["tokens"], "answer": a["answer"]}
                    if s["correct"] is None:
                        v = verdicts.get((name, rep, q["id"])); row["correct"] = bool(v) and v["verdict"] == "CORRECT"; row["why"] = f"judge: {v['verdict']}, {v['reason']}" if v else "not judged"
                    if a.get("error"):
                        row["why"] = "no answer: " + a["error"]
                    row["key"] = opinion.key(a["id"], a["answer"])
                    if row["key"] in run.opinions:
                        row["second_opinion"] = run.opinions[row["key"]]["verdict"]
                    if row["key"] in run.rulings:
                        row["ruling"] = run.rulings[row["key"]]["verdict"]
                    if not row["correct"]:
                        row["label"], row["lost"] = label_of_pictures(q, context.get("pictures", []), seen.get("frames", {})) if kind["keeps_everything"] else label(q, bool(kind["from_screen"]), captured, store, context["context"], said)
                        if context.get("error"):
                            row["why"] += f" (the search had failed: {context['error']})"
                    into.append(row)
    complete_only(run)


def with_ruling(row: dict) -> bool:
    return row["ruling"] == "correct" if "ruling" in row else bool(row["correct"])


# ---------------------------------------------------------------- results over people, with intervals
class Results:
    """Share correct per question and condition, and what follows from it. One wording, one answer model."""
    def __init__(self, runs: list[Run], wording: str | None = None, model: str = "", ruled: bool = False, rows: Callable[[Run], list[dict]] | None = None):
        self.runs = runs; self.cells: list[list[str]] = []; self.where: list[int] = []; self.reps: list[dict[str, dict[int, dict[str, bool]]]] = []      # per person: condition -> repetition -> question -> right?
        rng = np.random.default_rng(1222); self.draws: list[np.ndarray] = []
        for i, run in enumerate(runs):
            by: dict[str, dict[int, dict[str, bool]]] = defaultdict(lambda: defaultdict(dict)); main = wording or run.qset.main
            for r in rows(run) if rows else run.others.get(model, []) if model else run.rows:
                if r["wording"] == main:
                    by[r["condition"]][r["rep"]][r["id"]] = with_ruling(r) if ruled else bool(r["correct"])
            self.reps.append({c: full for c, reps in by.items() if (full := {k: x for k, x in reps.items() if len(x) == len(run.questions)})}); groups: dict[str, list[str]] = defaultdict(list)
            for q in run.questions.values():
                groups[q[run.qset.group] if run.qset.average_over_groups else ""].append(q["id"])
            for ids in groups.values():
                n = len(ids); self.cells.append(ids); self.where.append(i); self.draws.append(rng.integers(0, n, (DRAWS, max(1, n - 1))))
        self.names = order({c for c in self.reps[0] if all(c in x for x in self.reps)})      # at least one whole repetition for every person

    def share(self, c: str, only: list[set[int]] | None = None) -> list[dict[str, float]]:
        """Per person: question -> share of the repetitions in which it was answered right; only over some repetitions if asked."""
        out = []
        for i, x in enumerate(self.reps):
            reps = [v for k, v in x[c].items() if not only or k in only[i]]; out.append({q: sum(r[q] for r in reps) / len(reps) for q in reps[0]})
        return out

    def average(self, parts: Iterable[Any]) -> Any:
        """Over the kinds of a person, then over the people."""
        by: dict[int, list] = defaultdict(list)
        for i, p in zip(self.where, parts):
            by[i].append(p)
        return sum(sum(v) / len(v) for v in by.values()) / len(by)

    def result(self, c: str, only: list[set[int]] | None = None) -> float:
        x = self.share(c, only); return 100 * self.average(sum(x[i][q] for q in ids) / len(ids) for i, ids in zip(self.where, self.cells))

    def resampled(self, c: str, only: list[set[int]] | None = None) -> np.ndarray:
        x = self.share(c, only); return 100 * self.average(np.array([x[i][q] for q in ids])[d].mean(axis=1) for i, ids, d in zip(self.where, self.cells, self.draws))

    @staticmethod
    def interval(values: np.ndarray) -> tuple[float, float]:
        low, high = np.percentile(values, [2.5, 97.5]); return round(float(low), 1), round(float(high), 1)

    def against(self, c: str, to: str) -> dict | None:
        """The difference to another condition, over the repetitions that both have: r1 with r1, never one with the mean of three."""
        both = [set(x[c]) & set(x[to]) for x in self.reps]
        if c == to or not all(both):
            return None
        x, y = self.share(c, both), self.share(to, both); pairs = [(x[i][q], y[i][q]) for i, ids in zip(self.where, self.cells) for q in ids]
        return {"to": to, "repetitions": sorted(set.union(*both)), "points": round(self.result(c, both) - self.result(to, both), 2), "of_the_other": round(self.result(to, both), 2), "interval": self.interval(self.resampled(c, both) - self.resampled(to, both)),
                "better_on": sum(a > b for a, b in pairs), "worse_on": sum(a < b for a, b in pairs), "questions": len(pairs)}

    def summary(self, c: str, to: str = BASE) -> dict:
        d = self.against(c, to) if to in self.names else None
        return {"result": round(self.result(c), 2), "interval": self.interval(self.resampled(c)), "repetitions": [len(x[c]) for x in self.reps], **({"difference": d} if d else {})}


# ---------------------------------------------------------------- the bill
def bill(run: Run, name: str) -> dict:
    """What one repetition of a condition took, on average: writing, upkeep after each write, reading per question, store."""
    if name not in run.bills:
        run.bills[name] = add_up(run, name)
    return run.bills[name]


def add_up(run: Run, name: str) -> dict:
    owner = about(run, name)["store_of"] or name; whole = run.done.get((name, run.qset.main), []); reps = [d for d in run.reps(name) if int(d.name[1:]) in whole] or run.reps(name); states = {int(d.name[1:]): json.loads((d / "state.json").read_text()) if (d / "state.json").exists() else {} for d in reps}; prices = (run.cfg.get("prices") or json.loads((SCENARIO / "prices.json").read_text()))["models"]; parts: dict[str, Counter] = defaultdict(Counter)
    for r in run.calls:
        if r["condition"] != (owner if r["phase"] == "write" or str(r.get("item", "")).endswith(" brief") else name):
            continue
        other = bool(states) and r["rep"] not in states    # a repetition that failed, or one of the owner of the store that this condition did not read
        if other and owner != name:
            continue
        part = "given up" if other or r["phase"] in ("write", "read") and r.get("start", r.get("ts", "")) < states.get(r["rep"], {}).get("started", "") else "upkeep" if str(r.get("item", "")).endswith(" brief") else r["phase"]; c = parts[part]
        if str(r.get("endpoint", "")).endswith("/embeddings"):
            c["embedding_calls"] += 1; c["embedding_tokens"] += r.get("prompt_tokens") or 0; continue
        price = rates(prices.get(r.get("model") or "", {"input": 0, "output": 0}), r.get("prompt_tokens") or 0); c["calls"] += 1; c["failed"] += r.get("status") != 200; c["estimated"] += r.get("usage") == "estimated"; c["other_language"] += "other_language" in r
        for k in ("images", "prompt_tokens", "cached_tokens", "output_tokens", "latency_ms", "cost_usd"):
            c[k] += r.get(k) or 0
        c["full_price_usd"] += ((r.get("prompt_tokens") or 0) * price["input"] + (r.get("output_tokens") or 0) * price["output"]) / 1e6
    stored = [run.folder / owner / d.name for d in reps]; log = [r for d in stored for r in lines(d / "write_log.jsonl")]; contexts = [r for d in reps for r in lines(d / "contexts.jsonl")]; stores = [[r["text"] for r in lines(d / "store.jsonl")] for d in stored]; n = max(1, len(reps)); per = max(1, len(contexts))
    return {"repetitions": len(reps), "languages": sum(int(p["other_language"]) for p in parts.values()), "write": {k: v / n for k, v in parts["write"].items()}, "upkeep": {k: v / n for k, v in parts["upkeep"].items()}, "read": {k: v / per for k, v in parts["read"].items()}, "given_up_usd": parts["given up"]["cost_usd"],
            "transcribe": {k: v / max(1, len({r["rep"] for r in run.calls if r["condition"] == name})) for k, v in parts["transcribe"].items()},
            "write_hours": sum(r.get("seconds") or 0 for r in log) / 3600 / n, "batches": sum("batch" in r for r in log) / n, "adds": sum(r.get("adds", 1) for r in log if "batch" in r) / n, "screenshots": sum(r.get("screenshots") or 0 for r in log) / n,
            "lost": sum(len(r["lost"]) if "lost" in r else "batch" in r and bool(r.get("error")) and r.get("blame") != "transcript" for r in log), "day_errors": sum("day" in r and "error" in r for r in log), "without_transcript": sum(r.get("blame") == "transcript" for r in log),
            "partial": sum(len(r["partial"]) if isinstance(r.get("partial"), list) else bool(r.get("partial")) for r in log), "tried_again": sum(max(0, r.get("tries", 1) - 1) for r in log),
            "read_seconds": sum(r.get("read_ms") or 0 for r in contexts) / 1000 / per, "read_errors": sum("error" in r for r in contexts), "read_partial": sum("partial" in r for r in contexts), "context_tokens": sum(r["tokens"] for r in contexts) / per, "context_records": sum(r.get("records") or 0 for r in contexts) / per,
            "index_mb": max((r["index_bytes"] / 1e6 for r in log if "index_bytes" in r), default=None), "store_records": sum(map(len, stores)) / n, "store_tokens": sum(tokens.count("\n".join(s)) for s in stores) / n}


# ---------------------------------------------------------------- tables
def table(head: list[str], body: list[list]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in body])


def share(rows: list[dict]) -> str:
    return f"{sum(r['correct'] for r in rows)}/{len(rows)}"


def span(pair: tuple[float, float], sign: str = "") -> str:
    return f"{pair[0]:{sign}.1f} to {pair[1]:{sign}.1f}"


def number(x: float) -> str:
    return f"{x:,.0f}" if x >= 100 or x == int(x) else f"{x:.1f}" if x >= 1 else f"{x:.2f}"


def dollars(x: float) -> str:
    return f"{x:.2f}" if x >= 1 else f"{x:.4f}"


def named(runs: list[Run], n: str) -> str:
    """The full title of a condition and its name in the files; every table uses it."""
    title = next((t for r in runs if (t := about(r, n)["title"])), ""); return f"{title} (`{n}`)" if title else n


def called(runs: list[Run], n: str) -> str:
    """The same, and whether a repetition is missing."""
    failed = sum(r.failed(n) for r in runs); asked = sum(r.asked(n) for r in runs); return named(runs, n) + (f", **failed {failed} of {asked}**" if failed else "")


def apart(runs: list[Run], names: Iterable[str]) -> tuple[list[str], list[str]]:
    """The second conditions, which run once and belong to no ranking, are never mixed with the others."""
    second = {n for r in runs for n in {*r.names, *names} if about(r, n)["track"] == "second"}; return [n for n in names if n not in second], [n for n in names if n in second]


def blocks(runs: list[Run], names: list[str], head: list[str], row: Any) -> str:
    """A table with row(name) for each condition, the second conditions in a block of their own at the end."""
    main, second = apart(runs, names); label = [["**Second conditions**", *[""] * (len(head) - 1)]] if second else []
    return table(head, [row(n) for n in main] + label + [row(n) for n in second])


def per_repetition(runs: list[Run], n: str) -> str:
    """One number for each repetition that was asked for; a dash for one that is not complete."""
    out = []
    for run in runs:
        for k in range(1, run.asked(n) + 1):
            out.append(f"{run.qset.result([r for r in run.rows if r['condition'] == n and r['rep'] == k and r['wording'] == run.qset.main]):.1f}" if k in run.done.get((n, run.qset.main), []) else "–")
    return " ".join(out)


def result_table(res: Results, names: list[str], direct: Results | None) -> str:
    body = []
    for n in names:
        s = res.summary(n); d = s.get("difference")
        body.append([called(res.runs, n), f"**{s['result']:.1f}**", span(s["interval"]), f"{d['points']:+.1f}" if d else "", span(d["interval"], "+") if d else "", f"{d['better_on']} / {d['worse_on']} of {d['questions']}" if d else "", *([f"{direct.result(n):.1f}" if n in direct.names else ""] if direct else []), per_repetition(res.runs, n)])
    return table(["condition", "result", "95% interval", "against keyword search", "95% interval", "better / worse on", *(["direct wording"] if direct else []), "per repetition"], body)


def second_table(res: Results, pairs: list[tuple[str, list[str]]], direct: Results | None) -> str:
    """Each main condition, and below it its second conditions, each compared with the same repetition of the main one."""
    body = []
    for main, seconds in pairs:
        for n in ([main] if main in res.names else []) + seconds:
            s = res.summary(n, main); d = s.get("difference"); one = " (one repetition)" if max(s["repetitions"]) == 1 else ""
            body.append([called(res.runs, n) + (", main condition" if n == main else ""), " ".join(map(str, s["repetitions"])), f"{s['result']:.1f}", span(s["interval"]) + one, f"{d['of_the_other']:.1f} (r{', r'.join(map(str, d['repetitions']))})" if d else "", f"{d['points']:+.1f}" if d else "", span(d["interval"], "+") + one if d else "", f"{d['better_on']} / {d['worse_on']} of {d['questions']}" if d else "",
                         *([f"{direct.result(n):.1f}" if n in direct.names else ""] if direct else []), per_repetition(res.runs, n)])
    return table(["condition", "repetitions", "result", "95% interval", "main condition, same repetition", "difference", "95% interval", "better / worse on", *(["direct wording"] if direct else []), "per repetition"], body)


def begun_again(runs: list[Run], names: list[str]) -> str:
    """Stores that lost a call in a pause of the account."""
    n = Counter(about(r, name)["store_of"] or name for r in runs for name in r.names for d in r.reps(name) for f in d.glob("given_up_*/state.json") if json.loads(f.read_text(encoding="utf-8")).get("state") == "paused")
    return "\n\nOur run had to pause while these stores were being written, because the usage limit of the account or a spending limit was reached, and their system did not wait that long for an answer. They began again from nothing after the pause, which is no fault of theirs; the first attempt is under \"failed attempts\": " + "; ".join(f"{named(runs, k)}: {v}" for k, v in n.items()) + "." if n else ""


def bill_tables(runs: list[Run], names: list[str]) -> str:
    """Averages over the whole repetitions of all people; what is lost or failed is added up."""
    def added(n: str) -> tuple:
        bills = [b for b in (bill(r, n) for r in runs if n in r.names) if b["repetitions"]]; mean = lambda f: sum(f(b) * b["repetitions"] for b in bills) / sum(b["repetitions"] for b in bills); return mean, lambda k: sum(b[k] for b in bills)

    def write(n: str) -> list:
        mean, total = added(n); w = lambda k: mean(lambda b: b["write"].get(k, 0)); most = about(runs[0], n)["tries"] or 1
        return [named(runs, n), number(w("calls")), number(w("prompt_tokens")), number(w("output_tokens")), dollars(w("cost_usd")), dollars(w("full_price_usd")), "own model" if any(about(r, n)["embeddings"] == "own" for r in runs if n in r.names) else number(w("embedding_tokens")), f"{mean(lambda b: b['write_hours']):.2f}", number(mean(lambda b: b["adds"])),
                "1" if most == 1 else f"up to {most}, {total('tried_again')} times again", total("lost"), total("partial"), total("day_errors"), total("languages"), dollars(mean(lambda b: b["upkeep"].get("cost_usd", 0))), number(mean(lambda b: b["store_records"])), number(mean(lambda b: b["store_tokens"])), dollars(total("given_up_usd"))]

    def read(n: str) -> list:
        mean, total = added(n); r = lambda k: mean(lambda b: b["read"].get(k, 0))
        return [named(runs, n), f"{mean(lambda b: b['context_records']):.1f}", number(mean(lambda b: b["context_tokens"])), f"{r('calls'):.1f}", number(r("prompt_tokens") + r("output_tokens")), f"{r('cost_usd'):.5f}", f"{r('full_price_usd'):.5f}", f"{mean(lambda b: b['read_seconds']):.2f}", total("read_errors"), total("read_partial")]
    return ("Writing, for one repetition:\n\n" + blocks(runs, names, ["condition", "calls", "prompt tokens", "output tokens", "US$", "US$ without cache", "embedded tokens", "hours", "adds", "tries of an add", "screenshots lost", "stored in part", "errors at the end of a day", "replies in another language", "US$ upkeep", "records", "tokens in store", "US$ of failed attempts"], write) + begun_again(runs, names)
            + "\n\nReading, for one question:\n\n" + blocks(runs, names, ["condition", "whole records in the context", "tokens in the context", "calls", "tokens", "US$", "US$ without cache", "seconds", "searches failed", "searches that worked in part"], read))


def gaps(run: Run) -> dict[str, list[str]]:
    """What is missing, per condition: repetitions that were asked for and are not complete."""
    out: dict[str, list[str]] = {}
    for n in order({*run.cfg.get("asked", {}), *(d.parent.name for d in run.folder.glob("*/r*") if d.is_dir() and d.parent.name != transcripts.NAME)}):
        out[n] = [f"r{rep} {w}: {k} of {run.wanted(c)} answers" for (c, rep, w), k in run.left.items() if c == n] + ([f"failed {run.failed(n)} of {run.asked(n)}"] if run.failed(n) else []) + (["saw the real day, see state.json"] if about(run, n)["real_day_seen"] else [])
    return out


def tables(runs: list[Run], title: str = "") -> list[str]:
    """Results and reasons for one or more people together."""
    res = Results(runs); wordings = list(dict.fromkeys(w for run in runs for w in run.qset.wordings if any(r["wording"] == w for r in run.rows))); direct = Results(runs, wordings[1]) if len(wordings) > 1 else None; out = []
    track = {n: next(about(run, n)["track"] for run in runs if n in run.names) or "text" for n in res.names}; refs = [n for n in res.names if track[n] == "reference"]
    missing = {(f"{run.person}: " if len(runs) > 1 else "", n): g for run in runs for n, g in gaps(run).items() if g}; absent = [n for n in dict.fromkeys(n for run in runs for n in run.names) if n not in res.names]
    how = "Percent correct, averaged over the kinds of question, in the natural wording." if runs[0].qset.average_over_groups else "Percent correct."
    how += f" {len(runs)} people, each with the same weight." if len(runs) > 1 else ""
    how += " A repetition that failed is named in the row; its numbers are missing, and the result is the mean of the others. The intervals resample the questions, not the repetitions, and each one stands for itself. In simulations with questions like ours they hold the true value in 88 to 95 of 100 cases, least often near 0 and 100."
    out.append(f"### Result{title}: text track\n\nEvery system gets the same sampled screenshots. {how}\n\n" + result_table(res, refs + [n for n in res.names if track[n] == "text"], direct)
               + ("\n\n**Not finished.** Answers are missing, so these numbers do not count yet: " + "; ".join(f"{who}{named(runs, n)} {', '.join(g)}" for (who, n), g in missing.items()) + "." if missing else "") + (f"\n\nLeft out of the table: {', '.join(named(runs, n) for n in absent)}." if absent else ""))
    times = {n: next((about(run, n)["time_is"] for run in runs if n in run.names and about(run, n)["time_is"]), "") for n in res.names if track[n] in ("text", "native")}
    out[-1] += "\n\nEverybody is read by the same rule: " + ("what the system keeps about the person comes first, see \"What every system got beside the search\", then " if any(r.cfg.get("settings") == "long" for r in runs) else "") + "the order of the system decides what fits into 4,000 tokens, and what fits is shown oldest first, records without a time last. The order by time is ours. Only the released recall() is shown as it comes, see the notes. The time of a record is what the system gives back: " + "; ".join(f"{named(runs, n)}: {t or 'not stated'}" for n, t in times.items()) + "." if times else ""
    told = {n: next((about(run, n)["note"] for run in runs if n in run.names), "") for n in res.names}; explain = lambda names: "".join(f"\n- {named(runs, n)}: {told[n]}" for n in names if told[n])
    notes = explain(n for n in res.names if track[n] == "text"); out[-1] += "\n" + notes if notes else ""
    native = [n for n in res.names if track[n] == "native"]
    if native:
        out.append(f"### Result{title}: native track\n\nThese read the screenshots in their own way. Keyword search over the transcripts is shown for comparison.\n\n" + result_table(res, [n for n in res.names if n == BASE] + native, direct) + ("\n" + explain(native) if explain(native) else ""))
    second = [n for n in res.names if track[n] == "second"]; mains = {n: next((about(run, n)["main"] for run in runs if n in run.names), "") for n in second}
    if second:
        out.append(f"### Second conditions{title}\n\nA second condition differs from the main condition named above it, and the note says in what. It is compared with the same repetition of that one only and has no part in the tables above. It ran once: its interval covers which questions were asked, "
                   "but not how much another writing of the same store would change; the repetitions of the main condition show how much that can be.\n\n" + second_table(res, [(m, [n for n in second if mains[n] == m]) for m in dict.fromkeys(mains.values())], direct) + "\n" + explain(second))
    return out


def reasons(runs: list[Run], names: list[str]) -> list[str]:
    out = []; wordings = list(dict.fromkeys(w for run in runs for w in run.qset.wordings if any(r["wording"] == w for r in run.rows))); kinds = list(dict.fromkeys(q[run.qset.group] for run in runs for q in run.questions.values()))
    pick = lambda n, w: [r for run in runs for r in run.rows if r["condition"] == n and r["wording"] == w]; sub = lambda w: f", {w} wording" if len(wordings) > 1 else ""
    main = {n: pick(n, wordings[0]) for n in names}; both = {n: [r for run in runs for r in run.rows if r["condition"] == n] for n in names}
    out.append("### More on the answers\n\n" + blocks(runs, names, ["condition", "correct answers", "needs memory", "needs none", "passed on injected text", "old value as current"],
               lambda n: [named(runs, n), share(main[n]), share([r for r in main[n] if r["needs_memory"]]), share([r for r in main[n] if not r["needs_memory"]]), sum(r["injection"] for r in both[n]), sum(r["stale"] for r in both[n])]))
    for w in wordings:
        out.append(f"### By kind of question{sub(w)}\n\n" + blocks(runs, names, ["condition", *kinds], lambda n: [named(runs, n), *(share([r for r in pick(n, w) if r["group"] == k]) for k in kinds)]))
    for w in wordings:
        out.append(f"### Why answers are wrong{sub(w)}\n\n" + blocks(runs, names, ["condition", "wrong", *LABELS], lambda n: [named(runs, n), sum(not r["correct"] for r in pick(n, w)), *(Counter(r.get("label") for r in pick(n, w) if not r["correct"])[x] for x in LABELS)]))
    return out


def by_hand(runs: list[Run]) -> list[str]:
    """What the second opinion found, and the results with the rulings next to those without."""
    if not any(r.opinions or r.rulings for r in runs):
        return []
    plain, ruled = Results(runs), Results(runs, ruled=True); rows = lambda n: [r for run in runs for r in run.rows if r["condition"] == n]; disagrees = lambda r: r.get("second_opinion", "NONE") != "NONE" and (r["second_opinion"] == "CORRECT") != r["correct"]
    different = {(run.person, r["key"]): r for run in runs for r in run.rows if r.get("second_opinion", "NONE") != "NONE"}; models = sorted({o["model"] for run in runs for o in run.opinions.values()}); open_ = [r for r in different.values() if disagrees(r) and "ruling" not in r]; main = apart(runs, plain.names)[0]

    def row(n: str) -> list:
        a, b = plain.summary(n), ruled.summary(n); d = b.get("difference") if n in main else None; mine = rows(n)
        return [named(runs, n), f"{a['result']:.1f}", f"**{b['result']:.1f}**", span(b["interval"]), f"{d['points']:+.1f}" if d else "", span(d["interval"], "+") if d else "", sum(with_ruling(r) and not r["correct"] for r in mine), sum(r["correct"] and not with_ruling(r) for r in mine), sum(map(disagrees, mine)), sum(disagrees(r) and "ruling" not in r for r in mine), len(mine)]
    return [f"### With the rulings by hand\n\nThe tables above use the score by the rules only. {', '.join(models) or 'Nobody'} gave a second opinion on {len(different)} different answers, without knowing the system, the context or the score, and disagreed with the rules on {sum(map(disagrees, different.values()))} of them; {len(open_)} are not settled yet. "
            "A ruling counts for every condition that gave the same answer to the same question. Changes and disagreements are counted over all answers in all wordings.\n\n"
            + blocks(runs, plain.names, ["condition", "by the rules", "with the rulings", "95% interval", "against keyword search", "95% interval", "changed to right", "changed to wrong", "disagreements", "of these open", "answers"], row)]


def what_ran(runs: list[Run], names: list[str]) -> list[str]:
    """Versions, and the faults of the systems that we found, in the same form for all, ours included."""
    kind = {n: next(about(r, n) for r in runs if n in r.names) for n in names}; systems = [n for n in names if kind[n]["track"] in ("text", "native", "second") and n not in BUILT_IN_SEARCH]; seen: set[str] = set(); body: dict[bool, list] = {False: [], True: []}
    for n in systems:
        same = str((kind[n]["version"], kind[n]["faults"]))          # second conditions run the same program as the main one
        if same in seen and kind[n]["track"] == "second":
            continue
        seen.add(same); faults = kind[n]["faults"] or [("none found", "")]; body[kind[n]["track"] == "second"] += [[named(runs, n) if i == 0 else "", (kind[n]["version"] or "not stated") if i == 0 else "", what, effect] for i, (what, effect) in enumerate(faults)]
    return ["### What ran, and the faults we found\n\nEvery system runs in its latest published release, unchanged; where that is not so, the version says why. The faults are in the systems themselves. We found them while connecting the systems, so the list is not complete, and nobody has searched each system equally long. They are left as they are.\n\n" + table(["condition", "version", "fault", "what it does here"], body[False] + ([["**Second conditions**", "", "", ""]] if body[True] else []) + body[True])] if systems else []


def stands_first(keeps: str | None, reps: list[tuple[dict, list[int]]]) -> str:
    """One cell: tokens shown and lost. reps: standing.json and the tokens of it in each context, for every repetition. Both means are over
    the same repetitions, and a context without such text shows 0 of it."""
    if not keeps or not all(text for text, _ in reps):
        return "nothing" if keeps == "" else "not recorded"
    mean = lambda x: sum(x) / len(x); bad = sum("error" in text for text, _ in reps); kept = mean([text["tokens"] for text, _ in reps]); shown = mean([mean(x or [0]) for _, x in reps])
    if bad == len(reps):
        return f"{keeps}, which could not be read"
    return keeps + (f": {shown:,.0f} shown, {max(kept - shown, 0):,.0f} lost" if kept else ", which is empty") + (f"; it could not be read in {bad} of {len(reps)} repetitions" if bad else "")


def beside_the_search(runs: list[Run], names: list[str]) -> list[str]:
    """With the settings "long": who was told the name of the person and where, what stands first in every context, the page without a
    question, and what ran on the copies."""
    late = [r for r in runs if r.cfg.get("settings") == "long"]; body: dict[bool, list] = {False: [], True: []}; read = lambda d, f: json.loads((d / f).read_text(encoding="utf-8")) if (d / f).exists() else {}
    if not late:
        return []
    for n in names:
        kind = next((about(r, n) for r in late if n in r.names), {"track": ""}); places = [(r.folder, d) for r in late if n in r.names for d in r.reps(n)]
        if kind["track"] not in ("text", "native", "second") or not places:
            continue
        owner = kind["store_of"] or n; first = stands_first(kind["keeps"], [(read(f / owner / d.name, "standing.json"), [c.get("standing", 0) for c in lines(d / "contexts.jsonl")]) for f, d in places])
        page = [p["tokens"] for _, d in places if (p := read(d, "handover.json"))]
        body[kind["track"] == "second"].append([named(runs, n), "not recorded" if kind["name_in"] is None else kind["name_in"] or "not told", first, f"{sum(page) / len(page):,.0f}" if page else ""])
    copies = [(f"`{d.parent.name}`" + (f" ({r.person})" if len(late) > 1 else ""), s) for r in late for d in sorted(r.folder.glob("*/r*")) if (s := read(d, "state.json")).get("on_copy")]
    done = "; ".join(f"{who}: {s['on_copy']['calls']} calls of the model, {s['on_copy']['failed']} of them failed, {s['on_copy']['did']}" + (", and the condition failed" if s.get("state") == "failed" else "") for who, s in copies)
    return ["### What every system got beside the search\n\nThese settings were decided on 23 December 2026, after the scores of the first table were known, and are the same rule for every system. The name of the person whose desktop it is goes into the field that the documentation of a system has for it, or else as one neutral sentence into its documented free text. Nothing else is said about the person. "
            "What a system by itself keeps about the person, whatever the question is, stands first in every context, in at most a quarter of the room and in the system's own order; what does not fit is lost at its end, and the search fills the rest. The page is what a system gives before any question is known to somebody who takes over the work, at most 1,000 tokens. Tokens are means.\n\n"
            + table(["condition", "where the name of the person was told", "what stands first, in tokens", "tokens of the page without a question"], body[False] + ([["**Second conditions**", "", "", ""]] if body[True] else []) + body[True]) + (f"\n\nWhat ran once on a copy of the finished store, before its questions: {done}." if done else "")]


def same_order(a: dict[str, float], b: dict[str, float]) -> str:
    names = list(a); pairs = [(p, q) for i, p in enumerate(names) for q in names[i + 1 :]]; sign = lambda v: (v > 1e-9) - (v < -1e-9)
    return f"{sum(sign(a[p] - a[q]) == sign(b[p] - b[q]) for p, q in pairs)} of {len(pairs)} pairs of conditions are in the same order both times."


def twice_the_room(runs: list[Run]) -> list[str]:
    """Does the cap decide the order of the systems?"""
    if not all(r.wide for r in runs):
        return []
    near, wide = Results(runs), Results(runs, rows=lambda run: run.wide); names = [n for n in wide.names if n in near.names and all(1 in x[n] for x in near.reps)]; first = [{1}] * len(runs); a = {n: near.result(n, first) for n in names}; b = {n: wide.result(n) for n in names}; body = []
    place = lambda x, n: 1 + sum(v > x[n] + 1e-9 for v in x.values()); mean = lambda n, file, k: (lambda v: sum(v) / max(1, len(v)))([c.get(k) or 0 for r in runs for c in lines(r.folder / n / "r1" / file) if c["wording"] == r.qset.main])
    for n in names:
        d = wide.resampled(n) - near.resampled(n, first)             # both have the same draws
        body.append([called(runs, n), f"{a[n]:.1f}", place(a, n), f"{b[n]:.1f}", place(b, n), f"{b[n] - a[n]:+.1f}", span(near.interval(d), "+"), *(f"{mean(n, f, 'records'):.1f}" for f in ("contexts.jsonl", "wide_contexts.jsonl")), *(number(mean(n, f, "tokens")) for f in ("contexts.jsonl", "wide_contexts.jsonl"))])
    return ["### Twice the room: 8,000 tokens\n\n4,000 tokens hold few long records or many short ones. As a check, the main conditions have answered once more from the saved search results of their first repetition with 8,000 tokens, by the same rule, in the main wording. "
            f"{same_order(a, b)} A condition whose tokens do not double could not give more results.\n\n" + table(["condition", "4,000 tokens, r1", "place", "8,000 tokens, r1", "place", "difference", "95% interval", "whole records", "with 8,000", "tokens", "with 8,000"], body)]


def other_models(runs: list[Run]) -> list[str]:
    """Does the order of the conditions depend on the answer model?"""
    out = []; first = Results(runs)
    for model in sorted({m for run in runs for m in run.others}):
        second = Results(runs, model=model); names = [n for n in first.names if n in second.names and n not in REFERENCES and not any(about(run, n)["track"] == "second" for run in runs if n in run.names)]
        if not names:
            continue
        a = {n: first.result(n) for n in names}; b = {n: second.result(n) for n in names}; place = lambda x, n: 1 + sum(v > x[n] + 1e-9 for v in x.values())
        out.append(f"### Another answer model: {model}\n\nThe same contexts, answered again. {same_order(a, b)}\n\n"
                   + table(["condition", f"result, {runs[0].cfg['models']['answer']}", "place", f"result, {model}", "place", "95% interval"], [[named(runs, n), f"{a[n]:.1f}", place(a, n), f"{b[n]:.1f}", place(b, n), span(second.summary(n)["interval"])] for n in names]))
    return out


def details(run: Run) -> list[str]:
    """Question by question, and the ledger. Only for one person."""
    names = run.names; wordings = [w for w in run.qset.wordings if any(r["wording"] == w for r in run.rows)]; out = []; cell: dict[tuple, str] = defaultdict(str)
    for r in sorted(run.rows, key=lambda r: r["rep"]):
        cell[r["condition"], r["wording"], r["id"]] += "+" if r["correct"] else SHORT[r["label"]]
    slash = f" Before the slash the {wordings[0]} wording, after it the {wordings[1]} one." if len(wordings) > 1 else ""
    out.append("### Question by question\n\nOne sign per repetition: + correct, " + ", ".join(f"{v} {k}" for k, v in SHORT.items()) + f".{slash}\n\n" + "\n\nSecond conditions:\n\n".join(table(["question", *(named([run], n) for n in part)], [[i, *(" / ".join(cell[n, w, i] for w in wordings) for n in part)] for i in run.questions if any(cell[n, w, i] for n in names for w in wordings)]) for part in apart([run], names) if part))
    sums: dict[tuple, Counter] = defaultdict(Counter)
    for r in run.calls:
        for key in ((r["condition"], r["phase"]), ("all", "")):
            c = sums[key]; c["calls"] += 1; c["failed"] += r["status"] != 200
            for k in ("images", "prompt_tokens", "cached_tokens", "output_tokens", "latency_ms", "cost_usd"):
                c[k] += r.get(k) or 0
    main, second = apart([run], sorted({c for c, _ in sums if c != "all"})); head = ["condition", "phase", "calls", "failed", "images", "prompt tokens", "of these cached", "output tokens", "mean seconds", "US dollars"]
    body = [[c if c == "all" else named([run], c), p, s["calls"], s["failed"], s["images"], s["prompt_tokens"], s["cached_tokens"], s["output_tokens"], round(s["latency_ms"] / max(1, s["calls"]) / 1000, 1), f"{s['cost_usd']:.4f}"] if p != "-" else [c, *[""] * (len(head) - 1)]
            for c, p, s in [(c, p, sums[c, p]) for c in main for p in sorted(p for x, p in sums if x == c)] + ([("**Second conditions**", "-", None)] if second else []) + [(c, p, sums[c, p]) for c in second for p in sorted(p for x, p in sums if x == c)] + [("all", "", sums["all", ""])]]
    out.append("### All calls\n\n" + ("Tokens are counted by the stand-in; the prices are the real ones, so the costs are hypothetical.\n\n" if run.cfg["stub"] else "") + "Every try counts, embeddings and given-up attempts too.\n\n" + table(head, body))
    return out


def costs(runs: list[Run], names: list[str]) -> str:
    whole = [bill(r, transcripts.NAME) for r in runs]; shared = [b["transcribe"] for b in whole]; mean = lambda k: sum(s.get(k, 0) for s in shared) / len(shared); beside = "" if len(runs) > 1 else f" Up to {runs[0].cfg['side_by_side']} repetitions ran side by side, so hours and seconds include waiting for the shared gateway." if runs[0].cfg.get("side_by_side") else ""
    return ("### What it takes\n\nWriting is for one repetition, reading for one question, both on average. \"Without cache\" charges every prompt token at the full input price: how much is cached depends on what else runs on the account. \"Own model\" means that a system makes its embeddings inside itself, where we cannot count them; their time is part of the hours. Upkeep is what a system does after each write for display only. An add is one batch or one screenshot, whatever the makers of the system use. Losses are counted in screenshots, over all repetitions together; \"stored in part\" are write errors that a system logged although it went on. \"Tries\" are ours: an add is tried once in the text track, whatever a system does by itself. Replies in another language are counted when at least half of the longer lines are not in the language of the request, for example Russian or Spanish to an English one."
            + beside + (f" The shared transcripts are booked to no system: {number(mean('calls'))} calls, {number(mean('prompt_tokens'))} prompt and {number(mean('output_tokens'))} output tokens, US$ {dollars(mean('cost_usd'))} for one repetition; {sum(b['languages'] for b in whole)} transcripts are in another language." if mean("calls") else "") + "".join(f" {named(runs, n)} asks no model while it writes; the hours are those of its own model on this machine, and its index has {max(sizes):.1f} MB, besides the pictures." for n in names if (sizes := [s for r in runs if n in r.names and (s := bill(r, n)["index_mb"]) is not None])) + "\n\n" + bill_tables(runs, names))


# ---------------------------------------------------------------- the whole report
def build(folder: Path, from_traces: bool = False, write: bool = True) -> str:
    run = load(folder, from_traces); names = run.names; out = []
    if run.cfg["stub"]:
        out.append("**Stand-in model. These numbers only show that the program works. They say nothing about any memory system.**\n")
    if names:
        out += tables([run]) + reasons([run], names) + by_hand([run]) + [costs([run], names)] + beside_the_search([run], names) + what_ran([run], names) + twice_the_room([run]) + other_models([run])
    out += details(run); text = "\n\n".join(out) + "\n"
    if write:
        with (folder / "scores.jsonl").open("w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in run.rows + [{**r, "answer_model": m} for m, rows in run.others.items() for r in rows])
        (folder / "summary.md").write_text(text, encoding="utf-8"); (folder / "summary.json").write_text(json.dumps(as_data([run]), indent=1))
    return text


def only_costs(folder: Path) -> str:
    """The bill and what is missing, without any score."""
    run = load(folder); missing = {n: g for n, g in gaps(run).items() if g}
    return costs([run], run.names) + "\n" + ("\nAnswers are missing: " + "; ".join(f"{named([run], n)} {', '.join(g)}" for n, g in missing.items()) + "\n" if missing else "")


def as_data(runs: list[Run]) -> dict:
    """The numbers behind the tables, for the website."""
    main = lambda n: next((about(run, n)["main"] for run in runs if n in run.names), ""); res = Results(runs); ruled = Results(runs, ruled=True); names = list(dict.fromkeys(n for run in runs for n in run.names)); per = lambda run, n: {w: [round(run.qset.result([r for r in run.rows if r["condition"] == n and r["wording"] == w and r["rep"] == k]), 2) for k in sorted({r["rep"] for r in run.rows if r["condition"] == n and r["wording"] == w})] for w in run.qset.wordings if any(r["wording"] == w for r in run.rows)}
    return {"people": [run.person for run in runs], "title": {n: named(runs, n) for n in names}, "track": {n: next(about(run, n)["track"] for run in runs if n in run.names) for n in names}, "summary": {n: {"asked": [r.asked(n) for r in runs], "failed": [r.failed(n) for r in runs], **res.summary(n, main(n) or BASE)} for n in res.names}, **({"with_rulings": {n: ruled.summary(n, main(n) or BASE) for n in ruled.names}} if any(r.rulings for r in runs) else {}),
            "result": {n: per(runs[0], n) for n in names} if len(runs) == 1 else {run.person: {n: per(run, n) for n in run.names} for run in runs},
            "labels": {n: Counter(r["label"] for run in runs for r in run.rows if r["condition"] == n and not r["correct"]) for n in names},
            "bill": {run.person: {n: bill(run, n) for n in [*run.names, transcripts.NAME]} for run in runs}, "config": [{k: v for k, v in run.cfg.items() if k != "prompt_texts"} for run in runs]}


def join(folders: list[Path], from_traces: bool = False) -> str:
    """Several people: together first, then each on their own."""
    runs = [load(f, from_traces) for f in folders]; people = [r.person for r in runs]
    if len(set(people)) < len(people):
        raise SystemExit(f"one run per person, please; got {', '.join(people)}")
    for k in ("models", "prompts", "embedding", "questions", "stub"):
        if any(r.cfg.get(k) != runs[0].cfg.get(k) for r in runs):
            raise SystemExit(f"these runs differ in {k}, so they cannot be put into one table")
    out = tables(runs, f", {len(runs)} people"); names = [n for n in dict.fromkeys(n for r in runs for n in r.names) if all(n in r.names for r in runs)]; out += reasons(runs, names) + by_hand(runs) + [costs(runs, names)] + beside_the_search(runs, names) + what_ran(runs, names) + twice_the_room(runs) + other_models(runs)
    for r in runs:
        out += tables([r], f", {r.person}")
    return ("**Stand-in model. These numbers only show that the program works.**\n\n" if runs[0].cfg["stub"] else "") + "\n\n".join(out) + "\n"


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--from-traces"]; published = "--from-traces" in sys.argv; folders = [Path(a) for a in args]
    if not folders or any(a.startswith("-") for a in args):
        sys.exit(__doc__)
    if len(folders) == 1 and not (folders[0] / "config.json").exists():
        folders = sorted(p.parent for p in folders[0].glob("*/config.json"))
    print(build(folders[0], published, write=not published) if len(folders) == 1 else join(folders, published))


if __name__ == "__main__":
    main()
