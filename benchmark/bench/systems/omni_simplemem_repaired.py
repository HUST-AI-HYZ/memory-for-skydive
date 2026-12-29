"""Omni-SimpleMem 0.3.0 with its search for pictures repaired by us: as released, a picture stored with add_image() is not found by any question in words. systems/IMAGES.md, systems/omni_simplemem/serve.py."""
from __future__ import annotations

from .omni_simplemem import OmniSimpleMem


class OmniSimpleMemRepaired(OmniSimpleMem):
    title = "Omni-SimpleMem, picture search repaired by us"
    version = "0.3.0, simplemem/multimodal; pictures are stored with the makers' add_image_on_demand_caption_only(), given the sentence that Omni itself writes"
    env = {**OmniSimpleMem.env, "OMNI_FIND": "1"}
