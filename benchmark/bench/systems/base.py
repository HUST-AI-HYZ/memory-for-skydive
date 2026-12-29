"""Shared base for memory adapters. For screenshots, copy example.py and implement take_in(group, batch).

Pictures.write supplies the recorded screenshots instead of calling the transcript method add(). The runner waits for
pending writes, then searches for each question or Friday request. The other shared methods are:

  start()                    start the system with an empty store; first remove what a crashed run of the same project left
  add(text, time, title)     store one batch: the transcript of up to six screenshots, each part headed by its time and window
  drain()                    come back when everything that was added can be searched; also called at the end of each day
  search(question)           [{"text": ..., "time": ...}, ...] in the system's own order, enough to fill 8,000 tokens if the system
                             can give that much; the context takes the first 4,000. "time" is what the system returns in any of
                             its fields, as an ISO date with a time, or "". A hit may also have "score" and "raw", the record as
                             the system gave it; they go into the traces only
  records()                  the whole store as text, one entry per record
  stop()                     stop the system and remove everything it started, also after a failure

and says in which pieces its makers feed it, from their documentation or their benchmarks:

  unit = "batch"             one add() for up to six screenshots, each part headed by its time and window (the default)
  unit = "screenshot"        one add() for each screenshot, with its own time and window title

Either way it is the same text in the same order. makers_add says in a few words what one add of the makers is, if it is neither
of the two, for the note of the second condition. The adapter also says which embeddings it runs with:

  embeddings = "common"      the common model from self.settings(), for a system whose default is a paid cloud model (the default)
  embeddings = "own"         the local model that the system ships with, with its limits unchanged

The adapter looks at self.embeddings when it writes the settings of the system. What is not its own choice can be run once as a
second condition: <name>_batch or <name>_screenshot, and <name>_common. An adapter can name others:

  variants = {"bulk": ("What is different, for the report.", {"bulk": True, "title": "..."})}      # <name>_bulk, with this changed

If the system works off a queue, wait for the batch in add(). In a take about 25 to 30 seconds lie between two batches; how long a system needs is in the tables.

Losses. add(), drain(), end_of_day() and end_of_stream() may give back {"lost": ["<time>: <reason>", ...], "partial": "..."}: one
entry in "lost" for each screenshot that is not in the store, also if that is noticed only later; "partial" if something is stored
but a later step failed for good, or the system logged a write error. An exception in add() counts as the loss of all its
screenshots, one at the end of a day or of the stream as a loss of unknown size; the run goes on in both cases. From our side
every add is tried once. Retries are the business of the system, by its defaults.

Search. An exception is an empty context. self.search_note is {} before every search; put "query" there if the system searches
for something else than the question, and "partial" if only a part of its search worked.

Class attributes for the report:
  version                    what runs. That is the latest published release of the system; if not, say why
  faults                     faults that we found in the system itself, as (what is wrong and where, what it does here); they are
                             left as they are and listed for every system in the same form
  time_is                    one phrase on what the time of a record means: "time of the event, written by the model", "of filing", ...
  title                      what every table calls the system; that of a second condition says in what it differs

With the settings "long" (self.long; the first table ran without all of this):

  self.person                whose desktop it is. Put it into the field that the documentation of the system has for it; without such
                             a field it stands in self.about, the neutral sentence for a system with a field for a description.
                             "" with the settings of the first table. name_in says for the report where it goes
                             (or why it is not told), and keeps what standing() gives
  standing()                 what the system by itself keeps about the person and gives out whatever the question is, as plain text: all
                             of it, one item per line, in its own order; "" if it has nothing of the kind (the default). It is
                             asked for once, after the last write. We put it first in every context and cut it. Records that only
                             repeat it do not belong into search() then
  later                      second conditions that need a function which somebody has to call: name -> (method like read(), title,
                             note). second(name, folder) starts a copy of the finished store for it, never the store itself

What the runner gives to an adapter:
  self.store                 an empty folder for this repetition; keep everything here
  self.project               a name that no other system or repetition has; use it for containers (sys1222-<name>-...)
  self.port("http")          a free port of this machine, the same one each time it is asked for by this name
  self.settings()            where the language model and the embeddings are, as SYS_... variables (listed below)
  self.clock                 a file with the distance to the simulated time; self.clock_env() makes a program use it
  self.about                 one sentence on what the texts are, for a system with a documented field for that; no other hints. A sidecar
                             finds it and the name in SYS_ABOUT and SYS_PERSON, which do not exist with the first table's settings
"""
from __future__ import annotations

import asyncio, json, os, shutil, signal, subprocess
from pathlib import Path
from typing import Any

import httpx

from .. import transcripts
from ..conditions import Condition, end_with_parent, free_port, free_subnet, images, project, set_clock
from ..context import HANDOVER, HANDOVER_CAP
from ..paths import ROOT

CPUS = 8                                                            # at most, for each repetition; containers: cpus: 8 in compose.yml
EMBED_MODEL, EMBED_DIM = "Qwen/Qwen3-Embedding-0.6B", 1024
ABOUT = "The user's computer screen: the text of screenshots, each with its time and window title"


class TextSystem(Condition):
    unit = "batch"
    makers_add = ""
    embeddings = "common"
    variants: dict[str, tuple[str, dict]] = {}
    system = ""                                                     # name of the adapter file, also when it runs with the other unit
    track = "text"
    writes = True
    from_screen = True
    transcribed = True

    def __init__(self, cfg, client, folder, rep):
        super().__init__(cfg, client, folder, rep)
        self.store = folder / "store"; self.clock = folder / "simclock"; self.ports: dict[str, int] = {}
        self.home = ROOT / "systems" / (self.system or self.name)                    # install script, own environment, serve.py or compose file
        self.project = project(cfg, self.name, rep)

    # ---------------------------------------------------------------- to be filled in
    async def start(self) -> None: ...

    async def add(self, text: str, time: str, title: str) -> dict | None:
        raise NotImplementedError

    async def drain(self) -> dict | None: ...

    async def search(self, question: str) -> list[dict]:
        raise NotImplementedError

    async def records(self) -> list[str]:
        raise NotImplementedError

    async def stop(self) -> None: ...

    # ---------------------------------------------------------------- what an adapter can use
    def port(self, label: str) -> int:
        if label not in self.ports:
            self.ports[label] = free_port()
        return self.ports[label]

    def settings(self, container: bool = False) -> dict[str, str]:
        """container=True gives the addresses as a container sees them (add extra_hosts: host.docker.internal:host-gateway)."""
        here = lambda url: url.replace("127.0.0.1", "host.docker.internal") if container else url
        told = {"SYS_PERSON": self.person, "SYS_ABOUT": self.about} if self.long else {}
        return {**told, "SYS_LLM_URL": here(self.cfg["proxy"]) + "/v1", "SYS_LLM_KEY": self.client.token, "SYS_LLM_MODEL": self.cfg["models"]["writer"],
                "SYS_EMBED_URL": here(self.cfg["proxy"]) + "/v1", "SYS_EMBED_KEY": self.client.token, "SYS_EMBED_MODEL": EMBED_MODEL, "SYS_EMBED_DIM": str(EMBED_DIM), "SYS_STORE": str(self.store)}

    @property
    def about(self) -> str:
        """ABOUT, with the name of the person if the run gives one."""
        return f"The computer screen of {self.person}: the text of screenshots, each with its time and window title" if self.person else ABOUT

    def clock_env(self) -> dict[str, str]:
        """For a program on this machine. For a container mount these two files and set the same variables to the places there."""
        return {"LD_PRELOAD": str(clock_library()), "SIMCLOCK_FILE": str(self.clock)}

    def compose(self, *args: str, **env: str) -> None:
        """docker compose with systems/<name>/compose.yml, the project name of this repetition and settings(container=True).
        A single container needs no network of its own: network_mode: bridge. For several, give the default network the
        addresses in $SYS_SUBNET (networks: default: ipam: config: - subnet: ...); docker's own pool is too small."""
        self.subnet = getattr(self, "subnet", None) or free_subnet()
        r = subprocess.run(["docker", "compose", "-p", self.project, "-f", str(self.home / "compose.yml"), *args], capture_output=True, text=True,
                           env={**os.environ, **self.settings(container=True), "SYS_PROJECT": self.project, "SYS_CLOCK": str(self.clock), "SYS_CLOCK_LIB": str(clock_library()), "SYS_SUBNET": self.subnet, **env})
        if r.returncode:
            raise RuntimeError(f"docker compose {' '.join(args)}: {r.stderr[-800:]}")

    async def copy_of_store(self, name: str, folder: Path, volumes: tuple[str, ...], image: str, **keep: Any) -> "TextSystem":
        """For second() of an adapter with a compose file and a method run(): stops the containers of the finished store and copies
        their volumes into a project of its own. Gives back its adapter, made but not started; keep are attributes that it takes over."""
        own = type(self)(self.cfg, self.client.named(name), folder, self.rep); own.project = project(self.cfg, name, self.rep); own.home = self.home; own.clock = self.clock; self.copies.append(own)
        for k, v in keep.items():
            setattr(own, k, v)
        await asyncio.to_thread(self.run, "stop"); await asyncio.to_thread(own.run, "down", "-v", "--remove-orphans"); await asyncio.to_thread(own.run, "create")
        for v in volumes:
            r = await asyncio.to_thread(subprocess.run, ["docker", "run", "--rm", "--network", "none", "--user", "0", "--entrypoint", "sh", "-v", f"{self.project}_{v}:/from:ro", "-v", f"{own.project}_{v}:/to", image, "-c", "cp -a /from/. /to/"], capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(f"the store cannot be copied: {r.stderr[-300:]}")
        return own

    # ---------------------------------------------------------------- the same for every system
    def prepare(self) -> None:
        shutil.rmtree(self.store, ignore_errors=True); self.store.mkdir(parents=True); set_clock(self.clock, self.cfg["first"])

    async def write(self, batch: dict) -> dict:
        t = self.transcripts[batch["id"]]
        if t.get("error"):
            return {"error": "no transcript", "blame": "transcript"}
        await self.client.phase("write", batch["id"]); row: dict = {}; pieces = [p for p in transcripts.parts(batch, t["text"]) if p[2].strip()]
        if self.unit == "screenshot":
            adds = [({"text": transcripts.headed([p]), "time": p[0], "title": p[1] or "desktop"}, [p]) for p in pieces]
        else:
            adds = [({"text": transcripts.headed(pieces), "time": batch["occurred_at"], "title": transcripts.titles(batch)}, pieces)] if pieces else []
        self.given = {"adds": [one for one, _ in adds]}; failed = 0
        for one, screens in adds:
            set_clock(self.clock, one["time"])                      # the system believes that it is the time of what it gets
            try:
                said = await self.add(**one) or {}
            except Exception as e:  # noqa: BLE001 - lost is lost, whatever the reason
                failed += 1; said = {"lost": [f"{p[0]}: {type(e).__name__}: {e}"[:1000] for p in screens]}
            merge(row, said); await self.client.check()
        return {"adds": len(adds), "screenshots": len(pieces), **row, **({"error": f"nothing of it was taken, last: {row['lost'][-1]}"} if failed and failed == len(adds) else {})}

    async def end_of_day(self, day: int) -> dict | None:
        await self.client.phase("write", f"end of day {day}"); return await self.drain()

    async def end_of_stream(self) -> dict | None:
        await self.client.phase("write", "drain"); return await self.drain()

    def asks_begin(self) -> None:
        set_clock(self.clock, self.cfg["as_of"])

    async def read(self, question: str) -> str:
        return self.show(await self.look(question, "search"))

    async def handover(self) -> str:
        """Here standing text may take all of the room, because there is no question that the search could answer."""
        return self.show(await self.look(HANDOVER, "handover"), HANDOVER_CAP, HANDOVER_CAP)

    async def look(self, question: str, item: str) -> list[dict]:
        await self.client.phase("read", item); self.returned = []; self.search_note = {}; hits = await self.search(question); await self.client.check(); return hits

    async def versions(self) -> dict:
        return await asyncio.to_thread(images, self.project)


def merge(row: dict, said: dict) -> None:
    """Adds what a system says about losses to a row of the write log."""
    if said.get("lost"):
        row["lost"] = row.get("lost", []) + list(said["lost"])
    if said.get("partial"):
        row["partial"] = row.get("partial", []) + [str(said["partial"])]


def clock_library() -> Path:
    """bench/simclock.c, built once. It moves the wall clock of a program and leaves its timers alone."""
    lib = ROOT / ".cache" / "simclock-host.so"
    if not lib.exists():
        lib.parent.mkdir(parents=True, exist_ok=True); part = lib.with_suffix(f".{os.getpid()}")
        # older headers declare the second argument of gettimeofday differently, so their declaration is moved out of the way
        code = '#define _GNU_SOURCE\n#define gettimeofday gettimeofday_of_the_header\n#include <sys/time.h>\n#undef gettimeofday\n#include "simclock.c"\n'
        subprocess.run(["gcc", "-shared", "-fPIC", "-O2", "-I", str(ROOT / "bench"), "-x", "c", "-", "-o", str(part), "-ldl", "-lpthread"], input=code, text=True, check=True); part.chmod(0o755); part.replace(lib)
    return lib


class Sidecar(TextSystem):
    """For a Python library: systems/<name>/serve.py runs in systems/<name>/.venv and answers over HTTP on 127.0.0.1:$SYS_PORT.

      POST /add {"text", "time", "title"} and POST /drain -> {} or {"lost": [...], "partial": "..."}
      POST /search {"question"} -> {"results": [{"text", "time"}, ...]}
      GET /all -> {"records": ["...", ...]}, also used to see whether it is up

    An answer other than 200 is an error. It gets the SYS_... settings, the simulated clock, a home folder inside the store
    and nothing else from the environment. Its output goes to sidecar.log."""
    python = ".venv/bin/python"
    seconds = 1800                                                  # for one request
    env: dict[str, str] = {}                                        # more variables, for example to turn telemetry off

    async def start(self) -> None:
        for d in ("home", "tmp"):
            (self.store / d).mkdir(parents=True, exist_ok=True)
        keep = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "CUDA_VISIBLE_DEVICES")}
        env = {**keep, "HOME": str(self.store / "home"), "TMPDIR": str(self.store / "tmp"), "HF_HOME": str(self.home / ".cache" / "hf"), "PYTHONUNBUFFERED": "1", "TZ": "UTC", **{f"{x}_NUM_THREADS": str(CPUS) for x in ("OMP", "OPENBLAS", "MKL")}, "SYS_PORT": str(self.port("http")), **self.settings(), **self.clock_env(), **self.env}
        self.process = subprocess.Popen([str(self.home / self.python), str(self.home / "serve.py")], cwd=self.store, env=env, stdout=(self.folder / "sidecar.log").open("a"), stderr=subprocess.STDOUT, start_new_session=True, preexec_fn=end_with_parent)
        self.http = httpx.AsyncClient(base_url=f"http://127.0.0.1:{self.port('http')}", timeout=self.seconds, trust_env=False)
        for _ in range(600):
            if self.process.poll() is not None:
                raise RuntimeError(f"{self.name}: serve.py ended, see {self.folder / 'sidecar.log'}")
            try:
                (await self.http.get("/all")).raise_for_status(); return
            except httpx.HTTPError:
                await asyncio.sleep(0.5)
        raise RuntimeError(f"{self.name}: serve.py does not answer")

    async def call(self, method: str, path: str, **body) -> dict:
        r = await self.http.request(method, path, **({"json": body} if method == "POST" else {}))
        if r.status_code != 200:
            raise RuntimeError(f"{path}: HTTP {r.status_code} {r.text[:200]}")
        return r.json()

    async def add(self, text: str, time: str, title: str) -> dict | None:
        return await self.call("POST", "/add", text=text, time=time, title=title)

    async def drain(self) -> dict | None:
        return await self.call("POST", "/drain")

    async def search(self, question: str) -> list[dict]:
        return (await self.call("POST", "/search", question=question))["results"]

    async def records(self) -> list[str]:
        return (await self.call("GET", "/all"))["records"]

    async def versions(self) -> dict:
        r = await asyncio.to_thread(subprocess.run, [str(self.home / self.python), "-m", "pip", "list", "--format", "json", "--disable-pip-version-check"], capture_output=True, text=True)
        return {"packages": {p["name"]: p["version"] for p in json.loads(r.stdout or "[]")}}

    async def stop(self) -> None:
        if getattr(self, "http", None):
            await self.http.aclose()
        p = getattr(self, "process", None)
        if p and p.poll() is None:
            os.killpg(p.pid, signal.SIGTERM)
            try:
                await asyncio.to_thread(p.wait, 20)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL); p.wait()
