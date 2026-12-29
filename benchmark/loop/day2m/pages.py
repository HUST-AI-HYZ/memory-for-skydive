"""The pages on Friday, January 15: those of the museum at the end of Thursday, with what only shows "now" moved on: the date, the climate of
this morning, the canteen, and the bookings without those of Thursday. No page is new: the one form that a pair of jobs needs, New booking,
was there on Thursday. The names are those that desktop/serve.py knows. The state begins with that of the end of day 1 (desk/site.json)."""
import datetime as dt, importlib.util, json          # noqa: F401  serve.py uses pages.dt
from pathlib import Path

from loop.world.pages import E, HOUSE, PAPER, SITE, TRUCK          # noqa: F401  serve.py uses pages.E

from .draw import long          # noqa: F401  serve.py uses pages.long


def _own(name: str):
    """A copy of a module for this package alone: Thursday's pages stay as they are for everybody else."""
    spec = importlib.util.find_spec(name); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


B, L = _own("loop.world.pages"), _own("loop.long.pages"); L.base = B; B.TODAY = L.TODAY = "Friday, January 15"; HOSTS, bookings, change = L.HOSTS, L.bookings, L.change
CLIMATE = {"Store room 1": (66, 47), "Store room 2": (63, 46), "Store room 3": (62, 36), "Room 1": (61, 44), "Room 2": (64, 42), "Rooms 4 to 6": (63, 43)}          # degrees Fahrenheit, percent; all as wanted
PATHS = {HOUSE: ("/", "/climate", "/bookings", "/building", "/store", "/rules", "/people", "/canteen", "/arrive"), SITE: ("/", "/visit", "/toys", "/low-water", "/friends"), TRUCK: ("/", "/order/VP-3757"), PAPER: ("/", "/1", "/2", "/3", "/4", "/5", "/6")}          # for the search on the desk


def first_state(desk: Path) -> dict: return json.loads((desk / "site.json").read_text(encoding="utf-8"))


def moved(body: bytes, *pairs: tuple[str, str]) -> bytes:
    """Words of Thursday that are others on Friday; each must be there."""
    t = body.decode()
    for a, b in pairs: assert a in t, a; t = t.replace(a, b)
    return t.encode()


def climate(v: dict) -> bytes:
    return L.more(moved(B.climate({**v, "climate": CLIMATE, "wet": ""}), ("readings of 8:00 AM", "reading 1 of 3, 8:00 AM. Older readings are not kept"),
                        (" is a little too damp this morning. Milo has emptied the dryer and looks at it again at noon.", "Everything in the store rooms is as it should be. Milo has let the dryer run in store room 3 over night.")))


def get(v: dict, state: dict, host: str, path: str) -> bytes | None:
    path = path.rstrip("/") or "/"
    if host == HOUSE and path == "/climate": return climate(v)
    if host == HOUSE and path == "/canteen": return moved(L.get(v, state, host, path), (f"Today: {v['lunch'][0]}. Tomorrow: {v['lunch'][1]}.", f"Today: {v['lunch'][1]}. On Tuesday: pea soup."))
    return L.get(v, state, host, path)


def post(v: dict, state: dict, host: str, path: str, form: dict): return L.post(v, state, host, path, form)
