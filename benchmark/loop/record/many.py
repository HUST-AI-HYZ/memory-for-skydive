#!/usr/bin/env python3
"""Many short runs (loop/record/take.py --job-text), some side by side, each with containers, port and billing proxy of its own.

  python -m loop.record.many table --world W --out runs.tsv --rows none notes=<folder> ...   makes the table from jobs.json of the world: one line for each job and row; the memory of a row lies in <folder>/<job>.txt
  python -m loop.record.many go <batch> --table runs.tsv --world W [--side 4] [--total 40] [--limit 1.5] [--minutes 12]      works it through
  python -m loop.record.many show <batch>                                                    the results so far
  python -m loop.record.many judge <batch>                                                   judges the finished runs that are not judged yet

The table has tabs between its columns and the head `row job text memory`, if wanted also `minutes`: name of the row, id of the job, file with the job, file with the memory or none, time limit of this job (else --minutes). Files as absolute paths or seen from the table's folder.
A batch has runs/<batch>/: table.tsv (a copy), plan.json (settings), results.tsv (a line for every run, also a disturbed one), many.log. The runs lie in runs/<batch>-<row>-<job>, a second try has -2 behind it.

- Stop: `kill` of the process ends the runs that are under way "by hand", with their folders; `touch runs/<batch>/stop` lets them finish and begins no new one. The same line of `go` goes on: what is
  finished is not done again, what was disturbed (by hand, gateway, disk, broken) gets another try, three at most, not counting those stopped by hand. If this program alone was killed, its runs went on; it finds them again.
- Money: a new run begins only if what is spent, the limits of the runs under way and its own limit fit under --total together. So the total cannot be broken. Disturbed runs count, too.
- Set LOOP_JUDGE to the check module for the chosen world."""
import argparse, csv, fcntl, json, os, re, shutil, signal, subprocess, sys, time
from datetime import datetime
from pathlib import Path

RUNS = Path(os.environ.get("BENCH_RUNS", Path(__file__).resolve().parents[2] / "runs")).resolve()
ROOT = Path(__file__).resolve().parents[2]; DESK = ROOT
HEAD = ["row", "job", "run", "ended by", "counts as", "minutes", "turns", "actions", "dollars", "memory letters", "gone on", "answered", "faults", "judged", "trace"]
JUDGE = os.environ.get("LOOP_JUDGE") or "loop.day2.check"; TRIES = 3; ROOM = 16e9                                 # a run does not begin with less than 15 GB free


def lines(path: Path) -> list[dict]:
    out = []
    for x in path.read_text(errors="replace").splitlines() if path.exists() else []:
        try:
            out.append(json.loads(x))
        except ValueError:                                                        # being written
            pass
    return out


def read(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def table(path: Path) -> list[dict]:
    out = []; find = lambda f: (path.parent / f).resolve()
    for r in csv.DictReader(path.open(newline="", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
        x = {"row": r["row"].strip(), "job": r["job"].strip(), "text": find(r["text"].strip()), "memory": None if (r["memory"] or "").strip() in ("", "none", "-") else find(r["memory"].strip()), "minutes": float(r["minutes"]) if (r.get("minutes") or "").strip() else None}
        for f in (x["text"], x["memory"]):
            if f and not (f.is_file() and f.read_text(encoding="utf-8").strip()):
                raise SystemExit(f"{x['row']}, {x['job']}: {f} is missing or empty")
        out.append(x)
    names = [(x["row"], x["job"]) for x in out]
    if not out or len(set(names)) != len(names) or len({slug(*n) for n in names}) != len(names):
        raise SystemExit("the table is empty or has a row and job twice")
    return out


def slug(row: str, job: str) -> str:
    return "-".join(re.sub(r"[^A-Za-z0-9_.]+", "_", x).strip("_.") for x in (row, job))


def tries(batch: str, x: dict) -> list[Path]:
    base = f"{batch}-{slug(x['row'], x['job'])}"; return [d for d in (RUNS / (base + (f"-{n}" if n > 1 else "")) for n in range(1, 30)) if d.exists()]


def state(d: Path) -> str:
    """finished: counts, also when the agent did not get to the end; disturbed: another try; open: no ending yet (under way or broken off)."""
    r = read(d / "run.json"); return "open" if "counts_as" not in r else "disturbed" if r["counts_as"] == "disturbed" else "finished"


def spent(d: Path) -> float:
    return sum(r.get("cost_usd") or 0.0 for r in lines(d / "ledger.jsonl"))


def alive(pid: int, name: str) -> bool:
    """Is this process still that take? Its number alone may have been given to somebody else."""
    try:
        return name.encode() in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") and Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[0] != "Z"
    except OSError:
        return False


def line(x: dict, d: Path) -> list[str]:
    r = read(d / "run.json"); ended = r.get("task_ended") or {}; judged = d / "judged.json"; v = read(judged); word = next((str(v[k]) for k in ("verdict", "result", "judgement", "outcome", "end") if isinstance(v, dict) and isinstance(v.get(k), (str, bool))), "yes") if judged.exists() else "no"
    return [x["row"], x["job"], d.name, r.get("end") or "no ending", r.get("counts_as") or "disturbed", f"{r.get('minutes_used') or 0:.1f}", str(r.get("turns")), str(r.get("steps")), f"{spent(d):.3f}", str((r.get("memory") or {}).get("letters", 0)), str(r.get("started_again")), str(ended.get("asked", 0)), str(len(read(d / "log/check.json").get("bad", []))), word, str(d)]


def results(batch: str, plan: list[dict], under_way=()) -> list[list[str]]:
    out = [line(x, d) for x in plan for d in tries(batch, x) if d.name not in under_way]; to = RUNS / batch / "results.tsv"; tmp = to.with_suffix(".tmp")
    tmp.write_text("".join("\t".join(r) + "\n" for r in [HEAD, *out])); tmp.replace(to); return out


def size_of(d: Path) -> int:
    """Bytes in a run's folder. Runs that are ending remove folders meanwhile; what is gone counts nothing."""
    n = 0
    for at, _, files in os.walk(d):
        for f in files:
            try:
                n += os.stat(os.path.join(at, f)).st_size
            except FileNotFoundError:
                pass
    return n


def judge(batch: str, x: dict, d: Path) -> str:
    """The program of the world half, if it is there. It gets only the folder and the id."""
    plan = read(RUNS / batch / "plan.json")
    module = plan.get("judge", JUDGE)
    job = x["job"].upper() if module.endswith((".long_check", ".long2_check")) else x["job"]
    if not (DESK / f"{module.replace('.', '/')}.py").exists():
        return "no judge here"
    with (d / "log/judge.log").open("a") as log:
        try:
            r = subprocess.run([sys.executable, "-m", module, str(d), "--job", job, "--world", plan["world"], "--json", str(d / "judged.json")], cwd=DESK, stdin=subprocess.DEVNULL, stdout=log, stderr=log, timeout=600).returncode
        except subprocess.TimeoutExpired:
            r = "none after ten minutes"
    return "judged" if (d / "judged.json").exists() else f"the judge gave nothing (exit {r}), see {d.name}/log/judge.log"


def tidy(name: str):
    """Containers and volume of a take that died without taking them down; only these three exact names."""
    for c in ("", "-agent", "-screen"):
        subprocess.run(["docker", "rm", "-f", "-v", f"loop1223-{name}{c}"], capture_output=True)
    subprocess.run(["docker", "volume", "rm", f"loop1223-{name}-x11"], capture_output=True)


class Batch:
    def __init__(self, a, plan: list[dict]):
        self.a = a; self.plan = plan; self.dir = RUNS / a.batch; self.going: dict[str, tuple[dict, int, subprocess.Popen | None]] = {}; self.failed: dict[str, int] = {}; self.bad = 0; self.told = ""

    def say(self, *words):
        print(f"{datetime.now():%H:%M:%S}", *words, flush=True)

    def once(self, text: str):
        if text != self.told:
            self.told = text; self.say(text)

    def money(self) -> float:
        return sum(spent(d) for x in self.plan for d in tries(self.a.batch, x))

    def keep_pids(self):
        tmp = self.dir / "pids.tmp"; tmp.write_text(json.dumps({n: p for n, (_, p, _) in self.going.items()})); tmp.replace(self.dir / "pids.json")

    def adopt(self):
        """Runs of an earlier start of this batch that are still going, and those that broke off without an ending."""
        pids = read(self.dir / "pids.json")
        for x in self.plan:
            for d in tries(self.a.batch, x):
                if state(d) == "open":
                    if alive(pids.get(d.name, 0), d.name):
                        self.going[d.name] = (x, pids[d.name], None); self.say("still going from before:", d.name)
                    else:
                        tidy(d.name); self.say("broke off before:", d.name)

    def next(self) -> tuple[dict, str] | None:
        busy = {id(x) for x, _, _ in self.going.values()}
        for x in self.plan:
            t = tries(self.a.batch, x); n = sum(read(d / "run.json").get("end") != "by hand" for d in t) + self.failed.get(slug(x["row"], x["job"]), 0)
            if id(x) not in busy and not any(state(d) == "finished" for d in t) and n < TRIES:
                return x, f"{self.a.batch}-{slug(x['row'], x['job'])}" + (f"-{len(t) + 1}" if t else "")
        return None

    def start(self, x: dict, name: str):
        a = self.a; cmd = [sys.executable, "-u", "-m", "loop.record.take", name, "--world", a.world, "--job-text", x["text"], "--minutes", x["minutes"] or a.minutes, "--limit", a.limit, "--model", a.model]
        cmd += ["--memory", x["memory"]] if x["memory"] else []; cmd += ["--instructions", a.instructions] if a.instructions else []; cmd += ["--one-thread"] if a.one_thread else []; cmd += ["--stand-in", a.stand_in, "--done-after", a.done_after, "--seconds", a.seconds] if a.stand_in else []; cmd += ["--memory-port", a.memory_port] if a.memory_port else []
        env = {"LOOP_MOST": "6e8", "LOOP_LONGEST": "5400", "LOOP_PORTS": "18770-18831", **os.environ, **({} if a.stand_in else {"BENCH_UPSTREAM_KEY": KEY})}      # the key only in the environment, for the proxy of the run
        p = subprocess.Popen([str(c) for c in cmd], cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=(RUNS / f"{name}.log").open("a"), stderr=subprocess.STDOUT, start_new_session=True); self.going[name] = (x, p.pid, p); self.keep_pids(); self.say("begins:", name)

    def ended(self):
        for name, (x, pid, p) in list(self.going.items()):
            if (p.poll() is None) if p else alive(pid, name):
                continue
            del self.going[name]; self.keep_pids(); d = RUNS / name
            if not d.exists():                                                    # it refused to begin
                self.failed[slug(x["row"], x["job"])] = self.failed.get(slug(x["row"], x["job"]), 0) + 1; self.bad += 1; last = (RUNS / f"{name}.log").read_text().strip().splitlines()[-1:]; self.say("did not begin:", name, last); continue
            kind = state(d); self.bad = 0 if kind == "finished" else self.bad + 1
            if kind == "open":
                tidy(name)
            said = judge(self.a.batch, x, d) if kind == "finished" else "not judged"; r = line(x, d); self.say(f"{name}: {r[3]} ({r[4]}), {r[5]} min, {r[6]} turns, {r[7]} actions, ${r[8]}, {said}"); results(self.a.batch, self.plan, self.going)

    def stop_reason(self) -> str:
        if (self.dir / "stop").exists():
            return f"runs/{self.a.batch}/stop is there, nothing new begins"
        if self.bad >= 4:
            return "four runs in a row were disturbed, nothing new begins; look at them, then start again"
        if shutil.disk_usage(RUNS).free < ROOM:
            return f"less than {ROOM / 1e9:.0f} GB free, nothing new begins"
        size = sum(size_of(d) for x in self.plan for d in tries(self.a.batch, x)) / 1e9
        return f"the runs of this batch have {size:.1f} GB, --most-gb is {self.a.most_gb:g}, nothing new begins" if size > self.a.most_gb else ""

    def go(self):
        a = self.a; self.adopt()
        for x in self.plan:                                                       # finished before the judge was there
            for d in tries(a.batch, x):
                if state(d) == "finished" and not (d / "judged.json").exists():
                    judge(a.batch, x, d)
        while True:
            self.ended(); todo = self.next(); why = self.stop_reason() if todo else ""
            while todo and not why and len(self.going) < a.side:
                money = self.money(); open_ = sum(a.limit - spent(RUNS / n) for n in self.going)
                if money + open_ + a.limit > a.total + 1e-9:
                    self.once(f"${money:.2f} are spent and ${open_:.2f} set aside for the runs under way; another run of up to ${a.limit:g} does not fit under ${a.total:g}"); why = "money"; break
                self.start(*todo); time.sleep(3); todo = self.next(); why = self.stop_reason() if todo else ""
            if why and why != "money":
                self.once(why)
            if not self.going and (not todo or why):
                break
            time.sleep(1)
        done = results(a.batch, self.plan); ok = sum(any(state(d) == "finished" for d in tries(a.batch, x)) for x in self.plan); self.say(f"end: {ok} of {len(self.plan)} finished, {len(done)} runs, ${self.money():.2f}, runs/{a.batch}/results.tsv"); return ok == len(self.plan)

    def stop(self):
        self.say("stopped by hand; the runs under way end with their folders")
        for name, (_, pid, _) in self.going.items():
            if alive(pid, name):
                os.kill(pid, signal.SIGTERM)
        until = time.time() + 300
        while self.going and time.time() < until:
            self.ended(); time.sleep(1)
        results(self.a.batch, self.plan, self.going); self.say("still going:" if self.going else "all ended", *self.going)


def make_table(a):
    """jobs.json of the world is read by this program and by nobody else: every text goes into a file of its own."""
    out = Path(a.out).resolve(); texts = out.parent / (out.stem + "-jobs"); texts.mkdir(parents=True, exist_ok=True); jobs = json.loads((Path(a.world) / "jobs.json").read_text(encoding="utf-8"))[a.list]; rows = []
    for j in jobs:
        if a.jobs and j["id"] not in a.jobs:
            continue
        f = texts / f"{re.sub(r'[^A-Za-z0-9_.]+', '_', j['id'])}.txt"; f.write_text(j["text"], encoding="utf-8")
        for r in a.rows:
            name, _, folder = r.partition("="); rows.append([name, j["id"], str(f), str(Path(folder).resolve() / f"{j['id']}.txt") if folder else "none", str(j.get("minutes") or "")])
    out.write_text("".join("\t".join(r) + "\n" for r in [["row", "job", "text", "memory", "minutes"], *rows]), encoding="utf-8"); table(out); print(f"{len(rows)} runs, {len(rows) // len(a.rows)} jobs, in {out}")


def main():
    global KEY
    KEY = os.environ.pop("BENCH_UPSTREAM_KEY", os.environ.pop("OPENAI_API_KEY", ""))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="what", required=True)
    t = sub.add_parser("table"); t.add_argument("--world", required=True); t.add_argument("--out", required=True); t.add_argument("--rows", nargs="+", required=True); t.add_argument("--jobs", nargs="*"); t.add_argument("--list", default="day2")
    g = sub.add_parser("go"); add = g.add_argument; add("batch"); add("--table", required=True); add("--world", required=True); add("--side", type=int, default=4); add("--total", type=float, default=40); add("--limit", type=float, default=1.5); add("--minutes", type=float, default=12, help="for jobs without a time of their own in the table"); add("--model", default="gpt-6.1-sol"); add("--instructions"); add("--one-thread", action="store_true"); add("--most-gb", type=float, default=3)
    add("--stand-in"); add("--done-after", type=float, default=2); add("--seconds", type=float, default=2); add("--memory-port", type=int, help="host port for the live memory search tool")
    for n in ("show", "judge"):
        sub.add_parser(n).add_argument("batch")
    a = ap.parse_args()
    if a.what == "table":
        return make_table(a)
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", a.batch):
        ap.error("use a simple batch name")
    here = RUNS / a.batch; kept = here / "table.tsv"
    if a.what in ("show", "judge"):
        plan = table(kept); [judge(a.batch, x, d) for x in plan if a.what == "judge" for d in tries(a.batch, x) if state(d) == "finished" and not (d / "judged.json").exists()]
        for r in [HEAD, *results(a.batch, plan)]:
            print("\t".join(r[:-1]))
        return None
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{1,40}", a.batch):
        raise SystemExit("the name of the batch becomes the name of containers: letters, digits, _ . -")
    if not a.stand_in and not KEY:
        raise SystemExit("no key for the gateway: set OPENAI_API_KEY, or use --stand-in")
    if not (0 < a.total < float("inf") and 0 < a.limit < float("inf") and a.side > 0):
        ap.error("use positive, finite limits")
    a.world = str(Path(a.world).resolve())
    a.judge = JUDGE
    plan = table(Path(a.table).resolve()); here.mkdir(parents=True, exist_ok=True); lock = (here / "lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        raise SystemExit("this batch is being worked on already") from None
    kept.write_text("".join("\t".join(map(str, r)) + "\n" for r in [["row", "job", "text", "memory", "minutes"], *([x["row"], x["job"], x["text"], x["memory"] or "none", x["minutes"] or ""] for x in plan)]), encoding="utf-8"); (here / "plan.json").write_text(json.dumps(vars(a), indent=1)); b = Batch(a, plan)

    def leave(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, leave)
    try:
        return b.go()
    except KeyboardInterrupt:
        for s in (signal.SIGTERM, signal.SIGINT):
            signal.signal(s, signal.SIG_IGN)
        b.stop()


if __name__ == "__main__":
    sys.exit(1 if main() is False else 0)
