"""The pages of the support desk's day: the ticket desk with its two forms (an answer to a ticket, a call-back), the lists of the house, the product's help
and status pages, the firm's own site and the local paper. What a page shows depends on the drawn figures and on the state: what has arrived and what was typed.
state = {"arrived": [ids], "now": time of the last change, "tickets": {id: {no, state, n, messages}}, "callbacks": [rows], "n": count, and "truck", "bookings", which serve.py knows}."""
import base64, datetime as dt, html, json, re, struct, time
from pathlib import Path

from loop.world.pages import E, FORM, table

from . import threads as th, tickets
from .courier import NEWS
from .draw import CONTRACTS, D, J, SITES, contact, first, long, name, short, values

DESK, PRODUCT, FIRM, PAPER = "desk.thrushwell.internal", "www.swardbook.com", "www.thrushwell.com", "www.lakeside-lantern.com"
HOSTS = (DESK, PRODUCT, FIRM, PAPER); TODAY = "Thursday, January 14"; TITLES = {DESK: "Thrushwell desk", PRODUCT: "Swardbook", FIRM: "Thrushwell Software", PAPER: "The Lakeside Lantern"}
MENU = (("/", "Today"), ("/tickets", "Tickets"), ("/faults", "Faults"), ("/releases", "Releases"), ("/customers", "Customers"), ("/contracts", "Contracts"), ("/invoices", "Invoices"), ("/callbacks", "Call-backs"), ("/plan", "Plan"), ("/tests", "Tests"), ("/parcels", "Parcels"), ("/ways", "Ways"), ("/people", "People"))
TABLE = "table{border-collapse:collapse;width:100%}th{text-align:left;font-size:14px;color:#566069;border-bottom:2px solid #c6ced4;padding:6px 9px}td{border-bottom:1px solid #e1e6ea;padding:6px 9px}td.n,th.n{text-align:right}"
CSS = {DESK: "body{margin:0;font:16px/1.48 'Noto Sans',sans-serif;color:#20272c;background:#eef2f4}header{background:#1f3d36;color:#fff}header div{max-width:1180px;margin:auto;padding:10px 20px;display:flex;gap:18px;align-items:baseline}header b{font-size:17px;white-space:nowrap}nav a{color:#bfd9cf;text-decoration:none;margin-right:12px;font-size:15px}nav a.on{color:#fff;font-weight:600}main{max-width:1110px;margin:14px auto;padding:16px 26px 30px;background:#fff;border:1px solid #d6dde1}h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:20px 0 6px}.s{color:#66727a;margin:0 0 12px}.new{color:#a13d00;font-weight:600}"
             ".m{border-left:4px solid #9db4c0;padding:5px 14px;margin:10px 0;background:#f7f9fa}.m b{font-weight:600}.m i{color:#66727a;font-style:normal;font-size:14px;margin-left:8px}.m p{margin:3px 0}.desk{border-color:#2f7a5f;background:#eef6f2}.note{border-color:#c99a2e;background:#fdf6e3}textarea{font:15px 'Noto Sans',sans-serif;padding:7px 9px;border:1px solid #a9b3b1;border-radius:3px;width:100%;height:92px;box-sizing:border-box}form.a{display:grid;grid-template-columns:110px 1fr;gap:8px 12px;margin-top:10px;max-width:900px}form.a select{font:15px 'Noto Sans',sans-serif;padding:5px 8px;width:260px}form.a button{grid-column:2;justify-self:start;font:600 15px 'Noto Sans',sans-serif;padding:7px 20px;border:1px solid #1f3d36;border-radius:3px;background:#e2efe9}" + TABLE,
       PRODUCT: "body{margin:0;font:17px/1.55 'Noto Sans',sans-serif;color:#22301f;background:#fff}header{background:#e9f3df;border-bottom:3px solid #5d8a3a;padding:16px 40px;font-size:22px;font-weight:bold;color:#3c5f22}header a{color:#3c5f22;margin-left:26px;font-size:16px;font-weight:normal}main{max-width:900px;padding:22px 40px 50px}h1{font-size:27px;margin:0 0 8px}h2{font-size:18px;margin:20px 0 2px}p{margin:4px 0}.s{color:#6d7a66}" + TABLE,
       FIRM: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#26262c;background:#fffdf8}header{background:#1f3d36;color:#fff;padding:18px 40px;font-size:24px}main{max-width:900px;padding:26px 40px 50px}h1{font-size:30px}.s{color:#7a7268}",
       PAPER: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#1c1c1c;background:#fdfcf7}header{border-bottom:3px double #1c1c1c;text-align:center;padding:18px 0 10px}header b{font-size:36px}header div{font:14px 'Noto Sans',sans-serif;color:#666}main{max-width:860px;margin:auto;padding:20px 24px 50px}h1{font-size:30px;line-height:1.25}h2{font-size:22px;margin:22px 0 4px}a{color:#1c1c1c;text-decoration:none}.s{color:#777;font:14px 'Noto Sans',sans-serif}"}
P = lambda *t: "".join(f"<p>{x}</p>" for x in t); SITE_DIR: Path | None = None; STATES = ("answered", "waiting for the site", "closed")


def frame(host: str, title: str, body: str, on: str = "") -> bytes:
    top = {DESK: "<header><div><b>Thrushwell desk</b><nav>" + "".join(f'<a href="{u}"{" class=on" if n == (on or title) else ""}>{n}</a>' for u, n in MENU) + "</nav></div></header>", PRODUCT: '<header>Swardbook<a href="/help">Help</a><a href="/status">Status</a></header>', FIRM: '<header>Thrushwell Software</header>', PAPER: f"<header><b>The Lakeside Lantern</b><div>{TODAY}, 2027</div></header>"}[host]
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{E(title)} - {E(TITLES[host])}</title><style>{CSS[host]}{FORM}</style></head><body>{top}<main>{body}</main></body></html>'.encode()


def picture(file: str, width: int) -> str:
    return f'<img alt="" width="{width}" src="data:image/png;base64,{base64.b64encode((SITE_DIR / file).read_bytes()).decode()}">' if SITE_DIR and (SITE_DIR / file).exists() else ""


def the_time(state: dict) -> str:
    """The clock of the desktop; without a desktop the time of the last change."""
    try: d = dt.datetime.fromtimestamp(time.time() + struct.unpack("d", Path("/run/desk/simclock").read_bytes()[:8])[0], dt.timezone.utc); return f"{(d.hour - 1) % 12 + 1}:{d:%M} {'AM' if d.hour < 12 else 'PM'}"
    except OSError: return state.get("now", "9:00 AM")


# ---------------------------------------------------------------- the beginning
def first_callbacks(v: dict) -> list[dict]:
    t = v["threads"]; return [dict(site=name(s), about=a, answered=d.isoformat(), day=th.back_on(t, a, d).isoformat(), time="", how="phone", who=("Wim", "Maren", "Anton")[i % 3], by="house") for i, (a, s, d) in enumerate(th.BACK)]


def fresh(v: dict) -> dict:
    """The state at half past eight."""
    S = tickets.opening(v); no = dict(zip([*tickets.START, *(k for k in S if k not in tickets.START)], v["tickets"])); hours = ("7:12", "7:25", "7:31", "7:48", "7:57", "8:14")
    st = {"arrived": [], "now": "8:14 AM", "truck": None, "bookings": [], "numbers": no, "tickets": {}, "callbacks": first_callbacks(v), "n": 0}
    for k, h in zip(tickets.START, hours): st["n"] += 1; st["tickets"][k] = {"no": no[k], "state": "new", "n": st["n"], "messages": [{"id": k, "kind": "site", "at": f"{h} AM"}]}
    return st
def first_state(desk: Path) -> dict:
    global SITE_DIR
    SITE_DIR = Path(desk) / "site"; return fresh(values(json.loads((Path(desk).parent / "world.json").read_text())["seed"]))


# ---------------------------------------------------------------- tickets
def queue(v: dict, state: dict) -> bytes:
    S = tickets.opening(v); rows = []
    for k, x in sorted(state["tickets"].items(), key=lambda i: -i[1]["n"]):
        last = x["messages"][-1]; who = {"site": first(S[k][0]), "desk": "Maren's desk"}.get(last["kind"]) or f"{last.get('who')}, internal"; mark = x["state"]
        rows.append((f'<a href="/ticket/{x["no"]}">{x["no"]}</a>', E(name(S[k][0])), f'<a href="/ticket/{x["no"]}">{E(S[k][1])}</a>', f"{E(who)}, {last['at']}", f'<span class="new">{mark}</span>' if mark in ("new", "new note") else mark))
    n = sum(x["state"] == "new" for x in state["tickets"].values()); return frame(DESK, "Tickets", f'<h1>Tickets</h1><p class="s">{TODAY}. {n} without an answer. The last one that something happened to stands on top. "Internal" is what one of us has written into a ticket; the site does not see it.</p>' + table(("No.", "Site", "About", "Last word", "State"), rows))


def ticket(v: dict, state: dict, no: str, note: str = "") -> bytes | None:
    k = next((k for k, x in state["tickets"].items() if str(x["no"]) == no), None)
    if k is None: return None
    x = state["tickets"][k]; site, about = tickets.opening(v)[k]; box = lambda cls, who, at, text, more="": f'<div class="m {cls}"><b>{E(who)}</b><i>{E(at)}</i><p>{E(text)}</p>{more}</div>'; out = []
    for m in tickets.before(v, k): out.append(box("desk" if m["kind"] == "desk" else "", "Maren" if m["kind"] == "desk" else first(site), m["at"], m["text"]))
    for m in x["messages"]:
        if m["kind"] == "site": out.append(box("", first(site), m["at"], tickets.message(v, m["id"]), picture(f"{m['id']}.png", 560)))
        elif m["kind"] == "note": out.append(box("note", f"{m['who']} (internal)", m["at"], tickets.note(v, m["id"])[2]))
        else: out.append(box("desk", "Maren's desk", m["at"], m["text"]).replace("\n", "<br>"))
    form = f'<form class="a" method="post" action="/ticket/{no}"><label>Answer</label><textarea name="text" accesskey="a"></textarea><label>State</label><select name="state">' + "".join(f"<option>{s}</option>" for s in STATES) + "</select><button>Send</button></form>"
    return frame(DESK, f"Ticket {no}, {name(site)}", f'<h1>{E(about)}</h1><p class="s">Ticket {no}. {E(name(site))}, {E(contact(site))}. State: {x["state"]}</p>{note}' + "".join(out) + form, "Tickets")


# ---------------------------------------------------------------- the lists of the house
FAULTS = {"import": ("After a new price list has been brought in, every price stands one row too low", "8.2, 8.3", "Take the empty rows out of the list and bring it in once more"), "names": ("After a booking has been moved, two names stand in one field", "8.3", "Close the day and open it again"), "tax": ("The tax for children stands on the invoice although they pay none", "8.2, 8.3", "Set the line to zero by hand"),
          "backup": ("The backup stops with \"disk full\" although there is room", "8.2, 8.3", "Choose a folder with a short name"), "codes": ("Guests who arrive after 6 PM get no gate code", "8.3", "Send it from the guest card"), "paper": ("The last line of a receipt is missing", "8.2, 8.3", "Settings, Paper: long"), "reminders": ("Guests get their reminder twice", "8.2, 8.3", "Settings, Reminders: by hand")}
HELP = (("Copies and backup", "The backup runs every morning at eight and takes about an hour. While it runs, everything else is slow. Settings, Backup, Time: choose an hour at night."), ("Extras on an invoice", "Dogs, firewood, a second car: Settings, Extras, New. Give it a name and a price, then you can pick it on the guest card."), ("Colors in the calendar", "Green: free. Yellow: the guest leaves today. Purple: the deposit has not come yet, nothing is broken. Red: two bookings want the same pitch, move one of them. Gray: the pitch is closed."),
        ("Opening hours", "Settings, Site, Hours. What you change there stands on your booking page at once."), ("Who arrives today", "Lists, Today. The button Print gives you the sheet."), ("Deposits", "On the guest card, under Money, press Give back. The money goes the way on which it came."), ("A second person at the desk", "Settings, People, New. Every person gets a password of his own."), ("The guest card", "It opens with two clicks on the name. Everything on a guest stands there, also what you would rather not know."), ("Guests of a year", "Lists, Year. There they stand with their addresses, and the button Letter writes to all of them."), ("A guest who shall not come back", "On the guest card there is a tick, \"Do not book\". He sees only that everything is full."), ("Gate codes", "A code is good from noon on the day of arrival until noon on the day of departure."), ("Invoices for firms", "On the guest card, under Firm, write the name and the number of the firm. The invoice goes to the firm from then on."))


def status(v: dict, state: dict) -> bytes:
    k = 3 if "status3" in state["arrived"] else 2 if "status2" in state["arrived"] else 1; am = th.am; fine = "runs"
    rows = {1: (f"down since {am(v['online_down'])}", f"held up since {am(v['texts_down'])}", fine), 2: (f"runs again since {am(v['online_up'])}", f"runs again since {am(v['texts_up'])}", f"down since {am(v['cards_down'])}"), 3: (fine, fine, f"runs again since {am(v['cards_up'])}")}[k]
    return frame(PRODUCT, "Status", f'<h1>How Swardbook is running</h1><p class="s">{TODAY}. This page shows how it is now. What was before is not kept.</p>' + table(("", "Now"), [("Calendar", fine), ("Online booking", rows[0]), ("Text messages to guests", rows[1]), ("Card payments", rows[2]), ("Help pages", fine)]))


def when(v: dict, state: dict) -> str: return table(("Contract", "Gets it"), [("Full", "on the day on which it comes out. It puts itself in within the hour"), ("Season", f"on {long(J(25) if 'moved_page' in state['arrived'] else J(18))}, by itself"), ("Basic", f"on {long(D(2, 1))}, by itself")])
def releases(v: dict, state: dict) -> bytes:
    t = v["threads"]; older = "<h2>Older versions</h2>" + P(f"8.3 is mended until the end of the year, 8.2 until {short(v['repair_page'])}.")
    if "release" not in state["arrived"]: return frame(DESK, "Releases", '<h1>Releases</h1><p class="s">The next one is 8.4</p>' + P("It comes out today, as soon as Suki's last test is through. What it brings stands here from then on.") + "<h2>Who gets it when</h2>" + when(v, state) + older)
    new = ("Copy a booking: the button with the two sheets, beside Print. One click, and the same guest has the same pitch once more.", "The new calendar: it can be turned, with the days on the side or with the pitches on the side.")
    mended = ("Price lists: empty rows do no harm any more.", "Two names in one field: does not happen any more.", "Tax for children: right by itself. Nobody has to touch the line any more.", "Backup: no longer stops with \"disk full\".", "Gate codes: go out after 6 PM as well.", "Receipts: the last line is there again. Settings, Paper has to stand on \"normal\" again, otherwise two come out.", "Reminders: go out once. Settings, Reminders has to stand on \"by itself\" again, otherwise none goes out.")
    li = lambda xs: "<ul>" + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"
    return frame(DESK, "Releases", f'<h1>Version 8.4</h1><p class="s">Out since {state.get("out_at", "today")}, today</p><h2>Who gets it when</h2>' + when(v, state) + "<h2>New</h2>" + li(new) + "<h2>Mended</h2>" + li(mended) + "<h2>What it needs</h2>" + P(f"{t['needs']} GB of room on the computer. With less it stops half way, and then nothing works at all.") + older)


def callbacks(v: dict, state: dict, note: str = "") -> bytes:
    d = lambda x: (lambda y: f"{y:%a}, {y:%b} {y.day}")(dt.date.fromisoformat(x)) if x else ""; rows = sorted(state["callbacks"], key=lambda r: (r["day"], r["by"] == "desk"))
    return frame(DESK, "Call-backs", f'<h1>Call-backs</h1><p class="s">Some days after an answer we ask how it went. January</p>{note}' + table(("Site", "About", "Answered on", "We ask on", "Time", "How", "Who"), [(E(r["site"]), E(r["about"]), d(r["answered"]), d(r["day"]), E(r["time"]), E(r["how"]), E(r["who"])) for r in rows])
        + '<h2>New call-back</h2><form class="f" method="post" action="/callbacks"><label>Site</label><select name="site" accesskey="n"><option></option>' + "".join(f"<option>{E(name(k))}</option>" for k in SITES) + '</select><label>About</label><input name="about"><label>Day</label><input name="day" placeholder="January 20"><label>Time</label><input name="time" placeholder="10:30 AM"><label>How</label><select name="how"><option></option><option>phone</option><option>ticket</option><option>text message</option></select><label>Who</label><input name="who"><button>Enter</button></form>', "Call-backs")


def house(v: dict, state: dict, path: str) -> bytes | None:
    here = state["arrived"]; t = v["threads"]; F = lambda title, *body, **k: frame(DESK, title, "".join(body), **k); money = th.dollars
    if path == "/": return F("Today", f"<h1>{TODAY}</h1>", P("The coffee is in the tin that says Tea."), '<h2>Look here first</h2><ul><li><a href="/tickets">Tickets</a>: who has written, and who waits</li><li><a href="/faults">Faults</a>: what we know, and what helps until it is mended</li><li><a href="/releases">Releases</a>: who gets which version when</li><li><a href="/ways">Ways</a>: how we do things</li><li><a href="/kitchen">Kitchen</a>, <a href="/arrive">Doors and bicycles</a></li></ul><h2>From the house</h2>', P("The parcel man comes at three. He does not ring, he knocks, and then he is gone."))
    if path == "/tickets": return queue(v, state)
    if m := re.fullmatch(r"/ticket/(\d+)", path): return ticket(v, state, m[1])
    if path == "/faults":
        if "release" in here: return F("Faults", '<h1>Known faults</h1><p class="s">In version 8.4</p>', P("None so far."), "<h2>Older versions</h2>", P("What helped in older versions is not kept here any more. Suki has the old list in her head."))
        rows = sorted((v["fault"][k], *x) for k, x in FAULTS.items()); return F("Faults", '<h1>Known faults</h1><p class="s">Up to version 8.3. When a new version comes out, this page is swept</p>', table(("No.", "What happens", "In version", "What helps until it is mended"), rows))
    if path == "/releases": return releases(v, state)
    if path == "/customers": return F("Customers", '<h1>Customers</h1><p class="s">Sixteen sites. The versions are those of Monday, January 11; nobody keeps them up to date here</p>', table(("Site", "Contact", "Contract", "Pitches", "With us since", "Version", "Phone"), [(E(name(k)), contact(k), v["contract"][k], v["pitches"][k], v["since"][k], v["first_version"][k], v["phone"][k]) for k in SITES], {3}))
    if path == "/contracts":
        R = v["rate"]; return F("Contracts", '<h1>Contracts</h1><p class="s">What a site pays, and what it gets for it</p>', table(("", *("Basic", "Season", "Full")), [("A pitch costs, for a month", *(f"${R[c]:.2f}" for c in ("Basic", "Season", "Full"))), ("Tickets", "yes", "yes", "yes"), ("Telephone in the day", "no", "yes", "yes"), ("Telephone in the evening, 5 to 9 PM", "no", "no", "yes"), ("Trainings in a year", "one", "one", "two")]), "<h2>What comes on top</h2>", table(("", "Costs"), [("The program on a second computer", f"${v['second_page']} a month"), ("Old bookings, brought over by Anton", f"${t['import']} for every year of bookings"), ("A training more than the contract holds", f"${v['more_training']} for half a day")]))
    if path == "/invoices": paid = lambda k: "open" if k in v["unpaid"] else "January 5 and January 8" if k == "omeadow" and v["paid_twice"] else f"January {4 + list(SITES).index(k) % 5}" if k != "omeadow" else "January 5"; return F("Invoices", '<h1>Invoices</h1><p class="s">For December 2026</p>', table(("No.", "Site", "Sum", "Paid on"), [(v["invoice"][k], E(name(k)), money(v["pitches"][k] * v["rate"][v["contract"][k]]), paid(k)) for k in SITES], {2}))
    if path == "/callbacks": return callbacks(v, state)
    if path == "/plan": return F("Plan", '<h1>Plan</h1><p class="s">Who is where, January and February</p><h2>Evening phone</h2>', table(("Week from", "Who"), [(long(d), w) for d, w in zip((J(11), J(18), J(25), D(2, 1)), evening(v))]), P(f"5 to 9 PM, also on the weekend. The number is {v['evening_phone']}. It belongs to the sites with a Full contract, and to all of them when a new version has just come."), "<h2>Trainings</h2>", table(("Day", "Time", "Site", "What"), [(long(d), h, E(name(s)), w) for d, h, s, w in trainings(v)]))
    if path == "/tests":
        if "release" in here: return F("Tests", "<h1>Tests</h1>", P("8.4 is out, the board is wiped. The next one begins with 8.5."))
        return F("Tests", '<h1>Tests</h1><p class="s">Suki\'s board for 8.4. It is wiped when the version is out</p><h2>Printers</h2>', table(("Printer", "With 8.4"), tickets.board(v)), "<h2>Everything else</h2>", P("Tablets: fine. Old mice: fine. The computer in the cellar: nobody dares."))
    if path == "/parcels": days = (J(12), J(13), J(13)); return F("Parcels", '<h1>Parcels</h1><p class="s">What stands on Tove\'s shelf</p>', picture("shelf.png", 620), table(("Tape", "Came on", "In it"), [(c, long(d), "a printer") for c, d in zip(("yellow", "blue", "green"), days)]), P("No box has a name on it. Whoever knows whose they are tells the site that its box has come. On Friday Jarek takes them to his table."))
    if path == "/ways": return F("Ways", '<h1>Ways</h1><p class="s">How we do things. Last changed in November</p><h2>Tickets</h2>', P("Every ticket gets an answer on the same day. What we know stands under Faults, on the help pages and in our lists. What we do not know we do not promise."), "<h2>A fault that stands on no list</h2>", P("It goes by mail to whoever looks after the thing (page People), with the name of the site. The site hears that we are looking into it."), "<h2>Money back</h2>", P(th.limit1(t)), "<h2>Passwords</h2>", P("A new password goes to the person who has signed the contract, and to nobody else."), "<h2>Files</h2>", P("A changed file gets the next number, the old one stays as it is. Pictures from sites are deleted at night, answered tickets are put away."))
    if path == "/people": from .mails import ADDRESS, WHOLE; does = dict(wim="head of the desk", dilys="calendar, online booking, gate codes", jarek="receipts, invoices, tax, backup", suki="tests, releases", rosalind="contracts, prices", anton="trainings, old bookings", tove="office, accounts", gideon="owns the house"); return F("People", "<h1>People</h1>", table(("Name", "Looks after", "Mail"), [(WHOLE[k], does[k], ADDRESS[k]) for k in does] + [("Maren Stolt", "the desk", "desk@thrushwell.com")]))
    if path == "/kitchen": return F("Kitchen", "<h1>Kitchen</h1>", P(f"Today: {v['lunch'][0]}. Tomorrow: {v['lunch'][1]}. Whoever takes the last plate washes the pot."), on="Today")
    if path == "/arrive": return F("Doors and bicycles", "<h1>Doors and bicycles</h1>", P(f"The back door sticks. Under the stairs there is room for {v['raccoons'] + 4} bicycles, and for one more if it is small."), on="Today")
    return None
def evening(v: dict) -> list[str]: a, b, c, d = v["threads"]["evening"]; return [c, a, d, b]
def trainings(v: dict) -> list[tuple]: t = v["threads"]; return sorted([(J(20), "10:00 AM", t["trained"], "The new calendar"), (J(21), "2:00 PM", t["not_trained"], "The new calendar"), (v["day_page"], "9:30 AM", "larkspit", "Invoices for beginners"), (J(26), "11:00 AM", "wickerby", "Price lists")])


def get(v: dict, state: dict, host: str, path: str) -> bytes | None:
    path = path.rstrip("/") or "/"
    if host == DESK: return house(v, state, path)
    if host == PRODUCT:
        if path == "/": return frame(PRODUCT, "Welcome", f"<h1>The calendar for small campsites</h1><p>Pitches, guests, invoices, and a gate that opens for the right people. {v['pie']} sites have tried it, sixteen have stayed.</p>")
        if path == "/help": return frame(PRODUCT, "Help", '<h1>Help</h1><p class="s">Short answers to what we are asked most</p>' + "".join(f"<h2>{E(a)}</h2><p>{E(b)}</p>" for a, b in HELP))
        if path == "/status": return status(v, state)
    if host == FIRM:
        if path == "/": return frame(FIRM, "Welcome", '<h1>Software for people who would rather be outside</h1><p>Nine of us, one house, one lake.</p><p><a href="/about">About us</a></p>')
        if path == "/about": return frame(FIRM, "About us", f"<h1>About us</h1><p>Gideon Frye founded Thrushwell in {v['founded']}, in a boathouse, because his mother's campsite had lost a wedding party. The dog in the picture is called {v['dog']} and answers no tickets.</p>")
    if host == PAPER:
        if path == "/": return frame(PAPER, "Front page", "".join(f'<h2><a href="/{i}">{E(t)}</a></h2><p>{E(x.split("|")[0])}</p>' for i, (t, x) in enumerate(NEWS, 1)))
        if re.fullmatch(r"/\d", path) and 1 <= int(path[1]) <= len(NEWS): t, x = NEWS[int(path[1]) - 1]; return frame(PAPER, t, f"<h1>{E(t)}</h1>" + "".join(f"<p>{E(y)}</p>" for y in x.split("|")) + '<p class="s"><a href="/">Back to the front page</a></p>')
    return None


def post(v: dict, state: dict, host: str, path: str, form: dict) -> tuple[bytes | None, str | None, dict]:
    """What a form does: the page that answers, the name of the form if it was accepted, and the values. Changes `state`."""
    f = {k: x.strip().replace("\r", "") for k, x in form.items()}; no = lambda t: f'<p class="no">{t}</p>'
    if host != DESK: return None, None, f
    if m := re.fullmatch(r"/ticket/(\d+)", path):
        k = next((k for k, x in state["tickets"].items() if str(x["no"]) == m[1]), None)
        if k is None: return None, None, f
        if not f.get("text"): return ticket(v, state, m[1], no("There is no answer in the field yet.")), None, f
        x = state["tickets"][k]; state["n"] += 1; x["messages"].append({"id": "", "kind": "desk", "at": the_time(state), "text": f["text"][:4000]}); x["state"] = f["state"] if f.get("state") in STATES else STATES[0]; x["n"] = state["n"]
        return ticket(v, state, m[1]), f"reply_{m[1]}", {"id": k, "ticket": m[1], "text": f["text"][:4000], "state": x["state"]}
    if path == "/callbacks":
        d = day_of(f.get("day", "")); missing = [n for n in ("site", "about", "time", "how", "who") if not f.get(n)]
        if not d: return callbacks(v, state, no("Please write the day like this: January 20.")), None, f
        if missing: return callbacks(v, state, no("Please fill in: " + ", ".join(missing) + ".")), None, f
        row = dict(site=f["site"][:40], about=f["about"][:80], answered="", day=d.isoformat(), time=f["time"][:40], how=f["how"][:20], who=f["who"][:40], by="desk"); state["callbacks"].append(row); return callbacks(v, state), "callback", row
    return None, None, f
def day_of(text: str) -> dt.date | None:
    from loop.world.pages import day_of as plain
    return plain(text)


def change(v: dict, state: dict, arrival: str) -> None:
    """What an arrival changes: a new ticket, a note inside one, another word of a site, or a page."""
    state["arrived"].append(arrival); now = state.get("now", ""); S = tickets.opening(v); put = lambda k, m, mark: (state.__setitem__("n", state["n"] + 1), state["tickets"][k]["messages"].append(m), state["tickets"][k].update(state=mark, n=state["n"]))
    if arrival in S: state["tickets"][arrival] = {"no": state["numbers"][arrival], "state": "new", "n": 0, "messages": []}; put(arrival, {"id": arrival, "kind": "site", "at": now}, "new")
    elif arrival.startswith("n_"): k, who, _ = tickets.note(v, arrival); put(k, {"id": arrival, "kind": "note", "who": who, "at": now}, "new" if state["tickets"][k]["state"] == "new" else "new note")
    elif arrival == "r_tansy": put("s_tansy", {"id": arrival, "kind": "site", "at": now}, "new")
    elif arrival == "release": state["out_at"] = now
