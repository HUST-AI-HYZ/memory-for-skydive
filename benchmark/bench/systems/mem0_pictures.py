"""Mem0 with its own eyes: enable_vision, one add per picture, as its documentation advises. systems/IMAGES.md."""
from __future__ import annotations

from ._pictures import Pictures, heading, url
from .mem0 import Mem0


class Mem0Pictures(Pictures, Mem0):
    python = "../mem0/.venv/bin/python"
    title = "Mem0, own eyes"
    of = "mem0_pictures"                                             # serve.py there is that of the text version with enable_vision and the picture as a message of its own

    async def take_in(self, group, batch):
        s = group[0]; return await self.call("POST", "/add", text=heading(s), picture=url(s["path"]))
