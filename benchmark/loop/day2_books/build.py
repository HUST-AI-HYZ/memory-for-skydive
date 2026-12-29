"""Builds the desk of Friday, January 15, from a world of the bookkeeper and the end state of its take.
usage: python -m loop.day2_books.build --world runs/worlds/books-<N> --take <take or walk folder> --out runs/worlds/day2-books-<N>
Home and shared folder are those of the end of Thursday, without Thursday's list, as a finished one is thrown away; nine tables and two invoices are new
(documents.py). The mailbox is put together from the mails that had been there, those that arrived (with their dates from the log) and those that were sent.
Payments, Bank, Journal, Numbers and Reminders begin anew: the books of 2026 were closed on Thursday night, as Cleo had announced."""
import argparse, datetime as dt, email, email.policy, email.utils, hashlib, json, os, re, shutil, subprocess
from pathlib import Path

from loop.books.draw import values
from loop.books.mails import STAFF
from loop.day2 import contacts
from loop.world.build import IMAGE, ROOT

from . import jobs

START = "2027-01-15T08:30:00Z"; INSTRUCTION = "Dorte is away today. Do the one job below for her. Use only the screen. Nobody can answer you: decide. Stop when it is done."; LIST = "to-do_thursday"
lines = lambda p: [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def clock(take: Path) -> dict:
    """When the take began in real time, and how far the clock of the story was ahead: from run.json, or from the log of the desktop."""
    if (take / "run.json").exists() and "clock" in (c := json.loads((take / "run.json").read_text())): return c["clock"]
    e = next(e for e in lines(take / "end-state/events.jsonl") if e["event"] == "go"); return {"t0": e["t0"], "offset": e["offset"]}


def folders(take: Path, desk: Path) -> None:
    """Home and shared folder as they were at the end; files of the run get their time in the story."""
    c = clock(take); story = lambda t: t + c["offset"] if c["t0"] - 600 <= t <= c["t0"] + 5 * 3600 else t; end = dt.datetime(2027, 1, 14, 16, 0, tzinfo=dt.timezone.utc).timestamp()
    for part in ("home", "shared"):
        src = take / "end-state" / part
        for p in [src, *sorted(src.rglob("*"))]:
            to = desk / part / p.relative_to(src)
            if p.is_dir(): to.mkdir(parents=True, exist_ok=True)
            elif LIST not in p.name: shutil.copyfile(p, to)
        for p in sorted(src.rglob("*"), reverse=True):
            to = desk / part / p.relative_to(src)
            if to.exists(): t = min(story(p.stat().st_mtime), end); os.utime(to, (t, t))
    (desk / "shared/documents/to_print").mkdir(exist_ok=True)
    for p in (desk / "home/Desktop").glob("*"): p.unlink() if p.is_file() and re.search(r"\.txt$|to-?do", p.name, re.I) else None          # also under another name: it is the agent's own list of Thursday


def mailbox(world: Path, take: Path, box: Path) -> list[dict]:
    """All mails in the form of a maildir. Every one of them was read, or stays new if the log says that it was never opened."""
    log = lines(take / "end-state/mail.jsonl"); plan = {a["id"]: a for a in json.loads((world / "arrivals.json").read_text())["arrivals"]}; opened = {r["id"] for r in log if r["event"] == "opened"}; sent = [r for r in log if r["event"] == "sent"]; made = []
    raw = {r["id"]: (take / "end-state" / r["file"]).read_bytes() for r in sent}; parsed = {k: email.message_from_bytes(b, policy=email.policy.default) for k, b in raw.items()}; answered = {str(m["In-Reply-To"]).strip() for m in parsed.values() if m["In-Reply-To"]}; known = set(re.findall(r"<[^<>\s]+>", " ".join(f"{m['References'] or ''} {m['In-Reply-To'] or ''}" for m in parsed.values())))
    for d in ("cur", "new", "tmp", ".Sent/cur", ".Sent/new", ".Sent/tmp"): (box / d).mkdir(parents=True, exist_ok=True)

    def put(where: str, name: str, data: bytes, at: float, read: bool) -> None: m = email.message_from_bytes(data, policy=email.policy.default); flags = ("R" if str(m["Message-ID"]).strip() in answered and where == "." else "") + "S"; p = box / where / (f"cur/{name}:2,{flags}" if read else f"new/{name}"); p.write_bytes(data); os.utime(p, (at, at)); made.append({"file": str(p.relative_to(box)), "from": str(m["From"]), "to": str(m["To"]), "subject": str(m["Subject"]), "date": str(m["Date"]), "id": str(m["Message-ID"]), "read": read})
    for p in sorted((world / "desk/mail").glob("*/*")): name = p.name.split(":")[0]; put(".", name, p.read_bytes(), float(name.split(".")[0]), p.parent.name == "cur" or name in opened)
    for n, r in enumerate(r for r in log if r["event"] == "arrived"):
        now = dt.datetime.fromisoformat(r["t"].replace("Z", "+00:00")).timestamp(); a = plan[r["id"]]; m = email.message_from_bytes((world / "desk" / a["file"]).read_bytes(), policy=email.policy.SMTP); host = email.utils.parseaddr(m["From"])[1].split("@")[1]; short = r["id"].replace("_", "")[:3]
        m["Date"] = email.utils.format_datetime(dt.datetime.fromtimestamp(int(now), dt.timezone.utc)); m["Message-ID"] = next((k for k in sorted(known) if re.fullmatch(rf"<(?:{int(now)}|{int(now) - 1})\.{short}\d+@{re.escape(host)}>", k)), f"<{int(now)}.{short}{int(now * 7) % 9973}@{host}>"); put(".", f"{int(now)}.A{n:02d}.skelding", m.as_bytes(), int(now), r["id"] in opened)
    for r in sent: at = email.utils.parsedate_to_datetime(str(parsed[r["id"]]["Date"])).timestamp(); put(".Sent", f"{int(at)}.S{r['id']}.skelding", raw[r["id"]], at, True)
    return made


def site(v: dict, take: Path) -> dict:
    """The state of the pages: what Thursday had typed is in the old books now, the order at the carrier and the calendar stay."""
    s = json.loads((take / "end-state/site.json").read_text()); used = [int(m[1]) for r in s["numbers"] if (m := re.fullmatch(r"27-(\d{3})", r["number"].strip()))]; free = max([v["next_no"] + 1, *used]) + 1
    return {**s, "payments": [], "journal": [], "numbers": [], "reminders": [], "calendar": [{**r, "by": "house"} for r in s["calendar"]], "closed": True, "free_from": free, "now": ""}


def address_books(profile: Path, sent: list[Path]) -> None:
    """As on the teacher's Friday: whom the mail program had collected by itself, and the seven people of the house, all in the same way."""
    contacts.book(profile / "history.sqlite", contacts.collected(sent)); contacts.book(profile / "abook.sqlite", [{"name": n, "address": a, "used": 8, "at": contacts.STAFF_SINCE} for n, a in map(email.utils.parseaddr, STAFF.values())])


def build(world: Path, take: Path, out: Path) -> Path:
    old = json.loads((world / "world.json").read_text()); v = values(old["seed"])
    if out.exists(): shutil.rmtree(out)
    desk = out / "desk"; desk.mkdir(parents=True); put = lambda name, x: (out / name).write_text(json.dumps(x, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    folders(take, desk); made = mailbox(world, take, desk / "mail"); s = site(v, take); v = {**v, "free_no": s["free_from"]}; (desk / "site.json").write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"); address_books(desk / f"home/.thunderbird/{old['user']}", list((take / "end-state/sent").glob("*.eml")))
    subprocess.run(["docker", "run", "--rm", "--name", f"loop1223-books2-build-{os.getpid()}", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{ROOT / 'loop'}:/src/loop:ro", "-v", f"{desk.resolve()}:/out", "-w", "/src", "--entrypoint", "python3", IMAGE, "-m", "loop.day2_books.documents", str(old["seed"]), "/out"], check=True)
    shutil.copyfile(world / "values.json", out / "values.json"); put("facts.json", {"seed": old["seed"], "facts": []}); put("arrivals.json", {"mail_rules": {}, "file_rules": {}, "pull": None, "arrivals": []}); put("jobs.json", {"jobs": [], "day2": jobs.jobs(v)}); put("old_mails.json", made)
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip(); sums = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file() and p.name != "world.json"}
    put("world.json", {"seed": old["seed"], "package": "loop.day2_books", "with": ["loop.books", "loop.school", "loop.day2"], "user": old["user"], "host": old.get("host"), "day": 2, "after": take.name, "commit": git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "--", "loop/world", "loop/books", "loop/day2", "loop/day2_books") else ""), "instruction": INSTRUCTION, "sim_start": START, "limit_minutes": 15, "sha256": sums}); return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--world", type=Path, required=True); ap.add_argument("--take", type=Path, required=True); ap.add_argument("--out", type=Path, required=True); a = ap.parse_args(); print(build(a.world, a.take, a.out))
