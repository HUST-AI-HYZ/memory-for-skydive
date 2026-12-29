#!/usr/bin/env python3
"""Every saved version of a file. Runs as root inside the desktop container (/root/.desk/record/), needs nothing but Python, and
writes to its standard output, one JSON object per line, with the content of the file; take.py on the host keeps it.
Events: start (the file was there), saved, moved, deleted.   usage: saves.py <folder>[:flat] ...      flat: without the folders in it"""
import base64, ctypes, ctypes.util, hashlib, json, os, re, select, struct, sys, time

ROOTS = [a.removesuffix(":flat") for a in sys.argv[1:]]; FLAT = {a.removesuffix(":flat") for a in sys.argv[1:] if a.endswith(":flat")}; SKIP = re.compile(r"^\.|\.tmp$|\.part$|~$|^lu[0-9a-z]+\.tmp"); MOST = 64_000_000
CLOSE_WRITE, MOVED_FROM, MOVED_TO, CREATE, DELETE, ISDIR, IGNORED = 0x8, 0x40, 0x80, 0x100, 0x200, 0x40000000, 0x8000
libc = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6", use_errno=True); fd = libc.inotify_init1(0o2000000); folders: dict[int, str] = {}; have: dict[str, str] = {}


def say(event: str, path: str, real: float, **more):
    sys.stdout.write(json.dumps({"real": round(real, 3), "event": event, "path": path, **more}) + "\n"); sys.stdout.flush()


def keep(path: str, event: str, real: float):
    try:
        if not os.path.isfile(path) or os.path.islink(path) or os.path.getsize(path) > MOST:
            return
        data = open(path, "rb").read()
    except OSError:                                        # gone again
        return
    sha = hashlib.sha256(data).hexdigest()
    if have.get(path) != sha:
        have[path] = sha; say(event, path, real, sha256=sha, bytes=len(data), data=base64.b64encode(data).decode())


def follow(folder: str, event: str):
    for d, dirs, names in os.walk(folder):
        dirs[:] = [] if d in FLAT else [x for x in dirs if not x.startswith(".")]; w = libc.inotify_add_watch(fd, os.fsencode(d), CLOSE_WRITE | MOVED_FROM | MOVED_TO | CREATE | DELETE); folders[w] = d
        for n in names:
            if not SKIP.search(n):
                keep(os.path.join(d, n), event, time.time())


for r in ROOTS:
    if os.path.isdir(r):
        follow(r, "start")
say("watching", "", time.time()); waiting: dict[str, float] = {}; gone: dict[int, tuple[str, float]] = {}
while True:
    if select.select([fd], [], [], 0.1)[0]:
        buf = os.read(fd, 65536); at = 0
        while at < len(buf):
            w, mask, cookie, size = struct.unpack_from("iIII", buf, at); name = buf[at + 16 : at + 16 + size].rstrip(b"\0").decode("utf-8", "replace"); at += 16 + size; now = time.time()
            if mask & IGNORED:
                folders.pop(w, None); continue
            path = os.path.join(folders.get(w, "?"), name)
            if mask & ISDIR and folders.get(w) in FLAT:
                continue
            if mask & ISDIR:
                if mask & (CREATE | MOVED_TO) and not name.startswith("."):
                    follow(path, "saved")
                continue
            if SKIP.search(name):
                continue
            if mask & (CLOSE_WRITE | MOVED_TO):
                if cookie in gone and mask & MOVED_TO:
                    old, _ = gone.pop(cookie); have[path] = have.pop(old, ""); say("moved", old, now, to=path)
                waiting[path] = now                         # programs write in several steps: read it when it has been quiet for a moment
            elif mask & MOVED_FROM:
                gone[cookie] = (path, now)
            elif mask & DELETE and have.pop(path, None):
                say("deleted", path, now)
    now = time.time()
    for path, t in [x for x in waiting.items() if now - x[1] > 0.3]:
        del waiting[path]; keep(path, "saved", t)
    for c, (path, t) in [x for x in gone.items() if now - x[1][1] > 1]:       # moved out of what is watched, e.g. into the trash
        del gone[c]
        if have.pop(path, None):
            say("deleted", path, t)
