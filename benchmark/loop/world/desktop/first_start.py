#!/usr/bin/env python3
"""Opens the mail program and the browser once before the run (password, caches, first questions) and closes them again."""
import os, re, subprocess, time

env = {**os.environ, "DISPLAY": ":77"}; X = lambda *a: subprocess.run(["xdotool", *a], env=env, capture_output=True, text=True).stdout
windows = lambda: [(r.split()[0], r.split(None, 3)[3] if len(r.split(None, 3)) > 3 else "") for r in subprocess.run(["wmctrl", "-l"], env=env, capture_output=True, text=True).stdout.splitlines()]
USER = os.environ.get("DESK_USER", "edda"); start = lambda c: subprocess.Popen(["su", USER, "-s", "/bin/bash", "-c", f". /run/desk/session.sh; cd; nohup {c} >/dev/null 2>&1 &"])


def find(title: str, seconds: float) -> str | None:
    end = time.time() + seconds
    while time.time() < end:
        for w, t in windows():
            if re.search(title, t): return w
        time.sleep(0.3)
    return None


def close(title: str) -> None:
    for w, t in windows():
        if re.search(title, t): subprocess.run(["wmctrl", "-ic", w], env=env)
    end = time.time() + 15
    while time.time() < end and any(re.search(title, t) for _, t in windows()): time.sleep(0.3)


start("thunderbird"); main = find("Mozilla Thunderbird$", 60)
if w := find("(?i)password", 20): X("windowactivate", "--sync", w); time.sleep(1); X("type", "desk"); X("mousemove", "502", "465", "click", "1"); time.sleep(0.4); X("key", "Return")
time.sleep(6); subprocess.run(["wmctrl", "-ir", main or "", "-b", "add,maximized_vert,maximized_horz"], env=env); time.sleep(2)
X("mousemove", "760", "268", "mousedown", "1"); [(X("mousemove", "760", str(y)), time.sleep(0.1)) for y in (280, 300, 330, 360, 385)]; X("mouseup", "1"); time.sleep(1); close("Thunderbird$"); time.sleep(1)          # nine mails in the list instead of four
start("firefox-esr"); w = find("Mozilla Firefox$", 60); time.sleep(5); subprocess.run(["wmctrl", "-ir", w or "", "-b", "add,maximized_vert,maximized_horz"], env=env); time.sleep(2); close("Mozilla Firefox$")
X("mousemove", "760", "700"); time.sleep(1); T = f"/home/{USER}/thunderbird"; os.path.isdir(T) and not os.listdir(T) and os.rmdir(T); left = [t for _, t in windows() if t not in ("xfce4-panel", "Desktop")]; print("still open:", left) if left else None
