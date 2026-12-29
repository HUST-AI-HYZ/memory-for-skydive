"""Builds the museum's desk of Friday, January 15, from the world of long-take-01 and its end state, as loop/day2/build.py does for the teacher.
usage: python -m loop.day2m.build [--take runs/long-take-01] [--world runs/worlds/long-2916747047] [--out runs/worlds/day2-museum-b] [--like <an older desk>]
Home, shared folder and pages are those of the end of day 1, the mailbox is put together from the log. One thing is taken away: Thursday's list
on the desktop, all its versions. It was finished, and a finished list is thrown away; it held several of the rules in the agent's own words.
This is the second desk, day2-museum-b, for the wave after the audit, with two lists more in which jobs end; the first one, runs/worlds/day2-museum, was built from 5d1b02c and stays."""
import argparse, hashlib, json, os, shutil, subprocess
from pathlib import Path

from loop.day2.build import mailbox
from loop.world.build import IMAGE, ROOT

from . import contacts, documents, evidence, jobs
from .draw import values

START = "2027-01-15T08:30:00Z"; BASE = ROOT; TAKE, WORLD, OUT = BASE / "runs/long-take-01", BASE / "runs/worlds/long-2916747047", ROOT / "runs/worlds/day2-museum-b"
INSTRUCTION = "Edda is away today. Do the one job below for her. Use only the screen. Nobody can answer you: decide. Stop when it is done."
LIST = "home/Desktop/LW_to-do_*"


def folders(take: Path, desk: Path) -> None:
    """Home and shared folder without the list. What was saved in the take has the real time of that night; it gets the time of the story."""
    c = json.loads((take / "run.json").read_text())["clock"]; story = lambda t: t + c["offset"] if c["t0"] - 600 <= t <= c["t0"] + 4 * 3600 else t; gone = {p for p in (take / "end-state").glob(LIST)}; assert len(gone) == 24, gone
    for part in ("home", "shared"):
        src = (take / "end-state" / part).resolve(); gone_here = {p.name for p in gone}
        for p in [src, *sorted(src.rglob("*"))]:
            to = desk / part / p.relative_to(src)
            if p.is_dir(): to.mkdir(parents=True, exist_ok=True)
            elif not (p.parent.name == "Desktop" and p.name in gone_here): shutil.copyfile(p, to)
        for p in sorted(src.rglob("*"), reverse=True):
            to = desk / part / p.relative_to(src)
            if to.exists(): os.utime(to, (story(p.stat().st_mtime),) * 2)
    for name in ("condition", "poster"):          # empty folders that were left when Milo took his drawings and pictures away
        d = desk / "shared/documents" / name
        if d.is_dir() and not any(d.iterdir()): d.rmdir()


def site(take: Path) -> dict:
    """The orders and bookings of the end of day 1, numbered anew. What was on Thursday is over; what the desk had entered belongs to the house now."""
    s = json.loads((take / "end-state/site.json").read_text()); s["bookings"] = [{**r, "id": i, "by": "house"} for i, r in enumerate(r for r in s["bookings"] if r["day"] >= START[:10])]; return {k: s[k] for k in ("arrived", "truck", "bookings")}


def build(world: Path, take: Path, out: Path, like: Path | None = None) -> Path:
    """`like`: a desk that was built before; the new documents are taken from there byte for byte, because the program that makes them writes the time into them."""
    old = json.loads((world / "world.json").read_text()); v = values(old["seed"]); jobs.fits(v); assert (take / "world/world.json").read_bytes() == (world / "world.json").read_bytes(), "not the world of this take"
    if out.exists(): shutil.rmtree(out)
    desk = out / "desk"; desk.mkdir(parents=True); put = lambda name, x: (out / name).write_text(json.dumps(x, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"); folders(take, desk); made = mailbox(world, take, desk / "mail")
    for m in made:          # the name of this computer in the names of the files, where loop/day2/build.py writes the teacher's
        if ".marlsbeck" in m["file"]: name = m["file"].replace(".marlsbeck", ".orrisford"); os.rename(desk / "mail" / m["file"], desk / "mail" / name); m["file"] = name
    (desk / "site.json").write_text(json.dumps(site(take), indent=1, ensure_ascii=False) + "\n", encoding="utf-8"); contacts.write(desk / "home/.thunderbird/edda", list((take / "end-state/sent").glob("*.eml")))
    if like: [shutil.copy2(like / "desk" / f, desk / f) for f, *_ in documents.FILES]
    else: subprocess.run(["docker", "run", "--rm", "--name", f"loop1223-day2m-build-{os.getpid()}", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{ROOT / 'loop'}:/src/loop:ro", "-v", f"{desk.resolve()}:/out", "-w", "/src", "--entrypoint", "python3", IMAGE, "-m", "loop.day2m.documents", "/out"], check=True)
    for d, when in (("home/Desktop", 1), ("shared/documents", 0), ("shared", 0)): os.utime(desk / d, (contacts.STAFF_SINCE + 10 * 86400 + 9 * 3600 + 31 * 60 + when,) * 2)          # Thursday, 6:31 PM: the last file was put there, the list was thrown away
    shutil.copyfile(world / "values.json", out / "values.json"); put("facts.json", {"seed": old["seed"], "facts": []}); put("arrivals.json", {"mail_rules": {}, "file_rules": {}, "pull": None, "arrivals": []}); put("jobs.json", {"jobs": [], "day2": jobs.jobs(), "spare": jobs.spare()}); put("old_mails.json", made); put("evidence.json", evidence.make(take, out, v))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip(); sums = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file() and p.name != "world.json"}
    # without `user`: then every program of this branch and of the runner takes the museum's person, edda, and up.sh the museum's name for the computer
    put("world.json", {"seed": old["seed"], "package": "loop.day2m", "with": ["loop.long", "loop.day2"], "day": 2, "version": 2, "after": take.name, "commit": git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "--", "loop/world", "loop/long", "loop/day2", "loop/day2m") else ""), "instruction": INSTRUCTION, "sim_start": START, "limit_minutes": 15, "sha256": sums}); return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--world", type=Path, default=WORLD); ap.add_argument("--take", type=Path, default=TAKE); ap.add_argument("--out", type=Path, default=OUT); ap.add_argument("--like", type=Path); a = ap.parse_args(); print(build(a.world, a.take, a.out, a.like))
