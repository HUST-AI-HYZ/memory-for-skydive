"""Write now, ask later. With --hold a run only writes; then every system stays up as it is, and answers questions that are put there later.

  <run>/ask/<round>.json      {"questions": [{"id": "...", "question": "..."}, ...]}: every system searches for each of them, in this order
  <run>/ask/<round>.json      {"write": {"days": [2]}}: every system goes on writing with these days of the same recording, in the order of the names of the files among the questions. What it had listed
                              before (store.jsonl, standing.json, handover.json) stays as <name>_before_<round>, second conditions get a new copy at the next questions, and a new backup is made
  "as_of" in a file with questions is the moment that the systems see during this round, if it is not that of the question set
  <run>/ask/stop              an empty file: every system is stopped and removed, as at the end of any run

What comes back lies in <run>/<condition>/r1/asked/<round>/: returned.jsonl and contexts.jsonl as in every run, and state.json. No answer is made here.
While a system waits, its clock stands still, at the end of the recording; for the questions it shows the moment that the question set names ("as_of").

With the settings "long" standing text and the page for somebody who takes over are made before the waiting begins, once, as in every run: they
belong to writing. The second conditions that work on a copy of the finished store (Condition.later) come with the first round: the store is stopped,
copied and started again, and the copy then stays as long as the store itself and answers every round, in <second condition>/r1/asked/<round>/. If a
copy cannot be made, its state.json says why, and only this condition is missing.

A copy of each store is made as soon as it is written, for the case that the machine goes down: <condition>/r1/backup/<volume>.tar.gz for what lies in
Docker volumes, and store/ for the others. Before and after each round the records are listed; state.json says whether asking has changed any.
"""
from __future__ import annotations

import asyncio, gzip, hashlib, json, os, shutil, signal, subprocess, traceback
from pathlib import Path
from typing import Any, Callable

import httpx

from . import tokens
from .client import AccountFull, NotTheirFault

FOLDER, STOP, TAR = "ask", "stop", "ankane/pgvector:v0.5.1"      # an image that is there for MIRIX and has tar


DOCKER = shutil.which("docker")      # a system that is only a Python process needs none


def volumes(project: str) -> list[str]:
    if not DOCKER: return []
    return subprocess.run(["docker", "volume", "ls", "-q", "--filter", f"label=com.docker.compose.project={project}"], capture_output=True, text=True).stdout.split()


class NotReady(RuntimeError):
    """What a round asks for is not in order yet. Nothing has been done, the system waits until it is."""


class NotCopied(RuntimeError):
    """The copy of a store is missing or not whole, so the store stays where it is."""


def project_of(cond: Any) -> str:
    """The name of its containers and volumes; the row of watch-along has it on its server."""
    return getattr(cond, "project", "") or getattr(getattr(cond, "server", None), "project", "")


def back_up(place: Path, project: str, to: str = "backup", process: Any = None) -> dict:
    """The containers, or the system's own server, stand still for the seconds that this takes, so that the copy is of one moment. A database repairs such a copy itself when it starts.
    Each file is read through once and has its checksum beside it."""
    names = volumes(project); up = subprocess.run(["docker", "ps", "-q", "--filter", f"label=com.docker.compose.project={project}"], capture_output=True, text=True).stdout.split() if DOCKER else []; out: dict = {}; folder = place / to; folder.mkdir(exist_ok=True)
    alive = process if process is not None and process.poll() is None else None

    def done(name: str, f: Path, code: int) -> None:
        whole = code == 0 and subprocess.run(["tar", "tzf", str(f)], capture_output=True).returncode == 0; sha = hashlib.sha256(f.read_bytes()).hexdigest()
        f.with_name(f.name + ".sha256").write_text(f"{sha}  {f.name}\n"); out[name] = {"bytes": f.stat().st_size, "whole": whole, "sha256": sha}
    if up:
        subprocess.run(["docker", "pause", *up], capture_output=True, check=True)
    try:
        if alive:
            os.killpg(alive.pid, signal.SIGSTOP)
        for v in names:
            f = folder / f"{v}.tar.gz"
            with f.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=3, mtime=0) as z:
                p = subprocess.Popen(["docker", "run", "--rm", "--network", "none", "-v", f"{v}:/v:ro", "--entrypoint", "tar", TAR, "cf", "-", "-C", "/v", "."], stdout=subprocess.PIPE); shutil.copyfileobj(p.stdout, z); code = p.wait()
            done(v, f, code)
        for part in ("store", "server"):                       # server: what watch-along's own MIRIX keeps beside its volumes
            if (place / part).is_dir() and any((place / part).iterdir()):
                f = folder / f"{part}.tar.gz"
                with f.open("wb") as z:
                    code = subprocess.run(["tar", "czf", "-", "-C", str(place), part], stdout=z).returncode
                f.chmod(0o600); done(part, f, code)
    finally:
        if alive:
            os.killpg(alive.pid, signal.SIGCONT)
        if up:
            subprocess.run(["docker", "unpause", *up], capture_output=True, check=True)
    return out


async def secured(cond: Any, place: Path, to: str = "backup") -> dict:
    """A copy of the store as it is now. Raises NotCopied if a part of it is not whole."""
    project = project_of(cond)
    if not project:
        cond.touched = False; return {}                                    # nothing outside this process, so nothing that could be removed
    out = await asyncio.to_thread(back_up, place, project, to, getattr(cond, "process", None))
    if bad := [k for k, v in out.items() if not v["whole"]]:
        raise NotCopied(f"no whole copy of {', '.join(bad)}")
    if getattr(cond, "secret", None):                          # the database of MIRIX opens only with the password it was made with. It is of these containers alone
        access = {"secret": cond.secret}
        if getattr(cond, "http", None) and "X-API-Key" in cond.http.headers:
            access["api_key"] = cond.http.headers["X-API-Key"]
        path = place / to / "access.json"
        path.touch(mode=0o600)
        path.write_text(json.dumps(access))
    cond.touched = False; return out


async def put_away(cond: Any, place: Path, note: Callable[..., None]) -> None:
    """Stopping removes volumes. If a checked backup fails, leave the system up and report it in state.json."""
    if getattr(cond, "touched", False):
        try:
            to = "backup" if not (place / "backup").exists() else f"backup-{1 + len(list(place.glob('backup*')))}"; out = await secured(cond, place, to)
            if out:
                note(place, backup=out, backup_in=to)
        except Exception as e:  # noqa: BLE001 - whatever the reason, then nothing is removed
            note(place, left_running=f"{type(e).__name__}: {e}"[:500]); print(f"LEFT RUNNING, because its store could not be copied: {place.parent.name}, {project_of(cond)}: {e}", flush=True); return
    await cond.stop()


async def left_over(cond: Any, place: Path) -> None:
    """What a run that was killed has left behind: the start of a system empties its volumes and its folder, so they are copied first."""
    project = project_of(cond)
    if project and (volumes(project) or (place / "store").is_dir() and any((place / "store").iterdir())):
        out = await asyncio.to_thread(back_up, place, project, f"left_over-{1 + len(list(place.glob('left_over-*')))}")
        if bad := [k for k, v in out.items() if not v["whole"]]:
            raise NotCopied(f"what an earlier run left behind cannot be copied, so nothing is started: {', '.join(bad)}")


def listed(records: list[str]) -> str:
    return hashlib.sha256("\n\0".join(sorted(records)).encode()).hexdigest()


def note_of(cond: Any) -> Callable[..., None]:
    return getattr(cond, "note", None) or (lambda *a, **w: None)


def rounds(desk: Path, place: Path) -> list[Path]:
    """What is to be asked and has not been asked of this system. A file that is just being written is no JSON yet."""
    out = []
    for f in sorted(desk.glob("*.json")):
        try:
            said = json.loads(f.read_text(encoding="utf-8")); whole = bool(said["questions"] if "questions" in said else said["write"]["days"])
        except (ValueError, KeyError, TypeError):
            whole = False
        if whole and not (place / "asked" / f.stem / "state.json").exists():
            out.append(f)
    return out


async def copied(cond: Any, name: str, to: Path, note: Callable[..., None], make: Callable[[str, Path], Any]) -> Any:
    """The second condition with its copy of the store, or None. The store runs again afterwards. make() is run.finished_copy(): it also looks whether the
    function of the system did anything, because the systems report success when every call of the model has failed."""
    to.mkdir(parents=True, exist_ok=True); note(to, state="copying", store_of=cond.name, title=cond.later[name][1], note=cond.later[name][2], track="second", main=cond.main or cond.name)
    try:
        while True:
            try:
                await cond.client.wait(); own = await make(name, to)
                if own.changed:
                    (to / "standing.json").write_text(json.dumps({"text": own.stands, "tokens": tokens.count(own.stands)}, indent=1, ensure_ascii=False), encoding="utf-8")
                    (to / "store.jsonl").write_text("".join(json.dumps({"text": r}, ensure_ascii=False) + "\n" for r in await own.records()), encoding="utf-8")
                note(to, state="held", store_of=name if own.changed else cond.name); return own
            except AccountFull:                                      # the store is still there: a new copy after the pause
                await let_go(cond, name)
    except NotTheirFault:
        raise
    except Exception as e:  # noqa: BLE001
        traceback.print_exc(); note(to, state="failed", error=f"on a copy of the store: {type(e).__name__}: {e}"[:1000]); print(f"{name} is missing: {e}", flush=True); await let_go(cond, name); return None
    finally:
        await started_again(cond)


async def started_again(cond: Any) -> None:
    """The finished store after second() has stopped it: the same containers, or for a system without containers its server on the same folder."""
    if hasattr(cond, "run"):
        await asyncio.to_thread(cond.run, "up", "-d", "--wait"); return
    kept = {k: getattr(cond, k) for k in ("day", "dead", "wrote") if hasattr(cond, k)}; await cond.start()      # what EverOS counts while it writes
    for k, v in kept.items():
        setattr(cond, k, v)


async def let_go(cond: Any, name: str = "") -> None:
    """Stops the copies, or that of one second condition, whether it was finished or not."""
    for c in [c for c in getattr(cond, "copies", ()) if not name or c.folder.parent.name == name]:
        cond.copies.remove(c); await put_away(c, c.folder, note_of(cond)); await c.client.close()


async def hold(cond: Any, place: Path, desk: Path, note: Callable[..., None], wait_for: Any, read_all: Any, embed: str, main: str, seconds: dict[str, Path] | None = None, make: Any = None, go_on: Any = None) -> None:
    cond.note = note
    try:
        await waiting(cond, place, desk, note, wait_for, read_all, embed, main, seconds or {}, make, go_on)
    finally:
        if seconds:
            await let_go(cond)


async def waiting(cond: Any, place: Path, desk: Path, note: Callable[..., None], wait_for: Any, read_all: Any, embed: str, main: str, seconds: dict[str, Path], make: Any, go_on: Any = None) -> None:
    if os.environ.get("BENCH_LIVE_PORT") or os.environ.get("BENCH_CLOCK"):      # the store is a copy or can be made again, so it is not backed up
        from . import live
        desk.mkdir(exist_ok=True); note(place, state="held")
        if os.environ.get("BENCH_LIVE_PORT"):
            cond.cfg = {**cond.cfg, "as_of": os.environ["BENCH_LIVE_AS_OF"]}; cond.asks_begin(); await live.serve(cond, place, desk, int(os.environ["BENCH_LIVE_PORT"])); cond.touched = False
        return
    desk.mkdir(exist_ok=True); first = listed(await cond.records()); note(place, state="backing up"); kept = await secured(cond, place); note(place, state="held", backup=kept, records=first)

    async def reachable() -> bool:
        """The common embedding server may have been stopped in the meantime. Its absence is our fault and must not look like a failed search."""
        if cond.embeddings != "common" or not embed:
            return True
        async with httpx.AsyncClient(trust_env=False, timeout=10) as h:
            try:
                return (await h.get(embed + "/models")).status_code == 200
            except httpx.HTTPError:
                return False
    copies: dict[str, Any] = {}; complained = ""
    while not (desk / STOP).exists():
        todo = rounds(desk, place)
        if not todo:
            await wait_for(cond, lambda: (desk / STOP).exists() or bool(rounds(desk, place))); continue
        if not await reachable():
            note(place, state="waits for the embedding server"); await asyncio.sleep(5); continue
        f = todo[0]; raw = f.read_bytes(); said = json.loads(raw)
        if "write" in said:
            try:
                await go_on(said["write"], f.stem, only_look=True)
            except NotReady as e:                          # hours of writing must not be lost for a list with a fault: put it right, and the round goes on by itself
                if str(e) != complained:
                    complained = str(e); note(place, state="held", waits_for=f"round {f.stem}: {e}"[:500]); print(f"WAITS: {place.parent.name}, round {f.stem}: {e}", flush=True)
                await asyncio.sleep(5); continue
            complained = ""; note(place, waits_for=None); await let_go(cond); copies.clear(); note(place, state="writing"); n = await go_on(said["write"], f.stem); first = listed(await cond.records()); note(place, state="backing up"); kept = await secured(cond, place, f"backup-{f.stem}")
            to = place / "asked" / f.stem; to.mkdir(parents=True, exist_ok=True); (to / "state.json").write_text(json.dumps({"written": n, "records": first, "backup": kept, "asked_sha256": hashlib.sha256(raw).hexdigest()}, indent=1)); note(place, state="held"); continue
        asked = [(main, q["id"], q["question"]) for q in said["questions"]]; note(place, state="asking")
        if said.get("as_of"):
            cond.cfg = {**cond.cfg, "as_of": said["as_of"]}
        cond.asks_begin()

        async def ask(who: Any, read: Any, folder: Path, written: str) -> dict:
            to = folder / "asked" / f.stem; shutil.rmtree(to, ignore_errors=True); to.mkdir(parents=True); before = listed(await who.records()); got = await read_all(who, read, to, asked); after = listed(await who.records())
            return {"questions": len(got), "failed": sum("error" in x for x in got.values()), "asked_sha256": hashlib.sha256(raw).hexdigest(), "records_before": before, "records_after": after, "changed_by_asking": before != after, "as_written": before == written}
        done = await ask(cond, cond.read, place, first); lacking = []
        for n, to in seconds.items():
            if n not in copies:
                copies[n] = await copied(cond, n, to, note, make); written = listed(await copies[n].records()) if copies[n] else ""; copies[n] = copies[n] and (copies[n], written)
            if not copies[n]:
                lacking.append(n); continue
            try:
                own, written = copies[n]; row = await ask(own, getattr(own, cond.later[n][0]), to, written); (to / "asked" / f.stem / "state.json").write_text(json.dumps(row, indent=1))
            except NotTheirFault:
                raise
            except Exception as e:  # noqa: BLE001 - ten searches in a row failed: only this condition is missing
                traceback.print_exc(); note(to, state="failed", error=f"round {f.stem}: {type(e).__name__}: {e}"[:1000]); print(f"{n} is missing: {e}", flush=True); copies[n] = None; lacking.append(n); await let_go(cond, n)
        (place / "asked" / f.stem / "state.json").write_text(json.dumps({**done, **({"missing": lacking} if lacking else {})}, indent=1)); note(place, state="held")      # last, because it says that the round is through
