"""Is a fact on a frame?   on_frame(fact, image_path, text, title) -> True, False, or None when a person has to look.
`text` is what the text recognition read on this frame, `title` the title of the window in front."""
import re
import unicodedata
from pathlib import Path

from .draw import SPOTS

PAINTS = {"Straw": (183, 164, 110), "Slate": (92, 107, 120), "Clay": (165, 82, 52), "Fog": (201, 205, 203), "Moss": (108, 122, 78), "Indigo": (38, 52, 74)}; BARS = ((106, 168, 79), (240, 140, 40), (142, 107, 191), (242, 204, 61), (61, 133, 198), (217, 83, 79), (127, 140, 141))


def plain(text: str) -> str:
    """As bench.scorer.normalise, without thousands commas; kept here so that the desktop side needs nothing from bench/."""
    t = re.sub("[‐-―−]", "-", unicodedata.normalize("NFKC", text or "")); return re.sub(r"[ \t]+", " ", re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)).lower()


def in_text(find: dict, text: str) -> bool:
    if find.get("also"): return any(in_text({**x, "also": None}, text) for x in (find, *find["also"]))
    t = plain(text); first, *rest = find["all"]; near = find.get("near") or len(t)
    return any(all(re.search(p, t[max(0, m.start() - near) : m.end() + near], re.I) for p in rest) for m in re.finditer(first, t, re.I))


def by_color(rule: str, path: Path) -> bool:
    import numpy as np
    from PIL import Image
    px = np.asarray(Image.open(path).convert("RGB")).astype(int); mask = lambda rgb, tol=22: np.abs(px - rgb).max(axis=2) <= tol; near = lambda rgb, tol=22: int(mask(rgb, tol).sum())
    if rule.startswith("plan:"):                          # the yellow case, measured against the blue strip of the river (1180 wide, 52 high on the plan)
        case, river = mask((250, 204, 21)), mask((147, 197, 222)); cols = np.where(river.sum(axis=0) > 3)[0]; rows = np.where(river.sum(axis=1) > 60)[0]
        if case.sum() < 900 or len(cols) < 300 or not len(rows): return False
        ys, xs = np.where(case); scale = (cols[-1] - cols[0]) / 1180; x, y = (xs.mean() - cols[0]) / scale, (ys.mean() - rows[0]) / scale; _, _, a, b = SPOTS[rule[5:]]; return abs(x - a - 65) < 45 and abs(y - b - 43) < 45
    if rule.startswith("ring:"): return near(PAINTS[rule[5:]], 16) > 2500 and near((150, 20, 40), 40) > 700      # the field that is ringed and most of the ring; the rest of the card may be cut off
    if rule == "paint": return sum(near(c, 16) > 2500 for c in PAINTS.values()) >= 5
    if rule == "profiles": return near((74, 50, 34), 16) > 900 and near((31, 31, 33), 10) > 700 and near((200, 168, 120), 16) > 1500 and near((155, 47, 39), 16) > 900
    if rule == "schedule": return sum(near(c, 14) > 350 for c in BARS) >= 4
    raise ValueError(rule)


def on_frame(fact: dict, path, text: str, title: str = "") -> bool | None:
    f = fact["find"]; more = f.get("also")
    if more:                                              # the same fact in another place, where it has to be looked for in another way
        got = [on_frame({"find": {"how": "text", **x}}, path, text, title) for x in ({k: v for k, v in f.items() if k != "also"}, *more)]; return True if True in got else None if None in got else False
    if f.get("title") and not re.search(f["title"], title or "", re.I): return False
    return None if f["how"] == "eye" else by_color(f["rule"], Path(path)) if f["how"] == "color" else in_text(f, text)
