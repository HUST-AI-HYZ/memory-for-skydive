"""The one door to any model: an OpenAI-compatible proxy that keeps the ledger and stops at the spend limit.

Every caller uses a token of this run, "bench-<secret>-<condition>-r<rep>", never the real key. The condition is read
from the token, the phase (write, read, answer, judge) from the X-Bench-Phase header or, for callers that cannot send
one such as the MIRIX server, from the phase last set for that token with POST /_bench/phase. Each call becomes one line
in the ledger: who, phase, model, tokens, images, latency, cost. The complete request and reply, cleaned, become one
record with the same id in calls/ (see trace.py). If that cannot be written, no further call is let through. The key of the
real gateway is read from an environment variable, replaces the token on the way out, and is never written anywhere.

A fault of the gateway (429, 5xx, no connection) is not a fault of the system that asked, so the proxy tries again, up to
eight times in about three minutes, for every caller alike. Each try is a call of its own in the ledger, with its number.
An account can also have a usage limit for hours or days. When the gateway says that it is reached, this is no fault either:
the call is held until the time that the gateway names and then sent again; nobody gets the refusal, and it does not count as
a try. The runner sees the pause in the status and gives no new work to anybody until it is over. If a caller does not wait
that long, that is counted for its repetition ("not_waited"), because its store may now lack something.
Near a spending limit the status says the same to the condition or to all, and a call that does not fit under it waits, so that
nothing is lost while somebody decides whether to raise it.

The gateway is shared with others, so only so many calls go out at the same time; the rest wait their turn, first come,
first served, and the waiting is written down on its own ("queued_ms").
Embeddings with the local model go to the local embedding server; they are counted, too, and cost nothing.

There are two limits: one for the whole run and one for each condition with all its repetitions. A call that could go
over a limit is refused with 402 before it is made.

Settings (environment): BENCH_UPSTREAM (base URL ending in /v1), BENCH_UPSTREAM_KEY_VAR (name of the variable that holds
the key, default BENCH_UPSTREAM_KEY), BENCH_SECRET, BENCH_LIMIT_USD, BENCH_ASK_AT_LIMIT (1: pause near a limit), BENCH_LIMIT_EACH_USD (default:
the limit of the run), BENCH_EMBED (base URL of the embedding server), BENCH_PARALLEL (calls to the gateway at the same time, default 24), BENCH_LEDGER (file), BENCH_CALLS (folder of the
records, default calls/ next to the ledger), BENCH_FRAMES (FRAMES.sha256 of the recording, to name the frames), BENCH_LISTEN
("127.0.0.1:18400", several with commas).
"""
from __future__ import annotations

import asyncio, base64, contextlib, hmac, json, os, re, signal, time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import aiohttp
from aiohttp import web

from .paths import SCENARIO, STREAM
from .trace import Calls, Stream, other_language

PHASES = ("transcribe", "write", "read", "answer", "judge", "plan", "act")      # the last two: an agent that plays the person
ROUTES = {"/v1/chat/completions", "/v1/responses", "/v1/embeddings"}
RUNNER = "runner"                                          # the name with which the runner itself speaks to the proxy
AGAIN = {429, 500, 502, 503, 504}
NEAR = 0.95                                                # of a spending limit: from here on nobody begins anything new
SPARE = 30.0                                               # seconds after the time that the gateway names


def rates(price: dict, prompt: int) -> dict:
    """A request with a very long prompt has other rates, for all of its tokens."""
    return price["long"] if price.get("long") and prompt > price["long"]["over"] else price


class Ledger:
    def __init__(self, path: Path, limit: float, prices: dict, each: float | None = None, limits_of: dict[str, float] | None = None):
        self.set_limits(limit, limit if each is None else each, limits_of or {})
        self.path = path; self.spent_by: Counter = Counter(); self.reserved_by: Counter = Counter(); self.prices = {m: p["then"] if p.get("until", "9") < f"{datetime.now(timezone.utc):%Y-%m-%d}" else p for m, p in prices["models"].items()}; self.image_tokens = prices["image_tokens_estimate"]["tokens"]
        self.spent = 0.0; self.reserved = 0.0; self.calls = 0; self.last = 0
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():                                 # a restarted proxy continues to count
            for line in path.read_text().splitlines():
                r = json.loads(line); self.spent += r.get("cost_usd") or 0.0; self.calls += 1; self.last = max(self.last + 1, int(r.get("id", 0))); self.spent_by[r.get("condition")] += r.get("cost_usd") or 0.0

    def set_limits(self, limit: float, each: float, per_row: dict[str, float]) -> None:
        if not all(0 < value < float("inf") for value in (limit, each, *per_row.values())):
            raise ValueError("spending limits must be positive and finite")
        self.limit, self.each, self.limits_of = limit, each, per_row

    def cost(self, model: str, prompt: int, cached: int, output: int) -> float:
        p = rates(self.prices[model], prompt)
        return ((prompt - cached) * p["input"] + cached * p["cached"] + output * p["output"]) / 1e6

    def next_id(self) -> str:
        self.last += 1; return f"{self.last:06d}"

    def cap(self, condition: str) -> float:
        """The limit of a condition: its own, or the one for each."""
        return self.limits_of.get(condition, self.each)

    def near(self, condition: str) -> str:
        """Which limit is nearly reached: "the run", that of the condition, or "". What has begun still fits below it."""
        return "the run" if self.spent > NEAR * self.limit else condition if self.spent_by[condition] > NEAR * self.cap(condition) else ""

    def over(self, condition: str, dollars: float) -> str:
        """The limit that a call of this size could break, named in the same way."""
        return "the run" if self.spent + self.reserved + dollars > self.limit else condition if self.spent_by[condition] + self.reserved_by[condition] + dollars > self.cap(condition) else ""

    def reserve(self, condition: str, dollars: float) -> None:
        """Set aside what a call may cost at most."""
        self.reserved += dollars; self.reserved_by[condition] += dollars

    def release(self, condition: str, dollars: float) -> None:
        self.reserved -= dollars; self.reserved_by[condition] -= dollars

    def write(self, **row: Any) -> None:
        self.calls += 1; self.spent += row.get("cost_usd") or 0.0; self.spent_by[row.get("condition")] += row.get("cost_usd") or 0.0
        row = {"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), **row, "spent_usd": round(self.spent, 6)}
        with self.path.open("a") as f:
            f.write(json.dumps(row) + "\n")


def walk(node: Any):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def measure(body: dict) -> tuple[int, int]:
    """(images, characters of text) in a request."""
    images = chars = 0
    for d in walk(body.get("messages") or body.get("input") or []):
        if d.get("type") in ("image_url", "input_image"):
            images += 1
        for k, v in d.items():
            if isinstance(v, str) and not v.startswith("data:") and k in ("text", "content", "arguments", "output"):
                chars += len(v)
    if isinstance(body.get("input"), str):
        chars += len(body["input"])
    return images, chars + sum(len(json.dumps(body.get(k) or "")) for k in ("tools", "instructions", "response_format", "text"))


COUNTERS = {"prompt_tokens_details": ("audio_tokens", "cached_tokens"), "completion_tokens_details": ("accepted_prediction_tokens", "audio_tokens", "reasoning_tokens", "rejected_prediction_tokens")}


def whole_usage(reply: Any) -> bool:
    """The one place where a reply is changed. Our gateway leaves out counters of a chat completion that the official
    reference describes as integers with default 0. A program that checks for them refuses the reply. So a missing one is
    written as 0, for every caller alike, also in the last piece of a stream. The records keep the reply as it came."""
    u = reply.get("usage") if isinstance(reply, dict) else None
    if not isinstance(u, dict):
        return False
    changed = False
    for part, names in COUNTERS.items():
        have = u.get(part) or {}; more = {n: 0 for n in names if have.get(n) is None}
        if more:
            u[part] = {**have, **more}; changed = True
    return changed


def whole_lines(line: bytes) -> bytes:
    """The same for one line of a stream."""
    if line.startswith(b"data:") and b'"usage"' in line:
        try:
            d = json.loads(line[5:])
        except ValueError:
            return line
        if whole_usage(d):
            return b"data: " + json.dumps(d, ensure_ascii=False).encode() + (b"\r" if line.endswith(b"\r") else b"")
    return line


def correct(body: dict, path: str) -> dict | None:
    """The one place where a request is changed because of the gateway and not because of the caller. Gives back the reason
    and the part as it was.

    Chat completions with a JSON schema and no "strict": the official reference says strict is false by default and that
    the restrictions on schemas hold only for strict ones. Our gateway takes a missing "strict" for true and refuses the
    schema with HTTP 400. So the default is written out. /v1/responses is left as it is."""
    form = body.get("response_format"); schema = form.get("json_schema") if isinstance(form, dict) else None
    if path == "/v1/chat/completions" and isinstance(schema, dict) and schema.get("strict") is None:
        body["response_format"] = {**form, "json_schema": {**schema, "strict": False}}; return {"why": "strict=false written out, the gateway loses this default", "was": {"response_format": form}}
    return None


def reason(e: Any) -> str:
    return str((e.get("code") or e.get("type") or "error") if isinstance(e, dict) else e or "")[:80]


def usage_of(data: dict) -> dict | None:
    """Google leaves the tokens of its thinking out of the completion tokens, but not out of the total, and charges them as output."""
    u = data.get("usage") or (data.get("response") or {}).get("usage")
    if not u:
        return None
    details = u.get("prompt_tokens_details") or u.get("input_tokens_details") or {}; more = u.get("completion_tokens_details") or u.get("output_tokens_details") or {}
    prompt = u.get("prompt_tokens", u.get("input_tokens", 0)) or 0; output = u.get("completion_tokens", u.get("output_tokens", 0)) or 0; hidden = max(0, (u.get("total_tokens") or 0) - prompt - output)
    return {"prompt": prompt, "cached": details.get("cached_tokens") or 0, "output": output + hidden, "reasoning": more.get("reasoning_tokens") or hidden}


def full_until(status: int, reply: Any, now: float) -> float:
    """When the account can be used again, if a reply says that its usage limit is reached, otherwise 0. A short rate limit is
    something else; that is simply tried again."""
    e = reply.get("error") if status == 429 and isinstance(reply, dict) else None
    if not isinstance(e, dict) or not {e.get("type"), e.get("code")} & {"usage_limit_reached", "model_cooldown", "insufficient_quota"}:
        return 0.0
    left = float(e.get("resets_in_seconds") or e.get("reset_seconds") or (e.get("resets_at") or now + 1800) - now)      # half an hour if it does not say
    return 0.0 if "model_cooldown" in e.values() and left < 120 else now + max(0.0, left) + SPARE


class Proxy:
    def __init__(self, ledger: Ledger, upstream: str, key: str, secret: str, calls: Path | None = None, frames: Path | None = None, embed: str = "", parallel: int = 24):
        self.ledger = ledger; self.upstream = upstream.rstrip("/"); self.key = key; self.secret = secret; self.broken = ""
        self.phase: dict[str, tuple[str, str]] = {}; self.http: aiohttp.ClientSession | None = None; self.stopped: set[str] = set()
        self.full = 0.0                                    # the account is used up until then, no call can go out
        self.rest = 0.0; self.why = ""                     # the run rests until then: calls still go out, but no new work begins
        self.ask = False                                   # at a spending limit: wait until it is raised, instead of refusing
        self.short: Counter = Counter()                    # calls that wait for that, by the name of the limit
        self.not_waited: Counter = Counter()               # how often a caller did not wait until a held call could go out
        self.embed = embed.rstrip("/"); self.tries = 8; self.pause = 2.0; self.gate = asyncio.Semaphore(parallel)
        self.calls = Calls(calls or ledger.path.parent / "calls", {key: "[key]", secret: "[secret]", urlsplit(self.upstream).netloc: "[gateway]"}, frames)

    @staticmethod
    def token(request: web.Request) -> str:
        """The token of the run, as a bearer token or as the password of "bench". The second form is for programs that can only be
        given an address: http://bench:<token>@host:port/v1."""
        kind, _, value = (request.headers.get("Authorization") or "").strip().partition(" ")
        if kind.lower() == "basic":
            try:
                user, _, value = base64.b64decode(value, validate=True).decode().partition(":"); return value if user == "bench" else ""
            except ValueError:
                return ""
        return value.strip() if kind.lower() == "bearer" else ""

    def who(self, request: web.Request) -> tuple[str, int, str] | None:
        token = self.token(request)
        m = re.fullmatch(r"bench-([0-9a-f]+)-([a-z0-9_]+)-r(\d+)", token)
        if not m or not hmac.compare_digest(m[1], self.secret):
            return None
        return m[2], int(m[3]), f"{m[2]}-r{m[3]}"

    async def set_phase(self, request: web.Request) -> web.Response:
        who = self.who(request); body = await request.json()
        if who is None or body.get("phase") not in (*PHASES, "idle"):
            return web.json_response({"error": "bad token or phase"}, status=400)
        self.phase[who[2]] = (body["phase"], str(body.get("item", ""))); return web.json_response({"ok": True})

    def near(self, condition: str) -> str:
        return self.ledger.near(condition) or ("the run" if self.short["the run"] > 0 else condition if self.short[condition] > 0 else "") if self.ask else ""

    async def status(self, request: web.Request) -> web.Response:
        """"stopped" and "not_waited" are meant for the caller: the limit of its own condition or of the run is reached, and how
        many of its calls it gave up while the account was used up. Without a token: any."""
        who = self.who(request); led = self.ledger; near = self.near(who[0]) if who and who[0] != RUNNER else ""; until = max(self.full, self.rest)
        return web.json_response({"spent_usd": round(led.spent, 6), "reserved_usd": round(led.reserved, 6), "limit_usd": led.limit, "limit_each_usd": led.each, "limits_of": led.limits_of, "calls": led.calls, "by_condition": {k: round(v, 6) for k, v in led.spent_by.items()},
                                  "stopped": bool(self.stopped & {who[0], "the run"}) if who else bool(self.stopped), "near_limit": sorted({self.near(c) for c in [*led.spent_by, *self.short, ""]} - {""}),
                                  "paused_until": max(until, time.time() + 60 if near else 0), "why": "the usage limit of the account is reached" if self.full > self.rest else self.why, "not_waited": self.not_waited[who[2]] if who else self.not_waited.total()})

    async def set_rest(self, request: web.Request) -> web.Response:
        """From the runner only: a pause, or other spending limits."""
        body = await request.json(); who = self.who(request)
        if who is None or who[0] != RUNNER:
            return web.json_response({"error": "only for the runner"}, status=403)
        if "until" in body:
            self.rest = float(body["until"] or 0); self.why = str(body.get("why", ""))
        if "limit_usd" in body:
            try:
                limits = {key: float(value) for key, value in (body.get("limits_of") or self.ledger.limits_of).items()}
                self.ledger.set_limits(float(body["limit_usd"]), float(body["limit_each_usd"]), limits)
            except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
                return web.json_response({"error": "invalid spending limits"}, status=400)
            self.stopped.clear()
        return web.json_response({"ok": True})

    async def models(self, _: web.Request) -> web.Response:
        return web.json_response({"object": "list", "data": [{"id": m, "object": "model"} for m in self.ledger.prices]})

    @staticmethod
    def refuse(status: int, code: str, text: str) -> web.Response:
        return web.json_response({"error": {"message": text, "type": "bench", "code": code}}, status=status)

    def clean(self, data: bytes) -> bytes:
        return data.replace(self.key.encode(), b"[key]") if self.key else data

    def book(self, row: dict, request: Any, reply: Any = None, usage: dict | None = None, corrected: dict | None = None) -> None:
        """One line in the ledger and one record with the same id. A reply in another language than its request is marked."""
        if row.get("status") == 200 and not row["endpoint"].endswith("/embeddings") and (which := other_language(request, reply)):
            row["other_language"] = which
        self.ledger.write(**row, **({"corrected": corrected["why"]} if corrected else {}))
        try:
            self.calls.record(**{**row, "seconds": round(row.get("latency_ms", 0) / 1000, 3), "usage": usage, "usage_is": row.get("usage")}, request=request, reply=reply, corrected=corrected)
        except Exception as e:  # noqa: BLE001 - a run without complete records is worth nothing, so it must stop here
            self.broken = f"{type(e).__name__}: {e}"; print("RECORDS CANNOT BE WRITTEN:", self.broken, flush=True)

    async def forward(self, request: web.Request) -> web.StreamResponse:
        who = self.who(request); path = request.path
        if who is None:
            return self.refuse(401, "bad_token", "use the token of this run")
        if self.broken:
            return self.refuse(503, "no_records", "the records of the calls cannot be written")
        condition, rep, tag = who; phase, item = self.phase.get(tag, ("unassigned", ""))
        phase = request.headers.get("X-Bench-Phase", phase); item = request.headers.get("X-Bench-Item", item)
        row: dict[str, Any] = dict(id=self.ledger.next_id(), start=datetime.now(timezone.utc).isoformat(timespec="milliseconds"), condition=condition, rep=rep, phase=phase, item=item, endpoint=path)

        def refuse(status: int, code: str, text: str) -> web.Response:
            self.book({**row, "status": status, "error": code, "cost_usd": 0.0}, body); return self.refuse(status, code, text)

        try:
            body = await request.json(); assert isinstance(body, dict)
        except (ValueError, AssertionError):
            body = None; return refuse(400, "not_json", "the request is not a JSON object")
        if path not in ROUTES:
            return refuse(404, "unknown_endpoint", "not metered, so not allowed")
        model = str(body.get("model", "")); images, chars = measure(body); row.update(model=model, images=images)
        if model not in self.ledger.prices:
            return refuse(400, "no_price", f"no price for {model!r} in prices.json")
        local = bool(self.ledger.prices[model].get("local"))
        if local and not (self.embed and path.endswith("/embeddings")):
            return refuse(400, "no_embedding_server", "this model is only for /v1/embeddings, and BENCH_EMBED has to be set")
        if phase not in PHASES:
            return refuse(400, "no_phase", "set a phase before calling a model")
        most = int(body.get("max_completion_tokens") or body.get("max_tokens") or body.get("max_output_tokens") or 4000)
        guess = self.ledger.cost(model, chars // 3 + images * self.ledger.image_tokens, 0, min(most, 8000))
        gone = lambda: request.transport is None or request.transport.is_closing()
        while over := self.ledger.over(condition, guess):
            if not self.ask:
                self.stopped.add(over); return refuse(402, "spend_limit", f"the spend limit of {over} is reached")
            self.short[over] += 1; await asyncio.sleep(self.pause); self.short[over] -= 1
            if gone():
                self.not_waited[tag] += 1; return refuse(503, "not_waited", f"the spend limit of {over} is reached")
        self.ledger.reserve(condition, guess); corrected = correct(body, path)
        try:
            attempt = 1; now = lambda: datetime.now(timezone.utc).isoformat(timespec="milliseconds")
            while True:
                if not local and time.time() < self.full:
                    while time.time() < self.full and not gone():
                        await asyncio.sleep(min(self.pause, max(0.01, self.full - time.time())))
                    if gone():
                        self.not_waited[tag] += 1; return refuse(503, "not_waited", "the usage limit of the account is reached")
                    row["start"] = now()
                t0 = time.monotonic()
                async with contextlib.nullcontext() if local else self.gate:
                    answer, again, wait, full = await self.once(request, {**row, "attempt": attempt, "queued_ms": round((time.monotonic() - t0) * 1000)}, body, corrected, self.embed if local else "", chars)
                if full > self.full:
                    self.full = full; print(f"{now()} the usage limit of the account is reached, all calls wait until {datetime.fromtimestamp(full, timezone.utc):%Y-%m-%d %H:%M} UTC", flush=True)
                if not full:
                    if not again or attempt == self.tries or gone():      # the last: nobody waits for it any more
                        return answer
                    await asyncio.sleep(max(wait, min(60, self.pause * 2 ** (attempt - 1)))); attempt += 1
                row.update(id=self.ledger.next_id(), start=now())
        finally:
            self.ledger.release(condition, guess)

    async def once(self, request: web.Request, row: dict, body: dict, corrected: dict | None, local: str, chars: int) -> tuple[web.StreamResponse, bool, float, float]:
        """One try. Gives back the answer, whether it was a fault of the gateway, how long the gateway wants us to wait, and
        until when the account is used up, if it is."""
        streaming = bool(body.get("stream")); stream = Stream(); path = row["endpoint"]; model = row["model"]
        # the only other thing that is added: a streamed chat has to be told to report its tokens
        sent = {**body, "stream_options": {**(body.get("stream_options") or {}), "include_usage": True}} if streaming and path.endswith("chat/completions") else body
        token = f"Bearer {self.token(request)}" if local else f"Bearer {self.key}" if self.key else ""; headers = {"Content-Type": "application/json", **({"Authorization": token} if token else {})}
        t0 = time.monotonic(); status = 0; error = ""; served = ""; reply: Any = None; usage: dict | None = None
        try:
            async with self.http.post((local or self.upstream) + path.removeprefix("/v1"), json=sent, headers=headers, timeout=aiohttp.ClientTimeout(total=600)) as up:
                status = up.status
                if streaming and status == 200:
                    resp = web.StreamResponse(status=200, headers={"Content-Type": up.headers.get("Content-Type", "text/event-stream")}); await resp.prepare(request)
                    chat = path.endswith("chat/completions"); rest = b""
                    async for piece in up.content.iter_any():
                        stream.feed(piece)
                        if chat:                           # whole lines only, so that the one with the usage can be completed
                            *lines, rest = (rest + piece).split(b"\n"); piece = b"".join(whole_lines(x) + b"\n" for x in lines)
                        if piece:
                            await resp.write(piece)
                    stream.feed(b"\n"); await resp.write(whole_lines(rest)) if rest else None; await resp.write_eof(); return resp, False, 0, 0
                data = await up.read()
                try:
                    reply = json.loads(data); usage = reply.get("usage"); served = reply.get("model") or ""; error = reason(reply.get("error"))
                except (ValueError, AttributeError):
                    reply = {"error": data[:2000].decode("utf-8", "replace")}; error = "not json"
                if path.endswith("chat/completions") and status == 200 and isinstance(reply, dict):
                    full = json.loads(data); data = json.dumps(full, ensure_ascii=False).encode() if whole_usage(full) else data
                later = up.headers.get("Retry-After", ""); wait = min(60.0, float(later)) if re.fullmatch(r"\d+(\.\d+)?", later) else 0.0
                return web.Response(status=status, body=self.clean(data), content_type=up.content_type or "application/json", headers={"Retry-After": later} if later else None), status in AGAIN, wait, 0 if local else full_until(status, reply, time.time())
        except (aiohttp.ClientError, asyncio.TimeoutError, ConnectionResetError) as e:
            error = type(e).__name__; begun = streaming and status == 200; status = status or 502; return self.refuse(502, "upstream", error), not begun, 0, 0
        except asyncio.CancelledError:
            error = "cancelled"; raise
        finally:
            if streaming and status == 200:
                reply = stream.reply(); usage = stream.usage; served = stream.model; error = error or reason(stream.error)
            use = usage_of({"usage": usage}); counted = use is not None
            if use is None and status == 200:              # the gateway did not say: charge the estimate and mark it
                use = {"prompt": chars // 4 + row["images"] * self.ledger.image_tokens, "cached": 0, "output": 500, "reasoning": 0}
            use = use or {"prompt": 0, "cached": 0, "output": 0, "reasoning": 0}
            self.book({**row, "served": served, "status": status, "stream": streaming, "prompt_tokens": use["prompt"], "cached_tokens": use["cached"], "output_tokens": use["output"], "reasoning_tokens": use["reasoning"],
                       "usage": "reported" if counted else "estimated" if status == 200 else "none", "latency_ms": round((time.monotonic() - t0) * 1000), "cost_usd": round(self.ledger.cost(model, use["prompt"], use["cached"], use["output"]), 8), **({"error": error} if error else {})},
                      body, reply, usage, corrected)

    def app(self) -> web.Application:
        app = web.Application(client_max_size=256 * 2**20)

        async def http(_: web.Application):
            self.http = aiohttp.ClientSession(trust_env=False); yield; await self.http.close()

        app.cleanup_ctx.append(http)
        app.add_routes([web.get("/_bench/status", self.status), web.post("/_bench/phase", self.set_phase), web.post("/_bench/rest", self.set_rest), web.get("/v1/models", self.models), web.post("/{path:.*}", self.forward)])
        return app


async def serve() -> None:
    E = os.environ; prices = json.loads((SCENARIO / "prices.json").read_text())
    ledger = Ledger(Path(E["BENCH_LEDGER"]), float(E["BENCH_LIMIT_USD"]), prices, float(E["BENCH_LIMIT_EACH_USD"]) if E.get("BENCH_LIMIT_EACH_USD") else None, {k: float(v) for k, v in json.loads(E.get("BENCH_LIMITS_OF") or "{}").items()})
    proxy = Proxy(ledger, E["BENCH_UPSTREAM"], E.get(E.get("BENCH_UPSTREAM_KEY_VAR", "BENCH_UPSTREAM_KEY"), ""), E["BENCH_SECRET"],
                  Path(E["BENCH_CALLS"]) if E.get("BENCH_CALLS") else None, Path(E.get("BENCH_FRAMES") or STREAM / "FRAMES.sha256"), E.get("BENCH_EMBED", ""), int(E.get("BENCH_PARALLEL", "24"))); proxy.ask = E.get("BENCH_ASK_AT_LIMIT") == "1"
    # a call that is under way when the proxy is told to stop is given a few seconds, then it is booked as cancelled
    runner = web.AppRunner(proxy.app(), access_log=None, shutdown_timeout=5); await runner.setup()
    for spot in E.get("BENCH_LISTEN", "127.0.0.1:18400").split(","):
        host, port = spot.rsplit(":", 1); await web.TCPSite(runner, host, int(port)).start()
    end = asyncio.Event()
    for s in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(s, end.set)
    print("proxy ready", flush=True); await end.wait(); await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(serve())
