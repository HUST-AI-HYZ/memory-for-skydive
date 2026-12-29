"""EverOS, its own small server from the Python package, called over its HTTP API. Notes and settings: systems/IMAGES.md."""
from __future__ import annotations

import asyncio, json, os, re, shutil, sqlite3, subprocess, time
from datetime import datetime
from pathlib import Path

import httpx

from ..conditions import end_with_parent, project
from .base import CPUS, Sidecar

USER = "user"
FAILED = re.compile(r"\] (?:reflection_reflector_failed|reflection_reflector_unexpected_error|reflection_cluster_skipped|reflection_cluster_unexpected_error|reflection_deprecate_failed|reflection_deprecate_unexpected_error)\b")      # its names for a topic that was not merged because of an error; the last two: after the model call, the old episodes stay in use
HEAD = re.compile(r"^## (\d{4}-\d\d-\d\d) (\d\d:\d\d:\d\d) UTC, window: ", re.M)       # as transcripts.headed() writes it
THREADS = {k: str(CPUS) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "LANCE_CPU_THREADS", "RAYON_NUM_THREADS", "TOKIO_WORKER_THREADS")}      # the last three are LanceDB's
ENTRY = re.compile(r"<!-- entry:(\S+) -->\n(.*?)<!-- /entry:\1 -->", re.S)               # one memory in a Markdown file


def messages(text: str, person: str = "") -> list[dict]:
    """One message for each screenshot, with its own time and the name of the person, if the system is to know it."""
    cuts = list(HEAD.finditer(text)); ends = [m.start() for m in cuts[1:]] + [len(text)]
    return [{"sender_id": USER, **({"sender_name": person} if person else {}), "role": "user", "timestamp": int(datetime.fromisoformat(f"{m[1]}T{m[2]}+00:00").timestamp() * 1000), "content": text[m.start() : end].strip()} for m, end in zip(cuts, ends)]


def about(profile: dict) -> str:
    """The profile as its makers show it in their benchmarks (benchmarks/adapters/_profile.py): one line for each entry, the stated facts first, then
    the traits (none as shipped). Without the summary, which is only the first entry once more."""
    facts = [f"- [{i['category']}] {i['description']}" if i.get("category") else f"- {i['description']}" for i in profile.get("explicit_info") or [] if (i.get("description") or "").strip()]
    traits = [f"- [trait] {i['trait']} -- {i['basis']}" if i.get("trait") else f"- [trait] {i['basis']}" for i in profile.get("implicit_traits") or [] if (i.get("basis") or "").strip()]
    return "\n".join(" ".join(x.split()) for x in facts + traits)


class EverOS(Sidecar):                                               # only its stop() and versions(); there is no serve.py
    unit = "batch"                                                   # one add() with one message per screenshot
    title = "EverOS"
    version = "1.8.0 (25 November 2026), the latest release"
    faults = ()
    name_in = "`sender_name` of every message"
    keeps = "its profile"
    time_is = "of the last message of the episode"
    later = {"everos_reflection": ("read", "EverOS, Reflection once at the end", "A copy of the finished store on which Reflection has run once, by the documented start by hand (POST /api/v2/ome/trigger). It merges episodes on the same "
                                   "topic into one, at most ten groups in a run, and the merged ones are no longer found. Its makers have it off by default and recommend it once a week at most, because each run loses something.")}
    many = 40                                                        # search results; an episode has 150 to 1,300 tokens
    patience = 1800                                                  # seconds until the work behind one batch is over
    merge = 65                                                       # seconds after the last write until keyword search has it all

    async def start(self) -> None:
        self.root = self.store / "everos"; s = self.settings(); port = self.port("http"); self.day = ""; self.dead = 0; self.wrote = 0.0
        for d in ("home", "tmp"):
            (self.store / d).mkdir(parents=True, exist_ok=True)
        env = {**{k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL")}, "HOME": str(self.store / "home"), "TMPDIR": str(self.store / "tmp"), "PYTHONUNBUFFERED": "1", "TZ": "UTC", **THREADS, **self.clock_env(),
               "EVEROS_LLM__MODEL": s["SYS_LLM_MODEL"], "EVEROS_LLM__BASE_URL": s["SYS_LLM_URL"], "EVEROS_LLM__API_KEY": s["SYS_LLM_KEY"], "EVEROS_LLM__TIMEOUT_SECONDS": "300", "EVEROS_LLM__LANGUAGE__TIMEOUT_SECONDS": "60",
               "EVEROS_EMBEDDING__MODEL": s["SYS_EMBED_MODEL"], "EVEROS_EMBEDDING__BASE_URL": s["SYS_EMBED_URL"], "EVEROS_EMBEDDING__API_KEY": s["SYS_EMBED_KEY"], "EVEROS_EMBEDDING__DIM": s["SYS_EMBED_DIM"]}
        everos = [str(self.home / self.python), str(self.home / ".venv/bin/everos")]
        made = None if (self.root / "everos.toml").exists() else await asyncio.to_thread(subprocess.run, [*everos, "init", "--root", str(self.root)], cwd=self.store, env=env, capture_output=True, text=True)      # its two settings files, as shipped
        if made and made.returncode:
            raise RuntimeError(f"everos init: {(made.stdout + made.stderr)[-500:]}")
        self.process = subprocess.Popen([*everos, "server", "start", "--root", str(self.root), "--port", str(port)], cwd=self.store, env=env, stdout=(self.folder / "server.log").open("a"), stderr=subprocess.STDOUT, start_new_session=True, preexec_fn=end_with_parent)
        self.http = httpx.AsyncClient(base_url=f"http://127.0.0.1:{port}", timeout=self.patience, trust_env=False)
        for _ in range(240):
            if self.process.poll() is not None:
                raise RuntimeError(f"everos ended, see {self.folder / 'server.log'}")
            try:
                (await self.http.get("/health")).raise_for_status(); return
            except httpx.HTTPError:
                await asyncio.sleep(0.5)
        raise RuntimeError("everos does not answer")

    async def memory(self, what: str, **body) -> dict:
        r = await self.http.post("/api/v2/memory/" + what, json=body)
        if r.status_code != 200:
            raise RuntimeError(f"{what}: HTTP {r.status_code} {r.text[:300]}")
        return r.json()["data"]

    async def add(self, text: str, time: str, title: str) -> dict | None:
        """The day is the session. EverOS decides by itself where an episode ends; until then its messages wait in a buffer."""
        self.day = "desktop-" + time[:10]; await self.memory("add", session_id=self.day, messages=messages(text, self.person)); return await self.settle()

    def open_work(self) -> tuple[int, int]:
        """(chains of background steps that are not over, chains that failed for good), by the rule of EverOS itself (runs_settled
        in infra/ome/records.py): what counts is the newest run of a step, and "failed" means that another try will come."""
        with sqlite3.connect(f"file:{self.root}/.index/sqlite/ome.db?mode=ro", uri=True, timeout=30) as db:
            last = [s for (s,) in db.execute("SELECT status FROM run_record WHERE rowid IN (SELECT MAX(rowid) FROM run_record GROUP BY event_id, strategy_name)")]
        return sum(s in ("running", "failed") for s in last), sum(s in ("dead_letter", "crashed") for s in last)

    async def settle(self) -> dict | None:
        """Until the facts, the summary and the profile of every finished episode are written and the search index has them. The
        docs ask for two looks in a row that find nothing waiting."""
        end = time.monotonic() + self.patience; calm = 0
        while calm < 2:
            if time.monotonic() > end:
                return {"partial": f"the background work was not finished after {self.patience} s"}
            waiting, dead = await asyncio.to_thread(self.open_work); index = (await self.http.get("/health")).json()["cascade"]
            if waiting or index["pending"] or index["failed_retryable"]:
                calm = 0; self.wrote = time.monotonic()
            else:
                calm += 1
            await asyncio.sleep(1)
        dead += index["failed_permanent"]; new, self.dead = dead - self.dead, max(dead, self.dead)
        return {"partial": f"{new} background steps failed for good (facts, summary, profile or index)"} if new > 0 else None

    async def drain(self) -> dict | None:
        """The day is over: the open episode is closed, as at the end of every session in EverOS's own benchmarks and plugins."""
        if self.day:
            day, self.day = self.day, ""; self.wrote = time.monotonic(); await self.memory("flush", session_id=day); said = await self.settle(); await asyncio.sleep(max(0.0, self.wrote + self.merge - time.monotonic())); return said

    async def search(self, question: str) -> list[dict]:
        found = await self.memory("search", user_id=USER, query=question, top_k=self.many)
        return [{"text": f"{e['subject']}: {e['episode']}", "time": e["timestamp"], "score": e["score"], "raw": e} for e in found["episodes"]]      # shown as in its own benchmarks

    async def second(self, name: str, folder: Path) -> "EverOS":
        """A server of its own on a copy of the folder. The first server is stopped before, so that the copy is not taken in the middle
        of a change; it has been read by then. Reflection runs in it once, and what follows from it (facts, index) is awaited."""
        own = type(self)(self.cfg, self.client.named(name), folder, self.rep); own.project = project(self.cfg, name, self.rep); own.home = self.home; own.clock = self.clock; self.copies.append(own)
        await self.stop(); shutil.rmtree(own.store, ignore_errors=True); await asyncio.to_thread(shutil.copytree, self.root, own.store / "everos")
        log = folder / "server.log"; old = log.stat().st_size if log.exists() else 0      # what an attempt before a pause has written
        await own.client.phase("write", "start"); await own.start(); own.dead = self.dead; await own.client.phase("write", "reflection")
        r = await own.http.post("/api/v2/ome/trigger", json={"name": "reflect_episodes", "force": True, "timeout": own.patience - 60})
        said = r.json() if r.status_code == 200 else {"status": f"HTTP {r.status_code} {r.text[:300]}"}; late = await own.settle(); await own.client.check()
        with sqlite3.connect(f"file:{own.root}/.index/sqlite/system.db?mode=ro", uri=True, timeout=30) as db:
            merged = [dict(zip(("mode", "episodes", "into"), row)) for row in db.execute("SELECT mode, source_count, merged_entry_id FROM reflection_report ORDER BY created_at")]
        (folder / "reflection.json").write_text(json.dumps({"said": said, "merged": merged, **(late or {})}, indent=1, ensure_ascii=False))
        if said["status"] != "ok" or any(x["status"] != "success" for x in said.get("runs", ())):
            raise RuntimeError(f"Reflection did not end well: {json.dumps(said)[:500]}")
        await asyncio.sleep(max(0.0, own.wrote + own.merge - time.monotonic())); wrong = len(FAILED.findall(re.sub(r"\x1b\[[0-9;]*m", "", log.read_bytes()[old:].decode("utf-8", "replace"))))      # only the log says so, one line for each topic
        own.did = f"{len(merged)} topics merged, {wrong} failed"; own.undone = bool(wrong and not merged); own.changed = True; return own

    async def standing(self) -> str:
        """What EverOS keeps about the person whatever the question is: its profile, as a whole. Reading it needs no model."""
        return "\n".join(about(x["profile_data"]) for x in (await self.memory("get", user_id=USER, memory_type="profile"))["profiles"]).strip()

    async def records(self) -> list[str]:
        """From the Markdown files, which are the store; the index is made from them. What Reflection has merged into another entry stays
        in the files and is marked here; a search no longer finds it."""
        me = self.root / "default_app" / "default_project" / "users" / USER; out = []
        for kind, files in (("episode", "episodes/*.md"), ("fact", ".atomic_facts/*.md")):
            for f in sorted(me.glob(files)):
                whole = f.read_text(encoding="utf-8"); old = re.search(r"^deprecated_entries:\n((?:  .*\n)*)", whole, re.M); gone = set(re.findall(r"^  (\S+):", old[1], re.M)) if old else set()
                for entry, body in ENTRY.findall(whole):
                    at = re.search(r"^\*\*timestamp\*\*: (\S{19})", body, re.M); out.append(f"[{at[1] if at else ''}] ({kind}{', merged into another' if entry in gone else ''}) " + "\n".join(x for x in body.split("\n### ", 1)[-1].splitlines() if x.strip()))
        return out + [f"(profile) {f.read_text(encoding='utf-8')}" for f in me.glob("user.md")]
