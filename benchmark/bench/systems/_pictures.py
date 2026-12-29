"""Shared screenshot, time and title handling. See systems/IMAGES.md for per-adapter settings."""
from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

from ..conditions import set_clock
from ..paths import ROOT, STREAM
from .base import merge


def shots(batch: dict) -> list[dict]:
    return [{"t": f["t"], "title": f["title"] or "desktop", "path": (STREAM / "frames" / f["frame"]).resolve(), "frame": f["frame"]} for f in batch["frames"]]


def heading(s: dict) -> str:
    """The same line that stands above a transcript in the text version, and nothing after it."""
    return f"## {s['t'][:10]} {s['t'][11:19]} UTC, window: {s['title']}"


def data(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def url(path: Path) -> str:
    return "data:image/jpeg;base64," + data(path)


class Pictures:
    """Before the adapter of the text version in the bases, which keeps everything else: start, search, records, stop."""
    transcribed = False
    also: dict = {}                                                  # no second conditions in the trial
    later: dict = {}
    variants: dict = {}
    of = ""                                                          # folder in systems/ with the installation of the text version

    def __init__(self, *args: Any) -> None:
        super().__init__(*args)
        if self.of:
            self.home = ROOT / "systems" / self.of

    @property
    def about(self) -> str:
        return f"The computer screen of {self.person}: screenshots, each with its time and window title" if self.person else "A computer screen: screenshots, each with its time and window title"

    async def take_in(self, group: list[dict], batch: dict) -> dict | None:
        raise NotImplementedError

    async def write(self, batch: dict) -> dict:
        await self.client.phase("write", batch["id"]); S = shots(batch); groups = [[s] for s in S] if self.unit == "screenshot" else [S]; row: dict = {}; failed = 0
        self.given = {"adds": [{"frames": [s["frame"] for s in g], "text": "\n".join(map(heading, g)), "time": g[0]["t"]} for g in groups]}
        for g in groups:
            set_clock(self.clock, g[0]["t"] if self.unit == "screenshot" else batch["occurred_at"])
            try:
                said = await self.take_in(g, batch) or {}
            except Exception as e:  # noqa: BLE001 - lost is lost, whatever the reason
                failed += 1; said = {"lost": [f"{s['t']}: {type(e).__name__}: {e}"[:1000] for s in g]}
            merge(row, said); await self.client.check()
            if said.get("not_looked_at"):
                row.setdefault("not_looked_at", []).extend(said["not_looked_at"])      # its own decision, no loss; counted, see IMAGES.md
        return {"adds": len(groups), "screenshots": len(S), **row, **({"error": f"nothing of it was taken, last: {row['lost'][-1]}"} if failed and failed == len(groups) else {})}
