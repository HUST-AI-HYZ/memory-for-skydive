"""Hindsight with its own eyes: text and pictures of a batch as one item with blocks in their order. systems/IMAGES.md."""
from __future__ import annotations

from ._pictures import Pictures, data, heading
from .hindsight import Hindsight


class HindsightPictures(Pictures, Hindsight):
    title = "Hindsight, own eyes"
    of = "hindsight"

    async def take_in(self, group, batch):
        blocks = [b for s in group for b in ({"type": "text", "text": heading(s)}, {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": data(s["path"])}})]
        await self.call("POST", "/memories", json={"items": [{"content": blocks, "timestamp": batch["occurred_at"], "context": self.about}]}); return await self.settle()
