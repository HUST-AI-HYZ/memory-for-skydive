"""The pages on Friday, January 15: those of the clinic at the end of Thursday, and what only shows "now" has moved on. The board of the kennels and the
waiting lists are wiped, nobody has stood on the scales yet, and the cards show only what was done this year. The other names are those that
desktop/serve.py knows. The state begins with that of the end of day 1 (desk/site.json in the world folder)."""
import datetime as dt, importlib.util, json          # noqa: F401  serve.py uses pages.dt
from pathlib import Path

from loop.world.pages import E, table          # noqa: F401  serve.py uses pages.E

from .draw import long          # noqa: F401  serve.py uses pages.long

_spec = importlib.util.find_spec("loop.clinic.pages"); S = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(S)          # a copy of our own: Thursday's pages stay as they are for everybody else
S.TODAY = "Friday, January 15"; thursday, older, HOUSE, HOSTS, P = S.house, S.visits, S.HOUSE, S.HOSTS, S.P
S.visits = lambda v, a: [x for x in older(v, a) if x[0] >= dt.date(2027, 1, 1)]


def first_state(desk: Path) -> dict: return json.loads((desk / "site.json").read_text(encoding="utf-8"))


def moved(body: bytes, *pairs: tuple[str, str]) -> bytes:
    """Words of Thursday that are others on Friday; each must be there."""
    t = body.decode()
    for a, b in pairs: assert a in t, a; t = t.replace(a, b, 1)
    return t.encode()


def book(v: dict, state: dict, note: str = "") -> bytes: return moved(_thursdays_book(v, state, note), ("From tomorrow on. Whoever comes today stands on the sheet at the door.", "From today on."))
def board(v: dict, state: dict, note: str = "") -> bytes: return moved(_thursdays_board(v, state, note), ("Who sleeps here. The board has no memory: it shows only who is in there now", "Who sleeps here. Caspar wipes the board every morning; whoever is entered now stands there"))
_thursdays_book, _thursdays_board = S.bookings, S.kennels; S.bookings = bookings = book; S.kennels = board


def house(v: dict, state: dict, path: str) -> bytes | None:
    if path == "/": return S.frame(HOUSE, "Today", f"<h1>{S.TODAY}</h1>" + P("The kettle in the kitchen has been cleaned. It still smells of eggs.") + "<h2>Waiting for a place</h2>" + P("Fern writes the lists anew at noon."), "Today")
    if path == "/scales": return S.frame(HOUSE, "Scales", f'<h1>Scales</h1><p class="s">{S.TODAY}, who stood on them this morning. Wiped every evening</p>' + P("Nobody yet."), "Scales")
    body = thursday(v, state, path)
    if path == "/rota": return moved(body, (" today. Older plans", " yesterday. Older plans"))
    if path.startswith("/cards/") and body: return moved(body, ("<h2>What was done</h2>", "<h2>What was done</h2><p>Only this year. The older lines are being moved, they are back on Monday.</p>"))
    if path == "/lab": return moved(body, ("Those of Monday, sheet", "Those of last Monday, sheet"))
    return body


S.house = house; get, change, post = S.get, S.change, S.post
