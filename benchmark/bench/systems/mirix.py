"""MIRIX 2.0 with our patches, called over its HTTP API. It sees the screenshots themselves. We contribute to MIRIX and chose the patches on a
separate recording; what they change and why: systems/mirix/README.md. Its agents, their prompts, the meta agent that decides who writes, documents,
procedures, vault and core memory are those of the release."""
from __future__ import annotations

import asyncio, copy, json, secrets, subprocess
from datetime import datetime, timezone
from itertools import zip_longest

import httpx

from ..conditions import REDIS_FAULT, mirix_write_errors
from ._pictures import Pictures, heading, url
from .base import TextSystem

WINDOW = 1_050_000                                                   # of the writer model; a required field, their examples give the window of the model
USER = "user"
BLOCKS = [{"label": "human", "value": ""}, {"label": "persona", "value": "I am a helpful assistant."}]      # human: what is known about the user
# the configuration of the quick start in their README
QUICK_START = {"meta_agent_config": {"agents": [{"core_memory_agent": {"blocks": BLOCKS}}, "resource_memory_agent", "semantic_memory_agent", "episodic_memory_agent", "procedural_memory_agent", "knowledge_vault_memory_agent"]}}
TYPES = ["episodic", "semantic", "resource", "procedural", "knowledge_vault"]
COLUMNS = {"episodic_memory": "occurred_at, summary, details", "semantic_memory": "name, summary, details", "resource_memory": "title, summary, content", "block": "label, value"}
ONE_EACH = httpx.Limits(max_keepalive_connections=0)                 # a new connection for each call: after an error the server closes the old one without a word


class Mirix(Pictures, TextSystem):
    title = "MIRIX"
    unit = "batch"                                                   # their evaluation adds one session or up to 4,096 tokens at a time
    name_in = "name of the user, and first value of the core block `human`"
    keeps = "its core memory"
    time_is = "of the event, as the model read it from the screen; for other records of the last change"
    version = "MIRIX 2.0, naacl-2027-demo (5 December 2026), with the patches of systems/mirix/patches/series"
    faults = ((REDIS_FAULT, "Left alone. Every search goes to PostgreSQL, which has all records. Redis keeps them for one hour only; if it answered, older records would be missing."),)
    image = "bench-mirix:1"
    limit = 10                                                       # results per kind of memory, the default of the client
    patience = 1800                                                  # seconds for one add
    switches: dict[str, str] = {}                                    # SYS_VAULT_VALUES, SYS_ONE_RANK, SYS_ONLY_NEW_LINES, SYS_EVENTS_ONLY_ADDED, SYS_FORMER_VALUES: "false"

    def run(self, *args: str) -> None:
        self.compose(*args, SYS_PORT=str(self.port("http")), SYS_SECRET=self.secret, SYS_IMAGE=self.image, **self.switches)

    async def start(self) -> None:
        await self.client.phase("write", "start")                    # the setup asks for one embedding to see whether it works
        self.secret = secrets.token_hex(32)                          # for the database, Redis and the login of this repetition only
        await asyncio.to_thread(self.run, "down", "-v", "--remove-orphans"); await self.up()
        # step 2 of the quick start, "create an API key in the dashboard", by the requests that the dashboard sends
        me = await self.call("POST", "/admin/auth/register", name="desktop", email="desktop@example.com", password=self.secret)
        key = await self.call("POST", f"/clients/{me['client']['id']}/api-keys", {"Authorization": "Bearer " + me["access_token"]}, name="desktop")
        self.http.headers["X-API-Key"] = key["api_key"]; self.agent = (await self.call("POST", "/agents/meta/initialize", config=self.config()))["id"]
        await self.call("POST", "/users/create_or_get", user_id=USER, name=self.person or USER)

    async def up(self) -> None:
        await asyncio.to_thread(self.run, "up", "-d", "--wait")
        self.http = httpx.AsyncClient(base_url=f"http://127.0.0.1:{self.port('http')}", timeout=self.patience, trust_env=False, limits=ONE_EACH)

    def config(self) -> dict:
        """The quick start, with our model and embeddings, and the name of the person as the first value of the core block about the user."""
        s = self.settings(container=True); own = copy.deepcopy(QUICK_START)
        if self.person:
            own["meta_agent_config"]["agents"][0]["core_memory_agent"]["blocks"][0]["value"] = f"Name: {self.person}"
        # the embedding type "openrouter" passes the configured model on
        embed = {"embedding_model": s["SYS_EMBED_MODEL"], "embedding_endpoint_type": "openrouter", "api_key": s["SYS_EMBED_KEY"], "embedding_endpoint": s["SYS_EMBED_URL"], "embedding_dim": int(s["SYS_EMBED_DIM"])}
        return {**own, "embedding_config": embed, "llm_config": {"model": s["SYS_LLM_MODEL"], "model_endpoint_type": "openai", "api_key": s["SYS_LLM_KEY"], "model_endpoint": s["SYS_LLM_URL"], "context_window": WINDOW}}

    async def call(self, method: str, path: str, headers: dict | None = None, **body) -> dict:
        r = await self.http.request(method, path, headers=headers, **({"json": body} if method == "POST" else {}))
        if r.status_code != 200:
            raise RuntimeError(f"{path}: HTTP {r.status_code} {r.text[:300]}")
        return r.json()

    async def take_in(self, group: list[dict], batch: dict) -> dict | None:
        """One add for the batch: a heading with time and window title before each picture."""
        parts = [p for s in group for p in ({"type": "text", "text": heading(s)}, {"type": "image_url", "image_url": {"url": url(s["path"])}})]; begin = datetime.now(timezone.utc)
        await self.call("POST", "/memory/add_sync", user_id=USER, meta_agent_id=self.agent, messages=[{"role": "user", "content": parts}], chaining=True, verbose=False)      # waits until all agents are done, as in their evaluation
        wrong = await asyncio.to_thread(mirix_write_errors, self.project + "-api", begin)      # it says "processed" also when a record could not be stored
        return {"partial": f"{len(wrong)} write errors: " + "; ".join(wrong[:3])} if wrong else None

    async def search(self, question: str) -> list[dict]:
        """One list in the order of MIRIX. With the settings "long" core memory stands first and not in the list."""
        found = await self.call("POST", "/memory/retrieve/conversation", user_id=USER, messages=[{"role": "user", "content": [{"type": "text", "text": question}]}], limit=self.limit, memory_types=TYPES if self.long else [*TYPES, "core"])
        if not found["success"]:
            raise RuntimeError(found.get("error"))
        if "ranked" not in found["memories"]:                       # with the one rank switched off: the lists of MIRIX in turn
            return hits(found["memories"], {i: t for i, t, *_ in await self.rows("id, " + CHANGED)})
        return [{"text": r["text"], "time": r["timestamp"], "score": r["retrieval_scores"]["rrf"], "raw": {"kind": r["memory_type"], "id": r["id"]}} for r in found["memories"]["ranked"]["items"]]

    async def standing(self) -> str:
        """Core memory: what MIRIX keeps about the user and how the user wants things, given whole with every answer. Asked for alone
        it takes no call of a model. The makers show it first, too (render_memories)."""
        found = await self.call("POST", "/memory/retrieve/conversation", user_id=USER, messages=[{"role": "user", "content": [{"type": "text", "text": "-"}]}], memory_types=["core"])
        return "\n".join(h["text"] for h in hits({"core": found["memories"].get("core")}, {}))

    async def rows(self, columns: str, tables: list[str] | None = None) -> list[list]:
        """From the database. The search gives a time for events only, and the HTTP API lists at most 1,000 records of a kind."""
        out = []
        for t in tables or ["semantic_memory", "resource_memory", "procedural_memory", "knowledge_vault", "block"]:
            r = await asyncio.to_thread(subprocess.run, ["docker", "exec", self.project + "-db", "psql", "-U", "mirix", "-d", "mirix", "-At", "-c", f"select json_build_array({columns}) from {t} where not is_deleted order by created_at"], capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(f"{t}: {r.stderr[-300:]}")
            out += map(json.loads, r.stdout.splitlines())
        return out

    async def records(self) -> list[str]:
        """A fact stands with its former values, so that the file of the store shows them, too."""
        out = []; former = {f"[{t}] (semantic) " + "\n".join(v for v in text if v): "".join(f"\nEarlier text, until {p['moved_at'][:16].replace('T', ' ')}: {p['value']}" for p in prior or [])
                            for t, prior, *text in await self.rows(CHANGED + ", prior_values, name, summary, details", ["semantic_memory"])}
        for table, columns in {**COLUMNS, "procedural_memory": "name, description, instructions", "knowledge_vault": "caption, secret_value"}.items():
            for row in await self.rows((CHANGED if "occurred_at" not in columns else "to_char(occurred_at, " + ISO + ")") + ", " + columns.removeprefix("occurred_at, "), [table]):
                body = "\n".join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in row[1:] if v)
                out += [f"[{row[0]}] ({table.removesuffix('_memory')}) {body}"] if body else []
        return [r + former.get(r, "") for r in out]

    async def stop(self) -> None:
        if getattr(self, "http", None):
            await self.http.aclose()
        log = await asyncio.to_thread(subprocess.run, ["docker", "logs", self.project + "-api"], capture_output=True, text=True)
        (self.folder / "server.log").write_text(log.stdout + log.stderr); await asyncio.to_thread(self.run, "down", "-v", "--remove-orphans")


ISO = "'YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"'"
CHANGED = f"to_char(coalesce(updated_at, created_at) at time zone 'UTC', {ISO})"


def hits(memories: dict, changed: dict[str, str]) -> list[dict]:
    """The records of an answer in one order. MIRIX gives a list for each kind of memory and no rank between them, so the order
    between the lists is ours: what was found for the question comes first, taken in turn from the lists, each in its own order.
    What does not depend on the question fills the rest: core blocks and the most recent events. The fields are those of
    render_memories(), the function of their client that makes prompt text of an answer."""
    of = lambda kind, key="items": (memories.get(kind) or {}).get(key) or []

    def make(kind: str, items: list[dict], *fields: str) -> list[dict]:
        out = []
        for x in items:
            body = "\n".join(v.strip() for f in fields if isinstance(v := x.get(f), str) and v.strip())
            if body and (kind != "core" or (x.get("value") or "").strip()):
                out.append({"text": body, "time": x.get("timestamp") or changed.get(x["id"], ""), "raw": {"kind": kind, **x}})
        return out
    relevant = of("episodic", "relevant"); shown = {e["id"] for e in relevant}
    found = [make("event, relevant", relevant, "summary", "details"), make("semantic", of("semantic"), "name", "summary", "details"), make("procedural", of("procedural"), "name", "description", "summary", "instructions"),
             make("resource", of("resource"), "title", "resource_type", "summary"), make("vault", of("knowledge") + of("knowledge_vault"), "caption")]
    in_turn = [h for row in zip_longest(*found) for h in row if h]
    core = of("core") + [b for scope in ((memories.get("core") or {}).get("scopes") or {}).values() for b in scope["items"]]
    return in_turn + make("core", core, "label", "value") + make("event, recent", [e for e in of("episodic", "recent") if e["id"] not in shown], "summary", "details")
