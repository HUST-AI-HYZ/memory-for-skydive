"""Builds the desk day2-museum-c: that of day2-museum-b, byte for byte, with the eleven lists in which harder jobs end.
usage: python -m loop.day2m.harder_build [--from runs/worlds/day2-museum-b] [--out runs/worlds/day2-museum-c] [--like <an older one>]"""
import argparse, hashlib, json, os, shutil, subprocess
from pathlib import Path

from loop.world.build import IMAGE, ROOT

from . import harder, harder_evidence
from .build import TAKE
from .contacts import STAFF_SINCE
from .draw import values
from .harder_docs import PATH


def build(base: Path, out: Path, like: Path | None = None, take: Path = TAKE) -> Path:
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True); shutil.copytree(base / "desk", out / "desk"); [shutil.copy2(base / n, out / n) for n in ("values.json", "facts.json", "arrivals.json", "old_mails.json")]; desk = out / "desk"; put = lambda name, x: (out / name).write_text(json.dumps(x, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if like: [shutil.copy2(like / "desk" / p, desk / p) for p in PATH.values()]
    else: subprocess.run(["docker", "run", "--rm", "--name", f"loop1223-day2m-build-{os.getpid()}", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{ROOT / 'loop'}:/src/loop:ro", "-v", f"{desk.resolve()}:/out", "-w", "/src", "--entrypoint", "python3", IMAGE, "-m", "loop.day2m.harder_docs", "/out"], check=True)
    for d in ("home/Documents", "shared/documents"): os.utime(desk / d, (STAFF_SINCE + 10 * 86400 + 9 * 3600 + 31 * 60,) * 2)
    w = json.loads((base / "world.json").read_text()); put("jobs.json", {"jobs": [], "day2": harder.jobs()}); put("evidence.json", harder_evidence.make(take, out, values(w["seed"]))); git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    sums = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file() and p.name != "world.json"}; put("world.json", {**w, "version": 3, "made_from": base.name, "commit": git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "--", "loop/world", "loop/long", "loop/day2", "loop/day2m") else ""), "sha256": sums}); return out


if __name__ == "__main__": ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--from", dest="base", type=Path, default=ROOT / "runs/worlds/day2-museum-b"); ap.add_argument("--out", type=Path, default=ROOT / "runs/worlds/day2-museum-c"); ap.add_argument("--like", type=Path); ap.add_argument("--take", type=Path, default=TAKE); a = ap.parse_args(); print(build(a.base, a.out, a.like, a.take))
