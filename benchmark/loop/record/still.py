#!/usr/bin/env python3
"""Lets the desktop stand still and go on, clock included. Runs as root inside the desktop container (docker exec -i), needs nothing but Python.

It stops every process of the container but itself, its own parents, process 1 and the watcher of files (SIGSTOP), prints {"stopped": real time}, and waits for a line on
its standard input. Then it puts the clock back by the time that has passed, first in the journal for the dates of files, then the clock itself, then the beginning of
the run in go.json, and lets everything go on (SIGCONT). For the programs no time has passed; t0 + offset stays what it was. Prints {"going": real time, "seconds", "t0", "offset"}.
If its input is closed without a word, it lets everything go on as well: a desktop that stands still for ever helps nobody."""
import json, os, signal, struct, sys, time
from pathlib import Path

GO = Path("/run/desk/go.json"); CLOCK = "/run/desk/simclock"; JOURNAL = "/run/desk/clocklog"


def about(pid: int) -> tuple[int, str, str]:
    """Parent, state and command line."""
    text = Path(f"/proc/{pid}/stat").read_text(); rest = text[text.rindex(")") + 2 :].split(); return int(rest[1]), rest[0], Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")


def others() -> list[int]:
    keep = {1}; pid = os.getpid()
    while pid > 1:
        keep.add(pid); pid = about(pid)[0]
    out = []
    for p in map(int, filter(str.isdigit, os.listdir("/proc"))):
        try:
            _, state, line = about(p)
        except (OSError, ValueError):                    # gone in the meantime
            continue
        if p not in keep and state not in "Z" and "/record/saves.py" not in line:
            out.append(p)
    return out


def send(pids: list[int], s: int) -> None:
    for p in pids:
        try:
            os.kill(p, s)
        except ProcessLookupError:
            pass


t = time.time(); still: list[int] = []
while more := [p for p in others() if p not in still]:   # a program that was being started may come up while the others are stopped
    send(more, signal.SIGSTOP); still += more; time.sleep(0.02)
print(json.dumps({"stopped": round(t, 3), "processes": len(still)}), flush=True); sys.stdin.readline()
go = json.loads(GO.read_text()); now = time.time(); gone = now - t; go["t0"] += gone; go["offset"] -= gone
with open(JOURNAL, "ab", buffering=0) as j: j.write(struct.pack("dd", now, go["offset"]))
with open(CLOCK, "r+b", buffering=0) as c: c.write(struct.pack("d", go["offset"]))
tmp = GO.with_name("go.new"); tmp.write_text(json.dumps(go)); os.rename(tmp, GO); send(still, signal.SIGCONT)
print(json.dumps({"going": round(now, 3), "seconds": round(gone, 3), "t0": go["t0"], "offset": go["offset"]}), flush=True)
