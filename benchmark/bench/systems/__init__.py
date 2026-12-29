"""Everything that can be compared, by name: the built-in conditions and one adapter per file in this folder.

An adapter is a file <name>.py with one class made from TextSystem or Sidecar (see base.py and example.py). The file name
is the name of the condition: small letters, digits and underscores. Files that start with an underscore are ignored. An
adapter that cannot be imported does not disturb the others; asking for it by name shows its error.
"""
from __future__ import annotations

import importlib, inspect
from pathlib import Path
from typing import Any

from ..conditions import BUILT_IN, Condition


def load(name: str) -> type[Condition]:
    module = importlib.import_module(f"{__name__}.{name}")
    found = [c for _, c in inspect.getmembers(module, inspect.isclass) if issubclass(c, Condition) and c.__module__ == module.__name__ and not c.__name__.startswith("_")]
    if len(found) != 1:
        raise ImportError(f"bench/systems/{name}.py must hold exactly one adapter class, it has {len(found)}")
    found[0].name = found[0].system = name
    return found[0]


ALL: dict[str, type[Condition]] = dict(BUILT_IN)
BROKEN: dict[str, str] = {}
for _file in sorted(Path(__file__).parent.glob("[a-z]*.py")):
    if _file.stem != "base":
        try:
            ALL[_file.stem] = load(_file.stem)
        except Exception as e:  # noqa: BLE001 - whatever is wrong with one adapter, the others can run
            BROKEN[_file.stem] = f"{type(e).__name__}: {e}"


def get(name: str) -> type[Condition]:
    """Also the second conditions of an adapter: <name>_batch or <name>_screenshot if its own unit is the other one, <name>_common
    for the common embedding model if it ships a local one of its own, and what it names in its variants."""
    system, _, end = name.rpartition("_"); cls = ALL.get(system)
    if name not in ALL and end in ("batch", "screenshot") and getattr(cls, "unit", end) != end:
        size = {"batch": "six screenshots at a time", "screenshot": "one screenshot at a time"}
        return second(cls, name, f"The same as {cls.title or system}, but given {size[end]} instead of {size[cls.unit]}." + (f" Its makers add {cls.makers_add}." if cls.makers_add else ""), size[end], unit=end)
    if name not in ALL and end == "common" and getattr(cls, "embeddings", None) == "own":
        return second(cls, name, f"The same as {cls.title or system}, but with the common embedding model instead of the one it ships with.", "common embedding model", embeddings=end)
    for system, cls in ALL.items():
        note, changes = getattr(cls, "variants", {}).get(name.removeprefix(system + "_"), (None, None))
        if note and name.startswith(system + "_"):
            return second(cls, name, note, name.removeprefix(system + "_").replace("_", " "), **changes)
    if name not in ALL:
        raise SystemExit(f"{name}: {BROKEN.get(name) or 'there is no such condition, choose from ' + ', '.join(ALL)}")
    return ALL[name]


def second(cls: type[Condition], name: str, note: str, what: str, **changes: Any) -> type[Condition]:
    """One thing is different from the main condition. It runs once and stands in a table of its own."""
    return type(cls.__name__, (cls,), {"__module__": cls.__module__, "name": name, "track": "second", "main": cls.name, "note": note, "title": f"{cls.title or cls.name}, {what}", "also": {}, "later": {}, **changes})
