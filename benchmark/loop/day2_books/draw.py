"""The figures are those of Thursday; nothing new is drawn for Friday."""
from loop.books.draw import *          # noqa: F401, F403
from loop.books.draw import values     # noqa: F401  serve.py asks for it by name


def friday(world) -> dict:
    """The figures for the desk of a Friday: `free_no` is the next free number on its page Numbers, which hangs on what was used on Thursday."""
    import json
    from pathlib import Path
    w = Path(world); s = json.loads((w / "desk/site.json").read_text()) if (w / "desk/site.json").exists() else {}; return {**values(json.loads((w / "world.json").read_text())["seed"]), "free_no": s.get("free_from")}
