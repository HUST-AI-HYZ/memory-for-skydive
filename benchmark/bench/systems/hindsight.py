"""Hindsight, API image with embedded PostgreSQL, called over its HTTP API. Notes and settings: systems/IMAGES.md."""
from __future__ import annotations

import asyncio, re, subprocess, time
from pathlib import Path

import httpx

from .base import TextSystem

BANK = "/v1/default/banks/desktop"
# what Qwen3-Embedding puts before a search; Hindsight adds it by itself when it runs this model in its own process
QUERY = "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"

IMAGE = "ghcr.io/vectorize-io/hindsight-api:1.4.1"                       # as in compose.yml, here only for its cp
ENOUGH = 10_000                                                      # tokens of a search, by its own count; the check with 8,000 needs more than the default


class Hindsight(TextSystem):
    title = "Hindsight"
    unit = "batch"                                                   # the docs want a whole conversation as one item
    embeddings = "own"                                               # bge-small-en-v1.5 inside the container, the limits belong to it
    name_in = "one sentence in `context` of every write"
    time_is = "of the mention, which is the time given with the batch"
    version = "1.4.1 (22 December 2026), the latest release"
    faults = ()
    also = {"hindsight_benchmark": ("read_benchmark", "Hindsight, makers' search settings, cut to 4,000 tokens", "The same store, read with the settings of the makers' own benchmark: budget high, facts without observations, each with the piece of text it comes from. Their benchmark gives the reader up to 32,768 tokens of facts and 16,384 of source text.")}
    later = {"hindsight_reflect": ("read_reflect", "Hindsight, reflect", "The same store, but reflect answers each question, as its makers recommend for reasoned interpretation, with all defaults. It searches observations and facts by itself, in several calls of the model; its finished text takes the place of the records, under the same cap.")}
    patience = 1800                                                  # seconds for one batch until its facts are consolidated

    def run(self, *args: str) -> None:
        own = self.embeddings == "own"
        self.compose(*args, SYS_PORT=str(self.port("http")), SYS_EMBED_PROVIDER="local" if own else "openai", SYS_EMBED_QUERY="" if own else QUERY)

    async def start(self) -> None:
        await self.client.phase("write", "start")                    # it calls the model once to see whether it answers
        await asyncio.to_thread(self.run, "down", "-v", "--remove-orphans"); await self.up()

    async def up(self) -> None:
        await asyncio.to_thread(self.run, "up", "-d", "--wait")
        self.http = httpx.AsyncClient(base_url=f"http://127.0.0.1:{self.port('http')}", timeout=self.patience, trust_env=False, limits=httpx.Limits(max_keepalive_connections=0)); self.failed = 0

    async def call(self, method: str, path: str, **kw) -> dict:
        r = await self.http.request(method, BANK + path, **kw)
        if r.status_code != 200:
            raise RuntimeError(f"{path}: HTTP {r.status_code} {r.text[:300]}")
        return r.json()

    async def add(self, text: str, time: str, title: str) -> dict | None:
        """One document per batch. The answer comes when the facts are stored; the observations are made after it."""
        await self.call("POST", "/memories", json={"items": [{"content": text, "timestamp": time, "context": self.about}]}); return await self.settle()

    async def settle(self) -> dict | None:
        """Until no operation is open and every fact has been looked at for the observations."""
        end = time.monotonic() + self.patience
        while time.monotonic() < end:
            s = await self.call("GET", "/stats", params={"refresh": "true"}); by = s["operations_by_status"]
            if not by.get("pending") and not by.get("processing") and not s["pending_consolidation"]:
                lost = s["failed_operations"] + s["failed_consolidation"]
                if lost > self.failed:
                    self.failed, before = lost, self.failed
                    return {"partial": f"facts stored, but {lost - before} later steps failed for good (observations)"}
                return None
            await asyncio.sleep(1)
        return {"partial": f"facts stored, but the observations were not finished after {self.patience} s"}

    async def drain(self) -> None:
        await self.settle()

    async def search(self, question: str) -> list[dict]:
        """All defaults but max_tokens (4096), which is raised so that there is enough to fill the cap; the order stays the same."""
        found = await self.call("POST", "/memories/recall", json={"query": question, "max_tokens": ENOUGH}); return [hit(r) for r in found["results"]]

    async def read_benchmark(self, question: str) -> str:
        """What _recall_kwargs() and _format_result() of agent-memory-benchmark do for a data set without settings of its own."""
        await self.client.phase("read", "search"); self.returned = []; self.search_note = {}
        found = await self.call("POST", "/memories/recall", json={"query": question[:1900], "budget": "high", "types": ["world", "experience"], "max_tokens": 32768, "include": {"entities": None, "chunks": {"max_tokens": 16384}}})
        await self.client.check(); chunks = {k: (v or {}).get("text") or "" for k, v in (found.get("chunks") or {}).items()}; hits = []; seen = set()
        for r in found["results"]:
            if r["id"] not in seen:
                seen.add(r["id"]); source = chunks.pop(r.get("chunk_id"), ""); hits.append(hit(r, "\n> " + source if source else ""))      # a piece of text only once
        return self.show(hits)

    async def second(self, name: str, folder: Path) -> "Hindsight":
        """The container on a copy of the volume, which holds the whole database."""
        own = await self.copy_of_store(name, folder, ("data",), IMAGE); await own.client.phase("read", "start"); await own.up(); return own

    async def read_reflect(self, question: str) -> str:
        await self.client.phase("read", "reflect"); self.returned = []; self.search_note = {}
        said = await self.call("POST", "/reflect", json={"query": question}); await self.client.check(); return self.show([{"text": said["text"], "time": "", "raw": said}])

    async def records(self) -> list[str]:
        out: list[dict] = []
        while True:
            page = await self.call("GET", "/memories/list", params={"limit": 1000, "offset": len(out)}); out += page["items"]
            if not page["items"] or len(out) >= page["total"]:
                return [f"[{(r.get('mentioned_at') or r.get('date') or '')[:19]}] ({r.get('fact_type')}) {r['text']}" for r in reversed(out)]

    async def stop(self) -> None:
        if getattr(self, "http", None):
            await self.http.aclose()
        log = subprocess.run(["docker", "logs", self.project + "-api"], capture_output=True, text=True)
        (self.folder / "server.log").write_text(log.stdout + log.stderr); await asyncio.to_thread(self.run, "down", "-v", "--remove-orphans")


def hit(r: dict, more: str = "") -> dict:
    return {"text": r["text"] + more, "time": r.get("mentioned_at") or r.get("occurred_start") or "", "score": (r.get("scores") or {}).get("final"), "raw": r}


def stand_in(system: str, user: str) -> dict | None:
    """What the stand-in model answers to Hindsight, which describes its JSON only in the prompt."""
    if "SIGNIFICANT facts" in system:
        text = user.split("Content:\n")[-1].split("\n\nWrite each fact")[0]; lines = [x.strip() for x in text.splitlines() if len(x) > 40 and not x.startswith("#")][:2]
        return {"facts": [{"what": x, "when": "N/A", "where": "N/A", "who": "N/A", "why": "N/A", "fact_kind": "conversation", "fact_type": "world", "entities": [{"text": x.split()[0]}]} for x in lines]}
    if system.startswith("You keep a long-term memory"):
        facts = re.findall(r"^\[(F\d+)\] (.*?) \(mentioned_at", user.split("### New facts")[-1].split("### Existing")[0], re.M)
        return {"facts": [{"fact_id": f, "about": x.split()[0], "kind": "lasting", "existing": [], "adds": "yes", "new": ["Seen on the screen: " + x], "same_as_fact": None} for f, x in facts], "deletes": []}
    return None
