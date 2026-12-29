"""Cut the frozen frames into the batches watch-along would have sent.

The released watcher() itself runs here. Only its surroundings are replaced: capture() hands out the recorded frame,
front() the recorded window title, and the clock is the simulated one, moving 4 s per sampling point. So the frame
filter, the buffer, the gap, the flush and the daily cap are the shipped code, not a copy of it.

Usage: python -m bench.batching          writes stream/batches/day_N.jsonl and stream/batches/summary.json
"""
from __future__ import annotations

import asyncio, json, sys
from datetime import datetime
from types import SimpleNamespace

from .paths import DAYS, STREAM, watch


def ticks(day: int) -> list[dict]:
    return [json.loads(x) for x in (STREAM / f"ticks_day_{day}.jsonl").read_text().splitlines()]


class Jpeg(bytes):
    """The bytes of a frame that also know which frame they are."""
    n: int


def cut(rows: list[dict], read=lambda r: (STREAM / "frames" / r["frame"]).read_bytes(), rules: dict | None = None) -> tuple[list[list[int]], dict]:
    """Run the released watcher over the frames. Returns the frame numbers of each batch, and its counters. rules: other values
    for its constants, see realtime.py."""
    mw = watch(); pos = -1; batches: list[list[int]] = []
    at = [datetime.fromisoformat(r["t"].replace("Z", "+00:00")) for r in rows]
    cache: dict[str, Jpeg] = {}; sigs: dict[str, object] = {}
    rules = rules or {}; saved = {k: getattr(mw, k) for k in ("front", "capture", "now", "time", "asyncio", "spool", "signature", *rules)}
    state = dict(mw.state)
    mw.state.update({"seen": 0, "kept": 0, "skipped": 0, "sent": 0, "batches": 0, "failed": 0, "paused": False, "day": "", "today": 0, "capped": False})

    def step() -> bool:
        nonlocal pos
        pos += 1
        return pos < len(rows)

    def capture() -> bytes:
        r = rows[pos]; j = Jpeg(cache.setdefault(r["sha256"], read(r))); j.n = pos; j.sha = r["sha256"]
        if len(cache) > 64:
            cache.pop(next(iter(cache)))
        return j

    def signature(jpeg):                                  # the released function; identical frames are decoded once
        if jpeg.sha not in sigs:
            if len(sigs) > 8:
                sigs.pop(next(iter(sigs)))
            sigs[jpeg.sha] = saved["signature"](jpeg)
        return sigs[jpeg.sha]

    class Stop:
        def is_set(self) -> bool:
            return pos >= len(rows)

        async def wait(self) -> None:
            return None

    async def wait_for(coro, timeout):                    # the 4 s sleep between two samples
        coro.close()
        if step():
            raise asyncio.TimeoutError

    async def to_thread(fn, *args):
        return fn(*args)

    mw.front = lambda: ("", rows[pos]["title"]); mw.capture = capture; mw.signature = signature; mw.now = lambda: at[min(pos, len(rows) - 1)]
    mw.time = SimpleNamespace(time=lambda: at[min(pos, len(rows) - 1)].timestamp())
    mw.asyncio = SimpleNamespace(to_thread=to_thread, wait_for=wait_for, TimeoutError=asyncio.TimeoutError)
    for k, v in rules.items():
        setattr(mw, k, v)
    mw.spool = lambda frames: batches.append([j.n for _, _, j in frames])
    try:
        step(); asyncio.run(mw.watcher(Stop()))
        counters = {k: mw.state[k] for k in ("seen", "kept", "skipped", "today")}
    finally:
        for k, v in saved.items():
            setattr(mw, k, v)
        mw.state.clear(); mw.state.update(state)
    return batches, counters


def main() -> None:
    mw = watch(); out = STREAM / "batches"; out.mkdir(parents=True, exist_ok=True)
    summary = {"rules": {"every_s": mw.EVERY, "batch": mw.BATCH, "gap_s": mw.GAP, "flush_s": mw.FLUSH, "tile_diff": mw.DIFF, "daily_max": mw.DAILY_MAX}, "days": {}}
    for day in DAYS:
        rows = ticks(day); batches, c = cut(rows)
        with (out / f"day_{day}.jsonl").open("w") as f:
            for i, b in enumerate(batches):
                f.write(json.dumps({"id": f"d{day}-{i + 1:03d}", "day": day, "occurred_at": rows[b[0]]["t"], "end_at": rows[b[-1]]["t"],
                                    "frames": [{k: rows[n][k] for k in ("n", "t", "frame", "sha256", "title", "block")} for n in b]}) + "\n")
        summary["days"][day] = {"from": rows[0]["t"], "to": rows[-1]["t"], "frames": len(rows), "distinct_images": len({r["sha256"] for r in rows}),
                                "kept_frames": c["kept"], "skipped_by_title": c["skipped"], "batches": len(batches), "images_sent": sum(map(len, batches))}
        print(day, summary["days"][day], flush=True)
    d = summary["days"].values()
    summary["total"] = {k: sum(x[k] for x in d) for k in ("frames", "distinct_images", "kept_frames", "skipped_by_title", "batches", "images_sent")}
    (out / "summary.json").write_text(json.dumps(summary, indent=1)); print("total", summary["total"])


if __name__ == "__main__":
    sys.exit(main())
