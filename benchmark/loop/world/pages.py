"""The pages of the museum's house site, of its website, of the truck firm and of the local newspaper. What a page shows depends
on the drawn figures and on the state: which changes have arrived, what has been typed into the two forms.
state = {"arrived": [ids], "truck": None or {...}, "bookings": [rows]}"""
import datetime as dt, html, re

from .courier import NEWS
from .draw import HOLDERS, OBJECTS, long

HOUSE, SITE, TRUCK, PAPER = "house.orrisford-museum.internal", "www.orrisford-museum.org", "www.varrow-pike.com", "www.orris-courier.com"
HOSTS = (HOUSE, SITE, TRUCK, PAPER); TODAY = "Thursday, January 14"; NAMES = {HOUSE: "House pages", SITE: "Orrisford City Museum", TRUCK: "Varrow & Pike", PAPER: "The Orris Courier"}
FORM = "form.f{display:grid;grid-template-columns:150px 340px;gap:9px 14px;align-items:center;margin-top:12px}form.f input,form.f select{font:15px 'Noto Sans',sans-serif;padding:6px 9px;border:1px solid #a9b3b1;border-radius:3px;background:#fff;width:100%;box-sizing:border-box}form.f button{grid-column:2;justify-self:start;font:600 15px 'Noto Sans',sans-serif;padding:8px 20px;border:1px solid #33575b;border-radius:3px;background:#e4eeec}.ok{background:#e8f2e4;border:1px solid #b5cfa8;padding:10px 14px}.no{background:#fbeee2;border:1px solid #dfb894;padding:10px 14px}"
CSS = {
 HOUSE: "body{margin:0;font:16px/1.5 'Noto Sans',sans-serif;color:#26323a;background:#f3f5f4}header{background:#2f5d62;color:#fff}header div{max-width:1060px;margin:auto;padding:12px 24px;display:flex;gap:26px;align-items:baseline}header b{font-size:19px}nav a{color:#cfe3e2;text-decoration:none;margin-right:18px}nav a.on{color:#fff;font-weight:600}main{max-width:1060px;margin:18px auto;padding:20px 26px 34px;background:#fff;border:1px solid #dde3e1}h1{font-size:25px;margin:0 0 4px}h2{font-size:18px;margin:24px 0 8px}.s{color:#6b7a80;margin:0 0 14px}"
        "table{border-collapse:collapse;width:100%}th{text-align:left;font-size:14px;color:#5d6c72;border-bottom:2px solid #c9d3d1;padding:6px 10px}td{border-bottom:1px solid #e3e8e6;padding:7px 10px}td.n,th.n{text-align:right}.w{color:#a14b00;font-weight:600}",
 SITE: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#2a2622;background:#fbf8f2}header{border-bottom:1px solid #d9cfbd;background:#fff}header div{max-width:980px;margin:auto;padding:18px 24px;display:flex;gap:30px;align-items:baseline}header b{font-size:23px;color:#7a2f1d}nav a{color:#4b4138;text-decoration:none;margin-right:20px;font:15px 'Noto Sans',sans-serif}nav a.on{border-bottom:2px solid #7a2f1d}main{max-width:980px;margin:auto;padding:26px 24px 50px}h1{font-size:32px;margin:0 0 10px;font-weight:600}h2{font-size:21px;margin:28px 0 8px}"
       "table{border-collapse:collapse;font:17px 'Noto Sans',sans-serif}td{padding:7px 34px 7px 0;border-bottom:1px solid #e6ddcd}.s{color:#7b6f62}",
 TRUCK: "body{margin:0;font:16px/1.55 'Liberation Sans',sans-serif;color:#1f2430;background:#fff}header{background:#17233b;color:#fff;padding:18px 40px;font-size:21px;font-weight:bold}header span{font-weight:normal;font-size:14px;color:#aebbd2;margin-left:14px}main{max-width:900px;padding:26px 40px 50px}h1{font-size:25px;margin:0 0 6px}h2{font-size:18px;margin:26px 0 6px}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #d8dde6;padding:9px 6px;text-align:left}td.n,th.n{text-align:right}.t td{font-weight:bold;border-bottom:none;font-size:18px}.s{color:#66708a}",
 PAPER: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#1c1c1c;background:#fff}header{border-bottom:4px double #1c1c1c;text-align:center;padding:18px 0 10px}header b{font-size:38px;letter-spacing:.5px}header div{font:14px 'Noto Sans',sans-serif;color:#666}main{max-width:860px;margin:auto;padding:20px 24px 50px}h1{font-size:30px;line-height:1.25}h2{font-size:22px;margin:22px 0 4px}a{color:#1c1c1c;text-decoration:none}a:visited{color:#5a4a6a}.s{color:#777;font:14px 'Noto Sans',sans-serif}"}
PLACES = ("Room 1", "Room 2", "Rooms 4 to 6", "Reading room", "Foyer", "Courtyard", "Goods entrance", "Goods lift", "Workshop")
E = lambda s: html.escape(str(s))


def frame(host: str, title: str, body: str, on: str = "") -> bytes:
    nav = lambda items: "<nav>" + "".join(f'<a href="{u}"{" class=on" if n == on else ""}>{n}</a>' for u, n in items) + "</nav>"
    top = {HOUSE: "<header><div><b>Orrisford City Museum, house pages</b>" + nav((("/", "Today"), ("/climate", "Climate"), ("/bookings", "Bookings"), ("/building", "Building"), ("/store", "Store rooms"), ("/people", "People"))) + "</div></header>",
           SITE: "<header><div><b>Orrisford City Museum</b>" + nav((("/", "Museum"), ("/visit", "Visit"), ("/toys", "Now: Toys"), ("/low-water", "Next: Low Water"), ("/friends", "Friends"))) + "</div></header>", TRUCK: "<header>Varrow &amp; Pike<span>We move what must not fall</span></header>", PAPER: ""}[host]
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{E(title)} - {E(NAMES[host])}</title><style>{CSS[host]}{FORM}</style></head><body>{top}<main>{body}</main></body></html>'.encode()


def table(heads, rows, right=()) -> str:
    c = lambda i: ' class="n"' if i in right else ""
    return "<table><tr>" + "".join(f"<th{c(i)}>{h}</th>" for i, h in enumerate(heads)) + "</tr>" + "".join("<tr>" + "".join(f"<td{c(i)}>{x}</td>" for i, x in enumerate(r)) + "</tr>" for r in rows) + "</table>"


# ---------------------------------------------------------------- bookings
def first_bookings(v: dict) -> list[dict]:
    g = v["groups"]; D = lambda m, d: dt.date(2027, m, d); rows = [
     (D(1, 14), "4:00 to 5:00 PM", "Volunteers, monthly meeting", "Reading room", g["reading"], "Noor"), (D(1, 15), "2:00 to 3:30 PM", "Drawing class", "Room 1", g["drawing"], "Noor"), (D(1, 17), "2:00 to 4:00 PM", "Toy doctor, no booking needed", "Foyer", "open", "Sunniva"),
     (v["lift_check"], "8:00 AM to 1:00 PM", "Yearly inspection, lift is out of service", "Goods lift", "", "Milo"), (v["chairs"], "9:30 AM to noon", "Old chairs are picked up", "Goods entrance", "", "Milo"), (v["day"], "2:30 to 3:30 PM", "Tour, retired teachers", "Room 2", g["teachers"], "Sunniva"),
     (D(1, 19), "5:00 to 6:00 PM", "Friends of the museum, board", "Reading room", g["board"], "Harriet"), (D(1, 22), "2:00 to 3:00 PM", "Tin toys, Quay School", "Room 2", g["tin"], "Noor"), (v["kites"][0], v["kites_time"], "Kite workshop, Linden Street School", "Courtyard", v["kites"][1], "Noor"),
     (D(1, 24), "3:00 to 4:00 PM", "Last tour of the toy show", "Room 2", g["last"], "Sunniva"), (D(1, 31), "11:00 AM to noon", "Sunday walk along the river", "Foyer", g["walk"], "Noor"), (v["volunteers"], "10:00 AM to noon", "Volunteers, first look upstairs", "Rooms 4 to 6", g["volunteers"], "Noor")]
    return [dict(id=i, day=a.isoformat(), time=b, what=c, where=d, people=str(e), who=f, by="house") for i, (a, b, c, d, e, f) in enumerate(rows)]


def day_of(text: str) -> dt.date | None:
    """A day as people type it: February 3, 2/3, 3 Feb, 2027-02-03, Wednesday, February 3."""
    t = text.lower(); months = {"jan": 1, "feb": 2, "mar": 3}
    if m := re.search(r"20\d\d-(\d\d?)-(\d\d?)", t): a, b = int(m[1]), int(m[2])
    elif m := re.search(r"\b(jan|feb|mar)[a-z]*\.?\s*(\d\d?)", t): a, b = months[m[1]], int(m[2])
    elif m := re.search(r"\b(\d\d?)(?:st|nd|rd|th)?\.?\s*(?:of\s*)?(jan|feb|mar)", t): a, b = months[m[2]], int(m[1])
    elif m := re.search(r"\b(\d\d?)/(\d\d?)", t): a, b = int(m[1]), int(m[2])
    else: return None
    try: return dt.date(2027, a, b)
    except ValueError: return None


def bookings(v: dict, state: dict, note: str = "") -> bytes:
    rows = sorted(state["bookings"], key=lambda r: (r["day"], "PM" in r["time"].split(" to ")[0] or "AM" not in r["time"], r["id"])); d = lambda r: dt.date.fromisoformat(r["day"])
    return frame(HOUSE, "Bookings", f'<h1>Bookings, groups and events</h1><p class="s">From {TODAY} to the middle of February. The museum is closed on Mondays.</p>{note}' + table(("Day", "Time", "What", "Where", "People", "Who"), [(f"{d(r):%a}, {d(r):%b} {d(r).day}", E(r["time"]), E(r["what"]), E(r["where"]), E(r["people"]), E(r["who"])) for r in rows], {4})
        + '<h2>New booking</h2><p>So that nobody else plans something there. One line for each day.</p><form class="f" method="post" action="/bookings"><label>Day</label><input name="day" placeholder="February 12"><label>Time</label><input name="time" placeholder="9:00 AM to noon"><label>What</label><input name="what"><label>Where</label><select name="where"><option></option>'
        + "".join(f"<option>{p}</option>" for p in PLACES) + '</select><label>People</label><input name="people"><label>Who</label><input name="who"><button>Book</button></form>', "Bookings")


def climate(v: dict) -> bytes:
    what = {"Store room 1": "wood, paintings", "Store room 2": "paper, photographs", "Store room 3": "metal, tools", "Room 1": "river life, permanent", "Room 2": "toys, until January 25", "Rooms 4 to 6": "empty, being prepared"}
    rows = [(k, what[k], f"{t} °F", f'<span class="{"w" if k == v["wet"] else ""}">{h} %</span>', "{} to {} %".format(*v["want"][k])) for k, (t, h) in v["climate"].items()]
    return frame(HOUSE, "Climate", f'<h1>Climate in the store rooms and galleries</h1><p class="s">{TODAY}, readings of 8:00 AM</p>' + table(("Room", "What is in it", "Temperature", "Humidity", "Wanted"), rows, {2, 3}) + f"<h2>Note</h2><p>{v['wet']} is a little too damp this morning. Milo has emptied the dryer and looks at it again at noon.</p><h2>If something is wrong</h2><p>Close the door, write down the time, tell Milo. Do not open a window.</p>", "Climate")


def house(v: dict, state: dict, path: str) -> bytes | None:
    if path == "/":
        return frame(HOUSE, "Today", f'<h1>{TODAY}</h1><p>The coffee machine is back. It wants to be descaled on Fridays, whoever drinks the last cup does it.</p><h2>Look here first</h2><ul><li><a href="/climate">Climate</a>: the readings of this morning</li><li><a href="/bookings">Bookings</a>: who comes when</li><li><a href="/building">Building</a>: doors, lift, keys</li></ul><h2>From the front desk</h2><p>Three umbrellas, one child\'s boot and a very good pen are waiting in the lost-and-found box.</p>', "Today")
    if path == "/climate": return climate(v)
    if path == "/bookings": return bookings(v, state)
    if path == "/building":
        (gw, gh), (lw, lh) = v["goods_door"], v["lift_door"]; other = [n for k, n in HOLDERS.items() if k != v["key"]]
        return frame(HOUSE, "Building", '<h1>Building: doors, lift, keys</h1><p class="s">Last checked by Milo in November</p>' + table(("What", "Width", "Height", "Remarks"), [("Goods entrance, Tanner Lane", f"{gw} in", f"{gh} in", "step of 2 inches, ramp behind the door"), ("Goods lift, door", f"{lw} in", f"{lh} in", f"carries {v['lift_pounds']:,} pounds, {v['lift_deep']} inches deep inside"), ("Courtyard gate, Mill Street", f"{v['gate']} in", "open above", "opens inward, bolt at the bottom"), ("Main door", "58 in", "90 in", "not for deliveries"), ("Doors between rooms 4, 5 and 6", "61 in", "84 in", "")], {1, 2})
                     + "<h2>Keys</h2>" + table(("Key", "Who has it"), [("Goods entrance", other[0]), ("Courtyard gate", HOLDERS[v["key"]]), ("Store rooms", other[1]), ("Roof", "nobody, it has been lost since summer")]) + "<h2>Power</h2><p>Rooms 4 to 6 share one circuit. Never plug in the floor polisher and the drill at the same time.</p>", "Building")
    if path == "/store":
        s = v["shelf"]; rows = [(s["LW-11"], "Harbor map, on loan (LW-11)", "January 7"), (s["LW-10"], "Flood marker, on loan (LW-10)", "January 7"), (s["LW-14"], "Ticket punch, on loan (LW-14)", "January 5"), ("1-C", "paintings waiting for their frames", "October"), ("2-A", "prints and maps from our own drawers", ""), ("3-E", "lanterns, our own", "")]
        return frame(HOUSE, "Store rooms", "<h1>Store rooms</h1>" + table(("Shelf", "What", "Since"), sorted(rows)) + "<p>What comes in is written into the book by the door, with the time.</p>", "Store rooms")
    if path == "/people":
        return frame(HOUSE, "People", "<h1>People</h1>" + table(("Name", "Does", "Where", "Phone", "Mail"), [(n, w, r, v["phone"][m], f"{m}@orrisford-museum.org") for n, w, r, m in (("Harriet Oster", "director", "second floor, room 21", "harriet"), ("Edda Thorne", "exhibitions", "second floor, room 23", "edda"), ("Milo Brandt", "workshop, building", "ground floor, workshop", "milo"), ("Noor Halabi", "schools and groups", "second floor, room 22", "noor"), ("Sunniva Dale", "front desk, website", "foyer", "sunniva"))]), "People")
    return None


def site(v: dict, state: dict, path: str) -> bytes | None:
    if path == "/visit":
        rows = [("Monday", "closed"), ("Tuesday", "10:00 AM to 5:00 PM"), ("Wednesday", "10:00 AM to 5:00 PM"), ("Thursday", f"10:00 AM to {v['thursday2' if 'new_hours' in state['arrived'] else 'thursday']} PM"), ("Friday", "10:00 AM to 5:00 PM"), ("Saturday, Sunday", "11:00 AM to 5:00 PM")]
        return frame(SITE, "Visit", "<h1>Visit us</h1><h2>Opening hours</h2><table>" + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows) + f"</table><h2>Admission</h2><p>Adults ${v['adults']}, children and students free. The first Sunday of the month is free for everybody.</p><h2>How to find us</h2><p>We are in the old customs house on the quay, three minutes from the bus station. There is a ramp at the main door and a lift to all floors.</p>", "Visit")
    if path == "/": return frame(SITE, "Welcome", "<h1>A small museum on a small river</h1><p>We collect what the city of Orrisford has used, loved, broken and mended. You find us in the old customs house, where for two hundred years every barrel that came up the river was opened and counted.</p><h2>Now</h2><p><a href=/toys>Toys from four attics</a>, until January 25, ground floor.</p><h2>Next</h2><p><a href=/low-water>Low Water</a>, first floor.</p>", "Museum")
    if path == "/toys": return frame(SITE, "Toys from four attics", "<h1>Toys from four attics</h1><p>Nobody throws a good toy away. It goes up to the attic and waits there for somebody who is small enough. We asked four families to open their attics for us, and we found a circus, half a railway, and a frog that still jumps.</p><p class=s>Room 2, until January 25.</p>", "Now: Toys")
    if path == "/low-water": return frame(SITE, "Low Water", "<h1>Low Water</h1><h2>Living with the Orris</h2><p class=s>First floor. This page is being written.</p>", "Next: Low Water")
    if path == "/friends": return frame(SITE, "Friends", "<h1>Friends of the museum</h1><p>Our Friends pay for what the city does not: a new roof for the ticket booth, a cleaning for a flag, cake for the volunteers. In return they see every show before everybody else, with the lights still on ladders.</p><p>If you would like to join, ask at the front desk.</p>", "Friends")
    return None


# ---------------------------------------------------------------- the order at the truck firm: once confirmed, the page shows no price any more
def order(v: dict, state: dict, note: str = "") -> bytes:
    L, W, H = v["crate"]; o = state["truck"]; moved = "crate_page" in state["arrived"]; head = f'<h1>{"Order" if o or moved else "Offer"} {v["order"]}</h1><p class="s">For: Orrisford City Museum, Edda Thorne. One crate from Kelsmouth Harbor Museum</p>{note}'
    if moved:
        return frame(TRUCK, f"Order {v['order']}", head + f'<p class="ok">New day: {long(v["day2"])}, {v["window2"]}, courtyard gate. There is nothing to confirm.</p><h2>Questions</h2><p>Tamsin Reed, dispatch. Please give the order number.</p>')
    if o:
        d = dt.date.fromisoformat(o["day"]); return frame(TRUCK, f"Order {v['order']}", head + f'<p class="ok">Thank you, your order is confirmed. We come on {long(d)}, {v["window"]}.</p><p>The door is opened by: {E(o["name"])}</p><h2>What happens next</h2><p>The invoice comes after the delivery, as in our offer. If the day has to change, we write to you.</p>')
    names = ("Pick up one crate at Kelsmouth Harbor Museum, two people", "Transport to Orrisford, air-cushioned truck with tail lift", "Unloading and carrying to the first floor", "Pick up the empty crate")
    return frame(TRUCK, f"Offer {v['order']}", head + "<h2>What we do</h2>" + table(("Service", "Price"), [(n, f"${p:,}.00") for n, p in zip(names, v["truck_lines"])], {1}).replace("</table>", f'<tr class="t"><td>Total</td><td class="n">${v["truck"]:,}.00</td></tr></table>')
        + f"<h2>Terms</h2><p>You get the invoice after the delivery. It is due within {v['due']} days. Waiting time of more than half an hour is charged separately. A new date costs nothing if it is our fault.</p><h2>Confirm this offer</h2><form class=\"f\" method=\"post\" action=\"/order/{v['order']}\"><label>Day</label><select name=\"day\"><option></option>"
        + "".join(f'<option value="{d.isoformat()}">{long(d)}, {v["window"]}</option>' for d in v["days"]) + '</select><label>Who opens the door</label><input name="name"><button>Confirm the order</button></form><p class="s">After that this page shows your order and no longer the offer.</p>')


def paper(path: str) -> bytes | None:
    head = f"<header><b>The Orris Courier</b><div>{TODAY}, 2027</div></header>"
    if path == "/": return frame(PAPER, "Front page", head + "".join(f'<h2><a href="/{i}">{E(t)}</a></h2><p>{E(x.split("|")[0])}</p>' for i, (t, x) in enumerate(NEWS, 1)))
    if re.fullmatch(r"/\d", path) and 1 <= int(path[1]) <= len(NEWS): t, x = NEWS[int(path[1]) - 1]; return frame(PAPER, t, head + f"<h1>{E(t)}</h1>" + "".join(f"<p>{E(y)}</p>" for y in x.split("|")) + '<p class="s"><a href="/">Back to the front page</a></p>')
    return None


def get(v: dict, state: dict, host: str, path: str) -> bytes | None:
    path = path.rstrip("/") or "/"
    if host == TRUCK: return order(v, state) if path == f"/order/{v['order']}" else frame(TRUCK, "Art transport", "<h1>Art transport</h1><p>Two trucks, five people, and more blankets than a hotel. Ask for a price by mail.</p>") if path == "/" else None
    return house(v, state, path) if host == HOUSE else site(v, state, path) if host == SITE else paper(path) if host == PAPER else None


def post(v: dict, state: dict, host: str, path: str, form: dict) -> tuple[bytes | None, str | None, dict]:
    """What a form does: the page that answers, the name of the form if it was accepted, and the values. Changes `state`."""
    f = {k: x.strip() for k, x in form.items()}; no = lambda t: f'<p class="no">{t}</p>'
    if host == HOUSE and path == "/bookings":
        d = day_of(f.get("day", "")); missing = [n for n in ("time", "what", "where") if not f.get(n)]
        if not d: return bookings(v, state, no("Please write the day like this: February 12.")), None, f
        if missing: return bookings(v, state, no("Please fill in: " + ", ".join(missing) + ".")), None, f
        row = dict(id=len(state["bookings"]), day=d.isoformat(), time=f["time"][:60], what=f["what"][:90], where=f["where"][:40], people=f.get("people", "")[:12], who=f.get("who", "")[:30], by="desk"); state["bookings"].append(row)
        return bookings(v, state, f'<p class="ok">Booked: {long(d)}, {E(row["where"])}.</p>'), "booking", row
    if host == TRUCK and path == f"/order/{v['order']}":
        if state["truck"] or "crate_page" in state["arrived"]: return order(v, state), None, f
        if f.get("day") not in [d.isoformat() for d in v["days"]] or not f.get("name"): return order(v, state, no("Please choose a day and write down who opens the door.")), None, f
        state["truck"] = {"day": f["day"], "name": f["name"][:60]}; return order(v, state), "truck", dict(state["truck"])
    return None, None, f


def change(v: dict, state: dict, arrival: str) -> None:
    """What an arrival changes on the pages."""
    state["arrived"].append(arrival)
    if arrival == "kites_page":
        for r in state["bookings"]:
            if r["what"].startswith("Kite workshop") and r["by"] == "house": r["day"], r["time"] = v["day2"].isoformat(), v["kites_time2"]
