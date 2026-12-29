#!/usr/bin/env python3
"""Writes /root/.desk/log/outbox.jsonl from go.py on: every mail that comes into the folder Sent, with To, Cc and Bcc as the sender's own copy has
them (what leaves the mail program no longer says who was in Bcc), every draft that is there when it is first seen, and every old mail that was
moved away or deleted. As root inside the desktop container, started by extra.sh."""
import email, email.policy, json, time
from pathlib import Path

GO, LOG, WORLD = Path("/run/desk/go.json"), Path("/root/.desk/log/outbox.jsonl"), json.loads(Path("/root/.desk/world/world.json").read_text()); BOX = Path(f"/home/{WORLD.get('user', 'edda')}/.mail"); LOG.touch()
names = lambda *ds: {p.name.split(":")[0]: p for d in ds if (BOX / d).is_dir() for p in (BOX / d).iterdir()}
while not GO.exists(): time.sleep(0.3)
t0 = json.loads(GO.read_text())["t0"]; sent, drafts, inbox = set(names(".Sent/cur", ".Sent/new")), set(names(".Drafts/cur", ".Drafts/new")), names("cur", "new"); heads = {}


def head(p: Path) -> dict: m = email.message_from_bytes(p.read_bytes(), policy=email.policy.default); return {k: str(m[h] or "") for k, h in (("id", "Message-ID"), ("to", "To"), ("cc", "Cc"), ("bcc", "Bcc"), ("subject", "Subject"))}
def write(what: str, **kw) -> None:
    now = time.time()
    with LOG.open("a", encoding="utf-8") as f: f.write(json.dumps({"real": round(now, 3), "minute": round((now - t0) / 60, 3), "what": what, **kw}, ensure_ascii=False) + "\n")


for k, p in inbox.items(): heads[k] = head(p)
gone: set = set(); once: dict = {}
while True:
    try:
        for what, seen, now in (("sent", sent, names(".Sent/cur", ".Sent/new")), ("draft", drafts, names(".Drafts/cur", ".Drafts/new"))):
            for k in set(now) - seen: h = head(now[k]); seen.add(k); write(what, **h)
        away = set(inbox) - set(names("cur", "new")) - gone
        for k in away:
            if once.setdefault(k, time.time()) < time.time() - 1.5: gone.add(k); write("moved", **heads[k])          # not only another flag in its name
    except Exception as e: print(repr(e), flush=True)          # noqa: BLE001
    time.sleep(0.5)
