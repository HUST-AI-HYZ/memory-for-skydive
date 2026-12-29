"""Retrieval from the raw recording, often called video RAG: Qwen3-VL-Embedding-2B, a published model that puts pictures and questions
into one space, finds the screenshots nearest to a question, and the answer model gets the pictures themselves. Nothing is written
down and no language model is asked before the question. Notes: systems/IMAGES.md."""
from __future__ import annotations

import json, os

from .. import tokens
from ..paths import STREAM
from .base import Sidecar


class FrameSearch(Sidecar):
    title = "Picture search in the raw recording"
    track = "text"
    transcribed = False
    keeps_everything = True
    embeddings = "own"                                               # Qwen3-VL-Embedding-2B, served by embed/pictures/serve.py
    time_is = "when the picture was taken"
    version = "Qwen3-VL-Embedding-2B at 9f2f7e7 (16 April 2026) with the makers' code at 393e297 (23 June 2026), the latest of both on 23 December 2026"
    faults = ()
    note = "No memory system: it keeps every screenshot that the others got, writes nothing down, and shows the answer model the pictures nearest to the question. A picture counts with the tokens that the answer model is billed for it, so 3 fit into the cap, and 6 into 8,000 tokens."
    same = "picture"
    variants = {"plain": ("The same, but pictures that are nearly the same as a better one are not passed over.", {"same": "plain", "title": "Picture search, repetitions left in"})}

    @property
    def env(self) -> dict[str, str]:
        return {"SYS_SAME": self.same, "SYS_PICTURES": os.environ.get("BENCH_PICTURES", "http://127.0.0.1:18421")}

    async def write(self, batch: dict) -> dict:
        await self.client.phase("write", batch["id"]); self.given = {"frames": [f["frame"] for f in batch["frames"]]}; self.known = getattr(self, "known", {})
        new = [f for f in batch["frames"] if f["n"] not in self.known]; self.known.update({f["n"]: f for f in new})
        try:
            said = await self.call("POST", "/add", frames=[{"n": f["n"], "t": f["t"], "path": str((STREAM / "frames" / f["frame"]).resolve())} for f in new])
        except Exception as e:  # noqa: BLE001 - lost is lost
            return {"adds": 1, "screenshots": len(new), "lost": [f"{f['t']}: {type(e).__name__}: {e}"[:300] for f in new], "error": f"{type(e).__name__}: {e}"[:300]}
        return {"adds": 1, "screenshots": len(new), **({"partial": [said["partial"]]} if said.get("partial") else {})}

    async def end_of_stream(self) -> dict:
        now = await self.call("GET", "/all"); return {k: now[k] for k in ("frames", "index_bytes", "picture_bytes")}

    async def records(self) -> list[str]:
        return [f"{f['t']} {f['frame']} {f['title']}" for f in self.known.values()]

    async def read(self, question: str) -> str:
        """The pictures go into the context as names; run.answers() puts them in. The best ones are chosen, the oldest is shown first."""
        await self.client.phase("read", "search"); found = (await self.call("POST", "/search", question=question))["results"]; different = [r["n"] for r in found if not r["repeats"]]; near, wide = (different[: limit // tokens.PICTURE] for limit in (tokens.CAP, tokens.WIDE))
        self.returned = [{**{k: self.known[r["n"]][k] for k in ("frame", "t", "title")}, "score": r["score"], "repeats_a_better_one": r["repeats"], "in_context": "whole" if r["n"] in near else "no", "chosen_wide": r["n"] in wide} for r in found]
        self.info = {"tokens": len(near) * tokens.PICTURE, "cut": False, "records": len(near), "pictures": in_order(self.returned, "in_context", "whole")}; return ""

    async def handover(self) -> str:
        return ""                                                    # not one picture fits into the page

    async def versions(self) -> dict:
        return {**await super().versions(), "pictures": json.loads((self.store / "model.json").read_text())}      # model, code, instruction and card, as the server of the pictures says


def in_order(returned: list[dict], key: str, value: object) -> list[dict]:
    return sorted(({k: r[k] for k in ("frame", "t", "title")} for r in returned if r[key] == value), key=lambda r: r["t"])
