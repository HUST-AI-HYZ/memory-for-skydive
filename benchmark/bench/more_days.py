"""Join a later recording to a finished one, so that a run can write the first, be asked, and go on writing (bench/hold.py, "write").

  python -m bench.more_days <first recording> <later recording> <new folder> [--day 2]      both exist already
  python -m bench.more_days <first recording> - <new folder>                                 only the first one: a run can begin with this folder
  python -m bench.more_days - <later recording> <that folder> [--day 2]                      later, while the run waits: adds the day and touches nothing that is there

The new folder holds links to everything of the first recording, unchanged, with its own checksums, and beside it the batches of the later one as batches/day_2.jsonl and their screenshots. Batch ids go on where
the first recording ends (b0363, b0364, ...); "was" keeps the id in the later recording. batches/day_2.sha256 lists the new file and every new screenshot; run.write_on() compares all of them before it writes."""
from __future__ import annotations

import argparse, hashlib, json, re, sys
from pathlib import Path


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rows(folder: Path) -> list[dict]:
    return [json.loads(x) for f in sorted((folder / "batches").glob("day_*.jsonl"), key=lambda f: int(re.findall(r"\d+", f.stem)[0])) for x in f.read_text(encoding="utf-8").splitlines()]


def check(stream: Path, day: int) -> str:
    """Empty if the added day is as it was joined, else what is wrong."""
    mark = stream / "batches" / f"day_{day}.sha256"
    if not mark.exists():
        return f"{mark.name} is missing, see bench/more_days.py"
    listed = [x.split("  ", 1) for x in mark.read_text().splitlines()]; bad = [n for want, n in listed if not (stream / n).exists() or sha(stream / n) != want]; names = {n for _, n in listed}
    file = f"batches/day_{day}.jsonl"; shown = {"frames/" + f["frame"] for b in map(json.loads, (stream / file).read_text(encoding="utf-8").splitlines()) for f in b["frames"]} if (stream / file).exists() else set()
    return f"{len(bad)} files differ or are missing: {bad[:3]}" if bad else f"{len(shown - names)} screenshots are not in the list" if shown - names else "" if file in names else f"{file} is not in the list"


def prepare(first: Path, to: Path) -> dict:
    """Links to everything of the first recording. frames/ and batches/ are folders of their own, so that a day can be added without touching the recording."""
    if to.exists():
        raise SystemExit(f"{to} exists")
    (to / "frames").mkdir(parents=True); (to / "batches").mkdir()
    for f in first.iterdir():
        if f.name not in ("frames", "batches"):
            (to / f.name).symlink_to(f.resolve())
    for sub in ("frames", "batches"):
        for f in (first / sub).iterdir():
            (to / sub / f.name).symlink_to(f.resolve())
    return {"batches": len(rows(to)), "screenshots": sum(len(b["frames"]) for b in rows(to))}


def add(later: Path, to: Path, day: int = 2) -> dict:
    """The list with the checksums is written last, and in one step: run.write_on() refuses a day without it, so nobody can read half a day."""
    file = to / "batches" / f"day_{day}.jsonl"
    if file.exists():
        raise SystemExit(f"{file} exists")
    old, new = rows(to), rows(later); end = old[-1]["end_at"]
    if not new or new[0]["occurred_at"] <= end:
        raise SystemExit(f"the later recording has to begin after {end}" + (f", it begins at {new[0]['occurred_at']}" if new else ", it is empty"))
    n = int(re.findall(r"\d+", old[-1]["id"])[0]); past = 1 + max(f["n"] for b in old for f in b["frames"])      # the later recording counts its screenshots from 0 again, and picture search knows them by this number
    listed = []; out = []; done: set[str] = set()
    for i, b in enumerate(new, 1):
        frames = []
        for f in b["frames"]:
            name = f"day{day}-{f['frame']}" if (to / "frames" / f["frame"]).exists() and not (to / "frames" / f["frame"]).samefile(later / "frames" / f["frame"]) else f["frame"]; link = to / "frames" / name
            if not link.exists():
                link.parent.mkdir(parents=True, exist_ok=True); link.symlink_to((later / "frames" / f["frame"]).resolve())
            if name not in done:                           # every screenshot that the day shows, also one that was there already
                done.add(name); listed.append(f"{sha(link)}  frames/{name}")
            frames.append({**f, "n": f["n"] + past, "n_was": f["n"], "frame": name})
        out.append({**b, "id": f"b{n + i:04d}", "was": b["id"], "day": day, "frames": frames})
    file.write_text("".join(json.dumps(b, ensure_ascii=False) + "\n" for b in out), encoding="utf-8"); file.chmod(0o444)
    part = to / "batches" / f"day_{day}.sha256.part"; part.write_text("\n".join([f"{sha(file)}  batches/{file.name}", *listed]) + "\n"); part.rename(part.with_suffix("")); return {"batches": len(out), "screenshots": sum(len(b["frames"]) for b in out), "first": out[0]["id"], "last": out[-1]["id"]}


def join(first: Path, later: Path, to: Path, day: int = 2) -> dict:
    end = rows(first)[-1]["end_at"]; new = rows(later)
    if not new or new[0]["occurred_at"] <= end:            # before anything is made
        raise SystemExit(f"the later recording has to begin after {end}" + (f", it begins at {new[0]['occurred_at']}" if new else ", it is empty"))
    prepare(first, to); return add(later, to, day)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0]); p.add_argument("first"); p.add_argument("later"); p.add_argument("to", type=Path); p.add_argument("--day", type=int, default=2); a = p.parse_args()
    if a.later == "-":
        print(json.dumps(prepare(Path(a.first), a.to))); sys.exit()
    print(json.dumps(add(Path(a.later), a.to, a.day) if a.first == "-" else join(Path(a.first), Path(a.later), a.to, a.day))); wrong = check(a.to, a.day); print(wrong or "all files are as listed", file=sys.stderr); sys.exit(bool(wrong))
