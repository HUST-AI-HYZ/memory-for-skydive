"""The pages on Friday, January 15: those of the school at the end of Thursday, and what only shows "now" has moved on. New is the table for
the trolley of Monday with its form, because one pair of jobs works there. The page Trays shows no numbers of Jo's any more: she is ill and
the trolley is empty. The other names are those that desktop/serve.py knows.
The state begins with that of the end of day 1 (desk/site.json in the world folder) and has one more list, "trays"."""
import datetime as dt, importlib.util, json, re          # noqa: F401  serve.py uses pages.dt
from pathlib import Path

from loop.world.pages import E, table

from .draw import long          # noqa: F401  serve.py uses pages.long

_spec = importlib.util.find_spec("loop.school.pages"); S = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(S)          # a copy of our own: Thursday's pages stay as they are for everybody else
S.TODAY = "Friday, January 15"; thursday, STAFF, HOSTS, P, bookings = S.staff, S.STAFF, S.HOSTS, S.P, S.bookings
WEATHER = {"Temperature": (41, "°F"), "Wind": (9, "mph"), "Pressure": (29.9, "in")}; PERIOD = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th", 6: "6th"}


def first_state(desk: Path) -> dict: return json.loads((desk / "site.json").read_text(encoding="utf-8"))


def moved(body: bytes, *pairs: tuple[str, str]) -> bytes:
    """Words of Thursday that are others on Friday; each must be there."""
    t = body.decode()
    for a, b in pairs: assert a in t, a; t = t.replace(a, b)
    return t.encode()


def trays(v: dict, state: dict, note: str = "") -> bytes:
    rows = sorted(state["trays"], key=lambda r: r["period"]); pick = lambda name, xs: f'<select name="{name}"><option></option>' + "".join(f"<option>{x}</option>" for x in xs) + "</select>"
    return S.frame(STAFF, "Trays", f'<h1>Trays</h1><p class="s">What goes onto the trolley</p><h2>On the trolley now</h2>' + P("Nothing. Jo is ill, the trolley is empty and stands in the prep room.") + "<h2>For Monday, January 18</h2>" + note
        + (table(("Period", "Class", "Groups", "Boxes"), [(PERIOD[r["period"]], E(r["class"]), r["groups"], r["boxes"]) for r in rows], {2, 3}) if rows else P("Nobody has written anything down yet."))
        + '<h2>New line for Monday</h2><p>Angus loads what stands here. A second line for the same class takes the place of the first.</p><form class="f" method="post" action="/trays"><label>Class</label><input name="class"><label>Period</label>' + pick("period", range(1, 7)) + '<label>Groups</label><input name="groups"><label>Boxes</label><input name="boxes"><button>Enter</button></form>'
        + "<h2>Next week</h2>" + P("The slips for the trays are written, the file with them is in the shared folder."))


def staff(v: dict, state: dict, path: str) -> bytes | None:
    if path == "/trays": return trays(v, state)
    if path == "/weather": return S.frame(STAFF, "Weather", f'<h1>Weather station on the roof</h1><p class="s">{S.TODAY}, reading 1 of 2, 8:00 AM. Older readings are not kept</p>' + table(("What", "Reading"), [(x, f"{y} {u}") for x, (y, u) in WEATHER.items()], {1}) + "<h2>Greenhouse</h2>" + P(f"From a wind of {v['wind_limit']} mph on, the windows of the greenhouse have to be shut. Bea has the crank."))
    if path == "/canteen": return S.frame(STAFF, "Canteen", "<h1>Canteen</h1>" + P(f"Today: {v['lunch'][1]}. On Monday: noodles with cheese. Whoever brings back the tray gets an apple."), on="Today")
    body = thursday(v, state, path)
    if path == "/": return moved(body, ("who takes whose lessons tomorrow", "who takes whose lessons today"), ("<h2>From the office</h2>", "<h2>From the office</h2><p>Jo Catterlow is ill today.</p>"))
    if path == "/cover": return moved(body, ("Cover for tomorrow, Friday", "Cover for today, Friday"), (f"from {state['cover_at']} today", f"from {state['cover_at']} yesterday"))
    return body


S.staff = staff; get, change = S.get, S.change


def post(v: dict, state: dict, host: str, path: str, form: dict) -> tuple[bytes | None, str | None, dict]:
    if host != STAFF or path != "/trays": return S.post(v, state, host, path, form)
    f = {k: x.strip() for k, x in form.items()}; no = lambda t: f'<p class="no">{t}</p>'; missing = [n for n in ("class", "period", "groups", "boxes") if not f.get(n)]
    if missing: return trays(v, state, no("Please fill in: " + ", ".join(missing) + ".")), None, f
    if not all(re.fullmatch(r"\d{1,3}", f[n]) for n in ("groups", "boxes")) or f["period"] not in "123456": return trays(v, state, no("Groups and boxes are numbers.")), None, f
    row = {"id": len(state["trays"]), "class": f["class"][:20], "period": int(f["period"]), "groups": int(f["groups"]), "boxes": int(f["boxes"]), "by": "desk"}; same = lambda a: re.sub(r"\W|class", "", a.lower())
    state["trays"] = [r for r in state["trays"] if same(r["class"]) != same(row["class"])] + [row]; return trays(v, state), "trolley", row
