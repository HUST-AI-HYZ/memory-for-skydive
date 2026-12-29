"""MemPalace with pictures: its media source and EmbeddingGemma 2. No text is made from a picture, so a search gives pictures, and the answer model sees them. systems/IMAGES.md."""
from __future__ import annotations

import re

from .. import tokens
from ._pictures import Pictures, data
from .frame_search import in_order
from .mempalace import MemPalace


def file_name(s: dict) -> str:
    """As systems/mempalace_pictures/serve.py names the file of a screenshot."""
    window = re.sub(r"[^\w .,()-]+", " ", s["title"])[:120].strip(); return f"{s['t'][:10]} {s['t'][11:19].replace(':', '-')} {window}.jpg"


class MemPalacePictures(Pictures, MemPalace):
    title = "MemPalace, pictures"
    of = "mempalace_pictures"

    async def take_in(self, group, batch):
        self.shown = {**getattr(self, "shown", {}), **{file_name(s): {"frame": s["frame"], "t": s["t"], "title": s["title"]} for s in group}}
        return await self.call("POST", "/add", time=batch["occurred_at"], pictures=[{"t": s["t"], "title": s["title"], "data": data(s["path"])} for s in group])

    async def read(self, question: str) -> str:
        """Every picture counts with tokens.PICTURE against the limit, each different one once, in the order of rank; the oldest is shown first, as in the picture search."""
        hits = await self.look(question, "search"); found: dict[str, dict] = {}; strange = 0
        for h in hits:
            name = re.search(r"([^/\n]+\.jpg)", h["text"]); s = self.shown.get(name[1].removeprefix("Image asset: ").strip()) if name else None
            if s:
                found.setdefault(s["frame"], {**s, "score": h.get("score")})
            strange += s is None
        near, wide = (list(found)[: limit // tokens.PICTURE] for limit in (tokens.CAP, tokens.WIDE)); self.returned = [{**s, "in_context": "whole" if k in near else "no", "chosen_wide": k in wide} for k, s in found.items()]
        self.info = {"tokens": len(near) * tokens.PICTURE, "cut": False, "records": len(near), "pictures": in_order(self.returned, "in_context", "whole"), **({"hits_without_a_picture": strange} if strange else {})}; return ""

    async def handover(self) -> str:
        return ""                                                    # not one picture fits into the page
