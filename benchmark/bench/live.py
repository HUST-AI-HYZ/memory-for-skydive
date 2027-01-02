"""Two uses of one running memory system. Both are off unless their variable is set; evaluate.py serve and clock set them.

  BENCH_LIVE_PORT=<port>   the store answers searches over HTTP on 127.0.0.1 until <run>/ask/stop exists.
                           POST /v1/memory/search {"query", "task"} -> {"context", "id", "tokens"}
  BENCH_CLOCK=<plan.json>  the recording is played at BENCH_CLOCK_SPEED (1 = real time): each batch is given to the system at
                           the minute at which it ended, or as soon as the one before is written. Questions are searched for
                           meanwhile, at the minutes of the plan, in whatever is written by then.
                           Moment "final" is asked after everything is written and the end-of-day step is through.
"""
from __future__ import annotations

import asyncio, json, os, time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .context import finish
from .tokens import count

MARK = "<<<UNTRUSTED MEMORY>>>\n"
WIDE = int(os.environ.get("BENCH_LIVE_SIDE", "4"))        # searches at the same time


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def put(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


async def search(cond: Any, query: str) -> tuple[str, dict, dict]:
    """The search of the exam (run.read_all): same call, same frame, same 4,000 tokens; its own stopwatch, because the runner's is in use by the writing."""
    t = time.monotonic(); cond.info = None; error = {}
    try:
        body = await cond.read(query)                      # what show() leaves in cond.info and cond.returned is read before anything else can run
        info, returned = cond.info, cond.returned
    except Exception as e:  # noqa: BLE001 - an error of the system is an empty context, as in the exam
        body, info, returned, error = "", None, [], {"error": f"{type(e).__name__}: {e}"[:600]}
    seconds = time.monotonic() - t; text, info = finish(body, info)
    return text, {"seconds": round(seconds, 3), "tokens": count(text), **error}, {"returned": returned}


# ---------------------------------------------------------------- searches while the agent works
async def serve(cond: Any, place: Path, desk: Path, port: int) -> None:
    from friday import HEAD                                # the sentence in front of the memory that the agent gets with its task
    gate = asyncio.Semaphore(WIDE); n = [sum(1 for _ in (place / "live.jsonl").open()) if (place / "live.jsonl").exists() else 0]

    async def one(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        status, said = 400, {"error": "bad request"}
        try:
            head = (await reader.readuntil(b"\r\n\r\n")).decode("latin-1"); first = head.split("\r\n")[0].split(" ")
            size = next((int(x.split(":", 1)[1]) for x in head.split("\r\n") if x.lower().startswith("content-length:")), 0); body = await reader.readexactly(size)
            if first[1] == "/health":
                status, said = 200, {"ok": True}
            elif first[0] == "POST" and first[1] == "/v1/memory/search" and str(json.loads(body).get("query", "")).strip():
                x = json.loads(body); n[0] += 1; name = f"live-{n[0]:05d}"; came = time.monotonic()
                async with gate:
                    waited = time.monotonic() - came; text, row, more = await search(cond, str(x["query"]).strip()); text = text and HEAD + text[text.index(MARK) + len(MARK):]
                put(place / "live.jsonl", {"at": now(), "id": name, "task": x.get("task", ""), "query": x["query"], "waited": round(waited, 3), **row, "context": text, **more})
                status, said = (502, {"error": "the memory search failed"}) if "error" in row else (200, {"context": text, "id": name, "tokens": row["tokens"]})
        except (ValueError, IndexError, AttributeError, asyncio.IncompleteReadError, ConnectionError):
            pass
        try:
            out = json.dumps(said, ensure_ascii=False).encode(); writer.write(f"HTTP/1.1 {status} X\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: {len(out)}\r\n\r\n".encode() + out); await writer.drain(); writer.close()
        except ConnectionError:
            pass

    server = await asyncio.start_server(one, "127.0.0.1", port); (place / "live-port").write_text(str(port))
    async with server:
        while not (desk / "stop").exists():
            await asyncio.sleep(2)


# ---------------------------------------------------------------- the recording runs, questions come in between
async def against_the_clock(cond: Any, folder: Path, batches: list[dict], begin: Any, took: Any, log: Any, close_off: Any) -> None:
    plan = json.loads(Path(os.environ["BENCH_CLOCK"]).read_text(encoding="utf-8")); speed = float(os.environ.get("BENCH_CLOCK_SPEED", "1"))
    when = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")); zero = when(batches[0]["occurred_at"]); minute = lambda s: (when(s) - zero).total_seconds() / 60
    ends = [minute(b["end_at"]) for b in batches]; t0 = time.monotonic(); written: list[float] = []; gate = asyncio.Semaphore(WIDE)
    here = lambda: (time.monotonic() - t0) * speed / 60    # minute of the recording
    until = lambda m: asyncio.sleep(max(0.0, t0 + m * 60 / speed - time.monotonic())); out = folder / "clock.jsonl"; out.unlink(missing_ok=True)

    async def ask(q: dict, label: str, m: float | None) -> None:
        if m is not None:
            await until(m)
        due = here()
        async with gate:
            at = here(); have = len(written); arrived = sum(e <= at for e in ends); text, row, more = await search(cond, q["question"])
        put(out, {"at": now(), "id": q["id"], "moment": label, "minute_due": round(m if m is not None else due, 3), "minute": round(at, 3), "arrived": arrived, "written": have, "evidence_written": have > 0 and ends[have - 1] >= q["evidence_minute"] - 1e-3, **row, "context": text, **more})

    async def write() -> None:
        lost = 0
        for i, b in enumerate(batches):
            await until(ends[i]); start = here(); await begin(cond); cond.touched = cond.writes; row = await cond.write(b); await cond.client.check(); written.append(here())
            log(folder / "write_log.jsonl", {"batch": b["id"], "at": now(), "seconds": round(took(cond), 2), "arrived_minute": round(ends[i], 3), "start_minute": round(start, 3), "written_minute": round(written[-1], 3), **row, "given": cond.given})
            lost = lost + 1 if row.get("error") else 0
            if lost == 10:
                raise RuntimeError("10 batches in a row were lost")
    asks = [asyncio.create_task(ask(q, x["label"], x["minute"])) for q in plan["questions"] for x in q["moments"] if x["label"] != "final"]
    try:
        await write(); await asyncio.gather(*asks)
    except BaseException:
        for t in asks:
            t.cancel()
        raise
    put(folder / "clock-end.jsonl", {"recording_minutes": ends[-1], "written_minute": round(written[-1], 3)})
    await close_off(cond, folder, 1, lambda: cond.end_of_day(1)); await close_off(cond, folder, "all", cond.end_of_stream); cond.asks_begin()
    await asyncio.gather(*(ask(q, "final", None) for q in plan["questions"]))
