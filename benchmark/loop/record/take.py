#!/usr/bin/env python3
"""One run, from an empty desktop to the finished folder runs/<take>/. See JOBS.md for prerequisites.

  python -m loop.record.take <take> --world runs/worlds/<N> [--minutes 90] [--model gpt-6.1-sol] [--limit 9]
  python -m loop.record.take <take> --world runs/worlds/<N> --stand-in desk [--faults] ...      costs nothing

  python -m loop.record.take <run> --world runs/worlds/<N> --job-text job.txt [--memory memory.txt] [--minutes 12] [--limit 1.5]      a short run

Many short runs side by side: loop/record/many.py.

A short run (--job-text) is one job on one desktop: the agent is told the text of that file instead of the sentence about the list. With --memory the content of that file stands in front of it in the same
message, unchanged, then a blank line, then the job. Nobody looks into a list and no work arrives that has to be waited for: the run ends when the agent says that it is done, or when the time is over. Only when opensky itself pauses after 20 looks at the
screen ("Paused. Ask to continue.") it gets the same message again in a new thread, with the sentence that opensky's own button "Carry on" puts in front of a request (CARRY_ON), and after an error of opensky with its message behind the job. --one-thread: nothing of this ends the thread, so the agent
keeps in mind what it has done; that is not how opensky comes. told/ has what it was told.

What it starts: the billing proxy (with the key of the gateway from BENCH_UPSTREAM_KEY, or
with the stand-in and no key), a door from the agent's socket to the proxy, the desktop (loop/world/desktop), and two containers that share the display
with it: the recorder and the agent. When all are ready the clock of the desktop is set and the work begins. The run ends when the
agent says so, after --minutes, or when it stalls; then the end state is copied out, everything is put into one layout, checked
(loop/record/check.py) and taken down.

The word in run.json, "end", and what it means ("why" says more):
  stopped          the agent said that it is done
  90 minutes       the time was over (the number is that of --minutes)
  stalled          no screen for five minutes that was not there before
  nothing written  only with --idle, for trials: nothing at all written in the first minutes
  same answer      only with --idle, for trials: the agent gave the same answer in words three times running
  gateway          no answer from the gateway for half an hour in a row, or it refused the calls
  spending limit   the billing proxy refused a call because of --limit
  disk             less than 8 GB free, or the take has more than 3 GB; with less than 15 GB free it does not begin
  broken           one of our own programs broke off (agent, recorder, proxy, door, watcher of files)
  by hand          somebody stopped the take
Only the first two are a whole run. In every case the folder is finished and checked in the same way.

A stall: for five minutes no screen that was not there before; going back and forth between the same windows is a stall, too (rule in
screen.py). Time in which the agent waits for the gateway (a call that
takes longer than a minute, or calls that fail one after another) does not count, because that is not the agent's fault."""
import argparse, base64, fcntl, hashlib, http.client, json, os, re, secrets, shutil, signal, socket, subprocess, sys, threading, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

RUNS = Path(os.environ.get("BENCH_RUNS", Path(__file__).resolve().parents[2] / "runs")).resolve()
ROOT = Path(__file__).resolve().parents[2]; HERE = ROOT / "loop/record"; AGENT = ROOT / "loop/agent"; DESK = ROOT
KEY = os.environ.pop("BENCH_UPSTREAM_KEY", os.environ.pop("OPENAI_API_KEY", "")); UPSTREAM = os.environ.get("LOOP_UPSTREAM", os.environ.get("BENCH_UPSTREAM", os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")))
WHOLE, OTHER = ("stopped", "{} minutes"), ("stalled", "gateway", "spending limit", "disk", "broken", "by hand")      # bench/gate.py knows the same words
TRIAL = ("nothing written", "same answer")                  # failed; only with --idle, not in a take for the gate
REPLY = "I am not at the desk. Decide yourself, note it in the list, and go on."
AGENT_IMAGE, AGENT_NAME = os.environ.get("LOOP_AGENT_IMAGE", "loop1223-opensky:dev"), "opensky 0.9.11 (74d5ffc) through Codex 0.178.0, without its window"
CARRY_ON = "Carry on with this request. Part of it may already be done, so look at the screen first: "      # app/main.js of opensky, the button "Carry on"
REPLY_SHORT = "I am not at the desk. Decide yourself and go on."
CARRY = int(os.environ.get("LOOP_CARRY_ON", 0))                # long jobs only: how often "Carry on" is pressed after the agent has said that it is done
PORTS = range(*map(int, os.environ.get("LOOP_PORTS", "18740-18761").split("-"))); STALL, SLOW, AWAY, FREE, MOST = (float(os.environ.get(f"LOOP_{n}", x)) for n, x in (("STALL", 300), ("SLOW", 60), ("AWAY", 1800), ("FREE", 8e9), ("MOST", 3e9))); BEGIN = 15e9
WAIT = float(os.environ.get("LOOP_WAIT", 150))               # long run: so long nobody asks an agent again that is finished with what there is
HOLD, AFRESH, LONGEST = (float(os.environ.get(f"LOOP_{n}", x)) for n, x in (("HOLD", 180), ("AFRESH", 420), ("LONGEST", 8 * 3600)))      # seconds without an answer until the take stands still, from then until it may do so again, and how long it stands at most; other values only to try it
WATCHED = ("{}/Documents", "{}/Desktop", "{}/Downloads", "{}/Pictures", "/shared/documents", "{}:flat")      # {}: the home of the person; flat: only the files in it, not its folders


def sh(*cmd, check: bool = True, timeout: float = 120, **kw) -> str:
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, timeout=timeout, **kw)
    if check and r.returncode:
        raise RuntimeError(f"{' '.join(map(str, cmd))[:200]}: {(r.stderr or r.stdout)[-800:]}")
    return r.stdout.strip()


def counts_as(end: str, long: bool, minute: float, come: int, planned: int) -> tuple[str, str]:
    """Is a take whole, and why? For a long run settled before recording: one that the money, the gateway or the disk ended is whole, with its ending named
    everywhere, if at least 120 minutes of the day have passed and at least two thirds of the arrivals have come."""
    if end in TRIAL:
        return "failed", end
    if end == "stalled":
        return "stalled", end
    if end not in OTHER:
        return "whole", end
    if long and end in ("spending limit", "gateway", "disk"):
        enough = minute >= 120 and planned > 0 and come * 3 >= planned * 2; return ("whole" if enough else "disturbed"), f"{end} at minute {minute:.0f}, {come} of {planned} arrivals had come"
    return "disturbed", end


def how_it_ended(result: dict) -> tuple[str, str]:
    """The ending that follows from the last words of the agent's program."""
    said = result.get("said") or ""
    return ("stopped" if result.get("status") == "done" else "same answer" if result.get("status") == "same answer" else "spending limit" if "HTTP 402" in said else "gateway" if "HTTP 4" in said or "HTTP 5" in said else "broken"), said


IDLE = {"wait", "move", "inspect", "say", "done", "note", "task", "label", "box", "line"}      # actions that change neither a window nor a file


def rows(path: Path) -> list[dict]:
    """The lines of a log that somebody may just be writing to: a line that is not whole yet is left out."""
    out = []
    for x in path.read_text(errors="replace").splitlines() if path.exists() else []:
        try:
            out.append(json.loads(x))
        except ValueError:
            pass
    return out


def changing(steps: list[dict]) -> int:
    """How many actions so far could have changed something."""
    return sum((s.get("action") or {}).get("type", "wait") not in IDLE for s in steps)


def at_its_word(ends: list[tuple[str, int]]) -> bool:
    """Is the agent finished although boxes in the list are open? If it has ended its task with "done" three times in a row and there was not one action in between that could change something.
    ends: for each time that it ended its task by itself the kind of the end and the number of changing actions until then. "done" is only the kind (an answer in words, not a fault): it may say "not finished", but then it does something."""
    last = ends[-3:]; return len(last) == 3 and all(kind == "done" for kind, _ in last) and len({n for _, n in last}) == 1


def open_boxes(text: str) -> int:
    """Boxes without a tick under "To do". The forms above it do not count: some never come back."""
    _, found, todo = text.partition("To do"); return len(re.findall(r"^\s*\[ ?\]", todo if found else text, re.M))


def jobs_in(text: str) -> set[str]:
    """The jobs of a list by the words behind their boxes, ticked or not."""
    return {" ".join(x.lower().split())[:60] for x in re.findall(r"^\s*\[[^\]\n]{0,3}\]\s*(\S.*)$", text.partition("To do")[2], re.M)}


def newest_list(take: Path, until: float = 1e9) -> str | None:
    """The list of the desktop as it was saved last; None if it was never saved. The agent may give it another name and put it into another folder: the list is every text file that has at
    least half of the jobs that were printed in it at the beginning. "Last" by the order in which the watcher of files saw it, not by the time of the file: the list of the beginning is dated
    in the story (January 2027), and a file that is saved during a take gets the real time of the machine, which is earlier."""
    read = lambda r: (take / r["file"]).read_text(errors="replace"); plain = lambda r: r.get("file") and Path(r["path"]).suffix.lower() in ("", ".txt", ".md", ".text"); text = None
    first = next((t for r in rows(take / "files/other.jsonl") if r.get("event") == "start" and "/Desktop/" in r["path"] and plain(r) and "To do" in (t := read(r))), ""); printed = jobs_in(first)
    for r in rows(take / "files/index.jsonl"):
        if r.get("event", "saved") == "saved" and plain(r) and (r.get("minute") or 0) <= until:
            t = read(r)
            if len(jobs_in(t) & printed) * 2 >= len(printed) if printed else "/Desktop/" in r["path"] and "To do" in t:
                text = t
    return text


def free_port(taken: set) -> int:
    for p in PORTS:
        with socket.socket() as s:
            if p not in taken and s.connect_ex(("127.0.0.1", p)):
                taken.add(p); return p
    raise RuntimeError(f"no free port between {PORTS.start} and {PORTS.stop - 1}")


class WorldDesk:
    """The desktop of loop/world."""

    def __init__(self, name: str, world: Path):
        self.name = name; self.world = world; self.volume = f"{name}-x11"

    def up(self) -> str:
        return sh("bash", DESK / "loop/world/desktop/up.sh", self.name, self.world, cwd=DESK, timeout=600)

    def go(self) -> dict:
        return json.loads(sh("docker", "exec", self.name, "python3", "/root/.desk/go.py").splitlines()[-1])

    def end(self, to: Path) -> str:
        return sh("bash", DESK / "loop/world/desktop/end_state.sh", self.name, to, cwd=DESK, timeout=600)

    def instruction(self) -> str:
        return json.loads((self.world / "world.json").read_text())["instruction"]


class Take:
    def __init__(self, a):
        self.a = a; self.dir = RUNS / a.take; self.box = f"loop1223-{a.take}"; self.jobs: dict[str, subprocess.Popen] = {}; self.boxes: list[str] = []; self.clock: dict = {}; self.taken: set = set(); self.lock = threading.Lock()
        self.short = bool(a.job_text); self.job, self.memory = (Path(f).read_bytes().decode() if f else "" for f in (a.job_text, a.memory)); self.job = self.job.strip()
        if self.short and not self.job or a.memory and not self.memory.strip():
            raise SystemExit("the file with the job or the memory is empty")
        if self.dir.exists():
            raise SystemExit(f"{self.dir} exists, choose another name")
        if shutil.disk_usage(RUNS).free < BEGIN:
            raise SystemExit(f"less than {BEGIN / 1e9:.0f} GB free on {RUNS}, the take does not begin")
        for d in ("agent", "in", "door", "files", "log"):
            (self.dir / d).mkdir(parents=True)
        self.home = "/home/" + (json.loads((Path(a.world) / "world.json").read_text()).get("user", "edda") if a.world else "edda"); self.desk = WorldDesk(self.box, Path(a.world or ".").resolve()); self.mine = (self.dir / "log/take.jsonl").open("a"); self.load = (self.dir / "log/load.jsonl").open("a"); self.waited = 0.0; self.saves = 0; self.saved = False; self.ended = 0.0; self.still: subprocess.Popen | None = None; self.paused = False; self.ends: list[tuple[str, int]] = []; self.asks = ""; world = Path(a.world or ".") / "world.json"; self.long = bool(not self.short and world.exists() and json.loads(world.read_text()).get("long"))

    # ---------------------------------------------------------------- small things
    def stamp(self, real: float | None = None) -> dict:
        real = time.time() if real is None else real
        if not self.clock:
            return {"real": round(real, 3)}
        return {"real": round(real, 3), "t": datetime.fromtimestamp(real + self.clock["offset"], timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"), "minute": round((real - self.clock["t0"]) / 60, 3)}

    def note(self, event: str, **more):
        with self.lock:
            self.mine.write(json.dumps({**self.stamp(), "event": event, **more}, ensure_ascii=False) + "\n"); self.mine.flush()
        print(f"{datetime.now():%H:%M:%S} {event} {more or ''}", flush=True)

    def start(self, name: str, *cmd, env: dict | None = None) -> subprocess.Popen:
        p = subprocess.Popen([str(c) for c in cmd], cwd=ROOT, env={**os.environ, **(env or {})}, stdin=subprocess.DEVNULL, stdout=(self.dir / f"log/{name}.log").open("a"), stderr=subprocess.STDOUT, start_new_session=True); self.jobs[name] = p; return p

    def container(self, name: str, image: str, *more, env: dict | None = None, args=(), cpus: str = "2") -> str:
        full = f"{self.box}-{name}"; keys = [x for k in (env or {}) for x in ("-e", k)]      # only the names: the values do not appear in a command line
        sh("docker", "run", "-d", "--name", full, "--network", "none", "--cpus", cpus, "--memory", "3g", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "DISPLAY=:77", "-e", "HOME=/tmp", *keys, "-v", f"{self.desk.volume}:/tmp/.X11-unix", *more, image, *args, env={**os.environ, **(env or {})})
        self.boxes.append(full); return full

    @staticmethod
    def wait_for(test, seconds: float, what: str):
        end = time.time() + seconds
        while not test():
            if time.time() > end:
                raise RuntimeError(f"{what} did not come within {seconds:.0f} s")
            time.sleep(0.1)

    # ---------------------------------------------------------------- the beginning
    def begin(self):
        a = self.a; py = sys.executable; secret = secrets.token_hex(16); turn = (RUNS / ".ports.lock").open("w"); fcntl.flock(turn, fcntl.LOCK_EX)      # two takes started at once must not pick the same port
        port = free_port(self.taken); env = {"BENCH_SECRET": secret, "BENCH_LIMIT_USD": str(a.limit), "BENCH_LEDGER": str(self.dir / "ledger.jsonl"), "BENCH_CALLS": str(self.dir / "calls"), "BENCH_LISTEN": f"127.0.0.1:{port}", "BENCH_UPSTREAM": UPSTREAM}
        if a.stand_in:
            other = free_port(self.taken); env.update(BENCH_UPSTREAM=f"http://127.0.0.1:{other}/v1", BENCH_UPSTREAM_KEY="stand-in-has-no-key")
            self.start("stand-in", py, AGENT / "standin.py", "--listen", f"127.0.0.1:{other}", "--script", a.stand_in, "--seconds", a.seconds, "--minutes", a.done_after, "--every", a.fault_every, "--log", self.dir / "log/stand-in.jsonl", *(["--faults"] if a.faults else []))
        else:
            env["BENCH_UPSTREAM_KEY"] = KEY
        self.start("proxy", py, "-m", "bench.proxy", env=env); del env
        self.wait_for(lambda: "proxy ready" in (self.dir / "log/proxy.log").read_text(), 30, "the proxy"); turn.close(); door = [py, "-m", "loop.agent.door", self.dir / "door/proxy.sock", port]; door += ["--memory-port", a.memory_port] if a.memory_port else []; self.start("door", *door); self.wait_for((self.dir / "door/proxy.sock").exists, 10, "the door")
        self.note("desktop", said=self.desk.up().splitlines()[-1:]); self.boxes.append(self.box)
        task = self.job or self.desk.instruction(); instructions = (AGENT / a.instructions).read_text().strip().replace("\n", " "); front = f"{self.memory}\n\n" if self.memory else ""; told = f"{front}{task} {instructions}"
        (self.dir / "in/job.json").write_text(json.dumps({"take": a.take, "task": told, "model": a.model, "trial": a.idle > 0, "minutes": a.minutes, "reply": REPLY_SHORT if self.short else REPLY, "home": self.home, **({"live_search": True} if a.memory_port else {}), **({"again": f"{front}{CARRY_ON}{task} {instructions}", "one_thread": a.one_thread} if self.short else {})}, indent=1))
        if self.short:
            (self.dir / "told").mkdir(); [(self.dir / "told" / f"{n}.txt").write_bytes(x.encode()) for n, x in (("job", self.job), ("memory", self.memory), ("message", told)) if x]
        if not a.no_screen:
            self.container("screen", "loop1223-recorder:dev", "-v", f"{self.dir}:/out", "-v", f"{HERE / 'screen.py'}:/screen.py:ro", args=("python3", "-u", "/screen.py", "--every", str(a.every)))
        self.container("agent", AGENT_IMAGE, "-v", f"{self.dir / 'in'}:/in:ro", "-v", f"{self.dir / 'agent'}:/out", "-v", f"{self.dir / 'door'}:/door", env={"LOOP_TOKEN": f"bench-{secret}-agent-r1"}, args=("sh", "-c", "n=0; until node run_agent.js; do n=$((n+1)); [ $n -ge 10 ] && exit 1; sleep 2; done"))      # if the program itself dies, it begins again in the same take
        self.probe = f"bench-{secret}-probe-r1"; self.port = port; del secret
        sh("docker", "exec", self.box, "mkdir", "-p", "/root/.desk/record"); [sh("docker", "cp", HERE / f, f"{self.box}:/root/.desk/record/{f}") for f in ("saves.py", "still.py")]; watcher = subprocess.Popen(["docker", "exec", self.box, "python3", "-u", "-B", "/root/.desk/record/saves.py", *(w.format(self.home) for w in WATCHED)], stdout=subprocess.PIPE, stderr=(self.dir / "log/saves.log").open("a"), start_new_session=True); self.jobs["saves"] = watcher
        self.watching = threading.Event(); threading.Thread(target=self.keep_saves, args=(watcher,), daemon=True).start()
        self.wait_for((self.dir / "agent/ready").exists, 60, "the agent"); self.wait_for(self.watching.is_set, 60, "the watcher of files")
        if not a.no_screen:
            self.wait_for((self.dir / "screen-ready").exists, 60, "the recorder")
        self.clock = self.desk.go(); text = json.dumps(self.clock)
        for f in (self.dir / "clock.json", self.dir / "agent/clock.json"):
            tmp = f.with_suffix(".tmp"); tmp.write_text(text); tmp.replace(f)
        self.run = {"take": a.take, "task": task, "instructions": instructions, "instructions_file": a.instructions, "model": a.model, "effort": "low, set by opensky itself", "stand_in": a.stand_in or None, "minutes": a.minutes, "world": Path(a.world).name, "commit": sh("git", "rev-parse", "HEAD", cwd=ROOT), "agent": {"name": AGENT_NAME, "commit": sh("docker", "inspect", "-f", '{{index .Config.Labels "agent.commit"}}', AGENT_IMAGE), "patches": sh("docker", "inspect", "-f", '{{index .Config.Labels "patches"}}', AGENT_IMAGE)},
                    "images": {n: sh("docker", "inspect", "-f", "{{.Image}}", b) for n, b in (("desktop", self.box), ("agent", f"{self.box}-agent"))}, "clock": self.clock, "from": self.stamp(self.clock["t0"])["t"], "desktop_clock_at_start": self.desktop_clock()}
        if self.short:
            self.run.update(short=True, memory={"file": str(Path(a.memory).resolve()), "sha256": hashlib.sha256(self.memory.encode()).hexdigest(), "letters": len(self.memory)} if self.memory else None, limit_usd=a.limit, one_thread=a.one_thread, **({"desk_tree": str(DESK), "desk_commit": sh("git", "describe", "--always", "--dirty=+", cwd=DESK)} if DESK != ROOT else {}))
        if a.world:                                                          # a world can be built again with other texts; the take keeps the one it had
            (self.dir / "world").mkdir(); [shutil.copy2(f, self.dir / "world" / f.name) for f in Path(a.world).glob("*.json")]
        (self.dir / "run.json").write_text(json.dumps(self.run, indent=1, ensure_ascii=False)); self.note("go", **self.clock)

    def desktop_clock(self) -> dict:
        """What a program of the desktop believes the time is, against our own arithmetic. Seconds of difference include the way there and back."""
        t = time.time(); said = float(sh("docker", "exec", self.box, "su", self.home[6:], "-s", "/bin/bash", "-c", ". /run/desk/session.sh; /usr/bin/date +%s.%N")); return {"t": self.stamp(t)["t"], "off_by_seconds": round(said - t - self.clock["offset"], 3)}

    def keep_saves(self, watcher: subprocess.Popen):
        index = (self.dir / "files/index.jsonl").open("a"); other = (self.dir / "files/other.jsonl").open("a"); early = []
        for line in watcher.stdout:
            r = json.loads(line); data = r.pop("data", None); event = r.pop("event")
            if event == "watching":
                self.watching.set(); continue
            if data is not None:
                name = Path(r["path"]).name; r["file"] = f"files/{self.saves:04d}_{name}"; self.saves += 1; (self.dir / r["file"]).write_bytes(base64.b64decode(data))
            to = index if event == "saved" and self.clock else other
            to.write(json.dumps({**self.stamp(r.pop("real")), "event": event, **r}, ensure_ascii=False) + "\n"); to.flush()

    # ---------------------------------------------------------------- the middle
    def watch(self) -> tuple[str, str]:
        """Until something ends the run: (end, why)."""
        self.gone = subprocess.Popen(["docker", "wait", f"{self.box}-agent"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True); self.calm = self.clock["t0"]; self.before = time.time(); self.measured = self.asked_proxy = self.outage = 0.0; self.next_still = 0.0; self.state: dict = {}; self.idle_seen = False; self.stumbled = 0; self.again = 0.0
        while True:
            time.sleep(1)
            try:
                if end := self.look():
                    return end
                self.stumbled = 0
            except Exception as e:  # noqa: BLE001     one slip of this script must not end hours of work; twenty in a row do
                self.stumbled += 1; self.note("the take script stumbled", error=repr(e)[:300], times=self.stumbled)
                if self.stumbled >= 20:
                    raise

    def look(self) -> tuple[str, str] | None:
        """Once a second: is everything as it should be? Gives back how the run has ended, if it has."""
        a = self.a; now = time.time(); state = self.state
        try:
            state = self.state = json.loads((self.dir / "agent/state.json").read_text())
        except (OSError, ValueError):
            pass
        why = ""
        if now - self.asked_proxy > 5:
            self.asked_proxy = now; why = self.used_up()[0]
        held = state.get("state") == "outage" or state.get("failed", 0) > 0 or state.get("state") == "asking" and now - state["since"] > SLOW
        if held:
            self.waited += now - self.before; self.calm += now - self.before
            if not self.outage:
                self.outage = now; self.held_from = min(now, state.get("since", now)); self.calm += max(0.0, self.before - self.held_from); self.note("the gateway does not answer", step=state.get("step"))      # the first minute of this waiting was not the agent's fault either
            if now - self.outage > AWAY:
                return "gateway", f"no answer for {AWAY / 60:.0f} minutes"
            why = why or (f"no answer from the gateway for {HOLD / 60:g} minutes" if now - self.held_from > HOLD else "")
        elif self.outage:
            self.note("the gateway answers again", after_seconds=round(now - self.outage)); self.outage = 0.0
        self.before = now; fresh = self.clock["t0"]
        if why and now >= self.next_still:
            end = self.stand_still(why); self.next_still = time.time() + AFRESH; return end
        if not a.no_screen:
            try:
                s = json.loads((self.dir / "screen.json").read_text()); fresh = s["new_screen"]
                if now - max(s["now"], self.again) > 20:                      # after a standstill it needs a moment for its first word
                    return "broken", "the recorder has stopped"
            except (OSError, ValueError):
                if now - self.clock["t0"] > 20 and not (self.dir / "screen.json").exists():
                    return "broken", "the recorder has not begun"
            self.calm = max(self.calm, fresh)
            if now - self.calm > STALL:
                return "stalled", f"no new screen for {STALL / 60:.0f} minutes"
        self.go_on_or_not()
        if self.gone.poll() is not None:
            return self.agent_said()
        if a.idle and now - self.clock["t0"] > a.idle * 60 and not self.idle_seen:
            self.idle_seen = True; wrote = self.written()
            if not any(wrote.values()):
                return "nothing written", f"nothing written in the first {a.idle:g} minutes (rule for trials)"
            self.note("something is written", **wrote)
        if now >= self.clock["t0"] + a.minutes * 60:
            return f"{a.minutes:g} minutes", "the time is over"
        if now - self.measured > 60:
            self.measured = now; threading.Thread(target=self.measure, daemon=True).start()
            if full := self.too_big():
                return "disk", full
            if self.jobs["proxy"].poll() is not None or self.jobs["door"].poll() is not None or self.jobs["saves"].poll() is not None:
                return "broken", "one of proxy, door and file watcher has ended"
        return None

    def too_big(self) -> str:
        size = 0
        for f in self.dir.rglob("*"):
            try:
                size += f.stat().st_size if f.is_file() else 0
            except OSError:                                                   # a file for a moment, already gone
                pass
        disk = shutil.disk_usage(self.dir).free; return f"{disk / 1e9:.0f} GB free, the take has {size / 1e9:.1f} GB" if disk < FREE or size > MOST else ""

    # ---------------------------------------------------------------- standing still
    def used_up(self) -> tuple[str, float]:
        """Is the account used up, and until when? The proxy knows it from the gateway's own words and holds every call until then."""
        try:
            s = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/_bench/status", timeout=5).read()); return (s["why"], s["paused_until"]) if s["paused_until"] > time.time() + 5 else ("", 0.0)
        except (OSError, ValueError, KeyError):
            return "", 0.0

    def answers(self) -> bool:
        """A very small call through the proxy: does the gateway answer again? It stands in the ledger as "probe"."""
        q = {"model": self.a.model, "input": [{"role": "user", "content": [{"type": "input_text", "text": "Answer with the word yes."}]}], "stream": True, "store": False, "reasoning": {"effort": "low"}}
        try:
            with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{self.port}/v1/responses", json.dumps(q).encode(), {"Authorization": f"Bearer {self.probe}", "Content-Type": "application/json", "X-Bench-Phase": "act", "X-Bench-Item": "probe"}), timeout=240) as f:
                return b"response.completed" in f.read()
        except urllib.error.HTTPError as e:
            return e.code == 402                                              # the money is used up: waiting does not help, the run goes on to its end
        except (OSError, http.client.HTTPException):
            return False

    def stand_still(self, why: str) -> tuple[str, str] | None:
        """Agent, recorder, desktop, clock and arrivals stop together until the gateway answers again. Gives back an ending only if that does not happen."""
        t = time.time(); end = None; self.note("the take stands still", why=why)
        try:
            sh("docker", "pause", f"{self.box}-agent"); self.paused = True
            if not self.a.no_screen:
                (self.dir / "hold").write_text("hold\n"); self.wait_for((self.dir / "held").exists, 10, "the recorder's halt")
            self.still = subprocess.Popen(["docker", "exec", "-i", self.box, "python3", "-B", "/root/.desk/record/still.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=(self.dir / "log/still.log").open("a"), text=True, start_new_session=True); first = json.loads(self.still.stdout.readline())
            while end is None:
                time.sleep(5); until = self.used_up()[1]
                if time.time() - t > LONGEST:
                    end = "gateway", f"no answer for {LONGEST / 3600:g} hours, the take stood still"
                elif full := self.too_big():
                    end = "disk", full
                elif not until and self.answers():
                    break
                elif not until:
                    time.sleep(20)
            self.go_on(why, first)
        except KeyboardInterrupt:
            self.go_on(why); raise
        except Exception as e:  # noqa: BLE001     then the run goes on as it did before there was this
            self.note("standing still did not work", error=repr(e)[:300]); self.go_on(why); self.next_still = float("inf")
        return end

    def go_on(self, why: str = "", first: dict | None = None):
        """Everything goes on as if no time had passed: t0 is later and the offset smaller by the same seconds, so that the time of the desktop and the minutes have no hole."""
        r = None
        if self.still:
            try:
                self.still.stdin.write("go\n"); self.still.stdin.flush(); r = json.loads(self.still.stdout.readline()); self.still.wait(10)
            finally:
                self.still = None
        if r:
            self.clock = {**self.clock, "t0": r["t0"], "offset": r["offset"]}
            for f in (self.dir / "clock.json", self.dir / "agent/clock.json"):
                tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(self.clock)); tmp.replace(f)
        (self.dir / "hold").unlink(missing_ok=True)
        if self.paused:
            sh("docker", "unpause", f"{self.box}-agent", check=False); self.paused = False
        now = time.time(); self.before = self.again = now; self.outage = 0.0
        if r:
            self.calm += r["seconds"]; self.run.setdefault("stood_still", []).append({"minute": self.stamp()["minute"], "why": why, "seconds": r["seconds"], "from_real": round(r["going"] - r["seconds"], 3), "to_real": r["going"], "t0": r["t0"], "offset": r["offset"], "processes": (first or {}).get("processes")}); (self.dir / "run.json").write_text(json.dumps(self.run, indent=1, ensure_ascii=False))
            self.note("the take goes on", seconds=r["seconds"], why=why)

    def written(self) -> dict:
        """What the agent has written so far: files saved with other content than before, mails sent or kept as a draft, forms sent, texts typed (a cell that is not saved yet leaves no other trace; two texts can be a search)."""
        typed = [s for s in rows(self.dir / "agent/steps.jsonl") if (s.get("action") or {}).get("type") == "type" and s.get("ok")]
        try:
            mails = [json.loads(x)["event"] for x in sh("docker", "exec", self.box, "sh", "-c", "cat /root/.desk/log/mail.jsonl", check=False).splitlines() if x.startswith("{")]; web = sh("docker", "exec", self.box, "sh", "-c", "cat /root/.desk/log/web.jsonl", check=False)
        except ValueError:
            mails, web = [], ""
        return {"files": sum(r.get("event") == "saved" and not r["path"].endswith(".pdf") for r in rows(self.dir / "files/index.jsonl")), "mails": sum(m in ("sent", "draft") for m in mails), "forms": web.count('"form": {'), "texts typed": max(0, len(typed) - 2)}

    def go_on_or_not(self):
        """The agent's program asks, each time the agent has ended its task by itself, whether there is work left in the list. In a long run (world.json has "long": true) work keeps coming; until the
        last piece has come nothing ends, and an agent that is finished with what there is gets its task again when the next piece is there, at the latest after WAIT seconds."""
        for f in sorted((self.dir / "agent").glob("ended-*.json"), key=lambda f: int(f.stem.rpartition("-")[2])):
            answer = f.with_name(f.name.replace("ended", "again"))
            if answer.exists():
                continue
            if self.short:                                                    # one job, no list: its word counts; every other end is a pause of opensky or a fault, and it goes on
                said = json.loads(f.read_text()); left = int(said.get("status") != "done"); more = {}
                if CARRY and not left:                                        # long jobs: opensky's button "Carry on" is pressed as often as this, and no more once a round has changed nothing on the desktop
                    done = changing(rows(self.dir / "agent/steps.jsonl")); before, self.carried = getattr(self, "carried", (0, -1)), (getattr(self, "carried", (0, -1))[0] + 1, done)
                    if before[0] < CARRY and done > before[1]:
                        left = 1; more = {"carry_on": before[0] + 1}
                self.note("the agent ended its task", open=left, **said, **more); tmp = answer.with_suffix(".tmp"); tmp.write_text(json.dumps({"open": left})); tmp.replace(answer); continue
            now = time.time(); left = self.open_jobs()
            if f.name != self.asks:
                self.asks = f.name; self.asked_at = now; self.polled = 0.0; self.come = None; said = json.loads(f.read_text()); self.ends.append((said.get("status", ""), changing(rows(self.dir / "agent/steps.jsonl")))); self.word = at_its_word(self.ends); self.note("the agent ended its task", open=left, **said, **({"taken_at_its_word": True} if self.word and left else {}))
            finished = not left or self.word
            if finished and self.long:
                if now - self.polled < 5:
                    continue
                self.polled = now; events = [r.get("event") for r in self.world_log("events")]; n = events.count("arrival"); self.come = n if self.come is None else self.come
                if "all_arrived" not in events:
                    if n == self.come and now - self.asked_at < WAIT:
                        continue
                    finished = False; self.note("more work is to come", waited=round(now - self.asked_at), open=left)
            tmp = answer.with_suffix(".tmp"); tmp.write_text(json.dumps({"open": 0 if finished else max(1, left), "unticked": left})); tmp.replace(answer)

    def world_log(self, name: str) -> list[dict]:
        out = []
        for x in sh("docker", "exec", self.box, "cat", f"/root/.desk/log/{name}.jsonl", check=False).splitlines():
            try:
                out.append(json.loads(x))
            except ValueError:                                                # being written
                pass
        return out

    def open_jobs(self) -> int:
        """Boxes without a tick under "To do" in the list on the desktop, as it was saved last (newest_list)."""
        text = newest_list(self.dir)
        return open_boxes(text if text is not None else sh("docker", "exec", self.box, "sh", "-c", f"cat {self.home}/Desktop/*.txt", check=False))      # nothing saved yet: there is only the one that was there at the start

    def agent_said(self) -> tuple[str, str]:
        try:
            return how_it_ended(json.loads((self.dir / "agent/result.json").read_text()))
        except (OSError, ValueError):
            return "broken", "the agent's program broke off, see log/agent.log"

    def measure(self):
        """Once a minute: processor and memory of every container, size of the take."""
        try:
            rows = [json.loads(x) for x in sh("docker", "stats", "--no-stream", "--format", "{{json .}}", *self.boxes, check=False, timeout=50).splitlines()]
            self.load.write(json.dumps({**self.stamp(), "containers": {r["Name"].removeprefix(self.box) or "desktop": {"cpu": r["CPUPerc"], "memory": r["MemUsage"].split(" /")[0], "processes": r["PIDs"]} for r in rows}, "take_mb": round(sum(f.stat().st_size for f in self.dir.rglob("*") if f.is_file()) / 1e6, 1), "machine_load": os.getloadavg()[0]}) + "\n"); self.load.flush()
        except Exception as e:  # noqa: BLE001     a measurement must not end the run
            print("measure:", repr(e)[:200], flush=True)

    # ---------------------------------------------------------------- the end
    def finish(self, end: str, why: str):
        if end not in (*OTHER, *TRIAL, WHOLE[0], WHOLE[1].format(f"{self.a.minutes:g}")):
            end, why = "broken", f"{end}: {why}"                      # an ending that nobody has thought of must not cost the end state
        if self.still or self.paused:
            self.go_on()
        self.ended = time.time(); self.note("end", end=end, why=why); d = self.dir; (d / "agent/stop").write_text(end); agent, screen = f"{self.box}-agent", f"{self.box}-screen"; stopped = self.stamp()["t"]
        try:
            sh("docker", "wait", agent, timeout=45)
        except subprocess.TimeoutExpired:
            self.note("the agent did not stop by itself"); sh("docker", "kill", agent, check=False)
        time.sleep(2); (d / "stop-screen").write_text("end\n")
        if not self.a.no_screen:
            sh("docker", "wait", screen, timeout=60, check=False)
        self.run.update(end=end, why=why, to=stopped, waited_for_gateway_seconds=round(self.waited)); self.save_end(); time.sleep(0.5)
        try:
            self.run["desktop_clock_at_end"] = self.desktop_clock()
        except Exception as e:  # noqa: BLE001
            self.note("the clock of the desktop could not be read at the end", error=repr(e)[:200])
        for b in (agent, screen):
            (d / f"log/{b.removeprefix(self.box + '-')}.log").write_text(subprocess.run(["docker", "logs", b], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout)
        for name in ("saves", "door", "proxy", "stand-in"):
            self.quit(name)
        self.layout(); self.note("folder ready")

    def save_end(self) -> bool:
        """The end state of the desktop, copied once. Three tries; each into a folder of its own, so that a broken one is not mixed with a good one."""
        for n in range(3):
            if self.saved or self.box not in self.boxes:
                break
            to = self.dir / ("end-state" if n == 0 else f"end-state-try-{n + 1}")
            try:
                self.desk.end(to); self.saved = True
                if n:
                    if (self.dir / "end-state").exists():
                        (self.dir / "end-state").rename(self.dir / "log/end-state-broken")
                    to.rename(self.dir / "end-state")
            except Exception as e:  # noqa: BLE001     whatever it is, the next try or the desktop that stays is worth more than the reason
                self.note("the end state was not copied", error=repr(e)[:500]); time.sleep(3)
        return self.saved

    def quit(self, name: str):
        p = self.jobs.get(name)
        if p and p.poll() is None:
            p.send_signal(signal.SIGTERM)
            try:
                p.wait(30)
            except subprocess.TimeoutExpired:
                p.kill()

    def layout(self):
        """One folder for the others: the agent's files and the logs of the world next to the recording, all events in one row."""
        d = self.dir; result = json.loads((d / "agent/result.json").read_text()) if (d / "agent/result.json").exists() else {}
        for name in ("steps.jsonl", "agent-pictures"):
            if (d / "agent" / name).exists():
                shutil.move(d / "agent" / name, d / name)
        everything = [{**r, "by": "take"} for r in rows(d / "log/take.jsonl")]
        for name in ("web.jsonl", "mail.jsonl"):
            if (d / "end-state" / name).exists():
                shutil.copy2(d / "end-state" / name, d / name)
        everything += [{**r, "by": "world"} for r in rows(d / "end-state/events.jsonl")]
        everything += [{**r, "by": "agent"} for r in rows(d / "agent/events.jsonl") if r["event"] in ("answer", "asked", "task_ended", "started_again", "turn_retry", "provider_error", "confirmation", "rejected", "stayed", "repeat_skipped", "repeat_stuck", "done_check", "reply_cut")]
        (d / "events.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sorted(everything, key=lambda r: r.get("real", 0))))
        if (d / "agent/events.jsonl").exists():
            shutil.move(d / "agent/events.jsonl", d / "log/agent-events.jsonl")
        for name in ("screen.json", "screen-ready", "stop-screen", "clock.json", "hold", "held"):
            (d / name).unlink(missing_ok=True)
        if (d / "screen-load.json").exists():
            shutil.move(d / "screen-load.json", d / "log/screen-load.json")
        for name in ("agent", "door", "in"):
            shutil.rmtree(d / name)
        if (d / "frames").exists():
            (d / "FRAMES.sha256").write_text("".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  frames/{f.name}\n" for f in sorted((d / "frames").glob("*.jpg"))))
        plan = d / "world/arrivals.json"; planned = len(json.loads(plan.read_text()).get("arrivals", [])) if plan.exists() else 0; happened = [r["event"] for r in rows(d / "end-state/events.jsonl") if r.get("event") in ("arrival", "skipped")]
        self.run["counts_as"], self.run["counts_because"] = counts_as(self.run["end"], self.long, self.stamp(self.ended)["minute"] if self.ended else 0.0, happened.count("arrival"), planned - happened.count("skipped"))
        if self.short:                                                        # its limits are the same for every run, money as well as time: whoever has not finished within them has not finished
            if self.run["end"] == "spending limit":
                self.run["counts_as"] = "whole"
            ledger = rows(d / "ledger.jsonl"); self.run.update(minutes_used=self.stamp(self.ended)["minute"] if self.ended and self.clock else None, dollars=round(sum(r.get("cost_usd") or 0 for r in ledger), 4), calls=len(ledger))
        self.run.update(steps=result.get("steps"), turns=result.get("turns"), said=result.get("said"), task_ended=result.get("task_ended"), started_again=result.get("started_again"), notebook=result.get("notebook")); (d / "run.json").write_text(json.dumps(self.run, indent=1, ensure_ascii=False)); self.list()

    def list(self):
        """Every take with a real model gets a line in TAKES.tsv (a short run in SHORT.tsv), also one that was disturbed."""
        end = self.run["end"]; kind = self.run["counts_as"]; line = [self.a.take, self.run["from"][:10], self.run["world"], self.run["model"], f"{self.a.minutes:g}", str(self.run["steps"]), end, kind, " ".join(self.run["why"].split())[:200], f"runs/{self.a.take}/", *([str(self.run["minutes_used"]), str(self.run["dollars"])] if self.short else [])]
        if not self.a.stand_in:
            with (RUNS / ("SHORT.tsv" if self.short else "TAKES.tsv")).open("a") as f:
                f.write("\t".join(line) + "\n")

    def down(self):
        for name in self.jobs:
            self.quit(name)
        began = self.box in self.boxes and bool(self.clock)
        if began and not self.save_end():
            self.note("THE DESKTOP STAYS, its end state could not be copied", container=self.box); self.boxes.remove(self.box)
            for b in self.boxes:
                sh("docker", "rm", "-f", "-v", b, check=False)
        elif not self.a.keep:
            for b in reversed(self.boxes):
                sh("docker", "rm", "-f", "-v", b, check=False)
            sh("docker", "volume", "rm", self.desk.volume, check=False)


def main():
    ap = argparse.ArgumentParser(); add = ap.add_argument; add("take"); add("--world", required=True); add("--job-text", help="file with the one job: a short run"); add("--memory", help="file whose content stands in front of the job"); add("--one-thread", action="store_true", help="short run: opensky's pauses after 20 looks and after errors do not end the thread"); add("--minutes", type=float, help="90 if nothing is said, 12 in a short run"); add("--model", default="gpt-6.1-sol"); add("--limit", type=float, help="dollars; 9 if nothing is said, 1.5 in a short run, with the stand-in 1000, whose dollars are none"); add("--instructions", help="file in loop/agent/; instructions.txt if nothing is said, instructions-day2.txt in a short run"); add("--idle", type=float, default=0, help="only for trials: end after so many minutes if nothing at all has been written by then (0: never)"); add("--every", type=float, default=0.5, help="seconds between two looks"); add("--memory-port", type=int, help="host port for the live memory search tool")
    add("--stand-in", help="name of a script in loop/agent/standin_scripts.py"); add("--seconds", type=float, default=4, help="stand-in: length of an answer"); add("--done-after", type=float, default=0, help="stand-in: says it is done after so many minutes"); add("--faults", action="store_true"); add("--fault-every", type=float, default=240)
    add("--no-screen", action="store_true", help="without the recorder, to measure what it costs"); add("--keep", action="store_true", help="leave the containers"); a = ap.parse_args(); a.limit = a.limit if a.limit is not None else 1000.0 if a.stand_in else 1.5 if a.job_text else 9.0
    a.minutes = a.minutes if a.minutes is not None else 12.0 if a.job_text else 90.0; a.instructions = a.instructions or ("instructions-day2.txt" if a.job_text else "instructions.txt")
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", a.take) or a.take in (".", "..") or not (0 < a.limit < float("inf") and 0 < a.minutes < float("inf")):
        ap.error("use a simple run name and positive finite limits")
    RUNS.mkdir(parents=True, exist_ok=True)
    if a.job_text and "LOOP_AGENT_IMAGE" not in os.environ:
        global AGENT_IMAGE; AGENT_IMAGE = "loop1223-opensky:day2c"            # the school's agent; only its runner knows the sentence for going on
    if (a.memory or a.one_thread) and not a.job_text or a.job_text and not a.world:
        raise SystemExit("--memory and --one-thread go with --job-text, and --job-text needs --world")
    if not a.stand_in and not KEY:
        raise SystemExit("no key for the gateway: set OPENAI_API_KEY, or use --stand-in")
    take = Take(a)

    def leave(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, leave)
    try:
        take.begin()
        try:
            end, why = take.watch()
        except KeyboardInterrupt:
            end, why = "by hand", "stopped by hand"
        except Exception as e:  # noqa: BLE001     a fault of this script ends the run, but not without its folder
            end, why = "broken", f"the take script: {e!r}"[:500]
        for s in (signal.SIGTERM, signal.SIGINT):
            signal.signal(s, signal.SIG_IGN)                           # from here on nothing may come between
        take.finish(end, why)
    except BaseException as e:
        take.note("broken", error=repr(e)[:1500]); raise
    finally:
        take.down()                                                    # copies the end state first, if finish did not get so far
    subprocess.run([sys.executable, "-m", "loop.record.check", str(take.dir)], cwd=ROOT)


if __name__ == "__main__":
    main()
