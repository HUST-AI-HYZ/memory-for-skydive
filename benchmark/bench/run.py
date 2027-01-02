"""Write and query screenshot memories. See evaluate.py for the release protocol.

The gateway is BENCH_UPSTREAM (base URL ending in /v1); its key is taken by the proxy from BENCH_UPSTREAM_KEY and is not
read here. --answer-model and --second-opinion use BENCH_SECOND_UPSTREAM and BENCH_SECOND_UPSTREAM_KEY if they are set.
Embeddings come from the local server (embed/server.sh start).

Side by side: every repetition of every condition is a process of its own, with its own store, ports, clock and token. If one
fails, the others go on. The same command started again finishes what is missing: transcripts, stores with all their contexts,
and answers that are there are kept. A store that was not finished cannot be continued; what it left is moved to given_up_<n>/
and it starts from nothing. An empty answer counts as wrong and is not asked again. If the gateway gives no answer at all, also
after all tries, the repetition stops there, and only the missing answers are asked for the next time.

Pause: an account can have a usage limit for days. BENCH_USAGE is a command that prints how full it is, for example
{"used_percent": 22, "resets_at": 1798345438}. From --pause-at on, no repetition gets a new batch or question until that time;
what has begun is finished, the systems stay up, and their clock stands still. If the limit is reached all the same, the proxy
holds the calls. A store whose system did not wait that long may lack something, so it begins again from nothing after the
pause, by itself; this counts neither as a loss nor as a failure. Nothing has to be started again, only the program must go on.
The run pauses in the same way while the disk is nearly full, and the whole run at 95% of --limit, a condition at 95% of
--limit-each: write higher limits into limits.json in the folder of the run, and it goes on.
"""
from __future__ import annotations

import argparse, asyncio, fcntl, hashlib, importlib.metadata, itertools, json, os, platform, random, re, secrets, shutil, signal, subprocess, sys, time, traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

import httpx

from . import draw, hold, kept, more_days, opinion, prompts, report, tokens, trace, transcripts
from .client import STEP, AccountFull, Client, NotTheirFault, ProxyGone, SpendLimit, picture
from .conditions import REFERENCES, end_with_parent, free_port, turn_back, when
from .context import HANDOVER, finish, lay_out, with_pictures
from .paths import DAYS, QUESTIONS, ROOT, RUNS, SCENARIO, STREAM
from .proxy import RUNNER, rates
from .question_set import DEFAULT, SETS, loop, of
from .systems import ALL, BROKEN, get
from .systems.base import EMBED_DIM, EMBED_MODEL
from .tokens import PICTURE, WIDE, count

MODELS = {"writer": os.getenv("BENCH_WRITER_MODEL", "gpt-6-luna"), "answer": os.getenv("BENCH_ANSWER_MODEL", "gpt-6.1-terra"), "judge": "gpt-6.1-terra"}
EMBED = os.environ.get("BENCH_EMBED", "http://127.0.0.1:18420/v1")
ENDED = "the proxy or the stand-in model has ended, see its log"
OF_A_TAKE = ("questions_v2.json", "void.json", "captured_v2.json", "task.txt")      # see evidence.py
NOT_JUDGED, JUDGED = 2, 4                                  # the guard of a long shared beginning: single misses are normal, so it looks at the average of some calls after the first two
LOST_IN_A_ROW = 10                                         # so many batches or questions, and the system is taken to be down
OF_A_STORE = ("state.json", "versions.json", "write_log.jsonl", "store_day_*.jsonl", "store.jsonl", "standing.json", "handover.json", "returned.jsonl*", "contexts.jsonl", "answers*.jsonl", "wide_*.jsonl", "*.log")


def lines(path: Path) -> list[dict]:
    return list(trace.read(path))


def put(path: Path, *rows: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clock() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def note(folder: Path, **what: Any) -> None:
    """state.json: how far this repetition is."""
    file = folder / "state.json"; old = json.loads(file.read_text()) if file.exists() else {}; file.write_text(json.dumps({**old, **what}, indent=1))


# ---------------------------------------------------------------- one repetition of one condition
async def wait_for(cond: Any, ready: Any) -> None:
    """Until ready() says yes. For the system no time goes by, as in a pause: otherwise its clock would be far ahead of its next batch."""
    last = time.monotonic()
    while not ready():
        await asyncio.sleep(STEP); await cond.client.check(); now = time.monotonic(); turn_back(cond.clock, now - last); last = now


class Alone:
    """The pace of a system without the others: in the first pass each one writes its first batches while no other writes, one system after the
    other, and then all go on side by side (--alone-first). These batches are a part of the pass, so this costs nothing but time."""
    def __init__(self, cond: Any):
        plan = cond.cfg.get("alone") or {}; self.cond = cond; self.on = cond.writes and cond.rep == 1 and cond.name in plan.get("wait", ()); self.first = plan.get("batches", 0) if self.on and cond.name in plan["measured"] else 0; self.plan = plan; self.lock = None
        if self.on:
            self.place = cond.cfg["folder"] / "alone"; self.place.mkdir(exist_ok=True); self.first = 0 if (self.place / cond.name).exists() else self.first

    def take(self) -> bool:
        f = (self.place / "lock").open("w")
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); self.lock = f; return True
        except BlockingIOError:
            f.close(); return False

    def done(self) -> None:
        """Also if the system fails here: the others must not wait for it for ever."""
        if self.on and self.cond.name in self.plan["measured"]:
            (self.place / self.cond.name).touch()
        if self.lock:
            self.lock.close(); self.lock = None

    async def before(self, n: int) -> bool:
        """Before batch n, counted from 0. True: no other system writes now."""
        if not self.on:
            return False
        if n < self.first:
            if not self.lock:
                await wait_for(self.cond, self.take)
            return True
        self.done(); await wait_for(self.cond, lambda: all((self.place / x).exists() for x in self.plan["measured"])); self.on = False; return False


async def write_stream(cond: Any, folder: Path, batches: list[dict]) -> None:
    """Give the batches to the condition in order. The store is kept as it is at the end of each day."""
    if os.environ.get("BENCH_CLOCK"):
        from . import live
        await live.against_the_clock(cond, folder, batches, begin, took, put, close_off); return
    alone = Alone(cond)
    try:
        await write_days(cond, folder, batches, alone)
    finally:
        alone.done()


async def write_days(cond: Any, folder: Path, batches: list[dict], alone: Alone | None) -> None:
    lost = n = 0; days = [(d, list(g)) for d, g in itertools.groupby(batches, key=lambda b: b.get("day", 1))]
    for day, group in days:
        for b in group:
            by_itself = await alone.before(n) if alone else False; await begin(cond); cond.touched = cond.writes; row = await cond.write(b); n += 1
            if cond.writes:
                await cond.client.check()
            put(folder / "write_log.jsonl", {"batch": b["id"], "at": clock(), "seconds": round(took(cond), 2), **({"alone": True} if by_itself else {}), **row, "given": cond.given})
            lost = lost + 1 if row.get("error") and row.get("blame") != "transcript" else 0
            if lost == LOST_IN_A_ROW:
                raise RuntimeError(f"{lost} batches in a row were lost, the system seems to be down; last error: {row['error']}")
            if cond.writes and n % 20 == 0:
                print(f"{n} of {len(batches)} batches", flush=True)
        await close_off(cond, folder, day, lambda: cond.end_of_day(day))
        if day != days[-1][0]:
            await keep_store(cond, folder, f"store_day_{day}.jsonl")
    await close_off(cond, folder, "all", cond.end_of_stream); cond.asks_begin()


async def write_on(cond: Any, folder: Path, cfg: dict, what: dict, name: str, only_look: bool = False) -> int:
    """More days of the same recording after a round of questions (bench/hold.py). The lists from before stay under another name. only_look: is everything there and in order? Raises hold.NotReady if not, and
    changes nothing."""
    batches = [b for d in what["days"] for b in lines(STREAM / "batches" / f"day_{d}.jsonl")]; seen = [r for r in lines(folder / "write_log.jsonl") if r.get("batch")]
    if not batches or {b["id"] for b in batches} & {r["batch"] for r in seen}:
        raise hold.NotReady(f"days {what['days']}: nothing to write, or batches that are written already")
    written = {r["batch"] for r in seen}; last = max((b["end_at"] for f in (STREAM / "batches").glob("day_*.jsonl") for b in lines(f) if b["id"] in written), default="")
    if batches[0]["occurred_at"] < last:
        raise hold.NotReady(f"days {what['days']} begin at {batches[0]['occurred_at']}, before the end of what is written ({last})")
    if when(batches[0]["occurred_at"]) < when(cond.cfg["as_of"]) and not only_look:
        print(f"LOOK AT {cond.name}: it goes on at {batches[0]['occurred_at']}, but was asked at {cond.cfg['as_of']}, so its clock goes back", flush=True)
    if wrong := [x for d in what["days"] if (x := more_days.check(STREAM, d))]:
        raise hold.NotReady("; ".join(wrong))
    if cond.transcribed:
        try:
            more = transcripts.load(cfg["folder"], cond.rep, name)
        except RuntimeError as e:
            raise hold.NotReady(f"the texts of this round: {e}") from None
        if lacking := [b["id"] for b in batches if b["id"] not in more]:
            raise hold.NotReady(f"the texts of this round lack {len(lacking)} of {len(batches)} batches, the first is {lacking[0]}")
        if not only_look:
            cond.transcripts = {**cond.transcripts, **more}
    if only_look:
        return len(batches)
    for f in ("store.jsonl", "standing.json", "handover.json"):
        if (folder / f).exists():
            (folder / f).rename(folder / f.replace(".", f"_before_{name}."))
    await cond.goes_on(); await write_days(cond, folder, batches, None); await keep_store(cond, folder, "store.jsonl")
    if cond.long:
        await before_questions(cond, folder)
    return len(batches)


async def begin(cond: Any) -> None:
    """Before each piece of work: waits for the end of a pause and starts the clock for took()."""
    await cond.client.wait(); cond.began = time.monotonic(); cond.paused = 0.0


def took(cond: Any) -> float:
    """Seconds since begin(), without those of a pause."""
    return max(0.0, time.monotonic() - cond.began - cond.paused)


async def stand_still(cond: Any, work: asyncio.Task) -> None:
    """During a pause the system believes that no time goes by. Otherwise it would find itself days later than its last batch.
    If the run has to end, the work ends too, also when a system tries for ever and never comes back from its add."""
    last = time.monotonic()
    while True:
        await asyncio.sleep(STEP)
        try:
            now = await cond.client.status()
            if now["stopped"]:
                raise SpendLimit("the spend limit of this run is reached")
        except NotTheirFault:
            work.cancel(); raise
        until = now["paused_until"] - time.time() + time.monotonic(); before, last = last, time.monotonic(); end = min(last, until)
        if end > before:
            turn_back(cond.clock, end - before)
            for c in (cond, *getattr(cond, "copies", ())):
                c.paused += max(0.0, end - max(before, c.began))


async def close_off(cond: Any, folder: Path, day: Any, step: Any) -> None:
    """The end of a day or of the stream. An error here is a loss and not a reason to begin again from nothing: that would be
    a second try that the others do not get."""
    await begin(cond)
    try:
        row = await step() or {}
    except NotTheirFault:
        raise
    except Exception as e:  # noqa: BLE001
        row = {"error": f"{type(e).__name__}: {e}"[:1000]}
    if cond.writes:
        await cond.client.check()
    put(folder / "write_log.jsonl", {"day": day, "at": clock(), "seconds": round(took(cond), 2), **row})


async def keep_store(cond: Any, folder: Path, name: str) -> None:
    try:
        records = await cond.records()
    except Exception as e:  # noqa: BLE001 - it is for the traces and the failure labels, the answers do not need it
        records = []; put(folder / "write_log.jsonl", {"store": name, "at": clock(), "unreadable": f"{type(e).__name__}: {e}"[:1000]})
    put(folder / name, *({"text": r} for r in records))


async def before_questions(cond: Any, folder: Path) -> None:
    """Once, after the last write and before any question: what the system keeps about the person, and its page for somebody who
    takes over. Not a part of the first table's settings. An error leaves the text empty and is written down."""
    async def once(work: Any) -> tuple[Any, dict]:
        while True:
            await begin(cond); cond.info = None; cond.search_note = {}; cond.returned = []
            try:
                try:
                    out = await work()
                finally:
                    await cond.client.check()
                return out, {"seconds": round(took(cond), 2)}
            except AccountFull:                            # nothing has changed in the store, so it is simply done again
                continue
            except NotTheirFault:
                raise
            except Exception as e:  # noqa: BLE001
                return "", {"seconds": round(took(cond), 2), "error": f"{type(e).__name__}: {e}"[:1000]}

    text, row = await once(cond.standing); cond.stands = text or ""; keep_standing(cond.stands, folder, **row)
    body, row = await once(cond.handover); text, info = finish(body, cond.info)
    (folder / "handover.json").write_text(json.dumps({"asked": HANDOVER, "context": text, **info, **row, **({"searched": cond.search_note} if cond.search_note else {}), "returned": cond.returned}, indent=1, ensure_ascii=False))


def keep_standing(text: str, folder: Path, **row: Any) -> None:
    """All of it; how much of it a context shows is in contexts.jsonl."""
    (folder / "standing.json").write_text(json.dumps({"text": text, "tokens": count(text), **row}, indent=1, ensure_ascii=False))


def calls_on_the_copy(name: str, rep: int, cfg: dict) -> list[dict]:
    """The calls of the model that the function of the system has made on the copy, from the ledger."""
    return [r for r in trace.read(cfg["folder"] / "ledger.jsonl") if (r["condition"], r["rep"], r["phase"]) == (name, rep, "write") and r.get("item") != "start" and not r["endpoint"].endswith("/embeddings")]


async def finished_copy(cond: Any, name: str, folder: Path, cfg: dict) -> Any:
    """The copy on which the function of the system has run, with its standing text. An error if something failed and nothing was done: the
    systems report success all the same, and the row would read "no effect"."""
    before = len(calls_on_the_copy(name, cond.rep, cfg)); own = await cond.second(name, folder); calls = calls_on_the_copy(name, cond.rep, cfg)[before:]; failed = sum(r["status"] != 200 for r in calls)
    if own.changed:
        note(folder, on_copy={"calls": len(calls), "failed": failed, "did": own.did})
    own.touched = bool(own.changed)                        # then it is a store of its own and is copied before it goes
    if own.undone or calls and failed == len(calls):
        raise RuntimeError(f"nothing was done: {failed} of {len(calls)} calls of the model failed, {own.did}")
    own.stands = (await own.standing() or "") if own.changed else cond.stands; return own


async def on_a_copy(cond: Any, name: str, folder: Path, cfg: dict) -> dict[tuple[str, str], dict]:
    """A second condition that calls a function of the system which the main condition does not call. It gets a copy of the finished
    store. The main condition has its contexts by now, so whatever fails here is only missing here."""
    while True:
        try:
            await begin(cond); own = await finished_copy(cond, name, folder, cfg)
            put(folder / "write_log.jsonl", {"day": "copy", "at": clock(), "seconds": round(took(cond), 2)})
            if own.changed:                                # then it is a store of its own from here on
                await keep_store(own, folder, "store.jsonl"); note(folder, store_of=name); keep_standing(own.stands, folder)
            note(folder, state="reading", written=clock()); return await read_all(own, getattr(own, cond.later[name][0]), folder, questions(cfg))
        except AccountFull:
            continue                                       # the store is still there, a new copy can be made after the pause
        except NotTheirFault:
            raise
        except Exception as e:  # noqa: BLE001
            traceback.print_exc(); note(folder, state="failed", error=f"on a copy of the store: {type(e).__name__}: {e}"[:1000]); print(f"{name} is missing: {e}", flush=True); return {}
        finally:
            for c in cond.copies:                          # also one that did not get as far as to be given back
                await hold.put_away(c, c.folder, note); await c.client.close()
            cond.copies.clear()


async def read_all(cond: Any, read: Any, folder: Path, asked: list[tuple[str, str, str]]) -> dict[tuple[str, str], dict]:
    """A context for every question in every wording. read is cond.read or another way to read the same store."""
    out = {}; lost = 0; todo = asked[::-1]
    while todo:
        wording, qid, question = todo.pop(); await begin(cond); error = {}; cond.info = None; cond.search_note = {}
        try:
            try:
                body = await read(question); lost = 0
            finally:
                await cond.client.check()
        except AccountFull:                                # a search changes nothing in the store, so it is simply done again
            todo.append((wording, qid, question)); continue
        except NotTheirFault:
            raise
        except Exception as e:  # noqa: BLE001 - an error of the system is an empty context
            lost += 1; body = ""; error = {"error": f"{type(e).__name__}: {e}"[:1000]}; cond.returned = []
            if lost == LOST_IN_A_ROW:
                raise RuntimeError(f"{lost} searches in a row failed, the system seems to be down") from e
        ms = round(took(cond) * 1000); text, info = finish(body, cond.info)
        out[wording, qid] = {"id": qid, "wording": wording, "context": text, **info, "read_ms": ms, **error, **{k: v for k, v in cond.search_note.items() if k == "partial"}}
        put(folder / "returned.jsonl", {"id": qid, "wording": wording, "question": question, **({"searched": cond.search_note} if cond.search_note else {}), "returned": cond.returned}); put(folder / "contexts.jsonl", out[wording, qid])
    return out


def real_day_seen(folder: Path) -> int:
    """How many search results or contexts hold the day on which this runs. A system must not learn it: its own clock and that of
    its database show the time of the recording."""
    days = {f"{t:%Y-%m-%d}" for t in (datetime.now(timezone.utc), datetime.now(timezone.utc) - timedelta(days=1))}
    return sum(any(d in json.dumps(r) for d in days) for name in ("returned.jsonl", "contexts.jsonl", "store.jsonl") for r in trace.read(folder / name))


def set_aside(folder: Path) -> None:
    """Nothing is deleted: what an unfinished store left goes into a folder of its own."""
    left = [f for pattern in OF_A_STORE for f in folder.glob(pattern) if f.name != "worker.log"]
    if (folder / "state.json").exists():
        n = 1 + len(list(folder.glob("given_up_*"))); (folder / f"given_up_{n}").mkdir()
        for f in left:
            f.rename(folder / f"given_up_{n}" / f.name)


def questions(cfg: dict, name: str = "") -> list[tuple[str, str, str]]:
    """All natural wordings come first. A condition that is asked only a drawn part (bench/draw.py) stands in cfg["only"]."""
    only = cfg.get("only", {}).get(name); return [(w, q["id"], q[cfg["set"].wordings[w]]) for w in cfg["wordings"] for q in cfg["questions"].values() if only is None or q["id"] in only]


async def store_and_contexts(cond: Any, places: dict[str, Path], cfg: dict, batches: list[dict]) -> dict[str, dict]:
    name, folder, t0, contexts = cond.name, cond.folder, time.time(), {}; more = {**cond.also, **cond.later}
    for n, p in places.items():
        set_aside(p); note(p, state="writing", started=clock(), **cfg.get("code", {}), from_screen=cond.from_screen, transcribed=cond.transcribed, unit=getattr(cond, "unit", None), embeddings=cond.embeddings, store_of=name,
                           tries=cond.tries, keeps_everything=cond.keeps_everything, time_is=cond.time_is, version=cond.version, faults=cond.faults, **({"name_in": cond.name_in, "keeps": cond.keeps} if cond.long else {}), **({"track": cond.track, "main": cond.main, "title": cond.title, "note": cond.note} if n == name else {"track": "second", "main": cond.main or name, "title": more[n][1], "note": more[n][2]}))
    if cond.transcribed:
        cond.transcripts = transcripts.load(cfg["folder"], cond.rep)
        if cfg.get("texts"):                               # never the name of the system alone: its makers did not ship this
            note(folder, title=f"{cond.title or name} + {cfg['texts']}", texts=cfg["texts"])
    await cond.client.wait(); await cond.client.new_store(); still = asyncio.create_task(stand_still(cond, asyncio.current_task()))
    try:
        if cond.writes:
            await cond.client.phase("write", "start")
        await hold.left_over(cond, folder); cond.touched = cond.writes; source = kept.asked(cfg.get("from_kept", "")).get(name)
        if source:                                         # nothing is written: it goes on from a copy, bench/kept.py
            how = await kept.start(cond, folder, source, batches[-1]["end_at"]); cond.stands = kept.carried_over(source, folder); note(folder, from_kept={**how, **kept.same(await cond.records(), source)}); cond.asks_begin()
        else:
            cond.prepare(); await cond.start()
        (folder / "versions.json").write_text(json.dumps(await cond.versions(), indent=1))
        if cond.from_screen and not source:
            await write_stream(cond, folder, batches)
        if not source:
            await keep_store(cond, folder, "store.jsonl")
        if cond.long and not source:
            await before_questions(cond, folder)
        if cfg.get("hold"):
            note(folder, written=clock()); await hold.hold(cond, folder, cfg["folder"] / hold.FOLDER, note, wait_for, read_all, "" if cfg.get("stub") else EMBED, cfg["set"].main, {n: cfg["folder"] / n / f"r{cond.rep}" for n in with_seconds(name, cond.rep, cfg, cfg["without"]) if n in cond.later}, lambda n, to: finished_copy(cond, n, to, cfg), lambda what, name_, only_look=False: write_on(cond, folder, cfg, what, name_, only_look)); return {}
        if cond.writes:                                    # before the first question, so that the copy is of the store as it was written
            note(folder, state="backing up"); note(folder, backup=await hold.secured(cond, folder))
        for n, p in places.items():
            if n in cond.later:
                contexts[n] = await on_a_copy(cond, n, p, cfg); continue
            note(p, state="reading", written=clock()); contexts[n] = await read_all(cond, cond.read if n == name else getattr(cond, cond.also[n][0]), p, questions(cfg, n)); seen = real_day_seen(p) if n == name else 0; note(p, real_day_seen=seen)
            if seen:
                print(f"LOOK AT {n}: the real day appears in {seen} results, contexts or records", flush=True)
    except asyncio.CancelledError:
        if still.done() and not still.cancelled() and still.exception():
            raise still.exception() from None              # it was stand_still() that ended the work
        raise
    except Exception:
        await cond.client.check(); raise                   # if a pause of the account or a dead proxy is the reason, it is not a failure
    finally:
        still.cancel(); await hold.put_away(cond, folder, note)
    print(f"store and contexts ready after {time.time() - t0:.0f} s", flush=True); return contexts


async def one_rep(name: str, rep: int, cfg: dict, args: argparse.Namespace, batches: list[dict]) -> None:
    """One store, a context for every question in every wording, then the answers. In the first repetition the same for each
    second condition that reads from this store; it has a folder of its own, whose state.json names the store."""
    kind = get(name); places = {n: cfg["folder"] / n / f"r{rep}" for n in with_seconds(name, rep, cfg, getattr(args, "without", ""))}; folder = places[name]; client = Client(cfg["proxy"], cfg["secret"], name, rep)
    try:
        for p in places.values():
            p.mkdir(parents=True, exist_ok=True)
        contexts = {n: {(r["wording"], r["id"]): r for r in lines(p / "contexts.jsonl")} for n, p in places.items()}
        if cfg.get("hold"):                                # it only writes, and is asked later
            if (folder / "state.json").exists() and json.loads((folder / "state.json").read_text()).get("state") == "stopped after holding":
                return
            await store_and_contexts(kind(cfg, client, folder, rep), {name: folder}, cfg, batches); note(folder, state="stopped after holding", finished=clock()); return
        if any(len(c) < len(questions(cfg, n)) for n, c in contexts.items() if n not in kind.later):      # a finished store is not written again for a copy of it
            contexts = await store_and_contexts(kind(cfg, client, folder, rep), places, cfg, batches)
        for n, p in places.items():
            if len(contexts[n]) < len(questions(cfg, n)):
                note(p, state="failed"); print(f"{n} has no complete contexts and is left out", flush=True); continue
            own = client if n == name else Client(cfg["proxy"], cfg["secret"], n, rep); note(p, state="answering")
            try:
                await answers(p, contexts[n], cfg, args, own, cfg["models"]["answer"], p / "answers.jsonl", questions(cfg, n), one_by_one=kind.one_by_one); note(p, state="done", finished=clock(), error=None)
                if (p / "returned.jsonl").exists():        # by far the largest file, and only the tables and --wide read it from now on
                    trace.pack(p / "returned.jsonl")
            finally:
                if own is not client:
                    await own.close()
    finally:
        await client.close()


def with_seconds(name: str, rep: int, cfg: dict | None = None, without: str = "") -> list[str]:
    """The condition and, in the first repetition, those that read from its store. With the settings "long" instead those that work on a
    copy of it, and of the others only what was asked for by name. Never those that --without names."""
    if rep > 1:
        return [name]
    kind = get(name); more = list(kind.also) if (cfg or {}).get("settings") != "long" else [*(n for n in kind.also if n in cfg.get("named", ())), *kind.later]
    return [name, *(n for n in more if n not in without.split(","))]


def by_name(names: list[str]) -> tuple[list[str], list[str]]:
    """(conditions with a store of their own, second conditions that read from the store of one of them)."""
    owner = {m: n for n, c in ALL.items() for m in (*c.also, *c.later)}; seconds = [n for n in names if n in owner]
    if lonely := [n for n in seconds if owner[n] not in names]:
        raise SystemExit(f"{', '.join(lonely)} can only be made together with " + ", ".join(sorted({owner[n] for n in lonely})))
    return [n for n in names if n not in owner], seconds


def jobs_of(names: list[str], reps: int, once: Iterable[str] = ()) -> list[tuple[str, int]]:
    """First the first repetition of everything, then the second, and so on. Second conditions run once, and what --once names."""
    return [(n, r) for r in range(1, reps + 1) for n in names if r == 1 or get(n).track != "second" and n not in once]


def price_of_everything(cfg: dict, reps: int) -> str:
    """What "everything read" will cost, known as soon as the transcripts are there and before anybody asks."""
    done = [r for r in range(1, reps + 1) if transcripts.path(cfg["folder"], r).with_suffix(".sha256").exists()]
    if not done:
        return ""
    batches = [b for d in DAYS for b in lines(STREAM / "batches" / f"day_{d}.jsonl")]; said = transcripts.load(cfg["folder"], done[0]); text = transcripts.headed([p for b in batches if b["id"] in said and not said[b["id"]].get("error") for p in transcripts.parts(b, said[b["id"]]["text"])])
    n = tokens.count(text) + 600; hours = (when(batches[-1]["end_at"]) - when(batches[0]["occurred_at"])).total_seconds() / 3600; asked = len(questions(cfg, "read_all")); p = rates(cfg["prices"]["models"][cfg["models"]["answer"]], n); out = 200 * p["output"]
    best, worst = ((n * p["input"] + (asked - 1) * n * p["cached"] + asked * out) / 1e6, asked * (n * p["input"] + out) / 1e6)
    return f"Everything read: {n:,} tokens for each question" + (f" ({n / hours:,.0f} for an hour of recording)" if hours else "") + f", {asked} questions: US$ {best:.2f} for one repetition if the beginning is reused every time, US$ {worst:.2f} if never." + (" It is a very long prompt with the higher rates." if "long" not in p and n > 272_000 else "") + " --once read_all asks once, --without read_all leaves it out."


async def answers(folder: Path, contexts: dict, cfg: dict, args: argparse.Namespace, client: Client, model: str, file: Path, asked: list | None = None, mark: str = "", one_by_one: bool = False) -> None:
    have = {(r["wording"], r["id"]) for r in lines(file)}; gate = asyncio.Semaphore(1 if one_by_one else args.parallel); system = cfg["set"].answer_prompt.format(persona=cfg["persona"], now=cfg["now"], task=cfg["task"])

    watch = one_by_one and not (args.stub or args.no_reuse_check); paid = [(await client.look())["by_condition"].get(folder.parent.name, 0.0)] if watch else []; enough: list[bool] = []      # dollars after each of the first questions

    async def ask(wording: str, qid: str, question: str) -> None:
        async with gate:
            if enough:                                     # the others that wait for their turn must not go out any more
                return
            context = contexts[wording, qid]; user = prompts.question(context["context"], question)
            if context.get("pictures"):
                parts, after = with_pictures(context["pictures"], lambda frame: picture((STREAM / "frames" / frame).read_bytes())); user = [*parts, {"type": "text", "text": prompts.question(after, question)}]
            text, error = await client.chat("answer", f"{qid} {wording}{mark}", model, [{"role": "system", "content": system}, {"role": "user", "content": user}], 4000)
            if error and not error.startswith("empty answer"):
                raise RuntimeError(f"no answer from the model: {error}")
            put(file, {"id": qid, "wording": wording, "answer": text, **({"error": error} if error else {})})
            if watch and len(paid) <= NOT_JUDGED + JUDGED:
                paid.append((await client.look())["by_condition"].get(folder.parent.name, 0.0)); each = [b - a for a, b in zip(paid, paid[1:])]; n = context.get("tokens") or 0; full = n * rates(cfg["prices"]["models"][model], n)["input"] / 1e6
                if len(each) == NOT_JUDGED + JUDGED and full > 0.05 and sum(each[NOT_JUDGED:]) / JUDGED > 0.6 * full:
                    enough.append(True); raise SpendLimit(f"the gateway does not reuse the long beginning: US$ {full:.2f} is the full price, and after the first {NOT_JUDGED} questions the next {JUDGED} cost {', '.join(f'{x:.2f}' for x in each[NOT_JUDGED:])}. Look at the cached tokens in the ledger; --no-reuse-check goes on all the same")

    await asyncio.gather(*(ask(*x) for x in asked or questions(cfg) if x[:2] not in have))


async def worker(what: str, args: argparse.Namespace, folder: Path) -> int:
    """The process of one repetition. 0 done, 1 failed, 3 stopped by a spend limit, 4 told to stop, 5 to begin again after a pause."""
    name, rep = what.split("/"); place = folder / name / f"r{rep}"; asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, asyncio.current_task().cancel)
    try:
        await one_rep(name, int(rep), derive(json.loads((folder / "config.json").read_text()), folder, args), args, batches_of(args)); return 0
    except SpendLimit as e:
        note(place, state="stopped", error=str(e)); print("STOPPED:", e, flush=True); return 3
    except AccountFull as e:
        note(place, state="paused", error=f"{e}, so this store is not used"); print(f"{clock()} {e}: begins again from nothing after the pause", flush=True); return 5
    except (ProxyGone, asyncio.CancelledError) as e:
        why = str(e) or "told to stop"; note(place, state="stopped", error=why); print(why, flush=True); return 4
    except Exception as e:  # noqa: BLE001
        traceback.print_exc(); note(place, state="failed", error=f"{type(e).__name__}: {e}"[:1000]); return 1


# ---------------------------------------------------------------- the judge
def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout.strip()


def code_state() -> dict:
    """The commit, and whether the code of the benchmark differs from it. Runs, notes and other people's files do not count."""
    return {"commit": git("rev-parse", "HEAD"), "changed": [x.split(maxsplit=1)[1] for x in git("status", "--porcelain", "--", "bench", "systems", "mirix", "embed", "scenario").splitlines() if not x.endswith((".md", "/"))]}


def machine() -> dict:
    gpus = subprocess.run("nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null", shell=True, capture_output=True, text=True).stdout.splitlines()
    return {"embeddings_on": os.environ.get("BENCH_EMBED_ON", "this machine"), "system": platform.platform(), "python": platform.python_version(), "cpus": os.cpu_count(), "memory_gb": round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30), "gpus": gpus,
            "packages": {p: "stand-in (characters)" if tokens.STUB and p == "tiktoken" else importlib.metadata.version(p) for p in ("aiohttp", "httpx", "numpy", "tiktoken")}}


def config(args: argparse.Namespace, folder: Path, names: Iterable[str] = ()) -> dict:
    """config.json is written when a run begins. What decides the results must be the same whenever it is started again.
    "asked" is how many repetitions of which condition were wanted, so that a missing one can be seen."""
    file = folder / "config.json"; old = json.loads(file.read_text()) if file.exists() else None; summary = json.loads((STREAM / "batches" / "summary.json").read_text())
    was = (old or {}).get("models", {}); models = {**MODELS, "writer": getattr(args, "writer", "") or was.get("writer") or MODELS["writer"]}      # another model inside the systems is said once; the later steps find it here
    long = getattr(args, "settings", "first") or (old.get("settings", "first") if old else "long")
    qs = SETS[args.questions or (old.get("questions", DEFAULT) if old else DEFAULT)]; folder.mkdir(parents=True, exist_ok=True); person = "lin" if QUESTIONS.resolve() == SCENARIO.resolve() else QUESTIONS.name
    if qs.name == "loop":                                  # the questions of a take do not lie in the repository, so the run has its own copy
        person = STREAM.resolve().name; sources = [f for f in (QUESTIONS / n for n in OF_A_TAKE) if f.exists()]
        if not old or not any(f.stat().st_size for f in folder.glob("*/r*/*answers*.jsonl*")):      # until somebody has answered: the eye and the check of the filled answers may come after the transcripts
            for f in sources:
                shutil.copyfile(f, folder / f.name)
            if old:
                old.pop("questions_sha256", None); old.pop("only", None)
        elif [f.name for f in sources if sha(f) != sha(folder / f.name)]:
            raise SystemExit("the questions have changed since this run was started; use a new run name")
        qs = loop(folder)
    wordings = [qs.main] if args.natural_only else list(qs.wordings)
    everything = qs.load(); only = {k: draw.drawn(everything, use, n) for k, use, n in (("read_all", "everything", getattr(args, "everything_on", None)), ("wide", "check", getattr(args, "check_on", None))) if n}
    fixed = {"person": person, "questions": qs.name, "wordings": wordings, "models": models, "embedding": {"model": EMBED_MODEL, "dimensions": EMBED_DIM}, "stub": args.stub, "prompts": prompts.fingerprint(qs.answer_prompt),
             "questions_sha256": sha(qs.file), "frames_sha256": sha(STREAM / "FRAMES.sha256"), "batches": summary["total"]["batches"], "batches_per_day": args.batches, "mirix_brief": not args.no_brief, "settings": long, **({"only": only} if only else {})}
    if spec := getattr(args, "from_kept", "") or (old or {}).get("from_kept", ""):
        kept.asked(spec); fixed["from_kept"] = spec
        if not (getattr(args, "hold", False) or old):
            raise SystemExit("--from-kept goes together with --hold")
    if long == "long":                                     # the name as the scenario gives it, "Name, where they work", unless it is said
        fixed["named"] = sorted({*(old or {}).get("named", []), *getattr(args, "named", ())}); old = {**old, "named": fixed["named"]} if old else old
        fixed["person_name"] = getattr(args, "person", None) or json.loads(qs.file.read_text(encoding="utf-8"))["persona"].split(",")[0].strip()
    if old:
        for k, v in fixed.items():
            if k in old and old[k] != v:
                raise SystemExit(f"{k} has changed since this run was started; use a new run name")
    now = {**(old or {"begun": clock(), **code_state(), "machine": machine(), "prices": json.loads((SCENARIO / "prices.json").read_text()), "prompt_texts": {"transcribe": prompts.TRANSCRIBE, "answer": qs.answer_prompt, "judge": prompts.JUDGE, "empty": prompts.EMPTY}}),
           **fixed, "limit_usd": args.limit, "limit_each_usd": args.limit_each or args.limit, "limits_of": {k: float(v) for k, _, v in (x.partition("=") for x in (getattr(args, "limits_of", "") or "").split(",") if x)} or (old or {}).get("limits_of", {}), "side_by_side": args.side_by_side, "gateway_parallel": args.gateway_parallel}
    asked = now.get("asked", {})
    for name, rep in ((m, r) for n, r in jobs_of(list(names), getattr(args, "reps", 1), getattr(args, "once", "").split(",")) for m in with_seconds(n, r, now, getattr(args, "without", ""))):
        asked[name] = max(asked.get(name, 0), rep)
    now["asked"] = asked; now["without"] = getattr(args, "without", ""); now["hold"] = bool(getattr(args, "hold", False))
    if first := getattr(args, "alone_first", 0):
        writers = [n for n in names if get(n).writes]; now["alone"] = {"batches": first, "measured": [n for n in writers if get(n).track != "second" and n not in getattr(args, "once", "").split(",")], "wait": writers}
    file.write_text(json.dumps(now, indent=1)); secret = folder / "secret"
    (folder / "ledger.jsonl").touch(exist_ok=True)
    if not secret.exists():
        secret.write_text(secrets.token_hex(12)); secret.chmod(0o600)
    return derive(now, folder, args)


def derive(now: dict, folder: Path, args: argparse.Namespace) -> dict:
    """What the conditions need besides config.json."""
    qs = of(now, folder); spec = json.loads(qs.file.read_text(encoding="utf-8")); summary = json.loads((STREAM / "batches" / "summary.json").read_text())
    return {**now, "folder": folder, "secret": (folder / "secret").read_text(), "set": qs, "questions": qs.load(), "persona": spec["persona"], "now": spec["as_of_words"], "as_of": spec["as_of"], "task": (folder / "task.txt").read_text(encoding="utf-8").strip() if (folder / "task.txt").exists() else "", "first": summary["days"]["1"]["from"], "code": code_state(),
            "proxy": f"http://127.0.0.1:{args.port}", "proxy_for_containers": f"http://host.docker.internal:{args.port}", "embed_model": EMBED_MODEL, "mirix_keep": args.keep_server}


def batches_of(args: argparse.Namespace) -> list[dict]:
    return [b for d in DAYS for b in lines(STREAM / "batches" / f"day_{d}.jsonl")[: args.batches]]


# ---------------------------------------------------------------- the whole run
def spawn(module: str, log: Path, **env: str) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "-m", module], cwd=ROOT, env={**os.environ, **env}, stdout=log.open("a"), stderr=subprocess.STDOUT, start_new_session=True, preexec_fn=end_with_parent)


async def up(url: str, proc: subprocess.Popen | None = None, seconds: float = 30) -> None:
    end = time.time() + seconds
    async with httpx.AsyncClient(trust_env=False) as h:
        while time.time() < end:
            if proc and proc.poll() is not None:
                raise RuntimeError(f"{url}: the process ended, see its log")
            try:
                await h.get(url); return
            except httpx.HTTPError:
                await asyncio.sleep(0.2)
    raise RuntimeError(f"{url} does not answer")


async def progress(folder: Path, jobs: list[tuple[str, int]], cfg: dict, every: float = 300) -> None:
    async with httpx.AsyncClient(trust_env=False) as h:
        while True:
            await asyncio.sleep(every); out = []
            for name, rep in jobs:
                d = folder / name / f"r{rep}"; state = json.loads((d / "state.json").read_text())["state"] if (d / "state.json").exists() else "waiting"
                out.append(f"{name}-r{rep} {sum('batch' in r for r in lines(d / 'write_log.jsonl')) if state == 'writing' else state}")
            spent = (await h.get(cfg["proxy"] + "/_bench/status")).json()["spent_usd"]; print(f"{clock()[11:16]} ${spent:.2f}  " + "  ".join(out), flush=True)


async def watch_account(folder: Path, cfg: dict, args: argparse.Namespace, command: str) -> None:
    """Asks how full the account is and lets the proxy pause in time, also while the disk is nearly full, because then every database
    breaks. Near a spending limit it says so and takes higher ones from limits.json. account.jsonl: the used percent next to the
    dollars spent."""
    client = Client(cfg["proxy"], cfg["secret"], RUNNER, 1); last = -1.0; paused = warned = False; until = 0.0; why = ""; near: set[str] = set(); file = folder / "limits.json"; limits = {k: cfg[k] for k in ("limit_usd", "limit_each_usd")}
    file.write_text(json.dumps(limits))
    while True:
        try:
            now = await client.look(); used = None
            if command:
                p = await asyncio.create_subprocess_shell(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); out, _ = await p.communicate()
                try:
                    said = json.loads(out); used, resets = float(said["used_percent"]), float(said["resets_at"])
                except (ValueError, KeyError, TypeError):
                    if not warned:
                        warned = True; print("NOTE: BENCH_USAGE does not say how full the account is. The run goes on; if the account is used up, the calls are held.", flush=True)
            if used is not None:                           # otherwise what was said last still holds
                until, why = resets + 30 if used >= args.pause_at and resets > time.time() else 0.0, f"{used:.0f}% of the account is used"
                if used != last:
                    last = used; put(folder / "account.jsonl", {"at": clock(), "used_percent": used, "resets_at": resets, "spent_usd": now["spent_usd"]})
            try:
                if (new := {k: float(v) for k, v in json.loads(file.read_text()).items() if k in limits}) != limits and new.keys() == limits.keys():
                    response = await client.http.post(cfg["proxy"] + "/_bench/rest", json=new)
                    response.raise_for_status()
                    limits = new; now = await client.look(); print(f"{clock()[:16]} The spending limits are now US$ {limits['limit_usd']:g} for the run and {limits['limit_each_usd']:g} for one condition.", flush=True)
            except (OSError, ValueError, TypeError, AttributeError):
                pass                                       # somebody is just writing it
            for name in sorted(set(now["near_limit"]) - near):
                spent, limit = (now["spent_usd"], now["limit_usd"]) if name == "the run" else (now["by_condition"].get(name, 0), now.get("limits_of", {}).get(name, now["limit_each_usd"]))
                print(f"{clock()[:16]} PAUSE of {name}: US$ {spent:.2f} of {limit:g} are spent. Nothing new begins there, everything stays up. To go on, write higher limits into {file}", flush=True)
            near = set(now["near_limit"]); free = shutil.disk_usage(folder).free / 1e9; low = time.time() + 150 if free < args.keep_free else 0.0      # looked at again long before
            await client.http.post(cfg["proxy"] + "/_bench/rest", json={"until": max(until, low), "why": f"only {free:.0f} GB are free on the disk" if low > until else why}); now = await client.look()
            if (now["paused_until"] > time.time()) != paused:
                paused = not paused; print(f"{clock()[:16]} " + (f"PAUSE until {datetime.fromtimestamp(now['paused_until'], timezone.utc):%Y-%m-%d %H:%M} UTC: {now['why']}. Leave this program running, it goes on by itself." if paused else "The pause is over."), flush=True)
        except (ProxyGone, httpx.HTTPError):
            pass                                           # guard() says so
        await asyncio.sleep(2 if args.stub else 60)


def needs_embeddings(folder: Path) -> bool:
    """Does a system that uses the common embedding server write or read at this moment? Otherwise the server may be stopped or changed. A second
    condition uses what its owner uses; get() does not know its name, and a folder with an unknown name must not end the run."""
    owner = {m: n for n, c in ALL.items() for m in (*c.also, *c.later)}

    def common(name: str) -> bool:
        try:
            return get(owner.get(name, name)).embeddings == "common"
        except SystemExit:
            return False
    return any(common(f.parent.parent.name) and json.loads(f.read_text() or "{}").get("state") in ("writing", "reading", "asking", "copying") for f in folder.glob("*/r[0-9]*/state.json"))


async def reachable(url: str) -> bool:
    async with httpx.AsyncClient(trust_env=False, timeout=10) as h:
        try:
            return (await h.get(url + "/models")).status_code == 200
        except httpx.HTTPError:
            return False


async def guard(shared: list[subprocess.Popen], embed: str, busy: Any = lambda: True) -> str:
    """Comes back only when something breaks that all conditions share. Then it is our fault and not theirs, and every
    batch they would lose from now on would be held against them."""
    missed = 0
    async with httpx.AsyncClient(trust_env=False, timeout=20) as h:
        while True:
            await asyncio.sleep(5)
            if any(p.poll() is not None for p in shared):
                return ENDED
            if embed and busy():
                try:
                    (await h.get(embed + "/models")).raise_for_status(); missed = 0
                except httpx.HTTPError:
                    missed += 1
                if missed == 4:
                    return "the embedding server does not answer"


async def side_by_side(folder: Path, jobs: list[tuple[str, int]], cfg: dict, args: argparse.Namespace, shared: list[subprocess.Popen], embed: str) -> dict[str, int]:
    """One process per repetition; first the first repetition of every condition, then the second, and so on."""
    gate = asyncio.Semaphore(args.side_by_side); running: dict[str, asyncio.subprocess.Process] = {}; codes: dict[str, int] = {}; look = Client(cfg["proxy"], cfg["secret"], RUNNER, 1)

    async def one(name: str, rep: int) -> None:
        async with gate:
            place = folder / name / f"r{rep}"; place.mkdir(parents=True, exist_ok=True); what = f"{name}/{rep}"
            while name in args.later.split(",") and not ((folder / "go").exists() or (folder / f"go-{name}").exists()) or embed and not args.stub and get(name).embeddings == "common" and not await reachable(embed):
                await asyncio.sleep(STEP)
            while codes.get(what, 5) == 5:                 # 5: it lost something in a pause of the account
                await look.wait()
                with (place / "worker.log").open("a") as log:
                    log.write(f"--- {clock()}\n"); log.flush()
                    p = running[what] = await asyncio.create_subprocess_exec(sys.executable, "-m", "bench.run", *sys.argv[1:], "--port", str(args.port), "--worker", what, cwd=ROOT, stdout=log, stderr=log, start_new_session=True, preexec_fn=end_with_parent)
                codes[what] = await p.wait(); print(f"{clock()[11:16]} {name}-r{rep}: " + {0: "done", 3: "stopped by a spend limit", 4: "stopped", 5: "did not wait for the end of the pause, begins again after it"}.get(codes[what], f"FAILED, see {place.relative_to(folder)}/worker.log"), flush=True)

    watch = asyncio.create_task(progress(folder, jobs, cfg)); broken = asyncio.create_task(guard(shared, embed, lambda: needs_embeddings(folder))); work = asyncio.gather(*(one(*j) for j in jobs))
    try:
        await asyncio.wait({work, broken}, return_when=asyncio.FIRST_COMPLETED); gone = broken.result() if broken.done() else ENDED if any(p.poll() is not None for p in shared) else ""
        if gone:
            print(f"STOPPED: {gone}. Everything is told to stop.", flush=True); work.cancel()
        else:
            await work
    finally:
        watch.cancel(); broken.cancel(); work.cancel(); left = [p for p in running.values() if p.returncode is None]
        for p in left:
            p.terminate()                                  # they stop their systems and remove their containers
        if left:
            await asyncio.wait([asyncio.create_task(p.wait()) for p in left], timeout=300)
        await look.close()
    return {f"{n}/{r}": codes.get(f"{n}/{r}", 4) for n, r in jobs}


async def again(folder: Path, jobs: list[tuple[str, int]], cfg: dict, args: argparse.Namespace) -> None:
    """Another model answers from the contexts that are there. Nothing is written or searched again."""
    for name, rep in [(m, r) for n, r in jobs for m in with_seconds(n, r, cfg, args.without)]:
        d = folder / name / f"r{rep}"; contexts = {(r["wording"], r["id"]): r for r in lines(d / "contexts.jsonl")}
        if len(contexts) < len(questions(cfg)):
            print(f"{name}-r{rep} has no complete contexts, left out", flush=True); continue
        client = Client(cfg["proxy"], cfg["secret"], name, rep)
        try:
            await answers(d, contexts, cfg, args, client, args.answer_model, d / f"answers.{re.sub(r'[^A-Za-z0-9.-]+', '_', args.answer_model)}.jsonl", one_by_one=getattr(ALL.get(name), "one_by_one", False))
        finally:
            await client.close()


async def wide(folder: Path, names: list[str], cfg: dict, args: argparse.Namespace) -> None:
    """Does the cap decide the order of the systems? The main conditions answer again from the saved search results of the first
    repetition, with twice the room and otherwise by the same rule, in the main wording. Nothing is written or searched again."""
    for name in names:
        d = folder / name / "r1"; saved = [r for r in lines(d / "returned.jsonl") if r["wording"] == cfg["set"].main]; hits = {r["id"]: [h for h in r["returned"] if ("text" in h or "frame" in h) and h.get("chosen_wide", True)] for r in saved}
        if get(name).track not in ("text", "native") or len(saved) < len(cfg["questions"]) or not any(hits.values()):
            print(f"{name} is left out: " + ("not a main condition" if get(name).track not in ("text", "native") else "its search results are not complete, or it is the released recall(), which has no more"), flush=True); continue
        contexts = {}; kept = d / "standing.json"; stands = json.loads(kept.read_text())["text"] if kept.exists() else ""; drawn_ = {i for _, i, _ in questions(cfg, "wide")}
        for qid, h in hits.items():
            if qid not in drawn_:
                continue
            pictures = sorted((x for x in h if "frame" in x), key=lambda x: x["t"]); body, info, _ = lay_out([] if pictures else h, WIDE, stands)
            if pictures:
                info = {"tokens": len(pictures) * PICTURE, "cut": False, "records": len(pictures), "pictures": [{k: x[k] for k in ("frame", "t", "title")} for x in pictures]}
            text, info = finish(body, info); contexts[cfg["set"].main, qid] = {"id": qid, "wording": cfg["set"].main, "context": text, **info}
        (d / "wide_contexts.jsonl").unlink(missing_ok=True); put(d / "wide_contexts.jsonl", *contexts.values()); client = Client(cfg["proxy"], cfg["secret"], name, 1)
        try:
            await answers(d, contexts, cfg, args, client, cfg["models"]["answer"], d / "wide_answers.jsonl", [x for x in questions(cfg, "wide") if x[0] == cfg["set"].main], f" {WIDE} tokens")
        finally:
            await client.close()


async def second_opinion(folder: Path, cfg: dict, args: argparse.Namespace) -> None:
    """All conditions of the run together, whatever --conditions says."""
    if cfg["set"].name == "v1":
        raise SystemExit("the second opinion is not made for the first question set")
    names = sorted({p.parent.parent.name for p in folder.glob("*/r*/answers.jsonl")}); client = Client(cfg["proxy"], cfg["secret"], opinion.NAME, 1)
    try:
        await opinion.ask(folder, names, cfg["set"], cfg["questions"], cfg["now"], client, args.second_opinion, args.parallel * 2, args.opinion_effort)
    finally:
        await client.close()
        judged, apart, left = opinion.write_disagreements(folder, names, cfg["set"], cfg["questions"])
        print(f"{judged} different answers judged, {apart} disagreements with the rules, {left} not settled: {folder.name}/{opinion.FOLDER}/disagreements.md", flush=True)


def arguments() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = ap.add_argument
    add("--run", required=True); add("--conditions", default="no_memory", help="default: no_memory"); add("--no-reuse-check", action="store_true", help="go on with a condition that asks one after the other, even if the gateway does not reuse the beginning"); add("--once", default="", metavar="NAMES", help="these run once, whatever --reps says"); add("--without", default="", metavar="NAMES", help="these are left out, also second conditions that read from the store of another"); add("--transcripts", action="store_true", help="only make the shared transcripts"); add("--reps", type=int, default=1, help="repetitions of the main conditions; second conditions, such as mem0_batch or hindsight_common, always run once")
    add("--limit", type=float, default=40.0, help="US dollars for the whole run; near it the run pauses, see limits.json"); add("--limit-each", type=float, help="and for one condition with all its repetitions")
    add("--side-by-side", type=int, default=40, help="how many repetitions run at the same time"); add("--parallel", type=int, default=4, help="calls at the same time for transcripts and answers, for each repetition")
    add("--gateway-parallel", type=int, default=24, help="calls to the gateway at the same time, of all repetitions together"); add("--pause-at", type=float, default=97.0, help="percent of the account at which the run pauses, see BENCH_USAGE"); add("--keep-free", type=float, default=10.0, metavar="GB", help="the run also pauses while less than this is free on the disk")
    add("--batches", type=int, help="only the first N batches of each day, for a trial"); add("--questions", choices=SETS, help=f"question set, default {DEFAULT}"); add("--natural-only", action="store_true", help="leave out the direct wording")
    add("--settings", choices=("long", "first"), help="first: exactly those of the first table; default for a new run: long"); add("--person", help="the name of the owner of the desktop, default: the one in the question set")
    add("--answer-model", help="only answer again from the saved contexts, with this model; its price must be in scenario/prices.json")
    add("--hold", action="store_true", help="only write; then every system stays up as it is until it is asked, see bench/hold.py")
    add("--from-kept", default="", metavar="RUN:CONDITIONS", help="with --hold: these conditions start from the kept copies of their stores in another run (bench/kept.py); the others write")
    add("--texts-of", default="", metavar="ROUND:DAY", help="only the shared texts of a day that is written later, for the round of that name (bench/hold.py)")
    add("--writer", default="", metavar="MODEL", help=f"the model that the systems use inside, for writing and for their own calls when searching, instead of {MODELS['writer']}. The transcripts stay those of {MODELS['writer']} and have to be there")
    add("--limits-of", default="", metavar="NAME=USD,...", help="limits of single conditions, instead of --limit-each"); add("--later", default="", metavar="NAMES", help="these begin only when the file go, or go-<name> for one of them, lies in the folder of the run")
    add("--alone-first", type=int, default=0, metavar="N", help="in the first pass each system writes its first N batches while no other writes: its pace alone. Not those of --once")
    add("--everything-on", type=int, metavar="N", help="everything read answers only N questions, drawn by kind, see draw.py"); add("--check-on", type=int, metavar="N", help="and --wide only N; give both every time the run is started")
    add("--wide", action="store_true", help="only answer again from the saved search results of the first repetition, with 8,000 tokens"); add("--judge-of-the-same-maker", action="store_true", help="allow a judge from the maker of the answer model, but never the answer model itself; the report has to say so"); add("--second-opinion", metavar="MODEL", help="only judge every answer with this model of another vendor and list where it disagrees with the rules"); add("--limit-opinion", type=float, default=10.0, help="spend limit of the second opinion, on top of --limit"); add("--opinion-effort", default="low", help="reasoning effort of that model")
    add("--stub", action="store_true", help="the stand-in model"); add("--report", action="store_true", help="only the tables"); add("--no-brief", action="store_true", help="MIRIX with screenshots: leave out the panel refresh that watch-along does after each write")
    add("--port", type=int, default=0, help="port of the proxy, default: a free one"); add("--docker-host", default=os.getenv("BENCH_DOCKER_HOST", "172.17.0.1"), help="address of this machine as containers see it, empty if there is no docker"); add("--keep-server", action="store_true", help="MIRIX with screenshots: do not remove the server"); add("--worker", help=argparse.SUPPRESS)
    return ap.parse_args()


async def main() -> int:
    args = arguments(); folder = RUNS / args.run; args.port = args.port or free_port()
    tokens.STUB = args.stub
    if args.worker:
        return await worker(args.worker, args, folder)
    if args.report:
        print(report.build(folder)); return 0
    names, args.named = by_name([n for n in (args.conditions.split(",")) if n not in args.without.split(",")]); kinds = [get(n) for n in names]
    for name, why in BROKEN.items():
        print(f"bench/systems/{name}.py cannot be used: {why}")
    prices = json.loads((SCENARIO / "prices.json").read_text())["models"]; other = args.answer_model or args.second_opinion
    if args.writer and args.writer not in prices:
        raise SystemExit(f"no price for {args.writer} in scenario/prices.json")
    if other and other not in prices:
        raise SystemExit(f"no price for {other} in scenario/prices.json")
    if args.second_opinion and not args.stub and prices[other]["vendor"] == prices[MODELS["answer"]]["vendor"] and not args.judge_of_the_same_maker:
        raise SystemExit(f"{other} is from the same vendor as the answer model")
    if args.second_opinion and other == MODELS["answer"]:
        raise SystemExit("the answer model does not judge its own answers")
    os.environ.setdefault("BENCH_UPSTREAM", os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    os.environ.setdefault("BENCH_UPSTREAM_KEY", os.environ.pop("OPENAI_API_KEY", ""))
    if other and os.environ.get("BENCH_SECOND_UPSTREAM"):
        os.environ["BENCH_UPSTREAM"] = os.environ["BENCH_SECOND_UPSTREAM"]; os.environ["BENCH_UPSTREAM_KEY"] = os.environ.get("BENCH_SECOND_UPSTREAM_KEY", "")
    os.environ.pop("BENCH_SECOND_UPSTREAM_KEY", None)
    if subprocess.run([sys.executable, "-m", "bench.freeze", "--check"], cwd=ROOT, stdout=subprocess.DEVNULL).returncode:
        raise SystemExit("the recorded stream has changed: run python -m bench.freeze --check")
    if not args.stub and not os.environ.get("BENCH_UPSTREAM"):
        raise SystemExit("set BENCH_UPSTREAM and BENCH_UPSTREAM_KEY, or use --stub")
    cfg = config(args, folder, [] if other or args.wide or args.transcripts else names); lock = (folder / "lock").open("w"); jobs = jobs_of(names, args.reps, args.once.split(",")); codes: dict[str, int] = {}; procs = []; account = None
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit(f"run {args.run} is already going on") from None
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, asyncio.current_task().cancel)
    if cfg["code"]["commit"] != cfg["commit"] or cfg["code"]["changed"]:
        print(f"NOTE: the code is not that of commit {cfg['commit'][:7]}, with which this run began" + (": changed or new: " + ", ".join(cfg["code"]["changed"][:8]) if cfg["code"]["changed"] else f", but of {cfg['code']['commit'][:7]}"), flush=True)
    embed_needed = not (args.stub or other or args.wide or args.transcripts) and any(k.embeddings == "common" for k in kinds)
    try:
        upstream = os.environ.get("BENCH_UPSTREAM", ""); embed = EMBED; more = {}
        if args.stub:
            stub = f"127.0.0.1:{free_port()}"; procs.append(spawn("bench.stub_model", folder / "stub.log", BENCH_LISTEN=stub)); await up(f"http://{stub}/", procs[-1]); upstream = embed = f"http://{stub}/v1"; more = {"BENCH_UPSTREAM_KEY": ""}
        elif embed_needed and any(k.embeddings == "common" and n not in args.later.split(",") for n, k in zip(names, kinds)):
            try:
                await up(embed + "/models", seconds=3)
            except RuntimeError:
                raise SystemExit("the embedding server is not running: embed/server.sh start") from None
        listen = f"127.0.0.1:{args.port}" + (f",{args.docker_host}:{args.port}" if args.docker_host and any(k.writes for k in kinds) else "")
        limit, each = cfg["limit_usd"], cfg["limit_each_usd"]
        if args.second_opinion:                            # a limit of its own: what was spent before does not count
            limit, each = sum(r.get("cost_usd") or 0 for r in lines(folder / "ledger.jsonl")) + args.limit_opinion, args.limit_opinion
        procs.append(spawn("bench.proxy", folder / "proxy.log", BENCH_UPSTREAM=upstream, BENCH_EMBED=embed, BENCH_SECRET=cfg["secret"], BENCH_LIMIT_USD=str(limit), BENCH_LIMIT_EACH_USD=str(each), BENCH_LIMITS_OF="{}" if args.second_opinion else json.dumps(cfg.get("limits_of", {})), BENCH_ASK_AT_LIMIT="" if other or args.wide else "1", BENCH_PARALLEL=str(args.gateway_parallel), BENCH_LEDGER=str(folder / "ledger.jsonl"), BENCH_LISTEN=listen, **more))
        await up(cfg["proxy"] + "/_bench/status", procs[-1]); os.environ.pop("BENCH_UPSTREAM_KEY", None)       # only the proxy needs it
        usage = "" if other and os.environ.get("BENCH_SECOND_UPSTREAM") else os.environ.get("BENCH_USAGE", ""); account = asyncio.create_task(watch_account(folder, cfg, args, usage))
        if not usage and not args.stub:
            print("NOTE: BENCH_USAGE is not set, so the run cannot pause before the account is full, only when it is.", flush=True)
        if args.answer_model:
            await again(folder, jobs, cfg, args)
        elif args.wide:
            await wide(folder, names, cfg, args)
        elif args.second_opinion:
            await second_opinion(folder, cfg, args)
        else:
            if any(k.transcribed for k in kinds):
                if cfg["models"]["writer"] != MODELS["writer"] and not all(transcripts.path(folder, r).with_suffix(".sha256").exists() for r in range(1, args.reps + 1)):
                    raise SystemExit(f"the shared transcripts are made by {MODELS['writer']} for every table: put the frozen ones into {folder.name}/{transcripts.NAME} first")
                later, _, day = args.texts_of.partition(":"); batches = lines(STREAM / "batches" / f"day_{day}.jsonl") if later else batches_of(args); need = args.reps if args.transcripts else max(r for n, r in jobs if get(n).transcribed); clients = {r: Client(cfg["proxy"], cfg["secret"], transcripts.NAME, r) for r in range(1, need + 1)}      # no more than somebody reads
                await asyncio.gather(*(transcripts.make(folder, r, batches, c, cfg["models"]["writer"], args.parallel, later) for r, c in clients.items())); print(f"{clock()[11:16]} transcripts ready", *([price_of_everything(cfg, args.reps)] if args.transcripts or "read_all" in names else []), sep="\n", flush=True)
            if not args.transcripts:
                codes = await side_by_side(folder, jobs, cfg, args, procs, embed if embed_needed else "")
    except SpendLimit as e:
        print("STOPPED:", e, flush=True)
    finally:
        if account:
            account.cancel()
        for p in reversed(procs):
            p.terminate()
            try:
                p.wait(30)
            except subprocess.TimeoutExpired:
                p.kill()
        trace.compress(folder / "calls")
    if cfg.get("hold"):                                    # nothing was answered, so there is no table
        print("\n".join(f"{n}: {json.loads((folder / n / 'r1/state.json').read_text()).get('state')}" for n, _ in jobs if (folder / n / "r1/state.json").exists())); wrong = trace.check(folder / "calls", folder / "ledger.jsonl"); failed = [k for k, v in codes.items() if v]
        print((f"THE RECORDS DO NOT FIT THE LEDGER ({len(wrong)})\n" if wrong else "") + ("Not finished: " + ", ".join(failed) if failed else "All finished.")); return 1 if failed or wrong else 0
    # scores are shown only when they are asked for, so that nobody sees them by chance while something is still being settled
    print(report.build(folder) if args.stub else report.only_costs(folder) + f"\nThe tables with the scores: python -m bench.run --run {args.run} --report"); wrong = trace.check(folder / "calls", folder / "ledger.jsonl")
    if wrong:
        print(f"THE RECORDS DO NOT FIT THE LEDGER ({len(wrong)}):", *wrong[:5], sep="\n")
    failed = [k for k, v in codes.items() if v]; print("Not finished: " + ", ".join(failed) + ". Start the same command again to go on." if failed else "All finished.")
    return 1 if failed or wrong else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
