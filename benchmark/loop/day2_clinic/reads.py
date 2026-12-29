#!/usr/bin/env python3
"""Writes /root/.desk/log/reads.jsonl: each mail that the mail program has shown and each file that stood in the title of a window, once, with
its minute, from go.py on. One look every half second. As root inside the desktop container, started by extra.sh."""
import json, os, re, subprocess, time
from pathlib import Path

GO, SEEN, LOG = Path("/run/desk/go.json"), Path("/run/desk/seen/mails"), Path("/root/.desk/log/reads.jsonl"); NAME = re.compile(r"[\w .()-]*[\w)]\.(?:ods|odt|odp|txt|png|jpe?g|pdf|csv|xlsx|docx)\b", re.I)
env = {**os.environ, "DISPLAY": ":77"}; LOG.touch()
while not GO.exists(): time.sleep(0.5)
t0 = json.loads(GO.read_text())["t0"]; done: set = set(); start = SEEN.stat().st_size if SEEN.exists() else 0


def once(kind: str, key: str, **more) -> None:
    if (kind, key) in done: return
    done.add((kind, key)); now = time.time()
    with LOG.open("a", encoding="utf-8") as f: f.write(json.dumps({"real": round(now, 3), "minute": round((now - t0) / 60, 3), "what": kind, "id": key, **more}, ensure_ascii=False) + "\n")


while True:
    try:
        if SEEN.exists():
            for line in SEEN.read_bytes()[start:].decode("utf-8", "replace").splitlines():
                if line.endswith("}"): m = json.loads(line); once("mail", m["message"], folder=m["folder"], subject=m["subject"])
        for row in subprocess.run(["wmctrl", "-l"], env=env, capture_output=True, text=True).stdout.splitlines():
            title = row.split(None, 3)[3] if len(row.split(None, 3)) > 3 else ""
            if n := NAME.search(title): once("file", n[0].strip(), title=title)
    except Exception as e: print(repr(e), flush=True)          # noqa: BLE001
    time.sleep(0.5)
