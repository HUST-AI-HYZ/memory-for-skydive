"""The shared transcripts of the text track.

The writer model turns every batch of screenshots into text, once per repetition. The result is frozen in
runs/<run>/transcripts/r<rep>.jsonl with a checksum next to it, and every system of the text track reads this one file.
Its cost is booked under the name "transcripts", not to any system.
"""
from __future__ import annotations

import asyncio, hashlib, json, re
from pathlib import Path

from . import prompts
from .client import Client, picture
from .paths import STREAM
from .trace import foreign_lines

NAME = "transcripts"
WINDOWS = " @windows "                                       # in a heading of the looking module (bench/looking.py): its part shows several windows. A transcript never has it


def path(folder: Path, rep: int, more: str = "") -> Path:
    """more: the name of the round in bench/hold.py with which further days are written."""
    return folder / NAME / f"r{rep}{'-' + more if more else ''}.jsonl"


def rows(file: Path) -> dict[str, dict]:
    return {r["batch"]: r for r in map(json.loads, file.read_text(encoding="utf-8").splitlines())} if file.exists() else {}


def load(folder: Path, rep: int, more: str = "") -> dict[str, dict]:
    """batch -> {"text"} or {"error"}. Refuses a file that is not finished or was changed."""
    file = path(folder, rep, more); mark = file.with_suffix(".sha256")
    if not mark.exists() or mark.read_text().split()[0] != hashlib.sha256(file.read_bytes()).hexdigest():
        raise RuntimeError(f"{file} is not finished or has changed")
    return rows(file)


async def make(folder: Path, rep: int, batches: list[dict], client: Client, model: str, parallel: int, more: str = "") -> None:
    """Transcribe what is missing, side by side, then put the file in the order of time and freeze it. A batch that has no
    transcript after all tries is lost for every system alike."""
    file = path(folder, rep, more); mark = file.with_suffix(".sha256"); part = file.with_suffix(".part"); file.parent.mkdir(parents=True, exist_ok=True)
    if mark.exists():
        load(folder, rep, more); return
    done = {k: r for k, r in rows(part).items() if not r.get("error")}; gate = asyncio.Semaphore(parallel)

    async def one(b: dict) -> None:
        async with gate:
            fs = b["frames"]; head = f"{len(fs)} screenshots of {fs[0]['t'][:10]}:\n" + "\n".join(f"{i}. {f['t'][11:19]} UTC, window: {f['title'] or 'desktop'}" for i, f in enumerate(fs, 1))
            pictures = [picture((STREAM / "frames" / f["frame"]).read_bytes()) for f in fs]
            messages = [{"role": "system", "content": prompts.TRANSCRIBE}, {"role": "user", "content": [{"type": "text", "text": head}] + pictures}]
            text, error = await client.chat("transcribe", b["id"], model, messages, 16000)
            done[b["id"]] = {"batch": b["id"], **({"error": error} if error else {"text": text})}
            with part.open("a", encoding="utf-8") as f:
                f.write(json.dumps(done[b["id"]], ensure_ascii=False) + "\n")

    await asyncio.gather(*(one(b) for b in batches if b["id"] not in done))
    missing = [k for k, r in done.items() if r.get("error")]
    if len(missing) > 0.02 * len(batches):
        raise RuntimeError(f"{len(missing)} of {len(batches)} batches have no transcript, so the file is not frozen; start again, only these are asked for. Last error: {done[missing[-1]]['error']}")
    foreign = {k: x for k, r in done.items() if (x := foreign_lines(r.get("text", "")))[0] >= 2 and 5 * x[0] >= x[1]}      # one screenshot of six is enough to be named
    if foreign:
        print(f"LOOK AT transcripts r{rep}, not all in English: " + ", ".join(f"{k} ({n} of {total} long lines, {which})" for k, (n, total, which) in foreign.items()), flush=True)
    file.write_text("".join(json.dumps(done[b["id"]], ensure_ascii=False) + "\n" for b in batches), encoding="utf-8"); file.chmod(0o444)
    mark.write_text(f"{hashlib.sha256(file.read_bytes()).hexdigest()}  {file.name}\n"); part.unlink(missing_ok=True)


def titles(batch: dict) -> str:
    return "; ".join(dict.fromkeys(f["title"] or "desktop" for f in batch["frames"]))


def parts(batch: dict, text: str) -> list[tuple[str, str, str]]:
    """(time, window, text) per screenshot. A transcript without the headings is one part for the whole batch."""
    fs = batch["frames"]
    cuts = [(int(m[1]), m.start(), m.end()) for m in re.finditer(r"^#+ *(\d+)\b[^\n]*$", text, re.M) if 1 <= int(m[1]) <= len(fs)]
    if not cuts:
        return [(fs[-1]["t"], titles(batch), text)]
    shown = [text[a:b].split(WINDOWS, 1)[1] if WINDOWS in text[a:b] else "" for _, a, b in cuts]
    return [(fs[n - 1]["t"], shown[k] or fs[n - 1]["title"], text[end : cuts[k + 1][1] if k + 1 < len(cuts) else len(text)]) for k, (n, _, end) in enumerate(cuts)]


def headed(pieces: list[tuple[str, str, str]]) -> str:
    """The text as the systems get it: each part headed by its time and window title."""
    return "\n\n".join(f"## {t[:10]} {t[11:19]} UTC, window: {title or 'desktop'}\n{body.strip()}" for t, title, body in pieces if body.strip())
