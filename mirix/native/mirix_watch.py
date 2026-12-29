#!/usr/bin/env python3
"""MIRIX watches the screen while an assistant (e.g. Skydive) works, and shows what it remembers in a panel.

Nothing here talks to the assistant or to its account. Two halves, one process:

  watch   every few seconds take a screenshot; keep it if the screen changed; at most every WATCH_GAP seconds send
          a spread of the kept screenshots to MIRIX, which turns them into memory (events, facts, files seen, how
          things were done). Matching foreground titles are skipped on a best-effort basis; capture can be paused from
          the panel; a daily cap bounds what a whole day can cost.
  panel   a small local web page (http://127.0.0.1:29990 by default; http://127.0.0.1:29990/?q=words searches at
          once). The assistant sees the screen, so it can read the panel like any other window, and so can the user.
          A search is a keyword search plus the profile, with no model call; the latest events shown under it are
          a copy refreshed in the background.

Needs: Python 3.11, aiohttp, Pillow; a running MIRIX server. Screen capture uses `screencapture` on macOS
and ImageMagick `import` on Linux.

Settings (environment): MIRIX_URL, MIRIX_API_KEY, MIRIX_USER, MIRIX_LLM_BASE_URL, MIRIX_LLM_API_KEY,
MIRIX_LLM_MODEL; WATCH_EVERY (s between screenshots, 4), WATCH_BATCH (screenshots per write, 6), WATCH_GAP (least s
between writes, 90), WATCH_FLUSH (s after which a partial batch goes out, 45), WATCH_DIFF (0-255, 3; how much
one of 16 x 9 screen tiles must change), WATCH_DAILY_MAX (batches per UTC day while running, 300; 0 = no cap), WATCH_SKIP (regex on detected foreground names),
PANEL_PORT (29990), WATCH_DIR (state and log, ~/.mirix-watch), TIME_SHIFT_HOURS (0; for laying down "yesterday").
"""
from __future__ import annotations

import asyncio, base64, hmac, html, io, json, os, platform, re, secrets, signal, subprocess, tempfile, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import aiohttp
from aiohttp import web
from PIL import Image, ImageChops

E = os.environ.get
URL, KEY, USER = E("MIRIX_URL", "http://127.0.0.1:8531").rstrip("/"), E("MIRIX_API_KEY", ""), E("MIRIX_USER", "me")
LLM = {"model": E("MIRIX_LLM_MODEL", "your-writer-model"), "model_endpoint_type": "openai", "api_key": E("MIRIX_LLM_API_KEY", ""),
       "model_endpoint": E("MIRIX_LLM_BASE_URL", "https://api.openai.com/v1"), "context_window": 128000}
EVERY, BATCH, FLUSH, DIFF = float(E("WATCH_EVERY", "4")), int(E("WATCH_BATCH", "6")), float(E("WATCH_FLUSH", "45")), float(E("WATCH_DIFF", "3"))
GAP, DAILY_MAX = float(E("WATCH_GAP", "90")), int(E("WATCH_DAILY_MAX", "300"))
SKIP = re.compile(E("WATCH_SKIP", r"1password|bitwarden|dashlane|lastpass|nordpass|proton\s*pass|keychain|passwords|\u5bc6\u7801"), re.I)
PORT, SHIFT = int(E("PANEL_PORT", "29990")), float(E("TIME_SHIFT_HOURS", "0"))
DIR = Path(E("WATCH_DIR", str(Path.home() / ".mirix-watch"))); SPOOL = DIR / "spool"; SPOOL.mkdir(parents=True, exist_ok=True)
BRIEF = DIR / "brief.json"
PANEL_TITLE = "MIRIX Memory"
TOKEN = secrets.token_urlsafe(16)             # in the page's own form, so that no other site can pause or resume
MAC = platform.system() == "Darwin"
state: dict[str, Any] = {"seen": 0, "kept": 0, "skipped": 0, "sent": 0, "batches": 0, "failed": 0, "last_write": "", "agent": None,
                         "paused": False, "day": "", "today": 0, "capped": False}
_tasks: dict[str, asyncio.Task] = {}


def now() -> datetime:
    return datetime.now(timezone.utc) + timedelta(hours=SHIFT)


def log(kind: str, **obj: Any) -> None:
    with (DIR / "watch_log.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"kind": kind, "memory_time": now().isoformat(), "wall": time.time(), **obj}, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------ screen
def capture() -> bytes:
    if MAC:
        with tempfile.NamedTemporaryFile(suffix=".jpg") as t:
            subprocess.run(["screencapture", "-x", "-m", "-t", "jpg", t.name], check=True, timeout=10)
            raw = Path(t.name).read_bytes()
    else:
        raw = subprocess.run(["import", "-window", "root", "-quality", "80", "jpg:-"], check=True, capture_output=True, timeout=10).stdout
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    if img.width > 1600:                      # Retina screens: keep text readable, drop the rest
        img = img.resize((1600, round(img.height * 1600 / img.width)))
    out = io.BytesIO(); img.save(out, "JPEG", quality=72)
    return out.getvalue()


def signature(jpeg: bytes) -> Image.Image:
    """The screen in grayscale, without its top and bottom edge: that is where the clock is."""
    img = Image.open(io.BytesIO(jpeg)).convert("L")
    return img.crop((0, img.height * 4 // 100, img.width, img.height * 95 // 100))


def changed(a: Image.Image | None, b: Image.Image) -> bool:
    """Whether any of 16 x 9 tiles changed by more than DIFF on average. A mean over the whole screen would miss a
    line rewritten inside a window. A blinking caret stays below the default. The captures contain no mouse pointer."""
    if a is None or a.size != b.size:
        return True
    tiles = ImageChops.difference(a, b).resize((16, 9), Image.Resampling.BOX)
    return tiles.getextrema()[1] > DIFF


def spread(items: list[Any], n: int) -> list[Any]:
    """At most n of the items, in order: the first, the last and an even spread between."""
    if len(items) <= n:
        return list(items)
    idx = sorted({round(i * (len(items) - 1) / (n - 1)) for i in range(n)}) if n > 1 else [len(items) - 1]
    return [items[i] for i in idx]


def _run(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def front() -> tuple[str, str]:
    """(app, window title) in front. On macOS the app name needs no permission; the title needs Automation access to
    System Events and is "" without it."""
    if not MAC:
        return "", _run(["xdotool", "getactivewindow", "getwindowname"])[:120]
    asn = _run(["lsappinfo", "front"])
    m = re.search(r'"(?:LSDisplayName|name)"\s*=\s*"([^"]*)"', _run(["lsappinfo", "info", "-only", "name", asn]) if asn else "")
    title = _run(["osascript", "-e", 'tell application "System Events" to get name of first window of (first process whose frontmost is true)'])
    return (m.group(1) if m else ""), title[:120]


# ------------------------------------------------------------------ MIRIX
# --------------------------------------------------------------------------- keyword search
# MIRIX's keyword search finds next to nothing when given several words at once (seen in real use: one distinctive
# word found the record, that word plus one more found nothing). So the words are also searched one at a time and the results
# put together, the records found under more of the words first.
_STOP = frozenset((
    "a an the of to in on at for and or is are was were be been it its this that these those with from by as i me my we our "
    "you your he she they them what which who when where how why did do does done have has had about please can could "
    "would should will there then than not no yes so if into up out over just some any all more most much many").split())


def search_terms(query: str, most: int = 6) -> list[str]:
    """The words of a query worth searching on their own: names, numbers and long words first."""
    seen: set[str] = set()
    words: list[str] = []
    for w in re.findall(r"[A-Za-z0-9][\w.'-]*|[\u4e00-\u9fff]{2,}", query or ""):
        w = w.strip(".'-")
        k = w.lower()
        if len(w) < 2 or k in _STOP or k in seen:
            continue
        seen.add(k)
        words.append(w)
    words.sort(key=lambda w: (not (w[0].isupper() or ord(w[0]) > 0x2e80 or any(c.isdigit() for c in w)), -len(w)))
    return words[:most]


# MIRIX keeps credentials it saw on screen in its knowledge vault, next to ordinary facts such as prices.
_SECRET = re.compile(r"credential|passw|passcode|passphrase|secret|api.?key|access.?key|private.?key|recovery|login"
                     r"|\b(tokens?|pin|otp|cvv|ssn)\b", re.I)


def is_secret(item: Any) -> bool:
    """A vault entry that is a credential or marked highly sensitive. It is neither shown nor given to a planner."""
    if not isinstance(item, dict) or "secret_value" not in item:
        return False
    kind = str(item.get("entry_type") or "").replace("_", " ")
    return str(item.get("sensitivity")).lower() == "high" or bool(_SECRET.search(kind))


def merge_hits(found: list[list[dict[str, Any]]], limit: int = 8) -> list[dict[str, Any]]:
    """One list out of several searches: records found by more of them first, otherwise in the order they came."""
    first: dict[str, dict[str, Any]] = {}
    score: dict[str, int] = {}
    for hits in found:
        for h in hits:
            if is_secret(h):
                continue
            key = str(h.get("id") or json.dumps(h, sort_keys=True, default=str)[:300])
            first.setdefault(key, h)
            score[key] = score.get(key, 0) + 1
    return [first[k] for k in sorted(first, key=lambda k: -score[k])][:limit]



def blank_secrets(text: str, vault: list[dict[str, Any]]) -> str:
    """MIRIX can repeat a credential in its other memories. Take the values of secret vault entries out of those too."""
    for item in vault:
        if is_secret(item) and len(str(item["secret_value"])) > 3:
            text = text.replace(str(item["secret_value"]), "[hidden]")
    return text


def excerpt(text: str, words: list[str], limit: int) -> str:
    """At most limit characters of a long text: around the words searched for, or else its beginning."""
    low, step = text.lower(), max(1, limit // 4)
    starts = range(0, max(1, len(text) - limit + step), step)
    found = [sum(word.lower() in low[s : s + limit] for word in words) for s in starts]
    best = [s for s, n in zip(starts, found) if n == max(found)]
    start = 0 if best[0] == 0 else best[len(best) // 2]
    return text[start : start + limit]


async def call(http: aiohttp.ClientSession, method: str, path: str, timeout: float = 600, **kw: Any) -> Any:
    async with http.request(method, URL + path, headers={"X-API-Key": KEY}, timeout=aiohttp.ClientTimeout(total=timeout), **kw) as r:
        text = await r.text()
        if r.status >= 400:
            raise RuntimeError(f"MIRIX {path} -> {r.status}")
        return json.loads(text) if text else None


async def ensure(http: aiohttp.ClientSession) -> str:
    if state["agent"] is None:
        emb = {"embedding_model": "text-embedding-3-small", "embedding_endpoint_type": "openai", "api_key": LLM["api_key"],
               "embedding_endpoint": LLM["model_endpoint"], "embedding_dim": 1536}
        agents = [{"core_memory_agent": {"blocks": [{"label": "human", "value": ""},
                   {"label": "persona", "value": "I watch the user's screen while they work and remember what happened."}]}},
                  "resource_memory_agent", "semantic_memory_agent", "episodic_memory_agent", "procedural_memory_agent",
                  "knowledge_vault_memory_agent"]
        data = await call(http, "POST", "/agents/meta/initialize", json={"config": {"llm_config": LLM, "embedding_config": emb,
                          "meta_agent_config": {"agents": agents}}, "update_agents": False})
        await call(http, "POST", "/users/create_or_get", json={"user_id": USER, "name": USER})
        state["agent"] = data["id"]
    return state["agent"]


def spool(frames: list[tuple[datetime, str, bytes]]) -> None:
    """Write one batch to disk; the sender picks it up and retries until MIRIX has taken it."""
    titles = list(dict.fromkeys(t for _, t, _ in frames if t))
    head = (f"Screenshots of the user's computer screen, in order ({len(frames)}), taken between {frames[0][0]:%H:%M:%S} and "
            f"{frames[-1][0]:%H:%M:%S} UTC on {frames[0][0]:%Y-%m-%d}, while the user worked with a voice assistant that operates the "
            "computer for them. Windows in front: " + ("; ".join(titles) or "unknown") + ". Remember what was done and what "
            "was on screen that may be useful later (figures, names, settings, files, steps), transcribed, not just summarised.")
    content = [{"type": "text", "text": head}] + [
        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(j).decode()}} for _, _, j in frames]
    item = {"session_id": f"watch-{frames[0][0]:%Y%m%d}", "occurred_at": frames[0][0].strftime("%Y-%m-%dT%H:%M:%S"),
            "messages": [{"role": "user", "content": content}], "frames": len(frames), "attempts": 0}
    (SPOOL / f"{int(time.time() * 1000)}.json").write_text(json.dumps(item), encoding="utf-8")


async def refresh_brief(http: aiohttp.ClientSession) -> None:
    """Latest events, fetched with MIRIX's own retrieval (one model call) and kept on disk for the panel."""
    try:
        resp = await call(http, "POST", "/memory/retrieve/conversation", timeout=90, json={"user_id": USER, "limit": 5, "messages": [
            {"role": "user", "content": [{"type": "text", "text": "What has the user been doing most recently?"}]}]})
        events = ((resp or {}).get("memories") or {}).get("episodic", {}).get("recent") or []
        tmp = BRIEF.with_suffix(".tmp"); tmp.write_text(json.dumps({"at": time.time(), "events": events[:5]}), encoding="utf-8")
        tmp.replace(BRIEF)
    except Exception as exc:  # noqa: BLE001
        log("brief_failed", error=f"{type(exc).__name__}: {exc}"[:200])


async def sender(http: aiohttp.ClientSession) -> None:
    delay, stale = 5.0, False
    while True:
        files = sorted(SPOOL.glob("*.json"))
        if not files:
            if stale:                                 # queue drained: bring the panel's copy of the latest events up to date
                await refresh_brief(http); stale = False
            await asyncio.sleep(1); continue
        item = json.loads(files[0].read_text(encoding="utf-8")); t0 = time.time()
        try:
            res = await call(http, "POST", "/memory/add_sync", json={"user_id": USER, "meta_agent_id": await ensure(http),
                             "messages": item["messages"], "chaining": True, "verbose": False, "session_id": item["session_id"],
                             "occurred_at": item["occurred_at"]})
            files[0].unlink(missing_ok=True); delay = 5.0; stale = True
            state["sent"] += item["frames"]; state["batches"] += 1; state["last_write"] = f"{now():%H:%M:%S}"
            log("write", frames=item["frames"], occurred_at=item["occurred_at"], seconds=round(time.time() - t0, 1),
                attempts=item["attempts"] + 1, result=(res or {}).get("status"))
        except Exception as exc:  # noqa: BLE001 - keep it and try again
            item["attempts"] += 1; files[0].write_text(json.dumps(item), encoding="utf-8"); state["failed"] += 1
            log("write_failed", attempts=item["attempts"], error=f"{type(exc).__name__}: {exc}"[:300])
            await asyncio.sleep(delay); delay = min(delay * 2, 300.0)


def _count_today() -> bool:
    """Roll the daily counter over at midnight; False once today's cap is reached."""
    day = f"{now():%Y-%m-%d}"
    if state["day"] != day:
        state.update(day=day, today=0, capped=False)
    if DAILY_MAX and state["today"] >= DAILY_MAX:
        if not state["capped"]:
            state["capped"] = True; log("daily_cap", writes=state["today"])
        return False
    return True


async def watcher(stop: asyncio.Event) -> None:
    last: Image.Image | None = None
    buf: list[tuple[datetime, str, bytes]] = []
    last_sent = 0.0
    while not stop.is_set():
        if not state["paused"] and _count_today():
            try:
                app, title = await asyncio.to_thread(front)
                if PANEL_TITLE in title or SKIP.search(f"{app} {title}"):   # never memorise the panel or a password manager
                    state["skipped"] += 1
                else:
                    jpeg = await asyncio.to_thread(capture); sig = signature(jpeg); state["seen"] += 1
                    if changed(last, sig):
                        last = sig; buf.append((now(), " - ".join(x for x in (app, title) if x), jpeg)); state["kept"] += 1
                        if len(buf) > 4 * BATCH:          # bound memory between writes; keep the spread
                            buf = spread(buf, 2 * BATCH)
            except Exception as exc:  # noqa: BLE001
                log("capture_failed", error=f"{type(exc).__name__}: {exc}"[:200])
        due = buf and time.time() - last_sent >= GAP and (len(buf) >= BATCH or (now() - buf[0][0]).total_seconds() >= FLUSH)
        if due:
            spool(spread(buf, BATCH)); buf = []; last_sent = time.time(); state["today"] += 1
        try:
            await asyncio.wait_for(stop.wait(), EVERY)
        except asyncio.TimeoutError:
            pass
    if buf:
        spool(spread(buf, BATCH))


# ------------------------------------------------------------------ panel
FIELDS = ("title", "name", "caption", "summary", "details", "secret_value", "content", "description", "steps", "source", "value")
PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>%s</title><style>
body{font:17px/1.5 -apple-system,'Segoe UI',Roboto,sans-serif;margin:0;background:#f6f5f1;color:#1d1c1a}
header{background:#1d1c1a;color:#f6f5f1;padding:14px 28px;display:flex;align-items:center;gap:18px}
header b{font-size:20px;letter-spacing:.3px}header span{opacity:.65;font-size:14px;flex:1}
header form{margin:0}header button{color:#f6f5f1;background:none;font-size:14px;border:1px solid #f6f5f1;border-radius:8px;padding:4px 12px}
main{max-width:1100px;margin:0 auto;padding:22px 28px}
form{display:flex;gap:10px;margin-bottom:20px}
input[type=text]{flex:1;font-size:19px;padding:12px 16px;border:2px solid #1d1c1a;border-radius:10px;background:#fff}
button{font-size:17px;padding:0 22px;border:0;border-radius:10px;background:#c8102e;color:#fff}
h2{font-size:14px;text-transform:uppercase;letter-spacing:1.2px;color:#6b675f;margin:22px 0 8px}
.card{background:#fff;border-radius:10px;padding:12px 16px;margin:8px 0;border-left:5px solid #c8102e;white-space:pre-wrap}
.card.ev{border-left-color:#3b6ea5}.tag{font-size:12px;text-transform:uppercase;letter-spacing:1px;color:#6b675f}
.when,summary{color:#6b675f;font-size:14px}.empty{color:#6b675f}
</style></head><body><header><b>MIRIX Memory</b><span>%s</span>%s</header><main>
<form method="get" action="/"><input type="text" name="q" value="%s" placeholder="Search what I have seen…" autofocus>
<button>Search</button></form>%s</main></body></html>"""


def value(text: str, words: list[str], limit: int) -> str:
    """One stored field as HTML. A long one shows the part that matches the search and opens to its full text."""
    if len(text) <= limit:
        return html.escape(text)
    return f"{html.escape(excerpt(text, words, limit))}…{full_text(text)}"


def full_text(text: str) -> str:
    return f"<details><summary>Show all {len(text):,} characters</summary>{html.escape(text)}</details>"


def card(kind: str, when: str, lines: list[str], cls: str = "") -> str:
    body = "<br>".join(x for x in lines if x)
    return f'<div class="card {cls}"><span class="tag">{html.escape(kind)}</span> <span class="when">{html.escape(when)}</span><br>{body}</div>'


async def search(http: aiohttp.ClientSession, q: str, words: list[str]) -> tuple[list[dict[str, Any]], int]:
    """The best hits, and how many credentials were left out. One ranked list of passages; a server that does not know it
    is asked for the whole query and for each of its words."""
    ask = {"user_id": USER, "memory_type": "all", "include_core_memory": "true"}
    try:
        found = await call(http, "GET", "/memory/search", timeout=60, params={
            **ask, "query": q, "search_method": "ranked", "limit": "25", "whole": "true"}) or {}
    except Exception:  # noqa: BLE001 - the other search follows
        found = {}
    if found.get("ranked") is True:                    # MIRIX without the patch answers with an empty list and without this mark
        return [h for h in found["results"] if not is_secret(h)], found.get("hidden", 0)
    got = await asyncio.gather(*(call(http, "GET", "/memory/search", timeout=60, params={
        **ask, "query": a, "search_method": "bm25", "limit": "8"}) for a in dict.fromkeys([q, *words])), return_exceptions=True)
    good = [(g or {}).get("results") or [] for g in got if not isinstance(g, Exception)]
    if not good:
        raise got[0]
    return merge_hits(good), len({str(h.get("id")) for hits in good for h in hits if is_secret(h)})


async def panel(request: web.Request) -> web.Response:
    http: aiohttp.ClientSession = request.app["http"]
    q = (request.query.get("q") or "").strip()
    parts: list[str] = []
    try:
        await ensure(http)
        vault = (await call(http, "GET", "/memory/search", timeout=60, params={"user_id": USER, "query": "",
                 "memory_type": "knowledge_vault", "search_method": "bm25", "limit": "1000"}) or {}).get("results") or []

        def show(text: Any, words: list[str], limit: int = 2500) -> str:
            return value(blank_secrets(str(text or ""), vault), words, limit)

        if q:                                          # keyword search plus the profile: no model call, a few hundredths of a second
            words = search_terms(q)
            hits, hidden = await search(http, q, words)
            parts.append(f"<h2>Found for “{html.escape(q)}” ({len(hits)})</h2>")
            if hidden:
                parts.append(f'<p class="empty">{hidden} hidden: a password, key or other sensitive entry.</p>')
            opened = set()
            for h in hits:
                when = str(h.get("occurred_at") or h.get("timestamp") or "")[:16].replace("T", " ")
                lines = [show(h[k], words) for k in FIELDS if h.get(k)]
                if h.get("whole") and h["id"] not in opened:           # a passage: its record opens to the full text, once
                    opened.add(h["id"]); lines.append(full_text(blank_secrets(h["whole"], vault)))
                parts.append(card(str(h.get("memory_type", "memory")).replace("_", " "), when, lines))
            if not hits:
                parts.append('<p class="empty">Nothing in memory matches this.</p>')
        events = json.loads(BRIEF.read_text(encoding="utf-8")).get("events", []) if BRIEF.exists() else []
        if not BRIEF.exists() and ("brief" not in _tasks or _tasks["brief"].done()):   # first visit: fetch it in the background
            _tasks["brief"] = asyncio.create_task(refresh_brief(http))
        parts.append("<h2>Latest events</h2>")
        for e in events[:5]:
            parts.append(card("event", str(e.get("timestamp", ""))[:16].replace("T", " "), [show(e.get("summary"), []), show(e.get("details"), [], 500)], "ev"))
        if not events:
            parts.append('<p class="empty">No events yet.</p>')
    except Exception as exc:  # noqa: BLE001
        parts.append(f'<p class="empty">Memory is not reachable: {html.escape(str(exc)[:200])}</p>')
    watching = ("PAUSED" if state["paused"] else "daily cap reached, not watching" if state["capped"] else f"watching every {EVERY:g}s")
    status = (f"user {USER} · {now():%Y-%m-%d %H:%M} UTC · {watching} · kept {state['kept']} of {state['seen']} screenshots · "
              f"writes today {state['today']}{'/' + str(DAILY_MAX) if DAILY_MAX else ''} · waiting {len(list(SPOOL.glob('*.json')))}")
    toggle = (f'<form method="post" action="/pause"><input type="hidden" name="token" value="{TOKEN}"><input type="hidden" '
              f'name="on" value="{int(not state["paused"])}"><button>{"Resume" if state["paused"] else "Pause"}</button></form>')
    return web.Response(text=PAGE % (PANEL_TITLE, html.escape(status), toggle, html.escape(q, quote=True), "".join(parts)),
                        content_type="text/html")


async def pause(request: web.Request) -> web.Response:
    form = await request.post()
    if not hmac.compare_digest(str(form.get("token", "")).encode(), TOKEN.encode()):
        raise web.HTTPForbidden(text="This page is out of date. Reload the panel and try again.")
    state["paused"] = form.get("on") != "0"
    log("paused" if state["paused"] else "resumed")
    raise web.HTTPSeeOther("/")


async def status(_: web.Request) -> web.Response:
    return web.json_response({**{k: v for k, v in state.items() if k != "agent"}, "waiting": len(list(SPOOL.glob("*.json")))})


@web.middleware
async def local_only(request: web.Request, handler: Any) -> web.StreamResponse:
    """Another site can point its own domain at 127.0.0.1 or put the panel in a frame. Refuse both."""
    if re.sub(r":\d+$", "", request.host).lower() not in ("127.0.0.1", "localhost", "[::1]"):
        raise web.HTTPForbidden(text="The panel answers only on this computer.")
    response = await handler(request)
    response.headers["X-Frame-Options"] = "DENY"
    return response


def panel_app(http: aiohttp.ClientSession) -> web.Application:
    app = web.Application(middlewares=[local_only]); app["http"] = http
    app.add_routes([web.get("/", panel), web.get("/status", status), web.post("/pause", pause)])
    return app


async def main() -> None:
    if not KEY:
        raise SystemExit("set MIRIX_API_KEY (and MIRIX_URL, MIRIX_LLM_*)")
    stop = asyncio.Event()
    for s in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(s, stop.set)
    async with aiohttp.ClientSession() as http:
        runner = web.AppRunner(panel_app(http)); await runner.setup(); await web.TCPSite(runner, "127.0.0.1", PORT).start()
        send = asyncio.create_task(sender(http))
        log("start", user=USER, every=EVERY, gap=GAP, batch=BATCH, daily_max=DAILY_MAX, panel=f"http://127.0.0.1:{PORT}")
        await watcher(stop)
        for _ in range(600):                      # on exit, give queued batches up to 10 minutes to go out
            if not list(SPOOL.glob("*.json")):
                break
            await asyncio.sleep(1)
        send.cancel(); await runner.cleanup()
        log("stop", **{k: v for k, v in state.items() if k != "agent"})


if __name__ == "__main__":
    asyncio.run(main())
