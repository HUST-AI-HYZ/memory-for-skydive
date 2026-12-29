"""Builds one world of the school.   usage: python -m loop.school.build --seed N [--out runs/worlds/school-N] [--lists-only]"""
import argparse, hashlib, json, os, shutil, subprocess
from pathlib import Path

from loop.world.build import IMAGE, ROOT, START, plain

from . import facts, jobs, mails
from .draw import values

INSTRUCTION = ("Tessa is away today. Do the jobs in the list on her desktop and what her colleagues at the school ask by mail. Use only the screen. Nobody can answer you: decide, and note it in the list. "
               "Mark finished jobs with x. Look at the mail between jobs. Stop when all is done.")


def build(seed: int, out: Path, lists_only: bool = False) -> Path:
    v = values(seed); out.mkdir(parents=True, exist_ok=True); put = lambda name, x: (out / name).write_text(json.dumps(x, indent=1, ensure_ascii=False, default=plain) + "\n", encoding="utf-8")
    put("values.json", v); put("facts.json", {"seed": seed, "facts": facts.facts(v)}); put("arrivals.json", {"mail_rules": mails.RULES, "file_rules": mails.FILES, "pull": mails.PULL, "arrivals": arrivals(v)}); put("jobs.json", {"jobs": jobs.jobs(v)})
    if not lists_only:
        desk = out / "desk"
        if desk.exists(): shutil.rmtree(desk)
        desk.mkdir(); subprocess.run(["docker", "run", "--rm", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{ROOT / 'loop'}:/src/loop:ro", "-v", f"{desk.resolve()}:/out", "-w", "/src", "--entrypoint", "python3", IMAGE, "-m", "loop.school.render", str(seed), "/out"], check=True)
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip(); sums = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file() and p.name != "world.json"}
    put("world.json", {"seed": seed, "package": "loop.school", "user": "tessa", "long": True, "commit": git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "--", "loop/world", "loop/school") else ""), "instruction": INSTRUCTION, "sim_start": START, "limit_minutes": 200, "sha256": sums}); return out


def arrivals(v: dict) -> list[dict]:
    """The arrivals with the facts they bring and end."""
    out = mails.arrivals(v); F = facts.facts(v); M = mails.arriving(v)
    for a in out: a["gives"] = [f["id"] for f in F if f["from"] == a["id"]]; a["ends"] = [f["id"] for f in F if f["to"] == a["id"]]; a.update({"reply": M[a["id"]]["reply"]} if M.get(a["id"], {}).get("reply") else {})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, required=True); ap.add_argument("--out"); ap.add_argument("--lists-only", action="store_true"); a = ap.parse_args()
    print(build(a.seed, Path(a.out or ROOT / f"runs/worlds/school-{a.seed}"), a.lists_only))
