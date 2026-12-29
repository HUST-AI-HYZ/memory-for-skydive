"""Mem0, open-source Python library, in a sidecar: systems/mem0/serve.py. Notes and settings: systems/IMAGES.md."""
from __future__ import annotations

from ..paths import ROOT
from .base import Sidecar


class Mem0(Sidecar):
    title = "Mem0"
    unit = "screenshot"                                              # Mem0's own benchmarks add one or two messages at a time
    makers_add = "one or two messages of a conversation"
    name_in = "one sentence in `custom_instructions`"
    time_is = "of filing, which is the time given with the add"
    version = "2.2.1 (25 September 2026), the latest release"
    faults = (("A reply of the model that cannot be read gives the same empty list as a text without anything to remember; the error is in the log only (memory/main.py).", "We pass the logged error on, so the screenshot counts as lost."),)
    env = {"FASTEMBED_CACHE_PATH": str(ROOT / "systems" / "mem0" / ".cache" / "fastembed"), "HF_HUB_OFFLINE": "1"}      # fetched by install.sh
