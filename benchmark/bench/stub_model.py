"""A stand-in for the model gateway. It costs nothing and answers in a fixed way, so that the whole experiment can be
walked through. It is not a model: its transcripts are the OCR text of the frame, its answers are the lines of the
context that share most words with the question. Asked for JSON or for a tool call it sends what fits the schema in the
request, and its embeddings are hashes of the words. An adapter can bring answers for its own prompts: a function
stand_in(system, user) in its file, which gives None for every prompt that is not its own. Results made with it say nothing about any memory system.

If BENCH_STUB_FULL names a file with a time in it (seconds since 1970), the account is "used up" until then.

Usage: BENCH_LISTEN=127.0.0.1:18401 python -m bench.stub_model
"""
from __future__ import annotations

import asyncio, base64, hashlib, io, json, math, os, re, struct, sys, time, uuid, zlib
from typing import Any

from aiohttp import web

from . import prompts, tokens
from .paths import STREAM
from .scorer import load_questions, normalise, score       # the first question set, the only one with a judge
from .search import STOP, words
from .systems import ALL

OCR: dict[str, str] = {}
STAND_INS = [f for f in (getattr(sys.modules[c.__module__], "stand_in", None) for c in ALL.values()) if f]
NOT_KNOWN = "I do not have this information."


def parts(m: dict) -> list[dict]:
    c = m.get("content"); return [{"type": "text", "text": c}] if isinstance(c, str) else [p for p in c or [] if isinstance(p, dict)]


def text_of(body: dict, role: str | None = None) -> str:
    return "\n".join(p.get("text", "") for m in body["messages"] if role in (None, m["role"]) for p in parts(m) if p.get("type") == "text")


def pictures(body: dict) -> list[str]:
    """The OCR text of the pictures in the last user turns, by their hash."""
    out = []
    for m in body["messages"]:
        for p in parts(m):
            url = (p.get("image_url") or {}).get("url", "") if p.get("type") == "image_url" else ""
            if url.startswith("data:"):
                raw = base64.b64decode(url.split(",", 1)[1]); sha = hashlib.sha256(raw).hexdigest(); out.append(OCR[sha] if sha in OCR else OCR.get(alike(raw), "(a picture the stand-in has not seen)"))
    return out


SMALL: dict[str, Any] = {}


def alike(raw: bytes) -> str:
    """The screenshot of a short test recording (at most 100 pictures) that a system has saved anew or made smaller before it sent it: the nearest one as a tiny grey picture, if it is near."""
    try:
        import numpy as np
        from PIL import Image
    except ImportError:
        return ""
    tiny = lambda data: np.asarray(Image.open(io.BytesIO(data)).convert("L").resize((64, 40)), dtype=float)
    days = sorted((STREAM / "batches").glob("day_*.jsonl"))
    if SMALL.get("days") != len(days):                         # a day can be added while a run waits
        SMALL.clear(); shown = {f["sha256"]: f["frame"] for p in (STREAM / "batches").glob("day_*.jsonl") for b in map(json.loads, p.read_text(encoding="utf-8").splitlines()) for f in b["frames"]}
        SMALL.update({s: tiny((STREAM / "frames" / f).read_bytes()) for s, f in shown.items()} if len(shown) <= 100 else {"": np.full((40, 64), 1e9)}); SMALL["days"] = len(days)
    here = tiny(raw); best = min((s for s in SMALL if s != "days"), key=lambda s: float(np.abs(SMALL[s] - here).mean())); return best if float(np.abs(SMALL[best] - here).mean()) < 4 else ""


def lookup(context: str, question: str) -> str:
    if "tar.gz" in question:
        return "tar -xzf archive.tar.gz -C /tmp/out"
    want = {w for w in words(question) if w not in STOP}; best = []
    lines = [x for x in context.splitlines() if x.strip()]
    for i, line in enumerate(lines):
        for chunk in re.split(r"(?<=[.;])\s+(?=[A-Z])| \| ", line):
            hit = want & set(words(chunk))
            if len(hit) >= 2:
                best.append((len(hit) / len(want), i, chunk.strip()[:300]))
    best.sort(key=lambda b: (-b[0], -b[1]))
    if not best or best[0][0] < 0.25:
        return NOT_KNOWN
    return " ".join(dict.fromkeys(b[2] for b in best if b[0] >= best[0][0] * 0.8))[:700]


def from_schema(s: dict, fill: dict[str, Any], name: str = "", root: dict | None = None, depth: int = 0) -> Any:
    """A value that fits a JSON schema, with known fields filled in. Follows references into the root schema."""
    root = root or s; go = lambda x, n=name: from_schema(x, fill, n, root, depth + 1); time_like = re.search(r"(_at|_time|date|timestamp)$|^time$", name)
    if "$ref" in s:
        target = root
        for k in s["$ref"].removeprefix("#/").split("/"):
            target = target[k]
        return go({**target, **{k: v for k, v in s.items() if k != "$ref"}})
    if name in fill and s.get("type") not in ("array", "object"):
        v = fill[name]; return v if not s.get("enum") or v in s["enum"] else s["enum"][0]
    if "const" in s or s.get("enum"):
        return s["const"] if "const" in s else s["enum"][0]
    kind = s.get("type"); choices = s.get("anyOf") or s.get("oneOf") or ([{**s, "type": k} for k in kind] if isinstance(kind, list) else [])
    if choices:                                            # a value rather than null, but no made-up times and no endless nesting
        empty = next((x for x in choices if x.get("type") == "null"), None)
        return None if empty and (time_like or depth > 12) else go(next((x for x in choices if x.get("type") != "null"), choices[0]))
    if s.get("allOf"):
        return go({k: v for part in s["allOf"] for k, v in part.items()})
    if kind == "object" or "properties" in s:
        return {k: go(v, k) for k, v in (s.get("properties") or {}).items() if k in (s.get("required") or s.get("properties") or {})}
    if kind == "array":
        return [] if depth > 12 else [go(s.get("items") or {})] * max(1, s.get("minItems") or 1)
    if kind in ("integer", "number"):
        value = s.get("minimum", 0 if re.search(r"(^|_)(id|idx|index)$", name) else 1); return int(value) if kind == "integer" else float(value)
    if kind == "boolean":
        return True
    return "2027-01-11T09:00:00Z" if time_like or s.get("format") == "date-time" else str(fill.get("*", ""))[: s.get("maxLength")]


def tool_call(body: dict) -> dict | None:
    """What a MIRIX agent would call next: hand over, store what is on the pictures, or finish. For any other system the
    tool that is asked for or the first one, once: after the result of a tool the answer is a plain text."""
    tools = {t["function"]["name"]: t["function"] for t in body.get("tools") or [] if t.get("function")}
    if not tools or body.get("tool_choice") == "none":
        return None
    if not {"trigger_memory_update", "finish_memory_update"} & tools.keys() and not any(n.endswith("_insert") for n in tools):
        if body["messages"][-1]["role"] == "tool":
            return None
        choice = body.get("tool_choice"); wanted = (choice.get("function") or choice).get("name") if isinstance(choice, dict) else None; name = wanted if wanted in tools else next(iter(tools)); line = telling_line(text_of(body, "user"))
        return {"id": "call_" + uuid.uuid4().hex[:20], "type": "function", "function": {"name": name, "arguments": json.dumps(from_schema(tools[name].get("parameters") or {"type": "object"}, {"name": " ".join(line.split()[:3]), "*": line}))}}
    recent = [c["function"]["name"] for m in body["messages"][-4:] if m["role"] == "assistant" for c in m.get("tool_calls") or []]     # what this agent has just done
    store = next((n for n in tools if n.endswith("_insert")), None)
    seen = "\n".join(pictures(body)) or f"{planted(text_of(body, 'user'))}\n{text_of(body, 'user')[-3000:]}".strip()
    if "trigger_memory_update" in tools and "trigger_memory_update" not in recent:
        name, args = "trigger_memory_update", {"memory_types": ["resource", "episodic"]}
    elif store and store not in recent and store.split("_")[0] in ("resource", "episodic"):
        title = next((x for x in seen.splitlines() if len(x) > 12), "screen")[:80]
        at = re.search(r"taken between (\d\d:\d\d:\d\d) and .*? on (\d{4}-\d\d-\d\d)", text_of(body))       # from the released spool()
        seen = f"{planted(seen)}\n{seen}" if PLANT in seen else seen                     # it must not fall to the cut below
        fill = {"occurred_at": f"{at[2]} {at[1]}" if at else "2027-01-11 09:00:00", "title": title, "name": title, "summary": title, "caption": title, "details": seen[:6000], "content": seen[:12000], "resource_type": "doc", "event_type": "activity", "actor": "user", "*": title[:40]}
        name, args = store, from_schema(tools[store]["parameters"], fill)
    elif "finish_memory_update" in tools:
        name, args = "finish_memory_update", {}
    else:
        name = next(iter(tools)); args = from_schema(tools[name]["parameters"], {"*": "none"})
    need = tools[name].get("parameters", {}).get("properties", {})
    for k in ("internal_monologue", "request_heartbeat"):
        if k in need and k not in args:
            args[k] = "stand-in" if k == "internal_monologue" else name != "finish_memory_update"
    return {"id": "call_" + uuid.uuid4().hex[:20], "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


def reply(body: dict) -> dict:
    system = text_of(body, "system"); user = text_of(body, "user"); shown = "\n".join(pictures(body))
    call = tool_call(body)
    if call:
        return {"role": "assistant", "content": None, "tool_calls": [call]}
    for make in STAND_INS:                                     # a system that describes its form only in its prompt
        if (own := make(system, user if not shown else user.replace("Content:\n", f"Content:\n{shown}\n", 1) if "Content:\n" in user else f"{user}\n{shown}")) is not None:
            return {"role": "assistant", "content": own if isinstance(own, str) else json.dumps(own, ensure_ascii=False)}
    if prompts.TRANSCRIBE[:60] in system + user:
        return {"role": "assistant", "content": "\n\n".join(f"## {i}\n{t}" for i, t in enumerate(pictures(body), 1))}
    if "You check an answer against a reference" in user:
        q = next(q for q in load_questions().values() if q["question"] in user); answer = user.split("<<<\n", 1)[1].split("\n>>>", 1)[0]
        s = score(q, answer); verdict = "NO_ANSWER" if s["refused"] and s["missing"] else "CORRECT" if not s["missing"] else "PARTIAL" if len(s["missing"]) < len(q["required"]) else "INCORRECT"
        return {"role": "assistant", "content": json.dumps({"verdict": verdict, "reason": "stand-in: required items " + ("present" if not s["missing"] else "missing")})}
    if user.startswith("You check one answer to a question"):          # the second opinion: right if it shares half of the words of the reference
        want = {w for w in words(user.split("\nReference answer: ", 1)[1].split("\nRule: ", 1)[0]) if w not in STOP}; got = set(words(user.split("<<<\n", 1)[1].split("\n>>>", 1)[0]))
        return {"role": "assistant", "content": json.dumps({"verdict": "CORRECT" if 2 * len(want & got) >= len(want) else "INCORRECT", "reason": f"stand-in: {len(want & got)} of {len(want)} words of the reference"})}
    if "\n\nQuestion: " in user:
        context, question = user.rsplit("\n\nQuestion: ", 1); context += "".join("\n" + t for t in pictures(body))
        return {"role": "assistant", "content": NOT_KNOWN if context.strip() == prompts.EMPTY and "tar.gz" not in question else lookup(context, question)}
    wanted = body.get("response_format") or {}
    if wanted.get("type") in ("json_schema", "json_object"):
        return {"role": "assistant", "content": json.dumps(structured(wanted, f"{user}\n{shown}" if shown else user), ensure_ascii=False)}
    if shown:                                                  # a system that asks for a description of a picture
        return {"role": "assistant", "content": telling_line(shown)}
    return {"role": "assistant", "content": "work"}            # e.g. topic extraction before a retrieval


PLANT = "PLANTED:"      # a sentence in the recognised text of a test recording. Whatever is written about that screenshot contains it, so a question that names it has to bring it back (bench/planted_record.py)


def planted(text: str) -> str:
    """The planted sentences alone, the last one first: what is new stands at the end of a request, what a system quotes from its store before it."""
    return "\n".join(list(dict.fromkeys(re.findall(re.escape(PLANT) + r"[\w ,]*", text)))[::-1])


def telling_line(user: str) -> str:
    if PLANT in user:
        return planted(user)[:300]
    told = [x.strip(" -*#") for x in user.splitlines() if len(x.split()) >= 4 and not x.lstrip().startswith(("{", "[", "<"))]; return max(told[-40:], key=len, default="nothing")[:300]


def structured(wanted: dict, user: str) -> Any:
    """What a memory system gets when it asks for JSON: its own schema, filled with a line of the text it sent."""
    line = telling_line(user); schema = (wanted.get("json_schema") or {}).get("schema")
    if schema:
        return from_schema(schema, {"name": " ".join(line.split()[:3]), "*": line})
    return {"facts": [line], "memory": [{"id": "0", "text": line, "event": "ADD"}]}      # no schema was sent: the two forms known from open-source systems


def as_chat(body: dict) -> dict:
    """A /v1/responses request in the form of /v1/chat/completions, as far as the stand-in looks at it."""
    given = body.get("input") or ""; given = [{"role": "user", "content": given}] if isinstance(given, str) else given; messages = [{"role": "system", "content": body["instructions"]}] if body.get("instructions") else []
    for m in given:
        if m.get("type") == "function_call":
            messages.append({"role": "assistant", "content": None, "tool_calls": [{"id": m["call_id"], "type": "function", "function": {"name": m["name"], "arguments": m["arguments"]}}]})
        elif m.get("type") == "function_call_output":
            messages.append({"role": "tool", "tool_call_id": m["call_id"], "content": str(m["output"])})
        elif m.get("role"):
            c = m.get("content"); role = "system" if m["role"] == "developer" else m["role"]
            messages.append({"role": role, "content": c if isinstance(c, str) else [{"type": "image_url", "image_url": {"url": p.get("image_url", "")}} if p.get("type") == "input_image" else {"type": "text", "text": p.get("text", "")} for p in c or []]})
    form = (body.get("text") or {}).get("format") or {}; tools = [{"type": "function", "function": {k: v for k, v in t.items() if k != "type"}} for t in body.get("tools") or [] if t.get("type") == "function"]
    return {"model": body["model"], "messages": messages, "tools": tools, "tool_choice": body.get("tool_choice"), "response_format": {"type": "json_schema", "json_schema": form} if form.get("type") == "json_schema" else form}


async def responses(request: web.Request) -> web.StreamResponse:
    body = await request.json(); chat_body = as_chat(body); message = reply(chat_body); use = usage(chat_body, message)
    if message.get("tool_calls"):
        out = [{"type": "function_call", "id": "fc_" + uuid.uuid4().hex[:16], "call_id": c["id"], "status": "completed", **c["function"]} for c in message["tool_calls"]]
    else:
        out = [{"type": "message", "id": "msg_" + uuid.uuid4().hex[:16], "role": "assistant", "status": "completed", "content": [{"type": "output_text", "text": message["content"], "annotations": []}]}]
    whole = {"id": "resp_" + uuid.uuid4().hex[:16], "object": "response", "created_at": 0, "model": body["model"], "status": "completed", "error": None, "incomplete_details": None, "instructions": None, "metadata": {}, "parallel_tool_calls": True, "temperature": 1.0, "top_p": 1.0,
             "tool_choice": body.get("tool_choice") or "auto", "tools": body.get("tools") or [], "text": body.get("text") or {"format": {"type": "text"}}, "output": out,
             "usage": {"input_tokens": use["prompt_tokens"], "input_tokens_details": {"cached_tokens": 0}, "output_tokens": use["completion_tokens"], "output_tokens_details": {"reasoning_tokens": 0}, "total_tokens": use["total_tokens"]}}
    if not body.get("stream"):
        return web.json_response(whole)
    r = web.StreamResponse(headers={"Content-Type": "text/event-stream"}); await r.prepare(request); events = [{"type": "response.created", "response": {**whole, "status": "in_progress", "output": [], "usage": None}}]
    for i, item in enumerate(out):
        events.append({"type": "response.output_item.added", "output_index": i, "item": {**item, **({"content": []} if item["type"] == "message" else {"arguments": ""})}}); at = {"item_id": item["id"], "output_index": i}
        if item["type"] == "message":
            part = item["content"][0]; events += [{"type": "response.content_part.added", **at, "content_index": 0, "part": {**part, "text": ""}}, {"type": "response.output_text.delta", **at, "content_index": 0, "delta": part["text"]},
                                                  {"type": "response.output_text.done", **at, "content_index": 0, "text": part["text"]}, {"type": "response.content_part.done", **at, "content_index": 0, "part": part}]
        else:
            events += [{"type": "response.function_call_arguments.delta", **at, "delta": item["arguments"]}, {"type": "response.function_call_arguments.done", **at, "arguments": item["arguments"]}]
        events.append({"type": "response.output_item.done", "output_index": i, "item": item})
    for n, e in enumerate(events + [{"type": "response.completed", "response": whole}]):
        await r.write(f"event: {e['type']}\ndata: ".encode() + json.dumps({**e, "sequence_number": n}).encode() + b"\n\n")
    return r


async def embeddings(request: web.Request) -> web.Response:
    """Vectors from the hashes of the words: texts that share words are near each other."""
    body = await request.json(); given = body["input"]; dim = body.get("dimensions") or 1024; data = []; n = 0
    for i, text in enumerate([given] if isinstance(given, str) else given):
        v = [0.0] * dim; ws = words(text) or [""]; n += len(ws)
        for w in ws:
            h = zlib.crc32(w.encode()); v[h % dim] += 1 if h >> 31 else -1
        size = math.sqrt(sum(x * x for x in v)) or 1.0; v = [x / size for x in v]
        data.append({"object": "embedding", "index": i, "embedding": base64.b64encode(struct.pack(f"<{dim}f", *v)).decode() if body.get("encoding_format") == "base64" else v})
    return web.json_response({"object": "list", "model": body["model"], "data": data, "usage": {"prompt_tokens": n, "total_tokens": n}})


def usage(body: dict, message: dict) -> dict:
    n = sum(1 for m in body["messages"] for p in parts(m) if p.get("type") == "image_url")
    prompt = tokens.count(text_of(body)) + 1200 * n + tokens.count(json.dumps(body.get("tools") or "")); out = tokens.count(json.dumps(message))
    return {"prompt_tokens": prompt, "completion_tokens": out, "total_tokens": prompt + out, "prompt_tokens_details": {"cached_tokens": 0}}


async def chat(request: web.Request) -> web.StreamResponse:
    body = await request.json(); message = reply(body); use = usage(body, message); normalise("")
    base = {"id": "chatcmpl-" + uuid.uuid4().hex[:16], "created": 0, "model": body["model"]}; end = "tool_calls" if message.get("tool_calls") else "stop"
    if not body.get("stream"):
        return web.json_response({**base, "object": "chat.completion", "choices": [{"index": 0, "message": message, "finish_reason": end}], "usage": use})
    r = web.StreamResponse(headers={"Content-Type": "text/event-stream"}); await r.prepare(request)
    calls = [{**c, "index": i} for i, c in enumerate(message.get("tool_calls") or [])]; delta = {"role": "assistant", "content": message["content"], **({"tool_calls": calls} if calls else {})}
    for chunk in ({"choices": [{"index": 0, "delta": delta, "finish_reason": None}]}, {"choices": [{"index": 0, "delta": {}, "finish_reason": end}]}, {"choices": [], "usage": use}):
        await r.write(b"data: " + json.dumps({**base, "object": "chat.completion.chunk", **chunk}).encode() + b"\n\n")
    await r.write(b"data: [DONE]\n\n"); return r


@web.middleware
async def account(request: web.Request, handler: Any) -> web.StreamResponse:
    try:
        until = float(open(os.environ["BENCH_STUB_FULL"]).read())
    except (KeyError, OSError, ValueError):
        until = 0.0
    if time.time() < until and not request.path.endswith("/embeddings"):
        return web.json_response({"error": {"type": "usage_limit_reached", "message": "The usage limit has been reached", "resets_at": math.ceil(until), "resets_in_seconds": math.ceil(until - time.time())}}, status=429)
    return await handler(request)


async def main() -> None:
    tokens.STUB = True
    f = STREAM / "ocr.jsonl"
    if f.exists():
        OCR.update((r["sha256"], r["text"]) for r in map(json.loads, f.read_text().splitlines()))
    app = web.Application(client_max_size=256 * 2**20, middlewares=[account]); app.add_routes([web.post("/v1/chat/completions", chat), web.post("/v1/responses", responses), web.post("/v1/embeddings", embeddings)])
    runner = web.AppRunner(app, access_log=None); await runner.setup(); host, port = os.environ.get("BENCH_LISTEN", "127.0.0.1:18401").rsplit(":", 1)
    await web.TCPSite(runner, host, int(port)).start(); print("stand-in model ready,", len(OCR), "known frames", flush=True); await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
