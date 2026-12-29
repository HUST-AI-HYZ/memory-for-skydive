"""Omni-SimpleMem, the picture system in SimpleMem 0.3.0. A row of its own, not the picture side of simplemem. systems/IMAGES.md."""
from __future__ import annotations

from ._pictures import Pictures
from .base import Sidecar


class OmniSimpleMem(Pictures, Sidecar):
    title = "Omni-SimpleMem"
    of = "omni_simplemem"
    unit = "screenshot"                                              # add_image() takes one picture
    embeddings = "own"                                               # all-MiniLM-L6-v2 for texts, OpenVision for pictures, both of its own
    version = "0.3.0, simplemem/multimodal"
    faults = ()
    name_in = "not told: it has no place for it"
    time_is = "of filing, which is the time of the screenshot"
    env = {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}

    async def take_in(self, group, batch):
        s = group[0]; said = await self.call("POST", "/add", picture=str(s["path"]), time=s["t"], title=s["title"]); return {**({"not_looked_at": [s["frame"]]} if said.get("not_looked_at") else {}), **({"partial": said["partial"]} if said.get("partial") else {})}
