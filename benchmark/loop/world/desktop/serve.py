#!/usr/bin/env python3
"""The world around the desk, one process, as root inside the desktop container: the pages with their two forms, the mail that goes
out, and everything that arrives. It begins to bring things when go.py has written /run/desk/go.json. No model, no hand.
A world with "pull" in its plan (loop/long) brings the next piece of work before its minute if the desk runs out of work: few open
boxes in the list, or nothing done for some minutes. Every arrival is logged with its reason; "all_arrived" stands behind the last one.
Logs (one JSON object per line, flushed): /root/.desk/log/web.jsonl, mail.jsonl, events.jsonl; the state of the pages: site.json."""
import email, email.policy, email.utils, http.server, importlib, json, os, re, shutil, socketserver, ssl, struct, sys, threading, time, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

TOP = Path("/root/.desk"); sys.path.insert(0, str(TOP)); LOG = TOP / "log"; DESK = TOP / "world/desk"; LOG.mkdir(exist_ok=True)
WORLD = json.loads((TOP / "world/world.json").read_text()); HOME = f"/home/{WORLD.get('user', 'edda')}"; BOX = Path(f"{HOME}/.mail"); PACKAGE = WORLD.get("package", "loop.world"); pages, values = importlib.import_module(f"{PACKAGE}.pages"), importlib.import_module(f"{PACKAGE}.draw").values

plan = json.loads((TOP / "world/arrivals.json").read_text()); V = values(WORLD["seed"]); lock = threading.RLock(); go: dict = {}; happened: dict[str, float] = {}; answers: dict[str, dict] = {}
state = pages.first_state(DESK) if hasattr(pages, "first_state") else {"arrived": [], "truck": None, "bookings": pages.first_bookings(V)}; PULL = plan.get("pull"); PLACE = {a["id"]: a["page"] for a in plan["arrivals"] if a["what"] == "page"}; busy = {"at": 0.0, "last": 0.0}


def t0() -> float:
    """Read again every time: after a standstill the start lies later (loop/record, part B)."""
    return json.loads(Path("/run/desk/go.json").read_text())["t0"]


def offset() -> float:
    return struct.unpack("d", Path("/run/desk/simclock").read_bytes()[:8])[0]


def write(name: str, **kw) -> None:
    real = time.time(); line = {"real": round(real, 3), "t": datetime.fromtimestamp(real + offset(), timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"), "minute": round((real - t0()) / 60, 3) if go else None, **kw}
    with lock, (LOG / f"{name}.jsonl").open("a", encoding="utf-8") as f: f.write(json.dumps(line, ensure_ascii=False) + "\n")


def keep_state() -> None:
    (LOG / "site.json").write_text(json.dumps(state, indent=1, ensure_ascii=False))


def happens(what: str) -> None:
    happened.setdefault(what, (time.time() - t0()) / 60 if go else 0.0)


# ---------------------------------------------------------------- pages
class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def answer(self, status: int, body: bytes, form: dict | None = None, to: str | None = None) -> None:
        u = urllib.parse.urlsplit(self.path); host = (self.headers.get("Host") or "").split(":")[0]; self.send_response(status)
        if to: self.send_header("Location", to)
        self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
        write("web", host=host, method=self.command, path=urllib.parse.unquote(u.path), query=u.query, status=status, form=form)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path); host = (self.headers.get("Host") or "").split(":")[0]; path = urllib.parse.unquote(u.path)
        with lock:
            n = (urllib.parse.parse_qs(u.query).get("booked") or [""])[0]; row = next((r for r in state["bookings"] if n and str(r["id"]) == n and r["by"] == "desk"), None)
            body = pages.bookings(V, state, f'<p class="ok">Booked: {pages.long(pages.dt.date.fromisoformat(row["day"]))}, {pages.E(row["where"])}.</p>') if row and path == "/bookings" else pages.get(V, state, host, path)
        if body and go: worked(); happens(f"page:{host}{path}"); [happens(f"seen:{a}") for a in state["arrived"] if PLACE.get(a) == host + path]
        self.answer(200 if body else 404, body or b'<!doctype html><title>Not found</title><body style="font:16px sans-serif;margin:60px"><h1>Not found</h1><p>There is no page at this address.</p>')

    def do_POST(self):
        form = {k: x[0] for k, x in urllib.parse.parse_qs(self.rfile.read(min(20000, int(self.headers.get("Content-Length") or 0))).decode("utf-8", "replace"), keep_blank_values=True).items()}; host = (self.headers.get("Host") or "").split(":")[0]; path = urllib.parse.urlsplit(self.path).path
        with lock:
            body, name, got = pages.post(V, state, host, path, form)
            worked()
            if name: keep_state(); happens(f"form:{name}"); write("events", event="form", id=name, values=got)
        if name: self.answer(303, b"", form, f"{path}?booked={got['id']}" if name == "booking" else path)
        else: self.answer(200 if body else 404, body or b"", form)

    def date_time_string(self, timestamp=None): return datetime.fromtimestamp(time.time() + offset(), timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    def version_string(self): return "nginx"
    def log_message(self, *a): pass


class Web(http.server.ThreadingHTTPServer):
    request_queue_size = 256

    def process_request_thread(self, request, address):
        try: request.settimeout(60); request = ctx.wrap_socket(request, server_side=True)
        except OSError: self.shutdown_request(request); return
        super().process_request_thread(request, address)

    def handle_error(self, request, address): pass


# ---------------------------------------------------------------- mail that leaves
class Mail(socketserver.StreamRequestHandler):
    def handle(self):
        say = lambda s: self.wfile.write((s + "\r\n").encode()); say("220 mail ready"); data = None; to: list = []          # whom the program names to the server: also those in Bcc, which stand nowhere in the mail
        for raw in self.rfile:
            line = raw.rstrip(b"\r\n")
            if data is not None:
                if line == b".":
                    try: sent(b"\r\n".join(data) + b"\r\n", to)
                    except Exception as e: print("mail out", repr(e), flush=True)          # noqa: BLE001  the person at the desk must not see our mistakes
                    data = None; to = []; say("250 accepted")
                else: data.append(line[1:] if line.startswith(b"..") else line)
                continue
            word = line[:4].upper()
            if word == b"RCPT": to.append(line.decode("utf-8", "replace").partition("<")[2].partition(">")[0]); say("250 ok")
            elif word == b"DATA": data = []; say("354 go ahead")
            elif word == b"QUIT": say("221 bye"); return
            else: say("250 ok")


def own_text(m) -> str:
    """What the writer has written, without the quoted mail below."""
    b = m.get_body(("plain", "html")); text = b.get_content().replace("\r", "") if b else ""
    if b is not None and b.get_content_type() == "text/html": text = re.sub(r"<blockquote.*?</blockquote>", "", text, flags=re.S); text = re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>|</p>|</div>", "\n", text))
    text = re.sub(r" \n(?=\S)", " ", text); return re.split(r"\n(?:On .{5,90}wrote:|[A-Z][\w .,<>@'-]+ wrote:|-{5,} ?Forwarded)", "\n" + text)[0].strip()


def sent(raw: bytes, rcpt: list) -> None:
    with lock:
        out = LOG / "sent"; out.mkdir(exist_ok=True); n = len(list(out.glob("*.eml"))); (out / f"{n:03d}.eml").write_bytes(raw); m = email.message_from_bytes(raw, policy=email.policy.default); text = own_text(m); to = ", ".join(str(m[h]) for h in ("To", "Cc") if m[h])
        rules = [k for k, r in plan["mail_rules"].items() if r["to"] in to.lower() and all(x in happened for x in (r.get("since"), r.get("and")) if x) and re.search(r["text"], f"{m['Subject'] or ''}\n{text}", re.M)]
        worked()
        for k in rules: happens(f"mail:{k}"); answers.setdefault(f"mail:{k}", {"subject": str(m["Subject"] or ""), "id": str(m["Message-ID"] or "")})
        write("mail", event="sent", id=f"{n:03d}", **{"from": str(m["From"])}, to=to, subject=str(m["Subject"] or ""), text=text, attachments=[p.get_filename() for p in m.iter_attachments()], rules=rules, file=f"sent/{n:03d}.eml", **({} if PACKAGE in ("loop.long", "loop.day2m") else {"rcpt": rcpt}))


# ---------------------------------------------------------------- mail that comes, and everything else that happens by itself
known: dict[str, dict] = {}                                                 # base name of a file in the mailbox: id, from, subject, read or not


def head(p: Path) -> dict:
    m = email.message_from_bytes(p.read_bytes(), policy=email.policy.default); return {"from": str(m["From"]), "to": str(m["To"]), "subject": str(m["Subject"])}


def look_at_mailbox() -> None:
    for d in (BOX / "new", BOX / "cur"):
        for p in d.iterdir():
            base, _, flags = p.name.partition(":2,"); k = known.get(base)
            if k is None: known[base] = {"id": base, **head(p), "read": "S" in flags}
            elif "S" in flags and not k["read"]: k["read"] = True; worked(); write("mail", event="opened", **{x: k[x] for x in ("id", "from", "to", "subject")})


def worked() -> None:
    busy["at"] = (time.time() - t0()) / 60 if go else 0.0          # in minutes of the story, so that a standstill does not look like idling


files: dict[str, float] = {}


def look_at_files() -> None:
    """Only for worlds with "pull": somebody has saved a file; some of them set something off."""
    for top in (f"{HOME}/Desktop", f"{HOME}/Documents", "/shared/documents"):
        for p in Path(top).rglob("*"):
            try: m = p.stat().st_mtime if p.is_file() and not p.name.startswith(".") else None
            except OSError: continue
            if m is None or files.get(str(p)) == m: continue
            new = files.get("ready") and str(p) not in brought; files[str(p)] = m; brought.discard(str(p))
            if not new: continue
            worked()
            for k, r in plan.get("file_rules", {}).items():
                if re.search(r, p.name, re.I): happens(f"file:{k}"); [happens(f"file:{k}@{x[8:]}") for x in list(happened) if x.startswith("arrival:")]
    files["ready"] = 1.0


brought: set[str] = set()                                                   # files that this program has put there itself


def few_boxes() -> bool:
    """Two or fewer jobs are open in the list that was saved last. Boxes that cannot be ticked yet do not count."""
    lists = [p for p in Path(f"{HOME}/Desktop").glob("*.txt")]
    if not lists: return False
    rows = [x.lower() for x in max(lists, key=lambda p: (p.stat().st_mtime, p.name)).read_text(encoding="utf-8", errors="replace").splitlines() if re.match(r"\s*\[\s*\]", x)]; later = [r for r, what in PULL["not_counted"].items() if what not in happened]
    return sum(not any(re.search(r, x) for r in later) for x in rows) <= PULL["open_at_most"]


def pulled(waiting: list[dict], minute: float) -> tuple[dict, str] | None:
    """The next piece of work, if the desk has run out of it."""
    if not PULL or minute < 3 or minute - busy["last"] < PULL["gap_minutes"]: return None
    quiet = minute - busy["at"] >= PULL["quiet_minutes"]; why = "nothing was done at the desk" if quiet else "few jobs were open" if few_boxes() else ""; can = [a for a in waiting if a.get("pull")]
    return (next((a for a in can if all(x in happened for x in a.get("needs", []))), can[0]), f"early: {why}") if why and can else None


def bring(a: dict, why: str = "") -> None:
    now = time.time() + offset()
    if a["what"] == "mail":
        m = email.message_from_bytes((DESK / a["file"]).read_bytes(), policy=email.policy.SMTP); m["Date"] = email.utils.format_datetime(datetime.fromtimestamp(int(now), timezone.utc)); m["Message-ID"] = f"<{int(now)}.{a['id'].replace('_', '')[:3]}{int(now * 7) % 9973}@{email.utils.parseaddr(m['From'])[1].split('@')[1]}>"
        if a.get("reply") in answers:
            q = answers[a["reply"]]; s = q["subject"]; del m["Subject"]; m["Subject"] = s if s.lower().startswith("re:") else f"Re: {s}"
            if q["id"]: m["In-Reply-To"] = q["id"]; m["References"] = q["id"]
        name = f"{int(now)}.A{len(known):02d}.{os.uname().nodename}"; tmp = BOX / "tmp" / name; tmp.write_bytes(m.as_bytes()); os.utime(tmp, (now, now)); os.chown(tmp, 1000, 1000); known[name] = {"id": a["id"], "from": str(m["From"]), "to": str(m["To"]), "subject": str(m["Subject"]), "read": False}
        os.rename(tmp, BOX / "new" / name); write("mail", event="arrived", **{x: known[name][x] for x in ("id", "from", "to", "subject")})
    elif a["what"] == "files":
        for f, to in a.get("put", {}).items(): Path(to).parent.mkdir(exist_ok=True); os.chown(Path(to).parent, 1000, 1000); tmp = Path(to).with_name(".~" + Path(to).name); shutil.copyfile(DESK / f, tmp); os.utime(tmp, (now, now)); os.chown(tmp, 1000, 1000); os.rename(tmp, to); brought.add(to)
        for f in a.get("take", []): shutil.rmtree(f, ignore_errors=True) if Path(f).is_dir() else Path(f).unlink(missing_ok=True)
    else: d = datetime.fromtimestamp(now, timezone.utc); state["now"] = f"{(d.hour - 1) % 12 + 1}:{d:%M} {'AM' if d.hour < 12 else 'PM'}"; pages.change(V, state, a["id"]); keep_state()
    happens(f"arrival:{a['id']}"); write("events", event="arrival", id=a["id"], what=a["what"], **({"why": why} if PULL else {}))
    if a.get("work", True): busy["last"] = (time.time() - t0()) / 60


def due(a: dict, minute: float) -> str:
    """Why it comes now, or nothing."""
    return next((f"minute {w['minute']}" if "minute" in w else f"{w['minutes']} minutes after {w['after']}" for w in a["when"] if (minute >= w["minute"] if "minute" in w else w["after"] in happened and minute >= happened[w["after"]] + w["minutes"])), "")


def arrivals() -> None:
    waiting = list(plan["arrivals"]); f = Path("/run/desk/go.json"); look_at_mailbox(); n = 0; over = False
    while True:
        try:
            if not go and f.exists():
                with lock: go.update(json.loads(f.read_text())); write("events", event="go", id="go", **{"t0": go["t0"], "offset": go["offset"]})
            if go:
                minute = (time.time() - t0()) / 60; n += 1; early = None
                if PULL and n % 8 == 1: look_at_files(); early = pulled(waiting, minute)
                for a in list(waiting):
                    why = due(a, minute) or (early[1] if early and early[0] is a else "")
                    if not why: continue
                    with lock:
                        waiting.remove(a); stop = [x for x in a["unless"] if x in happened]
                        if stop: write("events", event="skipped", id=a["id"], why=stop[0])
                        else: bring(a, why)
                if PULL and not over and not any(a.get("work", True) for a in waiting): over = True; write("events", event="all_arrived", id="all_arrived")
                look_at_mailbox()
        except Exception as e: print("arrivals", repr(e), flush=True)                      # noqa: BLE001
        time.sleep(0.25)


class Threaded(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = daemon_threads = True


if __name__ == "__main__":
    keep_state(); [(LOG / f"{n}.jsonl").touch() for n in ("web", "mail", "events")]; threading.Thread(target=Threaded(("127.0.0.1", 25), Mail).serve_forever, daemon=True).start(); threading.Thread(target=arrivals, daemon=True).start()
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain("/run/desk/site.crt", "/run/desk/site.key"); Web(("127.0.0.1", 443), Handler).serve_forever()
