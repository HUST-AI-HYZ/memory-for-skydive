"""The built-in conditions. Each one turns the batches into a store and, for a question, the store into a context.
Other memory systems plug in as files in bench/systems/.

What of the records found the answer model gets to see, and in which order, is one rule for all: context.py.
"""
from __future__ import annotations

import asyncio, ctypes, fcntl, ipaddress, json, os, random, re, signal, socket, struct, subprocess, time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import numpy as np

from . import tokens, transcripts
from .client import Client
from .context import HANDOVER, HANDOVER_CAP, frame_text, lay_out
from .paths import ROOT, STREAM, sdk, watch
from .search import Index, words


def when(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def set_clock(file: Path, iso: str, plus: float = 0.0) -> datetime:
    """Programs that run with the clock preload (bench/simclock.c) read the distance to the simulated time from this file."""
    at = when(iso) + timedelta(seconds=plus)
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True); file.write_bytes(bytes(8)); file.chmod(0o644)
    with file.open("r+b") as f:                        # in place: the file is mapped into running programs
        f.write(struct.pack("d", at.timestamp() - time.time()))
    return at


def turn_back(file: Path | None, seconds: float) -> None:
    """Only if there is such a clock."""
    if file and file.exists():
        with file.open("r+b") as f:
            by = struct.unpack("d", f.read(8))[0]; f.seek(0); f.write(struct.pack("d", by - seconds))


REDIS_FAULT = "The text search of Redis, which MIRIX asks first, finds no event and no fact: its filter never matches an organisation ID with a hyphen, and the default ID has one (redis_client.py)."
PORTS = range(*map(int, os.getenv("BENCH_PORTS", "28600-29600").split("-")))


HELD: list[Any] = []                                       # the locks on the ports of this process


def free_port() -> int:
    """A port that nobody uses and that no other repetition gets as long as this process lives. Without the lock two that start
    at the same moment can choose the same one, because it is only taken when their programs are up."""
    places = ROOT / ".cache" / "ports"; places.mkdir(parents=True, exist_ok=True); first = os.getpid() * 7 + time.monotonic_ns() // 1000      # once, so that no port is passed over
    for i in range(len(PORTS)):
        port = PORTS[(first + i) % len(PORTS)]; lock = (places / str(port)).open("w")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with socket.socket() as s:
                s.bind(("0.0.0.0", port))
            HELD.append(lock); return port
        except OSError:                                    # taken, or chosen by another one
            lock.close()
    raise RuntimeError("no free port")


def end_with_parent() -> None:
    """If this program is killed, what it started is told to stop, too (Linux)."""
    try:
        ctypes.CDLL(None).prctl(1, signal.SIGTERM)
    except (OSError, AttributeError):
        pass


def project(cfg: dict, name: str, rep: int) -> str:
    """The name for the containers of one repetition. No other system, repetition or run has it."""
    return "sys1222-" + re.sub(r"[^a-z0-9]+", "-", f"{name}-{cfg['folder'].name}-r{rep}".lower())


def free_subnet() -> str:
    """Addresses for the network of one repetition. Docker's own pool has room for about 30 networks on the whole machine, so
    we take none of it and use small pieces of 198.18.0.0/15, the range that is set aside for benchmarks."""
    ids = subprocess.run(["docker", "network", "ls", "-q"], capture_output=True, text=True).stdout.split()
    out = subprocess.run(["docker", "network", "inspect", *ids, "--format", "{{range .IPAM.Config}}{{.Subnet}} {{end}}"], capture_output=True, text=True).stdout; taken = [ipaddress.ip_network(x) for x in out.split() if ":" not in x]
    pieces = list(ipaddress.ip_network("198.18.0.0/15").subnets(new_prefix=28)); random.shuffle(pieces)
    return str(next(p for p in pieces if not any(p.overlaps(t) for t in taken)))


def images(project: str) -> dict:
    """The images behind the containers of a docker compose project, with their digests."""
    run = lambda *a: subprocess.run(["docker", *a], capture_output=True, text=True).stdout
    names = sorted(set(run("ps", "-a", "--filter", f"label=com.docker.compose.project={project}", "--format", "{{.Image}}").split()))
    return {"images": {n: run("image", "inspect", n, "--format", '{{.Id}} {{join .RepoDigests " "}}').strip() for n in names}} if names else {}


class Condition:
    name = ""
    writes = False                     # a model writes the memory, so every repetition starts from nothing
    from_screen = False                # the memory is made from the recorded screen, so "not captured" is possible
    transcribed = False                # it reads the shared transcripts (bench/transcripts.py), not the pictures
    # the table it belongs to: "text" for shared transcripts, "native" for its own way of reading the pictures, "second" for one
    # that differs from a main condition in one thing: it runs once and is never part of the ranking
    track = "reference"
    main = ""                          # for a second condition: the name of its main condition
    title = ""                         # what every table calls it
    embeddings = "none"                # "own", "common" or "none"
    keeps_everything = False           # every kept frame is in its store as a picture, so a fact can only be missed by the search
    one_by_one = False                 # its questions share a long beginning, so they are asked one after the other and the gateway can reuse it
    tries = 1                          # how often an add is tried from our side at most
    version = ""                       # what runs: the latest published release, or why it is something else
    faults: tuple[tuple[str, str], ...] = ()      # faults that we found in the system itself: (what is wrong and where, what it does here)
    time_is = ""                       # what the time of a record means for it, for the report: of the event, of filing, written by the model
    name_in = ""                       # for the report: where the name of the person goes with the settings "long", or why it is not told; "" is "not told"
    keeps = ""                         # for the report: what standing() gives, for example "its profile"
    did = ""                           # for the report, set by second(): what the function of the system has done on the copy, and how much of it failed
    undone = False                     # set by second(): something failed and nothing was done, whatever the system answers
    note = ""                          # a sentence for the report, where a reader has to know something about this condition
    also: dict[str, tuple[str, str, str]] = {}      # second conditions that read from the same store: name -> (method like read(), title, note)
    later: dict[str, tuple[str, str, str]] = {}     # the same, but each on a copy of the finished store, see second(); only with the settings "long"

    def __init__(self, cfg: dict, client: Client, folder: Path, rep: int):
        self.cfg = cfg; self.client = client; self.folder = folder; self.rep = rep; self.transcripts: dict[str, dict] = {}
        self.given: dict | None = None                     # for the traces: what the last write() put in
        self.returned: list[dict] = []                     # for the traces: what the last read() got, in the system's own order
        self.search_note: dict = {}                        # for the traces: "query" if something else than the question was searched, "partial"
        self.clock: Path | None = None                     # the file with the simulated time of its programs, see set_clock()
        self.began = self.paused = 0.0                     # when the present piece of work began, and its seconds in a pause, see run.stand_still()
        self.info: dict | None = None                      # what lay_out() says about the last context; None if it did not make it
        self.long = cfg.get("settings") == "long"          # the settings of the long run; otherwise those of the first table, without anything that came later
        self.person: str = cfg.get("person_name", "") if self.long else ""      # whose desktop it is; "" with the first table's settings
        self.stands = ""                                   # what standing() gave after the last write, whole; put first in every context
        self.copies: list[Condition] = []                  # copies of the finished store that second() has started, the runner stops them
        self.changed = False                               # for such a copy: it no longer holds what the finished store holds

    def prepare(self) -> None:
        """Before every start: an empty place and the clock at the first day."""

    async def start(self) -> None: ...

    async def write(self, batch: dict) -> dict:
        return {}

    async def end_of_day(self, day: int) -> dict | None: ...

    async def end_of_stream(self) -> dict | None: ...

    async def goes_on(self) -> None:
        """Before more is written after end_of_stream(), see run.write_on()."""

    def asks_begin(self) -> None:
        """Before the first question: the clock at the morning of day four."""

    async def records(self) -> list[str]:
        """Everything in the store, as text, one entry per record."""
        return []

    async def read(self, question: str) -> str:
        """The context for a question, without the frame."""
        return ""

    def show(self, hits: list[dict], limit: int = tokens.CAP, room: int | None = None) -> str:
        """Lays the hits out by the common rule and notes down for each whether it is in the context."""
        body, self.info, there = lay_out(hits, limit, self.stands, room); self.returned = [{**h, "in_context": x} for h, x in zip(hits, there)]; return body

    async def standing(self) -> str:
        """What the system by itself keeps about the person and gives out whatever the question is: all of it, one item per line, in the
        system's own order, because it is cut at the end. Asked for once, after the last write, and only with the settings "long"."""
        return ""

    async def handover(self) -> str:
        """For somebody who takes over, before any question is known: standing text, then the normal search with one fixed sentence,
        together at most HANDOVER_CAP tokens. Only with the settings "long"."""
        return ""

    async def second(self, name: str, folder: Path) -> "Condition":
        """Starts a copy of the finished store for one of `later` and gives it back; the store itself is never read or changed by it.
        The copy has a client of its own, so that its calls are booked under the name of the second condition, and stands in
        self.copies before it is started, so that it is stopped whatever happens."""
        raise NotImplementedError(name)

    async def stop(self) -> None: ...

    async def versions(self) -> dict:
        """For the traces: versions of the packages or images that run. Asked for while the condition is running."""
        return {}


class NoMemory(Condition):
    name = "no_memory"
    title = "No memory"


def mirix_write_errors(container: str, since: datetime) -> list[str]:
    """Records that MIRIX could not store, from the log of its server. It says "processed" all the same, and its agent may have
    tried again, so this is what other systems report as stored in part."""
    r = subprocess.run(["docker", "logs", "--since", since.isoformat(), container], capture_output=True, text=True); out: list[str] = []; lines = (r.stdout + r.stderr).splitlines()
    for i, line in enumerate(lines):
        if m := re.match(r"\[(\w+)\] (\w+) FAILED for", line):
            why = next((x for x in lines[i + 1 : i + 60] if re.match(r"[\w.]*(Error|Exception)\b", x)), ""); out.append(f"{m[1]}: {m[2]} failed, {why}"[:300])
    return out


BUILT_IN = {NoMemory.name: NoMemory}
REFERENCES = (NoMemory.name,)
