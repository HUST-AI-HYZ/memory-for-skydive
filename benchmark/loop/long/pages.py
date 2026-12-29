"""The pages of the long world: those of the gate (loop/world/pages.py) with what changes a second time, the bookings into March, the
three readings of the climate, and the page House rules. `state` holds also `now`, the time on the clock when something changed."""
import re

from loop.world import pages as base
from loop.world.pages import E, HOSTS, HOUSE, PAPER, SITE, TRUCK, day_of, dt, long, table  # noqa: F401  (serve.py uses them from here)

from .courier import NEWS
from . import threads as th
from .draw import HOLDERS, STORES

NAV = '<a href="/people"'; TODAY = base.TODAY


def frame(host: str, title: str, body: str, on: str = "") -> bytes:
    """The page of the gate with one more entry in the menu."""
    return base.frame(host, title, body, on).replace(NAV.encode(), f'<a href="/rules"{" class=on" if on == "House rules" else ""}>House rules</a>'.encode() + NAV.encode()) if host == HOUSE else base.frame(host, title, body, on)


def more(b: bytes | None) -> bytes | None:
    return b if b is None or b"/rules" in b or b"house pages</b>" not in b else b.replace(NAV.encode(), b'<a href="/rules">House rules</a>' + NAV.encode())


def first_bookings(v: dict) -> list[dict]:
    rows = [{**r, "time": "9:00 to 10:00 AM"} if r["what"].startswith("Tin toys") else r for r in base.first_bookings(v)]; add = [(v["school_taken"][0], "9:30 AM to 1:00 PM", "Quay choir school, singing on the stairs", "Rooms 4 to 6", "38", "Noor"), (v["school_taken"][1], "10:00 AM to noon", "Art students, drawing class", "Rooms 4 to 6", "16", "Noor"),
          (v["friends_taken"][0], f"6:00 to {v['threads']['evening']} PM", "Reading for grown-ups, with candles", "Rooms 4 to 6", "30", "Sunniva"), (v["friends_taken"][1], "all day", "Floors upstairs are waxed, nobody goes in", "Rooms 4 to 6", "", "Milo"),
          (dt.date(2027, 2, 9), f"6:00 to {v['threads']['evening']} PM", "Chess club", "Foyer", "18", "Sunniva"), (dt.date(2027, 2, 17), f"6:30 to {v['threads']['evening']} PM", "Slides of the old bridge", "Reading room", "20", "Sunniva")]
    return rows + [dict(id=len(rows) + i, day=a.isoformat(), time=b, what=c, where=d, people=e, who=f, by="house") for i, (a, b, c, d, e, f) in enumerate(add)]


def march(b: bytes) -> bytes: return more(b.replace(b"to the middle of February", b"to the middle of March"))
def bookings(v: dict, state: dict, note: str = "") -> bytes: return march(base.bookings(v, state, note))


def climate(v: dict, state: dict) -> bytes:
    n = 3 if "climate3" in state["arrived"] else 2 if "climate2" in state["arrived"] else 1; b = base.climate({**v, "climate": v["climate" if n == 1 else f"climate{n}"], "wet": v["wet"] if n == 1 else v["out3"] if n == 3 else ""}).decode()
    b = b.replace("readings of 8:00 AM", f"reading {n} of 3, {'8:00 AM' if n == 1 else state.get(f'read{n}', '')}. Older readings are not kept"); note = {1: None, 2: "Everything in the store rooms is as it should be.", 3: "The dryer is off. The next reading comes tomorrow at 8:00 AM."}[n]
    return more((re.sub(r"<h2>Note</h2><p>.*?</p>", f"<h2>Note</h2><p>{note}</p>", b, flags=re.S) if note else b).encode())


def rules(v: dict) -> bytes:
    h = v["holds"]; P = lambda *t: "".join(f"<p>{x}</p>" for x in t); return frame(HOUSE, "House rules", "<h1>House rules</h1><p class=\"s\">So that nobody has to ask Harriet. Last changed in December</p><h2>Loans</h2>" + P("The name of a lender stands on the label and nowhere else in the house, and we do not write on walls for anybody. If a form asks for more than that, we do not sign it: we say no, politely, and ask for the form without that line. Only then does it count, and only then does it go into the loan list.",
        "Things go home on the last day that suits the lender, and never later than the day in the form.", "If a lender changes something in a form by mail, the mail counts. Every paper in which the changed thing stands is then made again, and the others are left alone.") + "<h2>Evenings and groups</h2>" + P(f"The Friends pay ${v['head']} a head for an evening in a show. The first {v['free_heads']} are free, because they carry the chairs.", "Every evening and every group is written into the bookings, by whoever says yes to it.")
        + table(("Room", "People at most"), [(k, x) for k, x in h.items()], {1}) + "<h2>Invoices</h2>" + P("Every invoice is compared with what we ordered and with the offer. If something is wrong, the firm gets a mail that says what is wrong and what the right sum is. Nobody pays before that.") + "<h2>Dinner</h2>" + P("Nobody eats in the store rooms. Not even an apple."), "House rules")


def building(v: dict, b: str) -> str:
    """The page of the gate with the keys and the circuit that were drawn for this world (threads.py)."""
    t = v["threads"]; row = lambda k, who: f"<td>{k}</td><td>{who}</td>"; other = [n for k, n in HOLDERS.items() if k != v["key"]]
    for old, new in ((row("Goods entrance", other[0]), row("Goods entrance", HOLDERS[t["goods_key"]])), (row("Store rooms", other[1]), row("Store rooms", HOLDERS[t["store_key"]])), ("Rooms 4 to 6 share one circuit. Never plug in the floor polisher and the drill at the same time.", th.circuit(t))): assert old in b, old; b = b.replace(old, new)
    return b


def get(v: dict, state: dict, host: str, path: str) -> bytes | None:
    path = path.rstrip("/") or "/"; here = state["arrived"]
    if host == HOUSE:
        if path == "/climate": return climate(v, state)
        if path == "/bookings": return bookings(v, state)
        if path == "/rules": return rules(v)
        if path == "/canteen": return frame(HOUSE, "Canteen", f"<h1>Canteen</h1><p>Today: {v['lunch'][0]}. Tomorrow: {v['lunch'][1]}. Whoever wants the last piece of cake has to say so before noon.</p>", "Today")
        if path == "/arrive": return frame(HOUSE, "How to get here", f"<h1>How to get here</h1><p>There are {v['parking']} parking places behind the house. The bicycle room is swept on {v['bike']}, please take your bicycle out before.</p><p>The wireless for guests is called {v['wifi']}, the password is on the coffee machine.</p>", "Today")
        b = more(base.get(v, state, host, path))
        if path == "/building": return building(v, b.decode()).encode()
        return b.replace(b"<h2>From the front desk</h2>", b'<h2>Also</h2><ul><li><a href="/rules">House rules</a>: loans, evenings, invoices</li><li><a href="/canteen">Canteen</a></li><li><a href="/arrive">How to get here</a>: parking, bicycles, wireless</li></ul><h2>From the front desk</h2>') if b and path == "/" else b
    if host == SITE and path == "/visit" and "hours3" in here: return base.site({**v, "thursday2": v["thursday3"]}, {**state, "arrived": [*here, "new_hours"]}, path)
    if host == TRUCK and "crate_page3" in here: return base.get({**v, "window2": v["window3"]}, {**state, "arrived": [*here, "crate_page"]}, host, path)
    if host == PAPER:
        old = base.NEWS; base.NEWS = NEWS
        try: return base.get(v, state, host, path)
        finally: base.NEWS = old
    return base.get(v, state, host, path)


def post(v: dict, state: dict, host: str, path: str, form: dict):
    b, name, got = base.post(v, state, host, path, form); return (march(b) if b and host == HOUSE else b), name, got


def change(v: dict, state: dict, arrival: str) -> None:
    base.change(v, state, arrival)
    if arrival in ("climate2", "climate3"): state[f"read{arrival[-1]}"] = state.get("now", "")
    if arrival == "kites_page3":
        for r in state["bookings"]:
            if r["what"].startswith("Kite workshop") and r["by"] == "house": r["day"] = v["kites3"].isoformat()
