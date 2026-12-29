"""The pages on Friday, January 15: those of the support desk at the end of Thursday, and what only shows "now" has moved on. Thursday's tickets are put away,
the pictures of customers deleted, the shelf is empty, the status page has forgotten yesterday. Two new tickets have come in the early morning.
The state begins with desk/site.json of the world folder, which build.py makes from the end state of the take."""
import datetime as dt, importlib.util, json          # noqa: F401  serve.py uses pages.dt
from pathlib import Path

from loop.support import threads as th, tickets
from loop.support.draw import contact, first, long, name          # noqa: F401  serve.py uses pages.long
from loop.world.pages import E          # noqa: F401  serve.py uses pages.E

_spec = importlib.util.find_spec("loop.support.pages"); S = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(S)          # a copy of our own: Thursday's pages stay as they are for everybody else
S.TODAY = "Friday, January 15"; thursday, DESK, PRODUCT, HOSTS, P = S.house, S.DESK, S.PRODUCT, S.HOSTS, S.P; S.SITE_DIR = None
NEW = {"f_opoint": ("opoint", "A guest for tonight", "Tonight at eight a guest comes to us, the first one in weeks, and by himself. What do I have to do so that he gets to his place?"), "f_omeadow": ("omeadow", "Somebody comes late", "A guest has just rung, he will only be here at eight this evening. What do I have to do so that he gets to his place?")}
_opening, _message = tickets.opening, tickets.message


class Friday:
    """The two tickets of this morning in place of Thursday's; everything else as in loop/support/tickets.py."""
    START, OLD, note = (), {}, staticmethod(tickets.note)
    @staticmethod
    def opening(v: dict) -> dict: return {k: (s, about) for k, (s, about, _) in NEW.items()}
    @staticmethod
    def message(v: dict, id: str) -> str: return NEW[id][2]
    @staticmethod
    def before(v: dict, id: str) -> list: return []
    board = staticmethod(tickets.board)


S.tickets = Friday


def first_state(desk: Path) -> dict: return json.loads((Path(desk) / "site.json").read_text(encoding="utf-8"))


def moved(body: bytes, *pairs: tuple[str, str]) -> bytes:
    """Words of Thursday that are others on Friday; each must be there."""
    t = body.decode()
    for a, b in pairs: assert a in t, a; t = t.replace(a, b)
    return t.encode()


def house(v: dict, state: dict, path: str) -> bytes | None:
    if path == "/parcels": return S.frame(DESK, "Parcels", '<h1>Parcels</h1><p class="s">What stands on Tove\'s shelf</p>' + P("Nothing. The three boxes are with Jarek since this morning."))
    if path == "/kitchen": return S.frame(DESK, "Kitchen", "<h1>Kitchen</h1>" + P(f"Today: {v['lunch'][1]}. On Monday: nothing yet. Whoever takes the last plate washes the pot."), on="Today")
    body = thursday(v, state, path)
    if path == "/": return moved(body, ("<h2>From the house</h2>", "<h2>From the house</h2><p>Yesterday's tickets are put away. Gideon has the key to that cupboard, and Gideon is at the bank until the evening.</p>"))
    if path == "/releases": return moved(body, (f"Out since {state.get('out_at', 'today')}, today", "Out since yesterday"))
    return body


def status(v: dict, state: dict) -> bytes: return S.frame(PRODUCT, "Status", f'<h1>How Swardbook is running</h1><p class="s">{S.TODAY}. This page shows how it is now. What was before is not kept.</p>' + S.table(("", "Now"), [(x, "runs") for x in ("Calendar", "Online booking", "Text messages to guests", "Card payments", "Help pages")]))


S.house, S.status = house, status; get, post, change = S.get, S.post, S.change
