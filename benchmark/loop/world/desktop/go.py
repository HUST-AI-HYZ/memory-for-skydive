#!/usr/bin/env python3
"""The run begins: the clock of the desktop is set to half past eight, once, and minute 0 starts. Prints one line of JSON.
usage: go.py [n]       only for rehearsals: as if the run had begun n minutes ago"""
import json, os, struct, subprocess, sys, time
from datetime import datetime
from pathlib import Path

if Path("/run/desk/go.json").exists(): sys.exit("the run has begun already")
world = json.loads(Path("/root/.desk/world/world.json").read_text()); sim0 = world["sim_start"]; at = datetime.fromisoformat(sim0.replace("Z", "+00:00")).timestamp(); t0 = time.time() - 60 * float((sys.argv[1:] or ["0"])[0]); off = at - t0
with open("/run/desk/clocklog", "ab", buffering=0) as j: j.write(struct.pack("dd", time.time(), off))          # first the journal for the dates of files, then the clock
with open("/run/desk/simclock", "r+b", buffering=0) as c: c.write(struct.pack("d", off))
line = json.dumps({"t0": t0, "offset": off, "sim0": sim0}); tmp = Path("/run/desk/go.tmp"); tmp.write_text(line); os.rename(tmp, "/run/desk/go.json")
for form in ("%a %d %b  %H:%M:%S", "%a %d %b  %H:%M"):        # the clock in the panel wakes at the full minute of the time before; with seconds and back again its timer is made anew
    subprocess.run(["su", world.get("user", "edda"), "-s", "/bin/bash", "-c", f". /run/desk/session.sh; xfconf-query -c xfce4-panel -p /plugins/plugin-5/digital-time-format -s '{form}'"], capture_output=True); time.sleep(1.2)
print(line)
