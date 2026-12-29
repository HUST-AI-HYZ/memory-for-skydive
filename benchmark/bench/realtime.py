"""Cut a recording that ran in real time (loop/record) into the batches that every memory gets.

  BENCH_STREAM=runs/<take> python -m bench.realtime           reads ticks.jsonl and frames/ of the take, writes batches/

The memories look at the screen every two seconds, as the released integrations of memory-for-skydive do while an agent works;
an agent acts about that often. A look is kept if the screen has changed, by the released rule (one of 16 x 9 tiles differs by
more than 3 of 255). Six kept frames are one batch, fewer if the oldest has waited for 45 seconds, and there is no pause between
two batches and no limit for a day. All of this is the released watcher() with other numbers, see batching.py.

batches/watcher.json says what the released watcher for people would have kept, which looks every four seconds and waits for 90
seconds after each batch. Nothing is made from it; evidence.py tells which facts it would have missed.
"""
from __future__ import annotations

import hashlib, json, sys
from datetime import datetime

from .batching import cut
from .paths import STREAM, watch

EVERY = 2.0
RULES = {"GAP": 0.0, "DAILY_MAX": 0}                         # what differs from the released watcher, besides EVERY


def when(row: dict) -> float:
    return datetime.fromisoformat(row["t"].replace("Z", "+00:00")).timestamp()


def ticks() -> list[dict]:
    """Every look of the recorder, about two in a second. The name of a frame is the one in frames/."""
    return [{**r, "frame": r["frame"].removeprefix("frames/")} for r in map(json.loads, (STREAM / "ticks.jsonl").read_text(encoding="utf-8").splitlines())]


def looks(rows: list[dict], every: float) -> list[dict]:
    """What somebody sees who looks every so many seconds: at each of these moments the last screen that was recorded."""
    out = []; at = when(rows[0]); i = 0; end = when(rows[-1])
    while at <= end + 1e-6:
        while i + 1 < len(rows) and when(rows[i + 1]) <= at + 1e-6:
            i += 1
        if not out or out[-1]["n"] != rows[i]["n"]:
            out.append(rows[i])
        at += every
    return out


def main() -> None:
    mw = watch(); rows = ticks(); out = STREAM / "batches"; out.mkdir(exist_ok=True); fields = ("n", "t", "frame", "sha256", "title"); hours = (when(rows[-1]) - when(rows[0])) / 3600
    seen = looks(rows, EVERY); groups, count = cut(seen, rules=RULES); person = looks(rows, mw.EVERY); theirs, count2 = cut(person)
    with (out / "day_1.jsonl").open("w", encoding="utf-8") as f:
        for i, b in enumerate(groups, 1):
            f.write(json.dumps({"id": f"b{i:04d}", "day": 1, "occurred_at": seen[b[0]]["t"], "end_at": seen[b[-1]]["t"], "frames": [{k: seen[n][k] for k in fields} for n in b]}, ensure_ascii=False) + "\n")
    whole = {"frames": len({r["frame"] for r in rows}), "distinct_images": len({r["sha256"] for r in rows}), "kept_frames": count["kept"], "skipped_by_title": count["skipped"], "batches": len(groups), "images_sent": sum(map(len, groups))}
    summary = {"rules": {"every_s": EVERY, "batch": mw.BATCH, "gap_s": RULES["GAP"], "flush_s": mw.FLUSH, "tile_diff": mw.DIFF, "daily_max": RULES["DAILY_MAX"]}, "days": {"1": {"from": rows[0]["t"], "to": rows[-1]["t"], "hours": round(hours, 3), "batches_per_hour": round(len(groups) / hours, 1) if hours else 0, **whole}}, "total": whole}
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    (out / "watcher.json").write_text(json.dumps({"rules": {"every_s": mw.EVERY, "batch": mw.BATCH, "gap_s": mw.GAP, "flush_s": mw.FLUSH, "tile_diff": mw.DIFF, "daily_max": mw.DAILY_MAX}, "kept_frames": count2["kept"], "batches": len(theirs), "images_sent": sum(map(len, theirs)), "frames": sorted({person[n]["frame"] for b in theirs for n in b})}, indent=1))
    freeze(); print(json.dumps(summary["days"]["1"])); print(f"the released watcher for people: {len(theirs)} batches with {sum(map(len, theirs))} frames")


def freeze() -> None:
    """The checksums of everything that a run is made from. bench.freeze --check looks at them before every run."""
    files = [STREAM / "ticks.jsonl", *sorted((STREAM / "batches").glob("*.json*")), *(p for p in (STREAM / "ocr.jsonl", STREAM / "evidence.json") if p.exists())]
    (STREAM / "FILES.sha256").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(STREAM)}\n" for p in files))


if __name__ == "__main__":
    sys.exit(main())
