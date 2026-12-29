"""MemOS, the makers' own server (memos.api.server_api) with Neo4j and Qdrant, called over its HTTP API. It looks at the screenshots itself. Notes and settings: systems/IMAGES.md."""
from __future__ import annotations

import asyncio, hashlib, json, os, re, secrets, subprocess
from pathlib import Path

import httpx
from aiohttp import ClientSession, ClientTimeout, web

from ..conditions import end_with_parent, images
from ..paths import STREAM
from ._pictures import Pictures, heading, url
from .base import CPUS, Sidecar

USER, CUBE = "user", "desktop"
PLACE = "http://screenshots.local/"                                  # where the screenshots lie for MemOS; nobody but the door below ever opens such an address
BAD = re.compile(r"^.* (?:WARNING|ERROR|CRITICAL) - .*$", re.M)      # a line of its log from the level "warning" on
HARMLESS = re.compile(r"SKILLS_REPO_BACKEND|No memory items extracted from image")      # a setting for a function that is not used; the model found nothing to remember, then its summary is stored


class MemOS(Pictures, Sidecar):                                      # of Sidecar only its call(), stop() and versions(); there is no serve.py
    title = "MemOS"
    of = "memos"
    unit = "screenshot"                                              # one add with one message of text and picture, as in examples/api/server_router_api.py
    version = "2.0.36 (9 November 2026), the latest release of the Python package"
    faults = (("The keys of `info`, which an add can give to its memories as fields to filter by, are lost with the default way of adding: they are laid open in the database and not read back (graph_dbs/neo4j.py, _flatten_info_fields; mem_reader/multi_modal_struct.py, _process_transfer_multi_modal_data).",
               "We do without them. Time and window title stand in the message."),
              ("A picture that is given as data and not as an address is also read as text: the model gets its characters as if they were conversation (mem_reader/multi_modal_struct.py, _expand_multimodal_messages; image_parser.py, parse_fast).",
               "Nothing here, because it gets addresses. With data one screenshot took 128,910 tokens instead of 3,545, tried with the stand-in."),
              ("After a refused call for a picture it stores \"Image analyzed: <address>\" as a memory and tells nobody (mem_reader/read_multi_modal/image_parser.py, parse_fine).",
               "Did not happen in the trials. The adapter counts such a screenshot as lost."))
    name_in = "in one sentence in front of every message"
    time_is = "of the screenshot: every memory keeps the address of its picture"
    note = "Its limit for the score of a result (0.45, one figure for all embedding models) is switched off, because our common embedding model stands in the place of the one that its makers use. Settled before any question was asked."
    least: float | None = 0                                          # 0 switches its limit for the score of a result off, None leaves it as it is
    later = {"memos_makers_limit": ("read", "MemOS, makers' limit", "The same store, asked with the limit of its makers: only results with a score of 0.45 or more. No copy is made, because a search changes nothing in the store.")}
    beside: "MemOS | None" = None                                    # for the second reading: whose server it asks
    many = 120                                                       # search results; a memory has 50 to 150 tokens, and the check with 8,000 needs more than the 4,000
    patience = 1800                                                  # seconds until the work behind one batch is over

    def __init__(self, *args) -> None:
        super().__init__(*args); self.project = "skydive-" + self.project.removeprefix("sys1222-"); self.raw: list[str] = []; self.read_to = 0; self.times: dict[str, str] = {}; self.log = self.folder / "server.log"; self.door: web.AppRunner | None = None

    # ---------------------------------------------------------------- start and stop
    def run(self, *args: str) -> None:
        self.compose(*args, SYS_ME=f"{os.getuid()}:{os.getgid()}", SYS_SECRET=self.secret, SYS_BOLT=str(self.port("bolt")), SYS_NEO4J=str(self.port("neo4j")), SYS_QDRANT=str(self.port("qdrant")))

    async def start(self) -> None:
        access = self.store / "access"                               # the password of the database lies beside its data, or a kept copy could not be opened (bench/kept.py)
        if not access.exists():
            access.touch(mode=0o600); access.write_text(secrets.token_hex(12))
        self.secret = access.read_text()
        for d in ("home", "tmp", "files", "neo4j/data", "neo4j/logs", "qdrant"):
            (self.store / d).mkdir(parents=True, exist_ok=True)
        await asyncio.to_thread(self.run, "up", "-d", "--wait"); await self.open_door(); s = self.settings(); llm = f"http://127.0.0.1:{self.port('door')}/v1"
        # the variables of docker/.env.example, the file that the README tells to copy, with our addresses and models; below them what differs
        env = {**{k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL")}, "OPENAI_API_KEY": s["SYS_LLM_KEY"], "OPENAI_API_BASE": llm, "MEMRADER_API_KEY": s["SYS_LLM_KEY"], "MEMRADER_API_BASE": llm,
               **dict.fromkeys(("MOS_CHAT_MODEL", "MEMRADER_MODEL", "MEMREADER_GENERAL_MODEL", "PREFERENCE_EXTRACTOR_MODEL", "FEEDBACK_MODEL", "SUGGESTION_MODEL", "MEMSCHEDULER_MODEL"), s["SYS_LLM_MODEL"]),
               "MOS_EMBEDDER_MODEL": s["SYS_EMBED_MODEL"], "MOS_EMBEDDER_BACKEND": "universal_api", "MOS_EMBEDDER_API_BASE": s["SYS_EMBED_URL"], "MOS_EMBEDDER_API_KEY": s["SYS_EMBED_KEY"], "EMBEDDING_DIMENSION": s["SYS_EMBED_DIM"], "MOS_EMBEDDER_TIMEOUT": "60", "MOS_RERANKER_BACKEND": "cosine_local",
               "NEO4J_BACKEND": "neo4j-community", "NEO4J_URI": f"bolt://127.0.0.1:{self.port('bolt')}", "NEO4J_USER": "neo4j", "NEO4J_PASSWORD": self.secret, "NEO4J_DB_NAME": "neo4j", "MOS_NEO4J_SHARED_DB": "false", "QDRANT_HOST": "127.0.0.1", "QDRANT_PORT": str(self.port("qdrant")), "MEMSCHEDULER_USE_REDIS_QUEUE": "false",
               "ENABLE_CHAT_API": "false", "ENABLE_INTERNET": "false", "PYTHON_DOTENV_DISABLED": "1", "HF_HOME": str(self.home / ".cache" / "hf"), "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "PYTHONPATH": str(self.home / ".cache" / "src" / "MemOS-2.0.36" / "src"),
               "HOME": str(self.store / "home"), "TMPDIR": str(self.store / "tmp"), "MEMOS_BASE_PATH": str(self.store), "MOS_CUBE_PATH": str(self.store / "tmp" / "cubes"), "FILE_LOCAL_PATH": str(self.store / "files"), "SKILLS_LOCAL_TMP_DIR": str(self.store / "tmp" / "skills"), "SKILLS_LOCAL_DIR": str(self.store / "files" / "skills"),
               "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1", "TZ": "UTC", **{f"{x}_NUM_THREADS": str(CPUS) for x in ("OMP", "OPENBLAS", "MKL")}, **self.clock_env()}
        self.process = subprocess.Popen([str(self.home / self.python), "-m", "uvicorn", "memos.api.server_api:app", "--host", "127.0.0.1", "--port", str(self.port("http")), "--workers", "1", "--log-level", "warning"], cwd=self.store, env=env, stdout=self.log.open("a"), stderr=subprocess.STDOUT, start_new_session=True, preexec_fn=end_with_parent)
        self.http = httpx.AsyncClient(base_url=f"http://127.0.0.1:{self.port('http')}", timeout=self.patience, trust_env=False)
        for _ in range(360):
            if self.process.poll() is not None:
                raise RuntimeError(f"the server of MemOS ended, see {self.log}")
            try:
                (await self.http.get("/health")).raise_for_status(); self.read_to = self.log.stat().st_size; return
            except httpx.HTTPError:
                await asyncio.sleep(0.5)
        raise RuntimeError("the server of MemOS does not answer")

    async def second(self, name: str, folder: Path) -> "MemOS":
        """No copy and no server of its own: it asks the one that runs, only with the other limit. What it uses for that is all it takes over; whose server it is, stop() knows."""
        own = type(self)(self.cfg, self.client.named(name), folder, self.rep); own.beside = self; own.least = None; own.http, own.ports, own.secret, own.log, own.clock = self.http, self.ports, self.secret, self.log, self.clock; self.copies.append(own); return own

    async def stop(self) -> None:
        """The data stays in the store, only the containers go."""
        if self.beside:
            return
        await super().stop()
        if self.door:
            await self.door.cleanup(); self.door = None
        if getattr(self, "secret", None):
            await asyncio.to_thread(self.run, "down")

    async def versions(self) -> dict:
        return {**await super().versions(), **await asyncio.to_thread(images, self.project), "source": (self.home / "source.sha256").read_text().split()[0]}

    # ---------------------------------------------------------------- the pictures
    async def open_door(self) -> None:
        """MemOS takes a picture as an address and hands the address on to the model, whose makers would fetch it. Ours cannot reach this machine. So the calls of the model go through this door on their way to
        the billing proxy: it puts the picture in the place of its address, as the makers of the model would, and changes nothing else. It also notes how each call ended."""
        self.calls: dict[str, int] = {}; self.out = ClientSession(timeout=ClientTimeout(total=1200), trust_env=False); target = self.settings()["SYS_LLM_URL"]

        async def through(request: web.Request) -> web.Response:
            raw = await request.read(); body = json.loads(raw)
            for i in [p["image_url"] for m in body.get("messages", ()) if isinstance(m.get("content"), list) for p in m["content"] if p.get("type") == "image_url"]:
                if i["url"].startswith(PLACE):
                    i["url"] = url((STREAM / "frames" / Path(i["url"]).name).resolve())
            async with self.out.post(target + "/" + request.match_info["path"], json=body, headers={"Authorization": request.headers.get("Authorization", "")}) as r:
                data = await r.read(); self.calls[hashlib.sha256(raw).hexdigest()] = r.status      # its own second try of the same call takes the place of the first
                return web.Response(status=r.status, body=data, content_type=r.content_type)

        async def closed(_: web.Application) -> None:
            await self.out.close()

        app = web.Application(client_max_size=64 * 2**20); app.add_routes([web.post("/v1/{path:.*}", through)]); app.on_cleanup.append(closed)
        self.door = web.AppRunner(app, access_log=None, shutdown_timeout=5); await self.door.setup(); await web.TCPSite(self.door, "127.0.0.1", self.port("door")).start()

    # ---------------------------------------------------------------- writing
    async def product(self, what: str, body) -> dict:
        r = await self.http.post("/product/" + what, json=body)
        if r.status_code != 200:
            raise RuntimeError(f"{what}: HTTP {r.status_code} {r.text[:300]}")
        return r.json()["data"]

    async def take_in(self, group: list[dict], batch: dict) -> dict | None:
        """The default is an add that comes back at once and is read in the background. The screenshots of a batch are handed over one after the other, and the last one waits until all have been read."""
        s, = group; last = s["frame"] == batch["frames"][-1]["frame"]
        said = await self.product("add", {"user_id": USER, "writable_cube_ids": [CUBE], "messages": [{"role": "user", "chat_time": s["t"], "content": [{"type": "text", "text": f"{self.about}\n{heading(s)}"}, {"type": "image_url", "image_url": {"url": PLACE + s["frame"]}}]}]})
        self.raw += [m["memory_id"] for m in said]
        return await self.settle(batch) if last else None

    async def settle(self, batch: dict | None = None) -> dict | None:
        """Until its scheduler has nothing waiting and nothing running, at two looks in a row. What it was given raw must be gone by then: it deletes that when the reading is over."""
        end = asyncio.get_running_loop().time() + self.patience; calm = 0
        while calm < 2:
            if asyncio.get_running_loop().time() > end:
                return {"partial": f"the background work was not finished after {self.patience} s"}
            now = (await self.call("GET", "/product/scheduler/allstatus"))["data"]["scheduler_summary"]; calm = 0 if now["waiting"] or now["in_progress"] or now["pending"] else calm + 1; await asyncio.sleep(0.5)
        said: dict = {}; raw, self.raw = self.raw, []; left = (await self.product("get_memory_by_ids", raw))["memories"] if raw else []
        if batch:
            kept = await self.memories([f["frame"] for f in batch["frames"]]); read = {frame(m) for m in kept if from_picture(m) and not m["memory"].startswith("Image analyzed: " + PLACE)}      # that sentence is what it stores after an error
            said["lost"] = [f"{f['t']}: no memory made from the picture" for f in batch["frames"] if f["frame"] not in read]; dumb = sum(m["vector_sync"] != "success" for m in kept)
        else:
            dumb = 0
        wrong = self.complaints(); calls, self.calls = self.calls, {}; refused = sum(x != 200 for x in calls.values())
        if left or dumb or wrong or refused:
            said["partial"] = "; ".join(x for x in (f"{len(left)} adds were not read and lie there raw" if left else "", f"{dumb} memories without a vector" if dumb else "", f"{refused} of {len(calls)} calls of the model failed" if refused else "", f"{len(wrong)} complaints in its log, the last: {wrong[-1][:300]}" if wrong else "") if x)
        return {k: v for k, v in said.items() if v} or None

    def complaints(self) -> list[str]:
        """What its log says since the last look: it goes on after most errors and tells nobody else."""
        with self.log.open("rb") as f:
            f.seek(self.read_to); new = f.read(); self.read_to += len(new)
        return [x for x in BAD.findall(new.decode("utf-8", "replace")) if not HARMLESS.search(x)]

    async def drain(self) -> dict | None:
        return await self.settle()

    # ---------------------------------------------------------------- reading
    async def search(self, question: str) -> list[dict]:
        """All defaults but top_k (10), which is raised so that there is enough to fill the cap, and the limit for the score, see least."""
        self.complaints(); found = await self.product("search", {"query": question, "user_id": USER, "readable_cube_ids": [CUBE], "top_k": self.many, **({} if self.least is None else {"relativity": self.least})})
        if wrong := self.complaints():                               # an error inside gives an empty list and nothing else
            self.search_note = {"partial": f"{len(wrong)} complaints in its log, the last: {wrong[-1][:300]}"}
        return [{"text": m["memory"], "time": self.at(m["metadata"]), "score": m["metadata"].get("relativity"), "raw": {"id": m["id"], **{k: v for k, v in m["metadata"].items() if k not in ("id", "embedding", "memory", "usage", "ref_id") and v not in (None, "", [], {})}}} for kind in ("text_mem", "pref_mem") for part in found.get(kind) or () for m in part["memories"]]

    async def memories(self, frames: list[str] | None = None) -> list[dict]:
        """From its database, all or those of some screenshots. Its own listing gives the vectors with every memory."""
        r = await self.http.post(f"http://127.0.0.1:{self.port('neo4j')}/db/neo4j/tx/commit", auth=("neo4j", self.secret), json={"statements": [{"statement": "MATCH (n:Memory {user_name: $cube}) WHERE $frames IS NULL OR any(s IN n.sources WHERE any(f IN $frames WHERE s CONTAINS f)) "
                                  "RETURN n {.id, .memory, .memory_type, .sources, .tags, .vector_sync, created_at: toString(n.created_at)}", "parameters": {"cube": CUBE, "frames": [PLACE + f for f in frames] if frames else None}}]}); r.raise_for_status(); said = r.json()
        if said["errors"]:
            raise RuntimeError(f"Neo4j: {said['errors'][0]}"[:500])
        return [x["row"][0] for x in said["results"][0]["data"]]

    async def records(self) -> list[str]:
        return [f"[{self.at(m)[:19]}] ({m['memory_type']}, from the {'picture' if from_picture(m) else 'text'}) {m['memory']}" for m in sorted(await self.memories(), key=lambda m: (self.at(m), m["id"]))]

    def at(self, m: dict) -> str:
        """The time of the screenshot whose address MemOS gives back with the memory. Its own created_at is the moment of the reading in the background, up to a minute later."""
        name = frame(m)
        if name and name not in self.times:
            self.times = {f["frame"]: f["t"] for p in (STREAM / "batches").glob("day_*.jsonl") for line in p.read_text(encoding="utf-8").splitlines() for f in json.loads(line)["frames"]}
        return self.times.get(name) or m.get("created_at") or ""


def frame(m: dict) -> str:
    return next((x["url"].removeprefix(PLACE) for x in map(source, m.get("sources") or ()) if (x.get("url") or "").startswith(PLACE)), "")


def source(x: str | dict) -> dict:
    return json.loads(x) if isinstance(x, str) else x


def from_picture(m: dict) -> bool:
    """What the reader of pictures makes has the picture as its only source, what the reader of texts makes also has the message."""
    return [source(x).get("type") for x in m.get("sources") or ()] == ["image"]


def stand_in(system: str, user: str) -> dict | None:
    """What the stand-in model answers to MemOS, which describes its JSON only in the prompt."""
    if system or "memory list" not in user:
        return None
    if "analyze the provided image" in user:
        seen = [x.strip() for x in user.split("Avoid speculation unless clearly relevant to user memory.", 1)[-1].splitlines() if len(x.split()) >= 4]; planted = list(dict.fromkeys(x for x in seen if "PLANTED:" in x)); lines = (planted + seen)[:3] or ["a screen"]
        return {"memory list": [{"key": x[:40], "memory_type": "LongTermMemory", "value": x[:400], "tags": ["image"]} for x in lines], "summary": " ".join(lines)[:500]}
    if "Conversation:\n" in user:
        said = user.rsplit("Conversation:\n", 1)[1].split("\n\nYour Output:")[0].strip(); return {"memory list": [{"key": said[:40], "memory_type": "UserMemory", "value": "The user looked at: " + said[:400], "tags": ["screen"]}], "summary": said[:400]}
    return None
