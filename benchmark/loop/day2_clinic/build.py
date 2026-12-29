"""Builds the desk of Friday, January 15, from the world of a take of the clinic's Thursday and its end state.
usage: python -m loop.day2_clinic.build --world runs/worlds/clinic-<N> --take runs/<take> [--out runs/worlds/day2-clinic]
Home and shared folder are those of the end of day 1, without Thursday's list. The mailbox is put together from the mails that had been there, those that
arrived (with their dates from the log) and those that were sent. The steps are those of the teacher's second day (loop/day2/build.py)."""
import argparse, datetime as dt, email, email.policy, email.utils, hashlib, json, os, re, shutil, subprocess
from pathlib import Path

from loop.clinic import pages as thursday
from loop.clinic.draw import D, values
from loop.world.build import IMAGE, ROOT

from . import contacts, jobs

START = "2027-01-15T08:30:00Z"; LIST = re.compile(r"to-?do", re.I)
INSTRUCTION = "Orla is away today. Do the one job below for her. Use only the screen. Nobody can answer you: decide. Stop when it is done."
MORE = [(D(2, 1), 560, "Duchess: belly", "Poole", "Dr. Ferriby"), (D(2, 1), 640, "Clover: weight", "Teale", "Dr. Ferriby"), (D(2, 1), 910, "Bruno: teeth, a look", "Wray", "Dr. Ferriby"), (D(2, 1), 910, "Radish: claws", "Norcott", "Dr. Strand")]          # what Fern has entered on Thursday afternoon
lines = lambda p: [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def clock(take: Path) -> tuple[float, float, float]:
    """When the take began, by how much the clock of its desktop was shifted, and its last minute."""
    ev = lines(take / "end-state/events.jsonl"); go = next(e for e in ev if e["event"] == "go"); c = json.loads((take / "run.json").read_text())["clock"] if (take / "run.json").exists() else go
    return c["t0"], c["offset"], max(e.get("minute") or 0 for e in (*ev, *lines(take / "end-state/web.jsonl"), *lines(take / "end-state/mail.jsonl")))


def folders(take: Path, desk: Path) -> None:
    """Home and shared folder. What was saved in the take has the real time of that night; it gets the time of the story."""
    t0, off, last = clock(take); story = lambda t: t + off if t0 - 600 <= t <= t0 + 5 * 3600 else t; end = dt.datetime(2027, 1, 14, 8, 30, tzinfo=dt.timezone.utc).timestamp() + (last + 2) * 60
    for part in ("home", "shared"):
        src = take / "end-state" / part
        for p in [src, *sorted(src.rglob("*"))]:
            to = desk / part / p.relative_to(src)
            if p.is_dir(): to.mkdir(parents=True, exist_ok=True)
            else: shutil.copyfile(p, to)
        for p in sorted(src.rglob("*"), reverse=True): to = desk / part / p.relative_to(src); t = p.stat().st_mtime; t = min(story(t), end) if t0 - 600 <= t <= t0 + 5 * 3600 else min(t, end) if t > end + 86400 * 5 else t; os.utime(to, (t, t))
    [p.unlink() for p in (desk / "home").rglob("*.txt") if LIST.search(p.name)]          # a finished list is thrown away; it would hold the notes of the agent
    porch = desk / "shared/documents/porch"; porch.rmdir() if porch.is_dir() and not any(porch.iterdir()) else None


def mailbox(world: Path, take: Path, box: Path) -> list[dict]:
    """All mails in the form of a maildir. Every one of them was read, or stays new if the log says that it was never opened."""
    log = lines(take / "end-state/mail.jsonl"); plan = {a["id"]: a for a in json.loads((world / "arrivals.json").read_text())["arrivals"]}; opened = {r["id"] for r in log if r["event"] == "opened"}; sent = [r for r in log if r["event"] == "sent"]; made = []
    raw = {r["id"]: (take / "end-state/sent" / f"{r['id']}.eml").read_bytes() for r in sent}; parsed = {k: email.message_from_bytes(b, policy=email.policy.default) for k, b in raw.items()}; answered = {str(m["In-Reply-To"]).strip() for m in parsed.values() if m["In-Reply-To"]}; known = set(re.findall(r"<[^<>\s]+>", " ".join(f"{m['References'] or ''} {m['In-Reply-To'] or ''}" for m in parsed.values())))
    for d in ("cur", "new", "tmp", ".Sent/cur", ".Sent/new", ".Sent/tmp"): (box / d).mkdir(parents=True, exist_ok=True)

    def put(where: str, name: str, data: bytes, at: float, read: bool) -> None:
        m = email.message_from_bytes(data, policy=email.policy.default); flags = ("R" if str(m["Message-ID"]).strip() in answered and where == "." else "") + "S"; p = box / where / (f"cur/{name}:2,{flags}" if read else f"new/{name}"); p.write_bytes(data); os.utime(p, (at, at)); made.append({"file": str(p.relative_to(box)), "from": str(m["From"]), "to": str(m["To"]), "subject": str(m["Subject"]), "date": str(m["Date"]), "id": str(m["Message-ID"]), "read": read})
    for p in sorted((world / "desk/mail").glob("*/*")): name = p.name.split(":")[0]; put(".", name, p.read_bytes(), float(name.split(".")[0]), p.parent.name == "cur" or name in opened)
    for n, r in enumerate(r for r in log if r["event"] == "arrived"):
        now = dt.datetime.fromisoformat(r["t"].replace("Z", "+00:00")).timestamp(); a = plan[r["id"]]; m = email.message_from_bytes((world / "desk" / a["file"]).read_bytes(), policy=email.policy.SMTP); host = email.utils.parseaddr(m["From"])[1].split("@")[1]; short = r["id"].replace("_", "")[:3]
        m["Date"] = email.utils.format_datetime(dt.datetime.fromtimestamp(int(now), dt.timezone.utc)); m["Message-ID"] = next((k for k in sorted(known) if re.fullmatch(rf"<(?:{int(now)}|{int(now) - 1})\.{short}\d+@{re.escape(host)}>", k)), f"<{int(now)}.{short}{int(now * 7) % 9973}@{host}>"); put(".", f"{int(now)}.A{n:02d}.ollerfen", m.as_bytes(), int(now), r["id"] in opened)
    for r in sent: at = email.utils.parsedate_to_datetime(str(parsed[r["id"]]["Date"])).timestamp(); put(".Sent", f"{int(at)}.S{r['id']}.ollerfen", raw[r["id"]], at, True)
    return made


def site(take: Path) -> dict:
    """The book, the lines on the cards and the order as they were at the end of day 1. The board of the kennels is wiped; what the pages have changed on Thursday has changed."""
    s = json.loads((take / "end-state/site.json").read_text()); n = max(r["id"] for r in s["bookings"] + s["off"]) + 1; s["bookings"] = [{**r, "by": "house"} for r in s["bookings"]] + [dict(id=n + i, day=d.isoformat(), time=thursday.hour(m), what=w, where=x, people="", who=o, by="house") for i, (d, m, w, o, x) in enumerate(MORE)]; s["kennels"] = {}; s.pop("now", None)
    s["arrived"] = list(dict.fromkeys([*s["arrived"], "rota_page2", "price_page2", "site_page2", "ways_page2", "rota_page3"])); s.setdefault("rota_at", "10:40 AM"); return s


def build(world: Path, take: Path, out: Path) -> Path:
    old = json.loads((world / "world.json").read_text()); v = values(old["seed"]); wrong = jobs.fits(v); assert not wrong, wrong
    if out.exists(): shutil.rmtree(out)
    desk = out / "desk"; desk.mkdir(parents=True); put = lambda name, x: (out / name).write_text(json.dumps(x, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    folders(take, desk); made = mailbox(world, take, desk / "mail"); (desk / "site.json").write_text(json.dumps(site(take), indent=1, ensure_ascii=False) + "\n", encoding="utf-8"); contacts.write(desk / f"home/.thunderbird/{old['user']}", list((take / "end-state/sent").glob("*.eml")))
    subprocess.run(["docker", "run", "--rm", "--name", f"loop1223-day2c-build-{os.getpid()}", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{ROOT / 'loop'}:/src/loop:ro", "-v", f"{desk.resolve()}:/out", "-w", "/src", "--entrypoint", "python3", IMAGE, "-m", "loop.day2_clinic.documents", str(old["seed"]), "/out"], check=True)
    shutil.copyfile(world / "values.json", out / "values.json"); put("facts.json", {"seed": old["seed"], "facts": []}); put("arrivals.json", {"mail_rules": {}, "file_rules": {}, "pull": None, "arrivals": []}); put("jobs.json", {"jobs": [], "day2": jobs.jobs(v)}); put("old_mails.json", made)
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip(); sums = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file() and p.name != "world.json"}
    put("world.json", {"seed": old["seed"], "package": "loop.day2_clinic", "with": ["loop.clinic"], "user": "orla", "host": "ollerfen", "day": 2, "after": take.name, "commit": git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "--", "loop/world", "loop/clinic", "loop/day2_clinic") else ""), "instruction": INSTRUCTION, "sim_start": START, "limit_minutes": 15, "sha256": sums}); return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--world", type=Path, required=True); ap.add_argument("--take", type=Path, required=True); ap.add_argument("--out", type=Path, default=ROOT / "runs/worlds/day2-clinic"); a = ap.parse_args(); print(build(a.world, a.take, a.out))
