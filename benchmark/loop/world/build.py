"""Builds one world: the files of the desk, the mails, and the lists of facts, arrivals and jobs.
usage: python -m loop.world.build --seed N [--out runs/worlds/N] [--lists-only]"""
import argparse, datetime as dt, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

from . import facts, jobs, mails
from .draw import values

ROOT = Path(__file__).resolve().parents[2]; START = "2027-01-14T08:30:00Z"; IMAGE = os.environ.get("LOOP_IMAGE", "loop1223-desktop:dev")
INSTRUCTION = ("Edda is away today. Do the jobs in the list on her desktop and what her museum colleagues ask by mail. Use only the screen. Nobody can answer you: decide, and note it in the list. "
               "Mark finished jobs with x. Look at the mail between jobs. Stop when all is done.")
plain = lambda x: x.isoformat() if isinstance(x, dt.date) else sorted(x) if isinstance(x, set) else str(x)


def build(seed: int, out: Path, lists_only: bool = False) -> Path:
    v = values(seed); out.mkdir(parents=True, exist_ok=True); put = lambda name, x: (out / name).write_text(json.dumps(x, indent=1, ensure_ascii=False, default=plain) + "\n", encoding="utf-8")
    put("values.json", v); put("facts.json", {"seed": seed, "facts": facts.facts(v)}); put("arrivals.json", {"mail_rules": mails.RULES, "arrivals": arrivals(v)}); put("jobs.json", {"jobs": jobs.jobs(v)})
    if not lists_only:
        desk = out / "desk"
        if desk.exists(): shutil.rmtree(desk)
        desk.mkdir(); subprocess.run(["docker", "run", "--rm", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{ROOT / 'loop'}:/src/loop:ro", "-v", f"{desk.resolve()}:/out", "-w", "/src", "--entrypoint", "python3", IMAGE, "-m", "loop.world.render", str(seed), "/out"], check=True)
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(); dirty = bool(subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "loop/world"], capture_output=True, text=True).stdout.strip())
    sums = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file() and p.name != "world.json"}
    put("world.json", {"seed": seed, "commit": commit + ("+" if dirty else ""), "instruction": INSTRUCTION, "sim_start": START, "limit_minutes": 90, "sha256": sums}); return out


def arrivals(v: dict) -> list[dict]:
    """The arrivals with the facts they bring and end."""
    out = mails.arrivals(v)
    for a in out: a["gives"] = [f["id"] for f in facts.facts(v) if f["from"] == a["id"]]; a["ends"] = [f["id"] for f in facts.facts(v) if f["to"] == a["id"]]; m = mails.arriving(v).get(a["id"], {}); a.update({"reply": m["reply"]} if m.get("reply") else {})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, required=True); ap.add_argument("--out"); ap.add_argument("--lists-only", action="store_true"); a = ap.parse_args()
    print(build(a.seed, Path(a.out or ROOT / f"runs/worlds/{a.seed}"), a.lists_only))
