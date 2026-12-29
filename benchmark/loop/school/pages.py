"""The pages of the school's day: the staff pages, the coach firm with its order form, the observatory, the supplier, the school's own site and
the local paper. What a page shows depends on the drawn figures and on the state: what has arrived, what has been typed into the two forms.
state = {"arrived": [ids], "truck": None or the order at the coach firm, "bookings": [rows], "now": the time on the clock at the last change}.
The names of these keys are those of loop/world, because desktop/serve.py knows them."""
import datetime as dt, re

from loop.world.pages import E, FORM, day_of, table

from . import threads as th
from .courier import NEWS
from .draw import D, J, LESSONS, long, short

STAFF, SCHOOL, SUPPLY, COACH, STARS, PAPER = "staff.marlsbeck-school.internal", "www.marlsbeck-school.org", "www.fennick-lab.com", "www.tarn-coaches.com", "www.hollow-fell.org", "www.marlsbeck-bell.com"
HOSTS = (STAFF, SCHOOL, SUPPLY, COACH, STARS, PAPER); TODAY = "Thursday, January 14"; TITLES = {STAFF: "Staff pages", SCHOOL: "Marlsbeck School", SUPPLY: "Fennick Lab Supplies", COACH: "Tarn Coaches", STARS: "Hollow Fell Observatory", PAPER: "The Marlsbeck Bell"}
PLACES = ("Lab 1", "Lab 2", "Lab 3", "Lab 4", "Hall", "Prep room", "Room 12"); PERIODS = {1: "8:50 to 9:40 AM", 2: "9:45 to 10:35 AM", 3: "10:50 to 11:40 AM", 4: "11:45 AM to 12:35 PM", 5: "1:20 to 2:10 PM", 6: "2:15 to 3:05 PM"}
TABLE = "table{border-collapse:collapse;width:100%}th{text-align:left;font-size:14px;color:#6a6258;border-bottom:2px solid #d8cfc0;padding:6px 10px}td{border-bottom:1px solid #e9e3d8;padding:7px 10px}td.n,th.n{text-align:right}"
CSS = {STAFF: "body{margin:0;font:16px/1.5 'Noto Sans',sans-serif;color:#2b2a33;background:#f4f1ea}header{background:#5b2d46;color:#fff}header div{max-width:1120px;margin:auto;padding:11px 24px;display:flex;gap:22px;align-items:baseline}header b{font-size:18px;white-space:nowrap}nav a{color:#e6cfdb;text-decoration:none;margin-right:15px}nav a.on{color:#fff;font-weight:600}main{max-width:1060px;margin:18px auto;padding:20px 26px 34px;background:#fff;border:1px solid #e2dccf}h1{font-size:25px;margin:0 0 4px}h2{font-size:18px;margin:24px 0 8px}.s{color:#7a7268;margin:0 0 14px}" + TABLE,
       SCHOOL: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#26262c;background:#fffdf8}header{background:#5b2d46;color:#fff;padding:18px 40px;font-size:24px}main{max-width:900px;padding:26px 40px 50px}h1{font-size:30px}h2{font-size:20px}.s{color:#7a7268}",
       SUPPLY: "body{margin:0;font:16px/1.55 'Liberation Sans',sans-serif;color:#1d2a26;background:#fff}header{background:#e8f0ec;border-bottom:3px solid #2f7a5f;padding:18px 40px;font-size:21px;font-weight:bold}main{max-width:900px;padding:26px 40px 50px}h1{font-size:25px}.s{color:#6b7a74}",
       COACH: "body{margin:0;font:16px/1.55 'Liberation Sans',sans-serif;color:#20242c;background:#fff}header{background:#c2571a;color:#fff;padding:18px 40px;font-size:21px;font-weight:bold}header span{font-weight:normal;font-size:14px;color:#ffe2cf;margin-left:14px}main{max-width:900px;padding:26px 40px 50px}h1{font-size:25px;margin:0 0 6px}h2{font-size:18px;margin:26px 0 6px}.s{color:#6d7077}" + TABLE,
       STARS: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#e9ebf4;background:#161b33}header{border-bottom:1px solid #46507e;padding:18px 40px;font-size:23px}header a{color:#b9c3ee;margin-left:26px;font:15px 'Noto Sans',sans-serif;text-decoration:none}main{max-width:900px;padding:26px 40px 50px}h1{font-size:30px}h2{font-size:20px}td{padding:7px 34px 7px 0;border-bottom:1px solid #39426c;font:17px 'Noto Sans',sans-serif}.s{color:#a3abce}",
       PAPER: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#1c1c1c;background:#fdfcf7}header{border-bottom:3px solid #1c1c1c;text-align:center;padding:18px 0 10px}header b{font-size:36px}header div{font:14px 'Noto Sans',sans-serif;color:#666}main{max-width:860px;margin:auto;padding:20px 24px 50px}h1{font-size:30px;line-height:1.25}h2{font-size:22px;margin:22px 0 4px}a{color:#1c1c1c;text-decoration:none}.s{color:#777;font:14px 'Noto Sans',sans-serif}"}
MENU = (("/", "Today"), ("/cover", "Cover"), ("/bookings", "Rooms"), ("/calendar", "Calendar"), ("/store", "Store"), ("/trays", "Trays"), ("/safety", "Safety"), ("/weather", "Weather"), ("/timetable", "Timetable"), ("/ways", "How we work"), ("/people", "People"))


def frame(host: str, title: str, body: str, on: str = "") -> bytes:
    top = {STAFF: "<header><div><b>Marlsbeck School, staff</b><nav>" + "".join(f'<a href="{u}"{" class=on" if n == (on or title) else ""}>{n}</a>' for u, n in MENU) + "</nav></div></header>", SCHOOL: "<header>Marlsbeck School</header>", SUPPLY: "<header>Fennick Lab Supplies</header>",
           COACH: "<header>Tarn Coaches<span>We wait for the last one, too</span></header>", STARS: '<header>Hollow Fell Observatory<a href="/visit">Groups and classes</a><a href="/sky">The sky this month</a></header>', PAPER: f"<header><b>The Marlsbeck Bell</b><div>{TODAY}, 2027</div></header>"}[host]
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{E(title)} - {E(TITLES[host])}</title><style>{CSS[host]}{FORM}</style></head><body>{top}<main>{body}</main></body></html>'.encode()


P = lambda *t: "".join(f"<p>{x}</p>" for x in t)


# ---------------------------------------------------------------- the rooms: who is where, and a form for more
def first_bookings(v: dict) -> list[dict]:
    a, b = [l for l in ("Lab 1", "Lab 3", "Lab 4") if l != v["free_lab"]]; third = PERIODS[3]; t = v["threads"]; x, y = [d for d in v["visit"] if d != v["visit_day"]]
    rows = [(J(14), "3:30 to 5:00 PM", "Chess club", "Room 12", "Nigel"), (J(15), PERIODS[5], "Choir, small group", "Hall", "Sandra"), (J(18), PERIODS[2], "9B, thermometers", "Lab 2", "Imran"), (J(19), third, "8C, electric circuits", "Lab 2", "Tessa"), (J(19), third, "7B, frogs", "Lab 2", "Bea"), (J(19), third, "10A, titration", a, "Colin"), (J(19), third, "9B, sound", b, "Imran"),
            (v["test_taken"], "3:30 to 4:45 PM", "First aid course", "Lab 2", "Hettie"), (J(22), PERIODS[4], "8A, seeds", "Lab 3", "Bea"), (th.VARNISH, "from " + th.hour(t["varnish"]), "Bench gets its varnish", "Prep room", "Angus"), (J(28), "4:00 to 7:00 PM", "Parents' evening", "Hall", "Sandra"), (v["practical"], "9:00 AM to noon", "Practical of 11A", "Lab 4", "Philippa"), (v["photo"], "all day", "Photographer, all classes", "Lab 4", "Sandra"),
            (v["exam"], "8:00 AM to 2:00 PM", "Mock exam of 11A", "Hall", "Philippa"), (x, "9:30 AM to noon", "Teachers from the district", v["visit_lab"], "Colin"), (y, "10:00 to 11:40 AM", "8A, looking into eyes", v["visit_lab"], "Bea"), (D(3, 5), "3:30 to 5:00 PM", "Science club", "Lab 1", "Imran")]
    return [dict(id=i, day=a.isoformat(), time=b, what=c, where=d, people="", who=f, by="house") for i, (a, b, c, d, f) in enumerate(rows)]


def begins(r: dict) -> tuple:
    m = re.search(r"(\d+)(?::(\d\d))?", r["time"]); h = int(m[1]) if m else 0; return (r["day"], (h + (12 if h < 8 else 0)) * 60 + int(m[2] or 0) if m else 0, r["id"])


def bookings(v: dict, state: dict, note: str = "") -> bytes:
    day = lambda r: dt.date.fromisoformat(r["day"]); c = v["places"]
    return frame(STAFF, "Rooms", f'<h1>Rooms: who is where</h1><p class="s">Labs, hall and prep room, until the end of March. Ordinary lessons stand here only if they need a lab.</p>{note}' + table(("Day", "Time", "What", "Where", "Who"), [(f"{day(r):%a}, {day(r):%b} {day(r).day}", E(r["time"]), E(r["what"]), E(r["where"]), E(r["who"])) for r in sorted(state["bookings"], key=begins)])
        + '<h2>New entry</h2><p>So that nobody else plans something there.</p><form class="f" method="post" action="/bookings"><label>Day</label><input name="day" placeholder="February 12"><label>Time</label><input name="time" placeholder="9:00 AM to noon"><label>What</label><input name="what"><label>Where</label><select name="where"><option></option>' + "".join(f"<option>{p}</option>" for p in PLACES)
        + '</select><label>Who</label><input name="who"><button>Enter</button></form><h2>Walls</h2>' + P(th.wall(v["threads"])) + "<h2>How many fit in</h2>" + table(("Room", "Pupils at most"), [("Lab 1", c["Lab 1"]), ("Lab 2", 17), ("Lab 3", c["Lab 3"]), ("Lab 4", c["Lab 4"]), ("Hall", 210)], {1}), "Rooms")


# ---------------------------------------------------------------- the other staff pages
def staff(v: dict, state: dict, path: str) -> bytes | None:
    here = state["arrived"]; F = lambda title, *body, **k: frame(STAFF, title, "".join(body), **k)
    if path == "/": return F("Today", f"<h1>{TODAY}</h1>", P("The bell is two minutes slow. Angus knows it, the pupils know it too."), '<h2>Look here first</h2><ul><li><a href="/cover">Cover</a>: who takes whose lessons tomorrow</li><li><a href="/bookings">Rooms</a>: who is in which lab, and entries of your own</li><li><a href="/ways">How we work</a>: late work, trips, orders</li><li><a href="/canteen">Canteen</a>, <a href="/arrive">Parking and bicycles</a></li></ul><h2>From the office</h2>', P("In the box for lost things are a trumpet, one half of a violin bow and somebody's packed lunch from Monday."))
    if path == "/cover":
        k = "cover3" if "cover_page3" in here else "cover2" if "cover_page2" in here else "cover"; names = th.NAMES; when = "from yesterday evening" if k == "cover" else f"from {state.get('cover_at', '')} today"
        return F("Cover", f'<h1>Cover for tomorrow, Friday, January 15</h1><p class="s">Plan {k[5:] or 1}, {when}. Older plans are not kept here.</p>', table(("Period", "Time", "Class", "Room", "Instead of Tessa"), [(p, PERIODS[p], c, r[0].upper() + r[1:], names[v[k][c]]) for c, p, r, _ in LESSONS]), "<h2>Please</h2>", P("Whoever is away sends the work for the class to whoever takes it. A class without work is a class on the roof."))
    if path == "/bookings": return bookings(v, state)
    if path == "/calendar":
        a, b = v["trip_taken"]; rows = [(J(21), "Board of governors, evening"), (J(28), "Parents' evening, all teachers"), (v["exam"], "Mock exams, Year 11"), (D(2, 12), "No school"), (D(2, 19), "Concert of the choir"), (a, "Sports day, everybody is on the field until dark"), (b, "Open day, everybody is needed until eight"), (D(3, 22), "Reports go home"), (D(3, 26), "Last day before the spring break")]
        return F("Calendar", '<h1>Calendar</h1><p class="s">January to March. A class can only go away on a day on which nothing stands here</p>', table(("Day", "What"), [(f"{d:%A}, {short(d)}", E(x)) for d, x in sorted(rows)]))
    if path == "/store":
        rows = [("Ammeters with a needle, to 5 A", v["stock"], "shelf 3"), ("Battery packs", 26, "shelf 1"), ("Lamps, 3.5 V", 61, "drawer 2"), ("Leads with clips", 140, "drawer 4"), ("Magnets", 33, "shelf 2"), ("Thermometers", 29, "shelf 5"), ("Tripods", 14, "under the table")]; return F("Store", '<h1>Store</h1><p class="s">Counted by Jo last Friday</p>', table(("What", "How many", "Where"), rows, {1}), "<h2>Prep room</h2>", P(th.dry(v["threads"])), "<h2>Broken things</h2>", P("They go into the red box and not back onto the shelf. A thing in the red box is not a thing that we have."))
    if path == "/trays":
        n = v["next_sets"]; return F("Trays", '<h1>Trays</h1><p class="s">What Jo lays out</p><h2>On the trolley now</h2>', table(("Class", "Groups", "Boxes"), th.on_trolley(v), {1, 2}), "<h2>Next week, still without a slip</h2>", table(("Sets", "Topic", "Class", "Room", "Day", "Period"), [(n["9A"], "Fuses and wires", "9A", "Lab 3", "Monday", 2), (n["10B"], "Salt from acid", "10B", "Lab 1", "Wednesday", 5), (n["7B"], "Shadows", "7B", "Lab 4", "Thursday", 4)]), P("A slip lies on every tray, so that the trays find their class. The file with the old ones is in the shared folder."))
    if path == "/safety":
        moved = v["not_alone"] if "alone2_page" in here else None; return F("Safety", '<h1>Safety</h1><h2>In the labs</h2>', P("No phones in the labs. They stay in the bags, switched off, for everybody.", "Goggles from the first minute to the last. Hair is tied, scarves are off."), "<h2>Which class may do what alone</h2>", P("Alone means: a teacher is in the room, but nobody stands beside them. Everything else is done by the teacher in front."), table(("Experiment", "Alone from"), [(x[0].upper() + x[1:], f"Year {v['year2'] if x == moved else v['year'][x]}") for x in v["year"]]), "<h2>Chemical store</h2>", table(("What", "Who has the key"), [("Chemical store", "Jo Catterlow"), ("Gas, main tap", "Angus Wetherlow")]))
    if path == "/weather":
        k = 2 if "weather2" in here else 1; w = v["weather"][k - 1]; at = "8:00 AM" if k == 1 else state.get(f"read{k}", ""); u = {"Temperature": "°F", "Wind": "mph", "Pressure": "in"}
        return F("Weather", f'<h1>Weather station on the roof</h1><p class="s">{TODAY}, reading {k} of 2, {at}. Older readings are not kept</p>', table(("What", "Reading"), [(x, f"{y} {u[x]}") for x, y in w.items()], {1}), "<h2>Greenhouse</h2>", P(f"From a wind of {v['wind_limit']} mph on, the windows of the greenhouse have to be shut. Bea has the crank."))
    if path == "/timetable":
        g = [["8C", "10B", "", "", "9A"], ["9A", "", "11A", "", "10B"], ["", "8C", "8C", "11A", ""], ["11A", "9A", "", "7B", "7B"], ["", "", "10B", "", ""], ["10B", "7B", "", "", "11A"]]; talk = "11A, questions on the exam" if not v["can_swap"] else ""; days = th.WEEK[:5]
        rows = [(p, *g[p - 1]) for p in (1, 2)] + [("Break", "", "", talk, "<b>duty in the yard</b>", "")] + [(p, *g[p - 1]) for p in (3, 4, 5, 6)]; return F("Timetable", '<h1>Timetable: Tessa Brindle</h1><p class="s">The break is from 10:35 to 10:50 AM</p>', table(("", *days), rows), P("What stands in a break counts like a lesson. Duties may be swapped if both are free."))
    if path == "/ways":
        return F("How we work", '<h1>How we work</h1><p class="s">So that nobody has to ask Colin. Last changed in December</p><h2>Work that comes late</h2>', P(f"A piece of work that comes late loses {v['late_off']} {'point' if v['late_off'] == 1 else 'points'} for every school day. This holds for folders, homework and everything else that has a date."), "<h2>Marks</h2>", P("Whoever was ill on the day of a test gets a dash and a new day, no zero."), "<h2>Trips</h2>", P("The class teacher orders the smallest coach in which everybody has a seat, the adults too. Seats are ordered for the whole class, also for those who stay at home in the end.", "Adults pay nothing, neither here nor at the other end."),
                 "<h2>Orders</h2>", P("What comes is compared with what was ordered, and an invoice with the offer. If something is wrong, the firm gets a mail that says what is wrong and what would be right."), "<h2>If something changes</h2>", P("Whoever has the old version gets the new one. A paper is made again only if the changed thing stands in it."))
    if path == "/people":
        rows = [("Colin Averley", "head of science", "c.averley"), ("Jo Catterlow", "lab technician", "j.catterlow"), ("Bea Lindqvist", "biology", "b.lindqvist"), ("Imran Vesely", "physics", "i.vesely"), ("Sandra Ollenby", "school office", "office"), ("Nigel Prowse", "cover plan", "n.prowse"), ("Angus Wetherlow", "house and yard", "a.wetherlow"), ("Philippa Storr", "exams", "p.storr"), ("Hettie Moor", "school nurse", "nurse"), ("Tessa Brindle", "physics, chemistry", "t.brindle")]; return F("People", "<h1>People</h1>", table(("Name", "Does", "Mail"), [(a, b, f"{c}@marlsbeck-school.org") for a, b, c in rows]))
    if path == "/canteen": return F("Canteen", "<h1>Canteen</h1>", P(f"Today: {v['lunch'][0]}. Tomorrow: {v['lunch'][1]}. Whoever brings back the tray gets an apple."), on="Today")
    if path == "/arrive": return F("Parking and bicycles", "<h1>Parking and bicycles</h1>", P(f"Behind the gym are {v['parking']} places for cars. The bicycle shed is locked on {v['bikes']}, because the lock wants to be oiled."), on="Today")
    return None


# ---------------------------------------------------------------- the coach firm: once ordered, the page shows no prices any more
def order(v: dict, state: dict, note: str = "") -> bytes:
    o, here = state["truck"], state["arrived"]; moved = "coach_page" in here; leaves = v["leaves2" if moved else "leaves"]; head = f'<h1>{"Order" if o or moved else "Offer"} {v["order"]}</h1><p class="s">For: Marlsbeck School, Tessa Brindle. To the Hollow Fell Observatory and back on the same evening</p>{note}'
    if moved: return frame(COACH, f"Order {v['order']}", head + f'<p class="ok">New time: the coach leaves your gate at {leaves} PM. There is nothing to confirm.</p><h2>Questions</h2><p>Dov Harkin, office. Please give the order number.</p>')
    if o: d = dt.date.fromisoformat(o["day"]); return frame(COACH, f"Order {v['order']}", head + f'<p class="ok">Thank you, your order is in our book: {long(d)}, a coach with {E(o["seats"])} seats. It leaves your gate at {leaves} PM.</p><p>Ordered by: {E(o["name"])}</p><h2>What happens next</h2><p>The invoice comes after the trip, as in our offer. If the hour has to change, we write to you.</p>')
    return frame(COACH, f"Offer {v['order']}", head + "<h2>Our coaches</h2>" + table(("Seats", "There and back"), [(s, f"${p}.00") for s, p in v["coaches"].items()], {0, 1}) + f"<h2>Hours</h2><p>The coach leaves your gate at {leaves} PM. The driver waits at the observatory and brings you back.</p><h2>Order</h2><form class=\"f\" method=\"post\" action=\"/order/{v['order']}\"><label>Day</label><select name=\"day\"><option></option>"
        + "".join(f'<option value="{d.isoformat()}">{long(d)}</option>' for d in v["trip_days"]) + '</select><label>Coach</label><select name="seats"><option></option>' + "".join(f'<option value="{s}">{s} seats</option>' for s in v["coaches"]) + '</select><label>Your name</label><input name="name"><button>Order</button></form><p class="s">After that this page shows your order and no longer the offer.</p>')


def stars(v: dict, state: dict, path: str) -> bytes | None:
    here = state["arrived"]; t = v["tour2" if "tour_page2" in here else "tour"]
    if path == "/": return frame(STARS, "Welcome", "<h1>A hill, a dome and a great deal of night</h1><p>We are eleven miles from the next street lamp. Bring a coat, also in June.</p><p>Classes find everything under Groups and classes.</p>")
    if path == "/visit": return frame(STARS, "Groups and classes", f"<h1>Groups and classes</h1><h2>The tour</h2><table><tr><td>Begins at</td><td>{t} PM</td></tr><tr><td>Lasts</td><td>an hour and a half</td></tr><tr><td>A pupil pays</td><td>${v['entry']}</td></tr><tr><td>Adults with a class</td><td>free</td></tr></table><h2>What to bring</h2><p>A warm coat and shoes that may get wet. Lamps with white light stay in the coach.</p>")
    if path == "/sky": return frame(STARS, "The sky this month", f"<h1>The sky this month</h1><p>On January 22 the Moon passes close to Mars. The best hour is {v['parking'] % 4 + 7} in the evening, if you have a hedge against the wind.</p>")
    return None


def get(v: dict, state: dict, host: str, path: str) -> bytes | None:
    path = path.rstrip("/") or "/"
    if host == STAFF: return staff(v, state, path)
    if host == COACH: return order(v, state) if path == f"/order/{v['order']}" else frame(COACH, "Coaches", "<h1>Coaches for schools, bands and weddings</h1><p>Seven coaches, six drivers. The seventh coach has its own opinion of mornings. Ask for a price by mail.</p>") if path == "/" else None
    if host == STARS: return stars(v, state, path)
    if host == SUPPLY: return frame(SUPPLY, "What a lab needs", "<h1>What a lab needs</h1><p>Glass, wire, scales, and somebody who answers. Offers are sent by mail, orders are taken by mail.</p>" + '<p><a href="/terms">Terms</a></p>') if path == "/" else frame(SUPPLY, "Terms", f"<h1>Terms</h1><p>What is broken when it arrives is replaced within {v['packs'] // 10 + 4} days. Glass is counted at the door.</p>") if path == "/terms" else None
    if host == SCHOOL: return frame(SCHOOL, "Welcome", "<h1>A school between the river and the hill</h1><p>Four hundred and ten pupils, two gardens, one goat. The office is open from half past seven.</p>" + '<p><a href="/news">News</a></p>') if path == "/" else frame(SCHOOL, "News", f"<h1>News</h1><p>The spring cleaning of the lost property has brought to light {v['lost']}. They wait in the hall until Friday.</p>") if path == "/news" else None
    if host == PAPER:
        if path == "/": return frame(PAPER, "Front page", "".join(f'<h2><a href="/{i}">{E(t)}</a></h2><p>{E(x.split("|")[0])}</p>' for i, (t, x) in enumerate(NEWS, 1)))
        if re.fullmatch(r"/\d", path) and 1 <= int(path[1]) <= len(NEWS): t, x = NEWS[int(path[1]) - 1]; return frame(PAPER, t, f"<h1>{E(t)}</h1>" + "".join(f"<p>{E(y)}</p>" for y in x.split("|")) + '<p class="s"><a href="/">Back to the front page</a></p>')
    return None


def post(v: dict, state: dict, host: str, path: str, form: dict) -> tuple[bytes | None, str | None, dict]:
    """What a form does: the page that answers, the name of the form if it was accepted, and the values. Changes `state`."""
    f = {k: x.strip() for k, x in form.items()}; no = lambda t: f'<p class="no">{t}</p>'
    if host == STAFF and path == "/bookings":
        d = day_of(f.get("day", "")); missing = [n for n in ("time", "what", "where") if not f.get(n)]
        if not d: return bookings(v, state, no("Please write the day like this: February 12.")), None, f
        if missing: return bookings(v, state, no("Please fill in: " + ", ".join(missing) + ".")), None, f
        row = dict(id=len(state["bookings"]), day=d.isoformat(), time=f["time"][:60], what=f["what"][:90], where=f["where"][:40], people="", who=f.get("who", "")[:30], by="desk"); state["bookings"].append(row); return bookings(v, state), "booking", row
    if host == COACH and path == f"/order/{v['order']}":
        if state["truck"] or "coach_page" in state["arrived"]: return order(v, state), None, f
        if f.get("day") not in [d.isoformat() for d in v["trip_days"]] or f.get("seats") not in [str(s) for s in v["coaches"]] or not f.get("name"): return order(v, state, no("Please choose a day and a coach, and write down your name.")), None, f
        state["truck"] = {"day": f["day"], "seats": f["seats"], "name": f["name"][:60]}; return order(v, state), "coach", dict(state["truck"])
    return None, None, f


def change(v: dict, state: dict, arrival: str) -> None:
    """What an arrival changes on the pages."""
    state["arrived"].append(arrival); now = state.get("now", "")
    if arrival == "weather2": state["read2"] = now
    if arrival in ("cover_page2", "cover_page3"): state["cover_at"] = now
    if arrival in ("rooms_page2", "rooms_page3"):
        for r in state["bookings"]:
            if r["what"] == "Practical of 11A" and r["by"] == "house": r["day"] = v["practical" + arrival[-1]].isoformat()
