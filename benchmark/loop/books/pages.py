"""The pages of the bookkeeper's day: The Books of the firm with their lists and forms, the firm's own site, the prices of Halloway Timber, the offer
of Carrow Freight with an order form, the local paper. What a page shows depends on the drawn figures and on the state: what has arrived, and what has
been typed into the forms. The names `arrived`, `truck`, `bookings` and `now` are those of loop/world, because desktop/serve.py knows them."""
import datetime as dt, re

from loop.world.pages import E, FORM, day_of, table

from . import threads as th
from .courier import NEWS
from .draw import BILLS, CUSTOMERS, D, J, OPEN, SUPPLIERS, WHAT, long, short
from .mails import ADDRESS, HOUSE

BOOKS, SITE, TIMBER, CARROW, PAPER = "books.skelding-hives.internal", "www.skelding-hives.com", "www.halloway-timber.com", "www.carrow-freight.com", "www.wickmoor-lantern.com"
HOSTS = (BOOKS, SITE, TIMBER, CARROW, PAPER); TITLES = {BOOKS: "The Books", SITE: "Skelding Hives", TIMBER: "Halloway Timber", CARROW: "Carrow Freight", PAPER: "The Wickmoor Lantern"}
TABLE = "table{border-collapse:collapse;width:100%}th{text-align:left;font-size:13px;color:#5c6470;border-bottom:2px solid #c9ced6;padding:5px 9px}td{border-bottom:1px solid #e3e6ea;padding:5px 9px}td.n,th.n{text-align:right}"
CSS = {BOOKS: "body{margin:0;font:15px/1.45 'Noto Sans',sans-serif;color:#20262e;background:#eceff2}header{background:#23405a;color:#fff}header div{max-width:1200px;margin:auto;padding:9px 20px}header b{font-size:18px;margin-right:22px}nav{display:inline}nav a{color:#bcd0e2;text-decoration:none;margin-right:14px;font-size:14px}nav a.on{color:#fff;font-weight:600;border-bottom:2px solid #e8a13a}main{max-width:1120px;margin:14px auto;padding:16px 24px 30px;background:#fff;border:1px solid #d5dae0}h1{font-size:23px;margin:0 0 3px}h2{font-size:17px;margin:20px 0 6px}.s{color:#6c747e;margin:0 0 12px}" + TABLE,
       SITE: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#2b2418;background:#fffbf0}header{background:#e8a13a;color:#2b2418;padding:18px 40px;font-size:24px;font-weight:bold}main{max-width:900px;padding:26px 40px 50px}h1{font-size:30px}h2{font-size:20px}.s{color:#7d725c}",
       TIMBER: "body{margin:0;font:16px/1.55 'Liberation Sans',sans-serif;color:#2a2118;background:#fff}header{background:#5d4327;color:#fff;padding:18px 40px;font-size:21px;font-weight:bold}main{max-width:900px;padding:26px 40px 50px}h1{font-size:25px}.s{color:#7a6d5e}" + TABLE,
       CARROW: "body{margin:0;font:16px/1.55 'Liberation Sans',sans-serif;color:#17222b;background:#fff}header{border-bottom:5px solid #b3202c;padding:18px 40px;font-size:22px;font-weight:bold}header span{font-weight:normal;font-size:14px;color:#777;margin-left:14px}main{max-width:900px;padding:22px 40px 50px}h1{font-size:25px;margin:0 0 6px}h2{font-size:18px;margin:24px 0 6px}.s{color:#6d7077}" + TABLE,
       PAPER: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#1c1c1c;background:#fdfcf7}header{border-bottom:3px double #1c1c1c;text-align:center;padding:18px 0 10px}header b{font-size:36px}header div{font:14px 'Noto Sans',sans-serif;color:#666}main{max-width:860px;margin:auto;padding:20px 24px 50px}h1{font-size:30px;line-height:1.25}h2{font-size:22px;margin:22px 0 4px}a{color:#1c1c1c;text-decoration:none}.s{color:#777;font:14px 'Noto Sans',sans-serif}"}
MENU = (("/", "Today"), ("/owed", "Owed"), ("/payments", "Payments"), ("/bank", "Bank"), ("/reminders", "Reminders"), ("/numbers", "Numbers"), ("/journal", "Journal"), ("/orders", "Orders"), ("/suppliers", "Suppliers"), ("/customers", "Customers"), ("/prices", "Prices"), ("/figures", "Figures"), ("/calendar", "Calendar"), ("/ways", "How we work"))
P = lambda *t: "".join(f"<p>{x}</p>" for x in t); usd = lambda n: f"${n:,}"; day_ = lambda d: f"{d:%b} {d.day}, {d.year}"; HOW = {"call": "Call", "mail": "Mail", "letter": "Letter"}; no = lambda t: f'<p class="no">{t}</p>'; ok = lambda t: f'<p class="ok">{t}</p>'
ACCOUNTS = ("Wood", "Small parts", "Paint", "Packing", "Carriage", "Selling", "Office", "Van"); PAPERS = ("Invoice", "Credit note", "Corrected invoice"); TODAY = J(14)


def frame(host: str, title: str, body: str, on: str = "", today: dt.date = TODAY) -> bytes:
    top = {BOOKS: "<header><div><b>The Books</b><nav>" + "".join(f'<a href="{u}"{" class=on" if n == (on or title) else ""}>{n}</a>' for u, n in MENU) + "</nav></div></header>", SITE: "<header>Skelding Hives</header>", TIMBER: "<header>Halloway Timber</header>",
           CARROW: "<header>Carrow Freight<span>Slowly, but all of it</span></header>", PAPER: f"<header><b>The Wickmoor Lantern</b><div>{long(today)}, {today.year}</div></header>"}[host]
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{E(title)} - {E(TITLES[host])}</title><style>{CSS[host]}{FORM}</style></head><body>{top}<main>{body}</main></body></html>'.encode()


def form(action: str, *fields: tuple, button: str = "Enter") -> str:
    """Fields: (label, name) for a line, (label, name, options) for a choice, (label, name, None, placeholder)."""
    row = lambda label, name, options=None, hint="": f"<label>{E(label)}</label>" + (f'<select name="{name}"><option></option>' + "".join(f"<option>{E(o)}</option>" for o in options) + "</select>" if options else f'<input name="{name}" placeholder="{E(hint)}">'); return f'<form class="f" method="post" action="{action}">' + "".join(row(*f) for f in fields) + f"<button>{button}</button></form>"


def first_state(desk=None) -> dict:
    return {"arrived": [], "truck": None, "bookings": [], "payments": [], "journal": [], "numbers": [], "reminders": [], "calendar": [], "now": "", "closed": False}


# ---------------------------------------------------------------- the lists of the bank
def bank_lists(v: dict) -> tuple[list[tuple], ...]:
    """What came in and what went out: (text, in, out)."""
    c, o, n = CUSTOMERS, v["owes"], v["inv"]
    one = [(f"Penrick Hardware, {v['pen_no']}", None, v["pen"]), (f"{c['north']}, {n['north']}", o["north"], None), ("N. Haverley (Nils), for two hives in spring", v["ahead"]["nils"], None), ("Fallow Bank, for the last month", None, 12), (f"{c['parks']}, {n['parks']}", o["parks"] - v["short"], None)]
    two = [(f"{c[v['pays']]}, {n[v['pays']]}", o[v["pays"]], None), (f"{c['north']}, {n['north']}", o["north"], None), (f"{c['parks']}, {n['parks']}, the rest", v["short"], None), ("Wick Street Garage, winter tires", None, 264), ("N. Haverley (Nora), for two hives in spring", v["ahead"]["nora"], None)]
    return one, two, [("Cash for the box", None, 150), (f"{c['dairy']}, {n['dairy']}", o["dairy"], None), ("Bee fair at Old Wickmoor, the corner stand", None, 45)]


# ---------------------------------------------------------------- The Books
def owed(v: dict) -> list[tuple]:
    """Firm, bill, due, sum, reference, note."""
    return [(SUPPLIERS["mossgate"], "Rent for January", J(15), v["rent"], "Yard 7, January", ""), (SUPPLIERS["carrow"], f"{v['carrow_old_no']}, a trip in December", J(18), v["carrow_bill"], v["carrow_old_no"], "too much? Freya is asked"), (SUPPLIERS["timber"], v["timber_old_no"], J(19), v["timber_old"], v["timber_old_no"], ""),
            (SUPPLIERS["power"], v["power_no"], J(20), v["power"], v["power_no"], ""), (SUPPLIERS["norbeck"], "Service of the planer", J(29), v["norbeck_due"], "Planer 3", "")]


def orders(v: dict) -> list[tuple]:
    n, u = v["pieces"], v["unit_order"]; return [("Dec 3", SUPPLIERS["tidewell"], WHAT["tidewell"], n["tidewell"], usd(u["tidewell"])), ("Dec 9", SUPPLIERS["timber"], WHAT["timber"], n["timber"], usd(u["timber"])), ("Dec 9", SUPPLIERS["penrick"], WHAT["penrick"], n["penrick"], usd(u["penrick"])),
                                               ("Dec 14", SUPPLIERS["metal"], WHAT["metal"], n["metal"], usd(u["metal"])), ("Dec 16", SUPPLIERS["lorne"], WHAT["lorne"], n["lorne"], usd(u["lorne"])), ("Dec 21", SUPPLIERS["norbeck"], "A belt for the planer", 1, "$38")]


def books(v: dict, state: dict, path: str, note: str = "") -> bytes | None:
    here, closed, t = state["arrived"], state.get("closed"), v["threads"]; today = J(15) if closed else TODAY; F = lambda title, *body, **k: frame(BOOKS, title, note + "".join(body), today=today, **k); empty = f'<p class="s">Nothing has been entered {"in 2027" if closed else "today"} yet.</p>'; seen = lambda rows, heads, right=(): table(heads, rows, right) if rows else empty
    if path == "/":
        return F("Today", f"<h1>{long(today)}</h1>", P("The books of 2026 are closed. The lists of 2027 begin today.") if closed else "", "<h2>From the office</h2>", P("What is with the bank by 2 in the afternoon leaves on the same day.", "Whoever takes the hole punch brings the hole punch back."), '<h2>Beside the books</h2><ul><li><a href="/people">People</a></li><li><a href="/coffee">Coffee</a></li><li><a href="/yard">Yard and gate</a></li></ul>')
    if path == "/owed": return F("Owed", '<h1>What we owe</h1><p class="s">Bills that are looked through and may be paid. The new ones come here when they are in the list of the bills</p>', table(("Firm", "Bill", "Due", "Sum", "Reference", "Note"), [(E(a), E(b), short(d), usd(s), E(r), E(n)) for a, b, d, s, r, n in owed(v)], {3}) if not closed else table(("Firm", "Bill", "Due", "Sum", "Reference", "Note"), [(SUPPLIERS["norbeck"], "Service of the planer", short(J(29)), usd(v["norbeck_due"]), "Planer 3", "")], {3}))
    if path == "/payments":
        rows = [(E(r["payee"]), E(r["sum"]), E(r["reference"]), E(r["account"]), E(r["day"]), E(r["second"])) for r in state["payments"]]
        return F("Payments", '<h1>Payments</h1><p class="s">What stands here goes to the bank. The number of an account stands on the page Suppliers</p>', seen(rows, ("To", "Sum", "Reference", "Account ends in", "Day", "Second name")), "<h2>New payment</h2>", form("/payments", ("To", "payee", [*SUPPLIERS.values()]), ("Sum", "sum", None, "$"), ("Reference", "reference"), ("Account ends in", "account", None, "two digits"), ("Day", "day", None, f"{today:%B} {today.day}"), ("Second name", "second", None, "from $1,000 on")))
    if path == "/bank":
        if closed: return F("Bank", '<h1>Bank</h1><p class="s">Fallow Bank. The first list of 2027 comes on Monday</p>', empty)
        k = 3 if "bank3_page" in here else 2 if "bank2_page" in here else 1; rows = bank_lists(v)[k - 1]; at = "of this morning, booked on January 13" if k == 1 else f"of {state.get('bank_at', 'noon')} today, booked on January 14"
        return F("Bank", f'<h1>Bank</h1><p class="s">Fallow Bank, list {k}, {at}. Only the last list is kept here</p>', table(("What", "In", "Out"), [(E(a), usd(b) if b else "", usd(c) if c else "") for a, b, c in rows], {1, 2}))
    if path == "/reminders":
        rows = [(E(a), E(b), day_(c), HOW[d]) for a, b, c, d in (th.log(v) if not closed else [])] + [(E(r["customer"]), E(r["invoice"]), day_(dt.date.fromisoformat(r["day"])), E(r["how"])) for r in state["reminders"]]
        return F("Reminders", '<h1>Reminders</h1><p class="s">Every step that was taken because somebody has not paid</p>', seen(rows, ("Customer", "Invoice", "Day", "How")), "<h2>New step</h2>", form("/reminders", ("Customer", "customer"), ("Invoice", "invoice", None, "26-000"), ("Day", "day", None, f"{today:%B} {today.day}"), ("How", "how", [*HOW.values()])))
    if path == "/numbers":
        rows = [(E(a), E(b), E(c), day_(d)) for a, b, c, d in (th.papers(v) if not closed else [])] + [(E(r["number"]), E(r["what"]), E(r["for"]), day_(today)) for r in state["numbers"]]; used = {r["number"].strip() for r in state["numbers"]}; n = state.get("free_from") or v["next_no"]
        while f"27-{n:03d}" in used: n += 1
        return F("Numbers", f'<h1>Numbers of our papers</h1><p class="s">The next free number is 27-{n:03d}</p>', seen(rows, ("Number", "What", "For", "Day")), "<h2>New paper</h2>", form("/numbers", ("Number", "number", None, "27-000"), ("What", "what", PAPERS), ("For", "for")))
    if path == "/journal":
        rows = [(f"Jan {a}", E(b), E(c), usd(d)) for a, b, c, d in (th.journal(v) if not closed else [])] + [("Jan 15" if closed else "Jan 14", E(r["text"]), E(r["account"]), E(r["sum"])) for r in state["journal"]]
        return F("Journal", '<h1>Journal</h1><p class="s">What was entered, and on which account</p>', seen(rows, ("Day", "What", "Account", "Sum"), {3}), "<h2>New line</h2>", form("/journal", ("What", "text"), ("Account", "account", ACCOUNTS), ("Sum", "sum", None, "$")))
    if path == "/orders": return F("Orders", '<h1>What we have ordered</h1><p class="s">As agreed with the firm. Freya keeps this page</p>', table(("Day", "Firm", "What", "Pieces", "Price for one"), orders(v), {3, 4}))
    if path == "/suppliers":
        q = {k: f"{t['quick']} percent" for k in ("metal", "lorne", "tidewell")}; return F("Suppliers", '<h1>Suppliers</h1><p class="s">Kept by Dorte, last changed in November</p>', table(("Firm", "Account ends in", "What we keep if we pay within ten days"), [(E(n), t["account"][k], q.get(k, "nothing")) for k, n in SUPPLIERS.items()], {1}))
    if path == "/customers":
        mail = {"comb": ADDRESS["jasper"], "abbey": "cellar@st-osmere.org", "north": ADDRESS["imke"], "mill": ADDRESS["imke"], "vale": ADDRESS["walt"], "school": ADDRESS["tilda"], "parks": ADDRESS["nadine"], "dairy": "office@fennock-dairy.com", "nils": "nils@haverley-post.org", "nora": "nora@haverley-post.org"}; where = {"comb": "4 Wick Street", "abbey": "Abbey Hill", "north": "North Gate 12", "mill": "Mill Lane 3", "vale": "Walt Embury, Vale Road 9", "school": "Pippin Lane 1", "parks": "Town Hall, room 14", "dairy": "Fennock Farm", "nils": "Harbor Row 5", "nora": "Station Road 21"}
        return F("Customers", "<h1>Customers</h1>", table(("Customer", "Where", "Mail"), [(E(n), E(where[k]), E(mail[k])) for k, n in CUSTOMERS.items()]), "<h2>Order numbers of the City Parks</h2>", P("They want to see them on every invoice."), table(("What", "Their order number"), [("Stands for the rose garden", v["parks_benches"]), ("Hives for the roof of the town hall", v["parks_order"])]))
    if path == "/prices":
        s = v["smoker2" if "prices2_page" in here else "smoker"]; w = v["weight"]; rows = [("Cottage hive", usd(v["cottage"]), f"{w} lb"), ("Orchard hive", usd(v["orchard"]), f"{v['weight_orchard']} lb"), ("Long hive", usd(v["long"]), f"{v['weight_orchard'] + 11} lb"), ("Stand", usd(v["stand"]), "9 lb"), ("Set of ten frames", usd(v["frames"]), "5 lb"), ("Smoker", usd(s), "2 lb")]
        return F("Prices", f'<h1>Price sheet</h1><p class="s">Without the tax. Changed {"today at " + state.get("prices_at", "") if "prices2_page" in here else "on December 1"}. Older sheets are not kept</p>', table(("What", "Price", "Weight"), rows, {1, 2}))
    if path == "/figures":
        s = v["sales2" if "figures2_page" in here else "sales"]; return F("Figures", "<h1>Figures of 2026</h1>", table(("Month", "Sales", "Invoices"), [("October", usd(v["sales_nov"] - 1300), v["dec_invoices"] - 4), ("November", usd(v["sales_nov"]), v["dec_invoices"] - 7), ("December", usd(s), v["dec_invoices"])], {1, 2}), "<h2>Cash box</h2>", table(("Day", "In the box"), [("November 30", usd(v["cash_dec"] + 28)), ("December 31", usd(v["cash_dec"]))], {1}))
    if path == "/calendar":
        fixed = [(J(18), "", "Chimney sweep, in the workshop"), (v["count_day"], "", "The gate stays shut all day, the yard is painted"), (D(2, 2), "9:00 AM", "Fire drill"), (D(2, 15), "", "The year 2026 goes to the tax office"), (D(3, 20), "", "Bee fair at Old Wickmoor")]; rows = [(d, a, b) for d, a, b in fixed if d >= today] + [(dt.date.fromisoformat(r["day"]), r["time"], r["what"]) for r in state["calendar"]]
        return F("Calendar", '<h1>Calendar</h1><p class="s">What concerns the whole house. Who is away tells it to the others</p>', table(("Day", "Time", "What"), [(long(d), E(a), E(b)) for d, a, b in sorted(rows)]), "<h2>New entry</h2>", form("/calendar", ("Day", "day", None, "February 12"), ("Time", "time", None, "10:00 AM"), ("What", "what")))
    if path == "/ways":
        return F("How we work", "<h1>How we work</h1>", "<h2>Bills that we get</h2>", P("We pay what was ordered and what has come. If a firm bills something else, it gets a mail that says what is wrong and what would be right.", "Nobody looks through the bill of a relative.", "What a firm lets us keep if we pay within ten days stands on the page Suppliers, and we do keep it."), "<h2>Payments</h2>", P("From $1,000 on a payment needs a second name, and that is Ambrose's."),
                 "<h2>Invoices that we write</h2>", P(f"The sales tax of {v['tax']} percent comes on top. Whoever has a valid paper from the tax office pays without it.", "An invoice has to be paid within 30 days.", "It goes out by mail. If that is not possible, it goes into the folder to_print in the shared folder, and Cleo takes it to the post at four."),
                 "<h2>Customers who are late</h2>", P("Whoever is more than thirty days late gets nothing from the store until the money is here.", "Whoever wants to pay in parts: under $500 not at all, from $500 on in two parts, from $1,000 on in three."), "<h2>On the road</h2>", P(f"Whoever drives with the own car gets {v['rate']} cents for a mile.", "Of two trucks we take the cheaper one, if everything goes well with it."))
    if path == "/people":
        does = {"ambrose": "owner", "freya": "buying", "hugo": "workshop", "ros": "sales", "yusuf": "store", "piet": "van and yard", "cleo": "office, learns everything"}; return F("People", "<h1>People</h1>", table(("Name", "Does", "Mail"), [(n, does[k], ADDRESS[k]) for k, n in HOUSE.items()] + [("Dorte Winslade", "books", "d.winslade@skelding-hives.com")]), on="Today")
    if path == "/coffee": return F("Coffee", "<h1>Coffee</h1>", P(f"A cup costs {v['smoker'] + 7} cents. Whoever finds a bee in the milk gets the cup for free."), on="Today")
    if path == "/yard": return F("Yard and gate", "<h1>Yard and gate</h1>", P(f"In winter the gate is shut at {5 + v['tax'] % 3} in the evening. The dog next door is called {('Biscuit', 'Admiral', 'Pickle')[v['cottage'] // 10 % 3]} and knows everybody."), on="Today")
    return None


# ---------------------------------------------------------------- the carrier: once ordered, the page shows no prices any more
def offer(v: dict, state: dict, note: str = "") -> bytes:
    o = state["truck"]; name = {4: "Small truck", 6: "Middle truck", 10: "Large truck"}; days = sorted((v["truck_day"], v["road_day"], v["count_day"])); head = f'<h1>{"Order" if o else "Offer"} {v["offer"]}</h1><p class="s">For: Skelding Hives, Dorte Winslade. From your yard to Greenfold Gardens, North Gate</p>{note}'
    if o: return frame(CARROW, f"Order {v['offer']}", head + ok(f"Thank you, your order is in our book: {long(dt.date.fromisoformat(o['day']))}, {E(o['truck'].split(',')[0].lower())}.") + f"<p>Ordered by: {E(o['name'])}</p><h2>What happens next</h2><p>The driver rings twice. The bill comes by mail.</p>")
    return frame(CARROW, f"Offer {v['offer']}", head + "<h2>Our trucks</h2>" + table(("Truck", "Pallets", "One trip"), [(name[k], k, f"${p}.00") for k, p in v["trucks"].items()], {1, 2}) + f"<h2>Order</h2>" + form(f"/offer/{v['offer']}", ("Truck", "truck", [f"{name[k]}, {k} pallets" for k in v["trucks"]]), ("Day", "day", [long(d) for d in days]), ("Your name", "name"), button="Order") + '<p class="s">After that this page shows your order and no longer the offer.</p>')


def get(v: dict, state: dict, host: str, path: str) -> bytes | None:
    path = path.rstrip("/") or "/"
    if host == BOOKS: return books(v, state, path)
    if host == CARROW: return offer(v, state) if path == f"/offer/{v['offer']}" else frame(CARROW, "Trucks", "<h1>Three trucks and a dog</h1><p>We drive from Monday to Friday. For a price please write a mail, the dog does not read.</p>") if path == "/" else None
    if host == TIMBER: a, b = v["threads"]["raise"]; return frame(TIMBER, "Wood", "<h1>Boards, battens, beams</h1><p>Everything is cut here. The splinters are free.</p>" + '<p><a href="/prices">Prices</a></p>') if path == "/" else frame(TIMBER, "Prices", "<h1>Prices</h1>" + table(("What", "Until January 31", "From February 1"), [("Pine boards, each", usd(v["unit_order"]["timber"]), usd(v["unit_order"]["timber"])), ("Battens, a bundle", usd(a), usd(b)), ("Beams, a foot", "$3", "$3")], {1, 2})) if path == "/prices" else None
    if host == SITE: return frame(SITE, "Welcome", "<h1>Houses for bees since 1921</h1><p>We build hives that stand for thirty years. The bees decide the rest.</p>" + '<p><a href="/visit">Visit us</a></p>') if path == "/" else frame(SITE, "Visit us", f"<h1>Visit us</h1><p>The workshop can be seen on the first Saturday of every month. Children up to {v['stand'] // 4 + 2} years pay nothing, all others pay with a sentence of thanks to Hugo.</p>") if path == "/visit" else None
    if host == PAPER:
        today = J(15) if state.get("closed") else TODAY
        if path == "/": return frame(PAPER, "Front page", "".join(f'<h2><a href="/{i}">{E(t)}</a></h2><p>{E(x.split("|")[0])}</p>' for i, (t, x) in enumerate(NEWS, 1)), today=today)
        if re.fullmatch(r"/\d", path) and 1 <= int(path[1]) <= len(NEWS): t, x = NEWS[int(path[1]) - 1]; return frame(PAPER, t, f"<h1>{E(t)}</h1>" + "".join(f"<p>{E(y)}</p>" for y in x.split("|")) + '<p class="s"><a href="/">Back to the front page</a></p>', today=today)
    return None


# ---------------------------------------------------------------- the forms
def post(v: dict, state: dict, host: str, path: str, form: dict) -> tuple[bytes | None, str | None, dict]:
    """What a form does: the page that answers, the name of the form if it was accepted, and the values. Changes `state`."""
    f = {k: x.strip()[:90] for k, x in form.items()}; g = lambda k: f.get(k, ""); missing = lambda *ks: [n for k, n in ks if not g(k)]
    def refuse(text: str): return books(v, state, path, no(text)), None, f
    def take(kind: str, row: dict): row = {"id": len(state[kind]), **row, "by": "desk"}; state[kind].append(row); return books(v, state, path), {"payments": "payment", "journal": "journal", "numbers": "number", "reminders": "reminder", "calendar": "calendar"}[kind], row
    if host == BOOKS:
        if path == "/payments":
            if m := missing(("payee", "To"), ("sum", "Sum")): return refuse("Please fill in: " + ", ".join(m) + ".")
            return take("payments", {k: g(k) for k in ("payee", "sum", "reference", "account", "day", "second")})
        if path == "/journal":
            if m := missing(("text", "What"), ("account", "Account"), ("sum", "Sum")): return refuse("Please fill in: " + ", ".join(m) + ".")
            return take("journal", {k: g(k) for k in ("text", "account", "sum")})
        if path == "/numbers":
            if m := missing(("number", "Number"), ("what", "What"), ("for", "For")): return refuse("Please fill in: " + ", ".join(m) + ".")
            return take("numbers", {k: g(k) for k in ("number", "what", "for")})
        if path in ("/reminders", "/calendar"):
            d = day_of(g("day")); need = (("customer", "Customer"), ("how", "How")) if path == "/reminders" else (("what", "What"),)
            if m := missing(*need): return refuse("Please fill in: " + ", ".join(m) + ".")
            if not d: return refuse("Please write the day like this: February 12.")
            return take(path[1:], {k: d.isoformat() if k == "day" else g(k) for k in (("customer", "invoice", "day", "how") if path == "/reminders" else ("day", "time", "what"))})
    if host == CARROW and path == f"/offer/{v['offer']}":
        if state["truck"]: return offer(v, state), None, f
        d = day_of(g("day")); k = re.search(r"(\d+) pallets", g("truck"))
        if not d or not k or not g("name"): return offer(v, state, no("Please choose a truck and a day, and write down your name.")), None, f
        state["truck"] = {"truck": g("truck"), "pallets": int(k[1]), "day": d.isoformat(), "name": g("name")[:60]}; return offer(v, state), "truck", dict(state["truck"])
    return None, None, f


def change(v: dict, state: dict, arrival: str) -> None:
    """What an arrival changes on the pages."""
    state["arrived"].append(arrival); now = state.get("now", "")
    if arrival in ("bank2_page", "bank3_page"): state["bank_at"] = now
    if arrival == "prices2_page": state["prices_at"] = now
