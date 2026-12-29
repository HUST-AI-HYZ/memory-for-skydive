#!/usr/bin/env python3
"""Looks at a display twice a second in real time and keeps every screen that is new. Runs in a container of its own that shares only
the socket of the display; one look is one request to the X server (about a millisecond), the rest happens here.

/out  clock.json {"t0", "offset"}  the recording begins when this file appears
      stop-screen  the recording ends when this file appears (one last line is written)
      hold       while this file is there no look is taken; when it goes, clock.json is read again (the take has stood still, see still.py)
      frames/000000.jpg ...  each distinct screen once, made like the pictures of the released watcher (mirix/native/mirix_watch.py, capture)
      ticks.jsonl  one line per look: n, real, t, minute, frame, sha256 (of the file), title of the window in front, new (this look
                   brought a screen that was not there before), area (share of the pixels that changed since the look before), box,
                   other (only there if true: a screen really different from all before, see Seen), pointer (where the mouse pointer is; the pictures do not show it, like those of the watcher and of the agent)
      screen.json  for the supervisor, once a second: time of the last screen that differs from every one before by the rule of the
                   released watcher (one of 16 x 9 tiles by more than 3 of 255) and stays for two looks. The clock, a caret or a button under
                   the pointer make nothing new, and going back and forth between the same windows neither
      screen-load.json  at the end: looks, looks that came late, time per look, processor time
usage: screen.py [--every 0.5]"""
import argparse, hashlib, io, json, resource, time
from datetime import datetime, timezone
from pathlib import Path

import mss
import numpy as np
from PIL import Image
from Xlib import X, display, error

OUT = Path("/out")


def picture(raw: bytes, size: tuple[int, int]) -> bytes:
    """`import -quality 80`, then quality 72, as the released watcher does it."""
    image = Image.frombytes("RGB", size, raw, "raw", "BGRX"); first = io.BytesIO(); image.save(first, "JPEG", quality=80)
    out = io.BytesIO(); Image.open(first).convert("RGB").save(out, "JPEG", quality=72); return out.getvalue()


class Seen:
    """All really different screens so far, small and gray, without the panel. A screen counts when two looks in a row have it, so that a
    window which is just being drawn is nothing new."""

    def __init__(self):
        self.all = np.empty((64, 180, 320), np.uint8); self.tiles = np.empty((64, 9, 16), np.float32); self.n = 0; self.maybe: np.ndarray | None = None

    @staticmethod
    def small(image: Image.Image) -> np.ndarray:
        return np.asarray(image.convert("L").crop((0, 32, image.width, image.height - 48)).resize((320, 180), Image.Resampling.BOX))

    @staticmethod
    def apart(many: np.ndarray, one: np.ndarray) -> np.ndarray:
        return np.abs(many.astype(np.int16) - one).reshape(-1, 9, 20, 16, 20).mean(axis=(2, 4)).max(axis=(1, 2))

    @staticmethod
    def means(one: np.ndarray) -> np.ndarray:
        return one.reshape(9, 20, 16, 20).mean(axis=(1, 3), dtype=np.float32)

    def known(self, one: np.ndarray) -> bool:
        """Is it like one of those before? Two screens cannot be alike if the mean gray of a tile differs by more than the rule allows, so most need no closer look; the result is the same."""
        near = np.flatnonzero(np.abs(self.tiles[: self.n] - self.means(one)).max(axis=(1, 2)) <= 3.01); return any(self.apart(self.all[near[k : k + 64]], one).min() <= 3 for k in range(0, len(near), 64))

    def look(self, image: Image.Image | None) -> bool:
        """image: None if nothing has changed since the last look. True: there is a new screen."""
        if image is None:
            now, found = None, self.maybe is not None
        else:
            now = self.small(image); found = self.maybe is not None and self.apart(self.maybe[None], now)[0] <= 3
        if found:
            if self.n == len(self.all):
                self.all = np.concatenate([self.all, np.empty_like(self.all)]); self.tiles = np.concatenate([self.tiles, np.empty_like(self.tiles)])
            self.all[self.n] = self.maybe; self.tiles[self.n] = self.means(self.maybe); self.n += 1
        self.maybe = None if now is None or self.known(now) else now
        return found


class Title:
    """The title of the window in front, asked in the same way as `xdotool getactivewindow getwindowname`."""

    def __init__(self):
        self.d = display.Display(); self.root = self.d.screen().root; a = self.d.intern_atom; self.active, self.name, self.utf8 = a("_NET_ACTIVE_WINDOW"), a("_NET_WM_NAME"), a("UTF8_STRING")

    def __call__(self) -> str:
        try:
            p = self.root.get_full_property(self.active, X.AnyPropertyType)
            if not p or not p.value or not p.value[0]:
                return "Desktop"
            w = self.d.create_resource_object("window", p.value[0]); n = w.get_full_property(self.name, self.utf8)
            text = n.value.decode("utf-8", "replace") if n else (w.get_wm_name() or ""); return (text if isinstance(text, str) else text.decode("latin-1"))[:200] or "Desktop"
        except (error.XError, AttributeError, UnicodeDecodeError):         # the window went away between two questions
            return "Desktop"

    def pointer(self) -> list[int]:
        p = self.root.query_pointer(); return [p.root_x, p.root_y]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--every", type=float, default=0.5); a = ap.parse_args()
    (OUT / "frames").mkdir(exist_ok=True); sct = mss.MSS(); screen = sct.monitors[0]; title = Title(); size = (screen["width"], screen["height"])
    grab = lambda: bytes(sct.grab(screen).raw); grab(); (OUT / "screen-ready").write_text("ready\n")
    while not (OUT / "clock.json").exists():
        time.sleep(0.01)
    clock = json.loads((OUT / "clock.json").read_text()); ticks = (OUT / "ticks.jsonl").open("w"); names: dict[bytes, tuple[str, str]] = {}; seen = Seen()
    held = 0.0; before = b""; have = ("", ""); n = late = shots = 0; spent = []; fresh = said = time.time(); area = 0.0; box = None; next_look = time.monotonic(); began = time.time(); cpu0 = time.process_time(); worst = 0.0

    def look(last: bool = False):
        nonlocal before, have, n, shots, fresh, area, box
        real = time.time(); raw = grab(); new = other = False; area, box = 0.0, None
        if raw != before:
            now = np.frombuffer(raw, np.uint32).reshape(size[1], size[0]) & 0xFFFFFF
            if before:
                diff = now != (np.frombuffer(before, np.uint32).reshape(size[1], size[0]) & 0xFFFFFF); rows, cols = np.flatnonzero(diff.any(1)), np.flatnonzero(diff.any(0)); area = float(diff.mean())
                box = [int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1] if len(rows) else None
            key = hashlib.md5(raw).digest(); before = raw
            if key not in names:
                data = picture(raw, size); name = f"frames/{shots:06d}.jpg"; (OUT / name).write_bytes(data); names[key] = (name, hashlib.sha256(data).hexdigest()); shots += 1; new = True
            have = names[key]
            if seen.look(Image.frombytes("RGB", size, raw, "raw", "BGRX")):
                fresh, other = real, True
        elif seen.look(None):
            fresh, other = real, True
        t = datetime.fromtimestamp(real + clock["offset"], timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        ticks.write(json.dumps({"n": n, "real": round(real, 3), "t": t, "minute": round((real - clock["t0"]) / 60, 3), "frame": have[0], "sha256": have[1], "title": title(), "new": new, "area": round(area, 5), "box": box, "pointer": title.pointer(), **({"other": True} if other else {}), **({"last": True} if last else {})}, ensure_ascii=False) + "\n"); n += 1

    while not (OUT / "stop-screen").exists():
        if (OUT / "hold").exists():
            t = time.time(); ticks.flush(); (OUT / "held").write_text("held\n")
            while (OUT / "hold").exists() and not (OUT / "stop-screen").exists():
                time.sleep(0.02)
            (OUT / "held").unlink(missing_ok=True); clock = json.loads((OUT / "clock.json").read_text()); gone = time.time() - t; held += gone; fresh += gone; said = 0.0; next_look = time.monotonic()
        t = time.monotonic(); look(); d = time.monotonic() - t; spent.append(d); worst = max(worst, d); next_look += a.every
        if time.time() - said >= 1:
            said = time.time(); ticks.flush(); tmp = OUT / "screen.tmp"; tmp.write_text(json.dumps({"now": said, "new_screen": fresh, "looks": n, "screens": shots, "really_new": seen.n})); tmp.replace(OUT / "screen.json")
        rest = next_look - time.monotonic()
        if rest < 0:                                                          # behind: leave looks out instead of taking them in a row
            late += 1; next_look = time.monotonic()
        else:
            time.sleep(rest)
    look(last=True); ticks.close(); wall = time.time() - began - held; spent.sort()
    (OUT / "screen-load.json").write_text(json.dumps({"seconds": round(wall, 1), "stood_still_seconds": round(held, 1), "looks": n, "looks_per_second": round(n / wall, 3), "late": late, "screens": shots, "look_ms": {"median": round(spent[len(spent) // 2] * 1000, 2), "p95": round(spent[int(len(spent) * 0.95)] * 1000, 2), "worst": round(worst * 1000, 1)},
                                                           "processor_seconds": round(time.process_time() - cpu0, 1), "processor_share": round((time.process_time() - cpu0) / wall, 4), "memory_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)}, indent=1))


if __name__ == "__main__":
    main()
