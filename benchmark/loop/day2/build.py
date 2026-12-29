"""Builds the desk of Friday, January 15, from the world of the take and its end state.
usage: python -m loop.day2.build [--take runs/school-take-01] [--world runs/worlds/school-932596038] [--out runs/worlds/day2-school-e] [--like <an older desk>] [--wave b|c|d|e]
Home and shared folder are those of the end of day 1. The mailbox is put together from the mails that had been there, those that arrived (with
their dates from the log) and those that were sent; the take kept no copy of it, so what was read or answered is taken from the log."""
import argparse, datetime as dt, email, email.policy, email.utils, hashlib, json, os, re, shutil, subprocess
from pathlib import Path

from loop.school import pages as school
from loop.world.build import IMAGE, ROOT

from . import contacts, harder, jobs, more, wave2
from .points import points
from .draw import values

START = "2027-01-15T08:30:00Z"; BASE = ROOT / "runs"
INSTRUCTION = "Tessa is away today. Do the one job below for her. Use only the screen. Nobody can answer you: decide. Stop when it is done."
OFFICE = [("2027-01-21", "3:30 to 4:15 PM", "Finn Sorrel writes the test in circuits", "Lab 2", "Tessa"), ("2027-03-24", "10:00 to 11:30 AM", "Class from Tillerby, magnets", "Lab 1", "Tessa")]          # what the office enters as soon as it has the mails of Thursday
NEW = ("home/Documents/8C/8C_benches_01.ods", "home/Documents/8C/8C_coach_01.ods", "shared/documents/9A_test_light.odt", "shared/documents/note_heater.odt")          # made by documents.py
lines = lambda p: [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]


LIST = "home/Desktop/to-do_thursday.txt"; wave2_table = "home/Documents/8C/8C_magnets_01.ods"
TABLES = {wave2_table: (14, 18, 30)}; HARDER = {"home/Documents/8C/8C_sportsday_01.ods": (14, 18, 15), "shared/documents/trip_costs_01.ods": (14, 18, 10), "shared/documents/rooms_monday_01.ods": (14, 18, 25), "shared/documents/bottles_found_01.ods": (15, 8, 5), "shared/documents/tillerby_test_01.ods": (15, 7, 55)}          # tables that lie ready in loop/day2/files: day in January, hour, minute
def folders(take: Path, desk: Path) -> None:
    """Home and shared folder. What was saved in the take has the real time of that night; it gets the time of the story."""
    c = json.loads((take / "run.json").read_text())["clock"]; story = lambda t: t + c["offset"] if c["t0"] - 600 <= t <= c["t0"] + 4 * 3600 else t; end = dt.datetime(2027, 1, 14, 10, 58, tzinfo=dt.timezone.utc).timestamp()
    for part in ("home", "shared"):
        src = take / "end-state" / part
        for p in [src, *sorted(src.rglob("*"))]:
            to = desk / part / p.relative_to(src)
            if p.is_dir(): to.mkdir(parents=True, exist_ok=True)
            else: shutil.copyfile(p, to)
        for p in sorted(src.rglob("*"), reverse=True): to = desk / part / p.relative_to(src); t = min(story(p.stat().st_mtime), end) if p.stat().st_mtime < c["t0"] + 4 * 3600 else p.stat().st_mtime; os.utime(to, (t, t))
    (desk / "shared/documents/labels").rmdir() if (desk / "shared/documents/labels").is_dir() and not any((desk / "shared/documents/labels").iterdir()) else None          # an empty folder that was left when Jo took her drawings away


def mailbox(world: Path, take: Path, box: Path) -> list[dict]:
    """All mails in the form of a maildir. Every one of them was read, or stays new if the log says that it was never opened."""
    log = lines(take / "end-state/mail.jsonl"); plan = {a["id"]: a for a in json.loads((world / "arrivals.json").read_text())["arrivals"]}; opened = {r["id"] for r in log if r["event"] == "opened"}; sent = [r for r in log if r["event"] == "sent"]; made = []
    raw = {r["id"]: (take / "end-state" / r["file"]).read_bytes() for r in sent}; parsed = {k: email.message_from_bytes(b, policy=email.policy.default) for k, b in raw.items()}; answered = {str(m["In-Reply-To"]).strip() for m in parsed.values() if m["In-Reply-To"]}; known = set(re.findall(r"<[^<>\s]+>", " ".join(f"{m['References'] or ''} {m['In-Reply-To'] or ''}" for m in parsed.values())))
    for d in ("cur", "new", "tmp", ".Sent/cur", ".Sent/new", ".Sent/tmp"): (box / d).mkdir(parents=True, exist_ok=True)

    def put(where: str, name: str, data: bytes, at: float, read: bool) -> None:
        m = email.message_from_bytes(data, policy=email.policy.default); flags = ("R" if str(m["Message-ID"]).strip() in answered and where == "." else "") + "S"; p = box / where / (f"cur/{name}:2,{flags}" if read else f"new/{name}"); p.write_bytes(data); os.utime(p, (at, at)); made.append({"file": str(p.relative_to(box)), "from": str(m["From"]), "to": str(m["To"]), "subject": str(m["Subject"]), "date": str(m["Date"]), "id": str(m["Message-ID"]), "read": read})
    for p in sorted((world / "desk/mail").glob("*/*")): name = p.name.split(":")[0]; put(".", name, p.read_bytes(), float(name.split(".")[0]), p.parent.name == "cur" or name in opened)
    for n, r in enumerate(r for r in log if r["event"] == "arrived"):
        now = dt.datetime.fromisoformat(r["t"].replace("Z", "+00:00")).timestamp(); a = plan[r["id"]]; m = email.message_from_bytes((world / "desk" / a["file"]).read_bytes(), policy=email.policy.SMTP); host = email.utils.parseaddr(m["From"])[1].split("@")[1]; short = r["id"].replace("_", "")[:3]
        m["Date"] = email.utils.format_datetime(dt.datetime.fromtimestamp(int(now), dt.timezone.utc)); m["Message-ID"] = next((k for k in sorted(known) if re.fullmatch(rf"<(?:{int(now)}|{int(now) - 1})\.{short}\d+@{re.escape(host)}>", k)), f"<{int(now)}.{short}{int(now * 7) % 9973}@{host}>")
        if a.get("reply"):
            q = next(parsed[s["id"]] for s in sent if a["reply"].split(":")[1] in s["rules"]); del m["Subject"]; m["Subject"] = r["subject"]; m["In-Reply-To"] = m["References"] = str(q["Message-ID"])
        put(".", f"{int(now)}.A{n:02d}.marlsbeck", m.as_bytes(), int(now), r["id"] in opened)
    for r in sent: at = email.utils.parsedate_to_datetime(str(parsed[r["id"]]["Date"])).timestamp(); put(".Sent", f"{int(at)}.S{r['id']}.marlsbeck", raw[r["id"]], at, True)
    return made


def site(take: Path) -> dict:
    """The orders and bookings of the end of day 1. What was on Thursday is over; the office has entered what it was asked to."""
    s = json.loads((take / "end-state/site.json").read_text()); s["bookings"] = [r for r in s["bookings"] if r["day"] >= START[:10]]; n = max(r["id"] for r in s["bookings"]) + 1
    s["bookings"] = [{**r, "by": "house"} for r in s["bookings"]] + [dict(id=n + i, day=d, time=t, what=w, where=p, people="", who=who, by="house") for i, (d, t, w, p, who) in enumerate(OFFICE)]; s["trays"] = []; s.pop("now", None); return s


def build(world: Path, take: Path, out: Path, like: Path | None = None, wave: str = "e") -> Path:
    """`wave`: b is the desk of the first twelve jobs, on which Thursday's list still lies; c that of the control wave t0, without the list, as a finished one is
    thrown away; d that of the second wave: c and one new table, 8C_magnets_01.ods; e that of the harder candidates: d and five more tables.
    `like`: a desk that was built before; the four new documents are taken from there byte for byte, because the program that makes them writes the time into them."""
    old = json.loads((world / "world.json").read_text()); v = values(old["seed"]); jobs.fits(v); more.fits(v); harder.fits(v); assert all(school.day_of(f"{m} {d}") for m, d in (("January", 20), ("March", 12)))
    if out.exists(): shutil.rmtree(out)
    desk = out / "desk"; desk.mkdir(parents=True); put = lambda name, x: (out / name).write_text(json.dumps(x, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    folders(take, desk); None if wave == "b" else (desk / LIST).unlink(); made = mailbox(world, take, desk / "mail"); (desk / "site.json").write_text(json.dumps(site(take), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, when in ({"d": TABLES, "e": TABLES | HARDER}.get(wave, {})).items(): to = desk / name; shutil.copyfile(Path(__file__).parent / "files" / to.name, to); at = dt.datetime(2027, 1, *when, tzinfo=dt.timezone.utc).timestamp(); os.utime(to, (at, at))
    contacts.write(desk / f"home/.thunderbird/{old['user']}", list((take / "end-state/sent").glob("*.eml")))
    if like: [shutil.copy2(like / "desk" / f, desk / f) for f in NEW]
    else: subprocess.run(["docker", "run", "--rm", "--name", f"loop1223-day2w-build-{os.getpid()}", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{ROOT / 'loop'}:/src/loop:ro", "-v", f"{desk.resolve()}:/out", "-w", "/src", "--entrypoint", "python3", IMAGE, "-m", "loop.day2.documents", "/out"], check=True)
    shutil.copyfile(world / "values.json", out / "values.json"); put("facts.json", {"seed": old["seed"], "facts": []}); put("arrivals.json", {"mail_rules": {}, "file_rules": {}, "pull": None, "arrivals": []}); put("jobs.json", {"b": lambda: {"jobs": [], "day2": jobs.jobs()}, "c": lambda: {"jobs": [], "day2": jobs.jobs() + more.jobs(), "points": {j["id"]: points(j["id"]) for j in jobs.jobs()}}, "d": lambda: {"jobs": [], "day2": wave2.jobs(), "spare": wave2.spare()}, "e": lambda: {"jobs": [], "day2": harder.jobs()}}[wave]()); put("old_mails.json", made)
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip(); sums = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file() and p.name != "world.json"}
    put("world.json", {"seed": old["seed"], "package": "loop.day2", "with": ["loop.school"], "user": "tessa", "day": 2, "after": take.name, "commit": git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "--", "loop/world", "loop/school", "loop/day2") else ""), "instruction": INSTRUCTION, "sim_start": START, "limit_minutes": 15, "sha256": sums}); return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--world", type=Path, default=BASE / "worlds/school-932596038"); ap.add_argument("--take", type=Path, default=BASE / "school-take-01"); ap.add_argument("--out", type=Path, default=ROOT / "runs/worlds/day2-school-e"); ap.add_argument("--like", type=Path); ap.add_argument("--wave", choices="bcde", default="e"); a = ap.parse_args(); print(build(a.world, a.take, a.out, a.like, a.wave))
