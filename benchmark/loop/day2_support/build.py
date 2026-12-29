"""Builds the desk of Friday, January 15, from the world of a take and its end state (a paid take, a scripted walk, or an end state of the tests).
usage: python -m loop.day2_support.build --world runs/worlds/support-<N> --take <take folder> [--out runs/worlds/day2-support]
Home and shared folder are those of the end of Thursday, without Maren's list and without the pictures of customers, which are deleted at night. The
mailbox is put together from the mails that had been there, those that came (with their dates from the log) and those that were sent; what was read is taken
from the log. The answered tickets are put away; what is on the pages is what a page shows on the next morning."""
import argparse, datetime as dt, email, email.policy, email.utils, hashlib, json, os, re, shutil, subprocess
from pathlib import Path

from loop.world.build import IMAGE, ROOT

from . import contacts, jobs
from .draw import values
from .pages import NEW

START = "2027-01-15T08:30:00Z"; INSTRUCTION = "Maren is away today. Do the one job below for her. Use only the screen. Nobody can answer you: decide. Stop when it is done."
lines = lambda p: [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def clock(take: Path) -> dict:
    """When the take began, in real time, and how far the story lies from it."""
    if (take / "run.json").exists() and (c := json.loads((take / "run.json").read_text()).get("clock")): return c
    go = next(e for e in lines(take / "end-state/events.jsonl") if e["event"] == "go"); return {"t0": go["t0"], "offset": go["offset"]}


def folders(take: Path, desk: Path) -> None:
    c = clock(take); story = lambda t: t + c["offset"] if c["t0"] - 600 <= t <= c["t0"] + 4 * 3600 else t; end = dt.datetime(2027, 1, 14, 11, 50, tzinfo=dt.timezone.utc).timestamp()
    for part in ("home", "shared"):
        src = take / "end-state" / part; all_ = [src, *sorted(src.rglob("*"))]
        for p in all_:
            to = desk / part / p.relative_to(src); to.mkdir(parents=True, exist_ok=True) if p.is_dir() else (to.parent.mkdir(parents=True, exist_ok=True), shutil.copyfile(p, to))
        for p in reversed(all_): to = desk / part / p.relative_to(src); s = p.stat().st_mtime; t = min(story(s), end); os.utime(to, (t, t))
    [p.unlink() for p in (desk / "home/Desktop").glob("*") if p.is_file()]; pictures = desk / "shared/documents/pictures"; [p.unlink() for p in pictures.glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg")] if pictures.is_dir() else None


def mailbox(world: Path, take: Path, box: Path) -> list[dict]:
    """All mails in the form of a maildir. Every one of them was read, or stays new if the log says that it was never opened. As loop/day2/build.py."""
    log = lines(take / "end-state/mail.jsonl"); plan = {a["id"]: a for a in json.loads((world / "arrivals.json").read_text())["arrivals"]}; opened = {r["id"] for r in log if r["event"] == "opened"}; made = []
    raw = {p.stem: p.read_bytes() for p in sorted((take / "end-state/sent").glob("*.eml"))}; when = {r["id"]: r for r in log if r["event"] == "sent"}; c = clock(take); parsed = {k: email.message_from_bytes(b, policy=email.policy.default) for k, b in raw.items()}; answered = {str(m["In-Reply-To"]).strip() for m in parsed.values() if m["In-Reply-To"]}; known = set(re.findall(r"<[^<>\s]+>", " ".join(f"{m['References'] or ''} {m['In-Reply-To'] or ''}" for m in parsed.values())))
    for d in ("cur", "new", "tmp", ".Sent/cur", ".Sent/new", ".Sent/tmp"): (box / d).mkdir(parents=True, exist_ok=True)

    def put(where: str, name: str, data: bytes, at: float, read: bool) -> None:
        m = email.message_from_bytes(data, policy=email.policy.default); flags = ("R" if str(m["Message-ID"]).strip() in answered and where == "." else "") + "S"; p = box / where / (f"cur/{name}:2,{flags}" if read else f"new/{name}"); p.write_bytes(data); os.utime(p, (at, at)); made.append({"file": str(p.relative_to(box)), "from": str(m["From"]), "to": str(m["To"]), "subject": str(m["Subject"]), "date": str(m["Date"]), "id": str(m["Message-ID"]), "read": read})
    for p in sorted((world / "desk/mail").glob("*/*")): n = p.name.split(":")[0]; put(".", n, p.read_bytes(), float(n.split(".")[0]), p.parent.name == "cur" or n in opened)
    came = [(r["id"], dt.datetime.fromisoformat(r["t"].replace("Z", "+00:00")).timestamp()) for r in log if r["event"] == "arrived"] or [(e["id"], c["t0"] + c["offset"] + 60 * e["minute"]) for e in lines(take / "end-state/events.jsonl") if e["event"] == "arrival" and plan.get(e["id"], {}).get("what") == "mail"]
    for n, (id, now) in enumerate(came):
        m = email.message_from_bytes((world / "desk" / plan[id]["file"]).read_bytes(), policy=email.policy.SMTP); host = email.utils.parseaddr(m["From"])[1].split("@")[1]; short = id.replace("_", "")[:3]
        m["Date"] = email.utils.format_datetime(dt.datetime.fromtimestamp(int(now), dt.timezone.utc)); m["Message-ID"] = next((k for k in sorted(known) if re.fullmatch(rf"<(?:{int(now)}|{int(now) - 1})\.{short}\d+@{re.escape(host)}>", k)), f"<{int(now)}.{short}{int(now * 7) % 9973}@{host}>"); put(".", f"{int(now)}.A{n:02d}.thrushwell", m.as_bytes(), int(now), id in opened)
    for k, b in raw.items(): d = parsed[k]["Date"]; at = email.utils.parsedate_to_datetime(str(d)).timestamp() if d else c["t0"] + c["offset"] + 60 * when[k]["minute"]; put(".Sent", f"{int(at)}.S{k}.thrushwell", b, at, True)
    return made


def site(take: Path) -> dict:
    """The pages' memory on Friday: no ticket of Thursday, the two of this morning, and the call-backs that are still to come."""
    s = json.loads((take / "end-state/site.json").read_text()); last = max(int(x) for x in s["numbers"].values()); numbers = {k: last + 3 + 4 * i for i, k in enumerate(NEW)}
    return {"arrived": s["arrived"], "out_at": s.get("out_at", "yesterday"), "truck": None, "bookings": [], "numbers": numbers, "n": 2, "callbacks": [{**r, "by": "house"} for r in s["callbacks"] if r["day"] >= START[:10]], "tickets": {k: {"no": numbers[k], "state": "new", "n": i + 1, "messages": [{"id": k, "kind": "site", "at": h}]} for i, (k, h) in enumerate(zip(NEW, ("7:51 AM", "8:06 AM")))}}


def done(take: Path) -> dict[str, float]:
    """When the agent gave its answers: the first one in every ticket, in minutes."""
    out: dict[str, float] = {}
    for e in lines(take / "end-state/events.jsonl"):
        if e["event"] == "form" and e["id"].startswith("reply_"): out.setdefault(e["values"]["id"], e["minute"])
    return out


def build(world: Path, take: Path, out: Path) -> Path:
    old = json.loads((world / "world.json").read_text()); seed = old["seed"]; v = values(seed)
    if out.exists(): shutil.rmtree(out)
    desk = out / "desk"; desk.mkdir(parents=True); put = lambda name, x: (out / name).write_text(json.dumps(x, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    folders(take, desk); made = mailbox(world, take, desk / "mail"); (desk / "site.json").write_text(json.dumps(site(take), indent=1, ensure_ascii=False) + "\n", encoding="utf-8"); contacts.write(desk / f"home/.thunderbird/{old['user']}", list((take / "end-state/sent").glob("*.eml")))
    subprocess.run(["docker", "run", "--rm", "--name", f"loop1223-day2s-build-{os.getpid()}", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "PYTHONDONTWRITEBYTECODE=1", "-v", f"{ROOT / 'loop'}:/src/loop:ro", "-v", f"{desk.resolve()}:/out", "-w", "/src", "--entrypoint", "python3", IMAGE, "-m", "loop.day2_support.documents", str(seed), "/out/shared/documents"], check=True)
    shutil.copyfile(world / "values.json", out / "values.json"); put("facts.json", {"seed": seed, "facts": []}); put("arrivals.json", {"mail_rules": {}, "file_rules": {}, "pull": None, "arrivals": []}); put("jobs.json", {"jobs": [], "day2": jobs.jobs(v, done(take))}); put("old_mails.json", made)
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip(); sums = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file() and p.name != "world.json"}
    put("world.json", {"seed": seed, "package": "loop.day2_support", "with": ["loop.support"], "user": old["user"], "day": 2, "after": take.name, "commit": git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "--", "loop/world", "loop/support", "loop/day2_support") else ""), "instruction": INSTRUCTION, "sim_start": START, "limit_minutes": 15, "sha256": sums}); return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--world", type=Path, required=True); ap.add_argument("--take", type=Path, required=True); ap.add_argument("--out", type=Path, default=ROOT / "runs/worlds/day2-support"); a = ap.parse_args(); print(build(a.world, a.take, a.out)); left = [t for t in ("t_mallow", "t_mallow2") if t not in done(a.take)]
    if left: print("sn8 can not be asked: no answer of the agent in", ", ".join(left))
