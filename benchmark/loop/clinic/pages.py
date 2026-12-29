"""The pages of the clinic's day. The house has pages of its own, and nearly everything goes through them: a card for every animal, the book with the
appointments, the board of the kennels, the rota, prices, stock, laboratory, scales, and how things are done. Outside: the clinic's website, the
supplier with an order form, the paper. What a page shows depends on the drawn figures and on the state: what has arrived and what was entered.
state = {"arrived": [ids], "truck": None or the order of food, "bookings": [rows], "off": [rows called off], "kennels": {number: [who, until]},
"lines": {card number: [lines]}, "now": the time on the clock at the last change}. Three of the names are those that desktop/serve.py knows."""
import datetime as dt, json, re
from pathlib import Path

from loop.world.pages import E, FORM, table

from .courier import NEWS
from .draw import ANIMALS, CALL, D, GUESTS, J, OWNERS, PRICES, SACK, SIZES, STAFF, WHOLE, clock, hour, kind, last, long, name, owner, short, values, what
from .mails import ADDRESS
from .threads import said

HOUSE, SITE, SUPPLY, PORCH, PAPER = "desk.ollerfen-clinic.internal", "www.ollerfen-clinic.org", "www.hobb-linnet.com", "www.second-porch.org", "www.ollerfen-post.com"
HOSTS = (HOUSE, SITE, SUPPLY, PORCH, PAPER); TODAY = "Thursday, January 14"; TITLES = {HOUSE: "Clinic pages", SITE: "Ollerfen Animal Clinic", SUPPLY: "Hobb & Linnet", PORCH: "Second Porch", PAPER: "The Ollerfen Post"}
MENU = (("/", "Today"), ("/bookings", "Appointments"), ("/cards", "Cards"), ("/kennels", "Kennels"), ("/rota", "Rota"), ("/prices", "Prices"), ("/stock", "Stock"), ("/lab", "Lab"), ("/scales", "Scales"), ("/ways", "How we work"), ("/people", "People"))
TABLE = "table{border-collapse:collapse;width:100%}th{text-align:left;font-size:14px;color:#5c6a62;border-bottom:2px solid #c8d5cb;padding:5px 9px}td{border-bottom:1px solid #e2eae3;padding:6px 9px;vertical-align:top}td.n,th.n{text-align:right}"
ROW = "form.r{display:flex;flex-wrap:wrap;gap:7px 9px;align-items:center;margin:6px 0 10px;background:#f1f6f1;border:1px solid #d3dfd5;padding:9px 12px}form.r b{font-size:14px;width:100%}form.r input,form.r select{font:15px 'Noto Sans',sans-serif;padding:5px 7px;border:1px solid #a7b8ab;border-radius:3px;background:#fff}form.r button{font:600 15px 'Noto Sans',sans-serif;padding:6px 14px;border:1px solid #2f6b4f;border-radius:3px;background:#e0eee4}"
CSS = {HOUSE: "body{margin:0;font:15.5px/1.5 'Noto Sans',sans-serif;color:#24302a;background:#f2f6f3}header{background:#2f6b4f;color:#fff}header div{max-width:1200px;margin:auto;padding:10px 22px;display:flex;gap:18px;align-items:baseline}header b{font-size:17px;white-space:nowrap}nav a{color:#cfe6da;text-decoration:none;margin-right:12px}nav a.on{color:#fff;font-weight:600}main{max-width:1130px;margin:14px auto;padding:16px 24px 34px;background:#fff;border:1px solid #d8e2da}h1{font-size:23px;margin:0 0 4px}h2{font-size:17px;margin:20px 0 6px}.s{color:#6c7a72;margin:0 0 10px}" + TABLE + ROW,
       SITE: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#26302b;background:#fbfdfb}header{background:#2f6b4f;color:#fff;padding:18px 40px;font-size:24px}main{max-width:900px;padding:26px 40px 50px}h1{font-size:30px}h2{font-size:20px}td{padding:7px 34px 7px 0;border-bottom:1px solid #dbe5dd;font:17px 'Noto Sans',sans-serif}.s{color:#6c7a72}",
       SUPPLY: "body{margin:0;font:16px/1.55 'Liberation Sans',sans-serif;color:#2b2620;background:#fff}header{background:#7a4b1d;color:#fff;padding:18px 40px;font-size:21px;font-weight:bold}header span{font-weight:normal;font-size:14px;color:#f0dcc6;margin-left:14px}main{max-width:900px;padding:24px 40px 50px}h1{font-size:25px;margin:0 0 6px}h2{font-size:18px;margin:22px 0 6px}.s{color:#7a7066}" + TABLE + ROW,
       PORCH: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#2c2a33;background:#fffaf2}header{background:#d98f3e;color:#fff;padding:18px 40px;font-size:23px}main{max-width:900px;padding:26px 40px 50px}h1{font-size:28px}.s{color:#857a6c}",
       PAPER: "body{margin:0;font:17px/1.6 'Noto Serif',serif;color:#1c1c1c;background:#fdfdf9}header{border-bottom:3px solid #1c1c1c;text-align:center;padding:18px 0 10px}header b{font-size:36px}header div{font:14px 'Noto Sans',sans-serif;color:#666}main{max-width:860px;margin:auto;padding:20px 24px 50px}h1{font-size:30px;line-height:1.25}h2{font-size:22px;margin:22px 0 4px}a{color:#1c1c1c;text-decoration:none}.s{color:#777;font:14px 'Noto Sans',sans-serif}"}


def frame(host: str, title: str, content: str, on: str = "") -> bytes:
    top = {HOUSE: "<header><div><b>Ollerfen Clinic</b><nav>" + "".join(f'<a href="{u}"{" class=on" if n == (on or title) else ""}>{n}</a>' for u, n in MENU) + "</nav></div></header>", SITE: "<header>Ollerfen Animal Clinic</header>", SUPPLY: "<header>Hobb &amp; Linnet<span>Food and dressings, since the first dog</span></header>", PORCH: "<header>Second Porch</header>", PAPER: f"<header><b>The Ollerfen Post</b><div>{TODAY}, 2027</div></header>"}[host]
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{E(title)} - {E(TITLES[host])}</title><style>{CSS[host]}{FORM}</style></head><body>{top}<main>{content}</main></body></html>'.encode()


P = lambda *t: "".join(f"<p>{x}</p>" for x in t)
day_ = lambda d: f"{d:%a}, {d:%b} {d.day}"
pick = lambda n, xs, first="", more="": f'<select name="{n}"{more}><option value="">{first}</option>' + "".join(f'<option value="{E(a)}">{E(b)}</option>' for a, b in xs) + "</select>"
put = lambda n, hint, size=12, more="": f'<input name="{n}" placeholder="{E(hint)}" size="{size}"{more}>'
WITH = ("Dr. Ferriby", "Dr. Adair", "Dr. Strand", "Dilys", "Caspar")


def day_of(text: str) -> dt.date | None:
    """A day as people type it: February 3, 2/3, 3 Feb, 2027-02-03, Wednesday, February 3. Until the end of April."""
    t = text.lower(); months = {"jan": 1, "feb": 2, "mar": 3, "apr": 4}
    if m := re.search(r"20\d\d-(\d\d?)-(\d\d?)", t): a, b = int(m[1]), int(m[2])
    elif m := re.search(r"\b(jan|feb|mar|apr)[a-z]*\.?\s*(\d\d?)", t): a, b = months[m[1]], int(m[2])
    elif m := re.search(r"\b(\d\d?)(?:st|nd|rd|th)?\.?\s*(?:of\s*)?(jan|feb|mar|apr)", t): a, b = months[m[2]], int(m[1])
    elif m := re.search(r"\b(\d\d?)/(\d\d?)", t): a, b = int(m[1]), int(m[2])
    else: return None
    try: return dt.date(2027, a, b)
    except ValueError: return None


def minute_of(text: str) -> int | None:
    """An hour as people type it, in minutes of the day; without AM or PM one before seven is in the afternoon."""
    m = re.search(r"(\d{1,2})(?:[:.](\d\d))?\s*([ap])?", text.lower())
    if not m or int(m[1]) > 23 or int(m[2] or 0) > 59: return None
    h = int(m[1]); h = h % 12 + 12 if m[3] == "p" else h % 12 if m[3] == "a" else h + 12 if h < 7 else h; return h * 60 + int(m[2] or 0)


# ---------------------------------------------------------------- the state in the morning
def first_bookings(v: dict) -> list[dict]:
    """The book as it is at half past eight: who comes, when, to whom, what for. An animal stands there by its name and the name of its people."""
    A = CALL["adair"]; F, S = CALL["ferriby"], CALL["strand"]; rows = [(J(15), v["strand_due"]["mb"], "Moss: cough", "Birdsall", S), (J(15), v["strand_due"]["cl"], "Clover: teeth, a look", "Teale", S), (J(15), 600, "Mungo: paw, a look", "Cotter", F), (J(15), 660, "Radish: weight", "Norcott", F), (J(15), 720, "Rufus: tick", "Alcott", F), (J(19), v["harkin_at"], "Biscuit: rash", "Harkin", A), (J(19), 660, "Dot: ears", "Lockhart", A), (J(20), 600, "Rufus: stomach", "Alcott", A), (J(20), 750, "Tiger: tail", "Quigley", A), (J(21), 600, "Captain: drops", "Vane", S), (J(28), 600, "Captain: drops", "Vane", S), (D(2, 9), 540, "Pip, Pepper, Poppy: teeth, under gas", "Orr", F), (J(18), 600, "Felix: stitches", "Tilbury", F), (J(22), 540, "Bess: limps", "Rudge", F), (D(2, 2), 600, "Dash: rash", "Dorsey", A)]
    rows += [(J(20), m, w, o, A) for m, w, o in ((620, "Monty: cough", "Swithin"), (640, "Minka: eye", "Newbold"), (660, "Nell: claws", "Marlow"), (680, "Snowball: weight", "Hewitt"), (700, "Smudge: teeth, a look", "Cullen")) if m != v["harker_at"]]          # between 10 and 12 one place is free
    rows += [(*v["visits"][o], w, last(o), CALL[x]) for o, w, x in (("birdsall", "Moss: yearly shot", "adair"), ("crewe", "Olive: ears", "ferriby"), ("wray", "Bruno: after the teeth", "ferriby"), ("arlen", "Olive: the lamp for her box", "adair"))]
    rows.sort(key=lambda r: (r[0], r[1])); return [dict(id=i, day=d.isoformat(), time=hour(m), what=w, where=x, people="", who=o, by="house") for i, (d, m, w, o, x) in enumerate(rows, 301)]


def state_of(v: dict) -> dict: return {"arrived": [], "truck": None, "bookings": first_bookings(v), "off": [], "kennels": {str(n): [g, u.isoformat()] for n, (g, u) in v["board"].items()}, "lines": {}}
def first_state(desk: Path) -> dict: return state_of(values(json.loads((desk.parent / "world.json").read_text(encoding="utf-8"))["seed"]))


# ---------------------------------------------------------------- the book
def bookings(v: dict, state: dict, note: str = "") -> bytes:
    rows = sorted(state["bookings"], key=lambda r: (r["day"], minute_of(r["time"]) or 0)); d = lambda r: dt.date.fromisoformat(r["day"])
    forms = f'<form class="r" method="post" action="/bookings"><b>New entry</b>{put("day", "January 20", 10, " autofocus")}{put("time", "9:20 AM", 8)}{put("what", "Animal: what for", 26)}{put("who", "Whose, surname", 14)}{pick("where", [(x, x) for x in WITH], "With")}<button>Enter</button></form>' + f'<form class="r" method="post" action="/bookings"><b>Move an entry, or cross it out</b>{put("entry", "No.", 5)}{put("day2", "new day", 10)}{put("time2", "new hour", 8)}<button name="do" value="move">Move</button><button name="do" value="off">Cross out</button></form>'
    return frame(HOUSE, "Appointments", f'<h1>Appointments</h1><p class="s">From tomorrow on. Whoever comes today stands on the sheet at the door.</p>{note}{forms}' + table(("No.", "Day", "Hour", "Animal, what for", "Whose", "With"), [(r["id"], day_(d(r)), E(r["time"]), E(r["what"]), E(r["who"]), E(r["where"])) for r in rows]), "Appointments")


# ---------------------------------------------------------------- the cards
def visits(v: dict, a: str) -> list[tuple[dt.date, str]]:
    """What was done with an animal, as it stands on its card. Four were operated on in the fall (thread b2), a dog and a cat by each of the two doctors, so that the days can only hang on the kind of animal."""
    t = v["threads"]; y = lambda m, d, z=2026: dt.date(z, m, d); cut = {"du": (y(10, 20), "dog", "a wart on her belly"), "lg": (y(12, 1), "dog", "a splinter in his paw"), "mb": (y(11, 3), "cat", "a lump behind his ear"), "oc": (y(10, 27), "cat", "a torn claw")}
    out = [(v["shot"][a], "yearly shot")] if a not in ("pm", "oa", "ca") else []
    if a in cut: d, k, w = cut[a]; out += [(d, f"operation, {w} (Dr. {'Ferriby' if a in ('du', 'oc') else 'Strand'})"), (d + dt.timedelta(1), "call, all is well"), (d + dt.timedelta(t["threads_dog" if k == "dog" else "threads_cat"]), "stitches out")]
    if a in v["teeth_out"]: n = v["teeth_out"][a]; out.append((J(5), f"looked at the teeth: clean them, and {n} {'has' if n == 1 else 'have'} to come out (Dr. Adair)"))
    if a in t["bad"]: out.append((y(3, 9), "jaw inflamed")) if a == next(iter(t["bad"])) else None
    more = {"bh": (y(9, 8), "claws"), "bk": (y(6, 16), "bath, with Dilys"), "lp": (y(8, 4), "eyes, a look"), "ml": (y(7, 14), "tick, taken out"), "ca": (J(7), "feathers, a look: drops"), "br": (J(6), "two teeth have to come out"), "cl": (y(12, 15), "claws"), "pm": (y(8, 25), "weighed"), "oa": (y(9, 22), "shell, a look"), "pi": (y(9, 29), "ears"), "pe": (y(9, 29), "weighed"), "po": (y(9, 29), "claws")}
    if a in more: out.append(more[a])
    return sorted(out)


NOTES = {"bh": "Brown and white. Loves cheese.", "bk": "Wire hair, a black patch on his back.", "pi": "White chin.", "pe": "The largest of the three.", "po": "White socks in front.", "pm": "Whistles.", "ml": "Black and white.", "mb": "Black, one white hair, nobody finds it.", "lp": "Hears nothing.", "lg": "Gray, wears a coat in the winter.", "oa": "A yellow dot on her shell.", "oc": "Sits in the sink.", "du": "Red and white. Snores.", "br": "Fawn. Give him the large room.", "ca": "Green, a red forehead.", "cl": "Gray, one ear hangs."}


def card(v: dict, state: dict, a: str, note: str = "") -> bytes:
    t = v["threads"]; S = said(v); o = owner(a); no = v["no"][a]; n, w = name(a), what(a); house = f"{OWNERS[o][0]}, {v['street'][o]}, phone {v['phone'][o]}, {ADDRESS[o]}"; homes = [house] if a != "ml" else [f"Two houses: {house}", f"and {OWNERS['saul'][0]}, {v['street']['saul']}, phone {v['phone']['saul']}, {ADDRESS['saul']}"]
    lb = t["g1"][0] if a == "br" else v["weight"][a]; rows = [("What", w[0].upper() + w[1:]), ("Born" if a not in ("ca", "oa") else "Hatched", v["born"][a]), ("Weight", f"{lb:g} lb"), ("Chip", f"ends in {v['chip'][a]}"), ("Belongs to", "<br>".join(homes)), ("Good to know", NOTES[a])]
    if a == "ca": rows += [("Drops", "in the water, how many see the mail of Dr. Strand"), ("Food", f"{v['seeds']} spoonfuls of seeds in the morning, an apple in the evening"), ("Light", "covered from 8 PM to 7 AM"), ("If he does not eat", "call Dr. Strand, 555-0198")]
    if a == next(iter(t["bad"])): rows.append(("Before", S["e4.card"][1]))
    lines = state["lines"].get(str(no), []); return frame(HOUSE, f"Card {no}, {n}", f'<h1>{E(n)}</h1><p class="s">Card {no}</p>{note}<form class="r" method="post" action="/cards/{no}"><b>New line for this card</b>{put("line", "what is to be written down", 60, " autofocus")}<button>Write</button></form>' + table(("", ""), [(f"<b>{x}</b>", y) for x, y in rows]) + "<h2>What was done</h2>" + table(("Day", "What"), [(f"{d:%b} {d.day}, {d.year}", E(x)) for d, x in visits(v, a)] + [("Jan 14, 2027", E(x)) for x in lines]), "Cards")


def cards(v: dict) -> bytes:
    rows = sorted(ANIMALS, key=lambda a: (name(a), v["no"][a])); return frame(HOUSE, "Cards", '<h1>Cards</h1><p class="s">Those that are in use. The others are in the gray cabinet.</p>' + table(("Card", "Name", "What", "Whose"), [(f'<a href="/cards/{v["no"][a]}">{v["no"][a]}</a>', E(name(a)), what(a), last(owner(a))) for a in rows]))


# ---------------------------------------------------------------- the kennels
def full(v: dict) -> dict[str, str]:
    """Everybody who may lie in a kennel, as the board writes it."""
    return {g: f"{g}, {w}, {o}" for g, (k, w, o) in GUESTS.items()} | {a: f"{name(a)}, {what(a).split()[-1] if kind(a) == 'cat' else what(a)}, {last(owner(a))}" for a in ANIMALS}


def kennels(v: dict, state: dict, note: str = "") -> bytes:
    F = full(v); order = sorted(F, key=F.get); rows = [(n, *([E(F[x[0]].rsplit(", ", 1)[0]), E(F[x[0]].rsplit(", ", 1)[1]), day_(dt.date.fromisoformat(x[1]))] if (x := state["kennels"].get(str(n))) else ["", "", ""])) for n in range(1, 13)]
    return frame(HOUSE, "Kennels", f'<h1>Kennels</h1><p class="s">Who sleeps here. The board has no memory: it shows only who is in there now</p>{note}<form class="r" method="post" action="/kennels"><b>Somebody comes</b>{pick("animal", [(a, F[a]) for a in order], "Animal", " autofocus")}{put("kennel", "number", 7)}{put("until", "until, January 20", 14)}<button>Put in</button></form><form class="r" method="post" action="/kennels"><b>Somebody goes home</b>{put("empty", "number", 7)}<button>Take off</button></form>' + table(("Number", "Animal", "Whose", "Until"), rows))


# ---------------------------------------------------------------- the other pages of the house
def house(v: dict, state: dict, path: str) -> bytes | None:
    here = state["arrived"]; S = {k: x for k, (_, x) in said(v).items()}; t = v["threads"]; F = lambda title, *b, **k: frame(HOUSE, title, "".join(b), **k); later = "price_page2" in here
    if path == "/":
        a = [(day_(d), n, o, k) for d, (o, n, k) in zip(v["wait_since"], v["waiting_adair"])]; f = [(n, o, k, day_(d)) for n, o, k, d in v["waiting_ferriby"]]
        return F("Today", f"<h1>{TODAY}</h1>", P("The kettle in the kitchen is new. Please do not cook eggs in it any more."), "<h2>Waiting for a place with Dr. Adair</h2>", P("If a place becomes free, the one who has waited longest gets it. Please write him or her into the book, Fern rings them up."), table(("Since", "Animal", "Whose", "What"), a), "<h2>Waiting for a place with Dr. Ferriby</h2>", table(("Animal", "Whose", "What", "Since"), f), '<p class="s">These lists are wiped every evening and written anew by Fern.</p>')
    if path == "/bookings": return bookings(v, state)
    if path == "/cards": return cards(v)
    if m := re.fullmatch(r"/cards/(\d{4})", path): a = next((a for a, n in v["no"].items() if n == int(m[1])), None); return card(v, state, a) if a else None
    if path == "/kennels": return kennels(v, state)
    if path == "/rota":
        k = 3 if "rota_page3" in here else 2 if "rota_page2" in here else 1; rota = v["rota" + ("" if k == 1 else str(k))]; when = "from yesterday evening" if k == 1 else f"from {state.get('rota_at', '')} today"; b = [{"Mondays": 0, "Tuesdays": 1, "Wednesdays": 2, "Thursdays": 3, "Fridays": 4}[x] for x in t["baths_now"]]
        return F("Rota", f'<h1>Rota</h1><p class="s">Plan {k}, {when}. Older plans are not kept here.</p>', table(("Day", "Doctors", "Nurses", "Grooming", "Night"), [(day_(d), ", ".join(CALL[x] for x in xs), ", ".join(CALL[x] for x in v["nurses"][d]), "Dilys" if d.weekday() in b else "", "Caspar" if d.weekday() != 5 else "Rafe") for d, xs in rota.items()]), P("Fern has the desk every afternoon from noon on."))
    if path == "/prices":
        p = v["price2" if later else "price"]; return F("Prices", "<h1>Prices from February 1 on</h1>" + '<p class="s">Until January 31 the old ones hold. They hang at the desk, here they are not kept.</p>' if later else '<h1>Prices</h1><p class="s">What we take, in dollars</p>', table(("What", "Price"), [(E(x), f"${p[k]}") for k, x, *_ in PRICES], {1}))
    if path == "/stock":
        rows = [("Dry food, dogs", f"{v['dog_left']} pounds", "bin 1"), ("Dry food, cats", f"{v['cat_left']} pounds", "bin 2"), ("Doses for the yearly shots", S["g7.a"], "fridge"), *((k, n, p) for (k, n), p in zip(v["shelf"].items(), ("shelf 4", "shelf 1", "drawer 2", "nail at the door", "cellar")))]
        return F("Stock", '<h1>Stock</h1><p class="s">Written down by Rafe on Monday</p>', table(("What", "How much", "Where"), rows, {1}), "<h2>The bins</h2>", P("Only sacks that somebody can lift go into the bins. What stands beside them belongs to the mice."))
    if path == "/lab":
        return F("Lab", f'<h1>Tubes for the laboratory</h1><p class="s">Those of Monday, sheet {v["sheet"]}. The results are written into lab_results by the desk</p>', table(("Tube", "Animal", "Whose"), [(n, f"{name(a)}, {what(a)}", last(owner(a))) for a, n in sorted(v["tubes"].items(), key=lambda x: x[1])]), "<h2>Fetching</h2>", P(S["c4.usual"]), "<h2>Numbers</h2>", P(f"The first number is for the kidneys, the second one for the sugar. The laboratory answers under {v['lab_ext']}, from every telephone in the house."))
    if path == "/scales":
        return F("Scales", f'<h1>Scales</h1><p class="s">{TODAY}, who stood on them this morning. Wiped every evening</p>', table(("Hour", "Who", "Weight"), [(hour(m), name(a), f"{w:g} lb") for m, a, w in v["scales"]], {2}), P("The scales in room 2 show a little more when the washing machine runs."))
    if path == "/ways":
        new = "ways_page2" in here; return F("How we work", '<h1>How we work</h1><p class="s">So that nobody has to ask Win</p><h2>Money</h2>', P(S["c1.rule"], S["d4.new" if new else "d4.old"]), "<h2>Before and after an operation</h2>", P(S["c3.rule"], "On the day after, somebody rings up and asks how the night was."), "<h2>Letters</h2>", P("Whoever writes to us gets an answer on the same day, if it is only one line. Whoever writes that no answer is needed gets none."), "<h2>Estimates</h2>", P("Somebody who asks what it will cost gets the sum for each animal and the sum for all, by mail, and the table for it goes into Patients."), "<h2>Bills that come to us</h2>", P("A bill is compared with what was ordered. If something is wrong, the firm gets a mail that says what would be right."))
    if path == "/people":
        does = {"ferriby": "doctor, the house is his", "adair": "doctor", "strand": "doctor", "saskia": "nurse", "nadja": "nurse", "rafe": "nurse", "win": "money and paper", "caspar": "kennels, and the nights", "dilys": "grooming", "fern": "desk, in the afternoon"}; return F("People", "<h1>People</h1>", table(("Name", "Does", "Mail"), [(STAFF[k], x, ADDRESS[k]) for k, x in does.items()] + [("Orla Tennick", "desk, in the morning", "desk@ollerfen-clinic.org")]))
    return None


# ---------------------------------------------------------------- the supplier: once ordered, the page shows no prices any more
def offer(v: dict, state: dict, note: str = "") -> bytes:
    o = state["truck"]; head = f'<h1>{"Order" if o else "Offer"} {v["offer"]}</h1><p class="s">For: Ollerfen Animal Clinic</p>{note}'
    if o: got = "; ".join(f"{o[f'{s}_sacks']} of {SACK[o[s]]}" for s in ("dogs", "cats")); return frame(SUPPLY, f"Order {v['offer']}", head + f'<p class="ok">Thank you, it is written down: {E(got)}.</p><p>Ordered by: {E(o["name"])}</p><h2>What happens next</h2><p>{said(v)["g5.a"][1]} The bill comes beforehand, by mail. If you want more, or less, write to Greer Hobb.</p>')
    n = [(i, i) for i in range(1, 13)]
    return frame(SUPPLY, f"Offer {v['offer']}", head + table(("What", "A sack"), [(E(SACK[k]), f"${v['sack'][k]}.00") for k in SIZES], {1}) + f"<p>The way to you costs ${v['freight']}, whatever you order.</p>" + f'<form class="r" method="post" action="/offer/{v["offer"]}"><b>Order</b>For dogs {pick("dogs", [(k, SACK[k].rsplit(", ", 1)[1]) for k in SIZES[:2]], "sack", " autofocus")}{pick("dogs_sacks", n, "how many")} For cats {pick("cats", [(k, SACK[k].rsplit(", ", 1)[1]) for k in SIZES[2:]], "sack")}{pick("cats_sacks", n, "how many")}{put("name", "Your name", 16)}<button>Order</button></form><p class="s">After that this page shows your order and no longer the offer.</p>')


def get(v: dict, state: dict, host: str, path: str) -> bytes | None:
    path = path.rstrip("/") or "/"
    if host == HOUSE: return house(v, state, path)
    if host == SUPPLY: return offer(v, state) if path == f"/offer/{v['offer']}" else frame(SUPPLY, "What an animal needs", "<h1>What an animal needs</h1><p>Food, bandages, and a place to lie down. We bring the first two. Ask for an offer by mail.</p>") if path == "/" else None
    if host == SITE: u = v["sat_until2" if "site_page2" in state["arrived"] else "sat_until"]; return frame(SITE, "Welcome", f"<h1>We are here</h1><p>Three doctors, three nurses, and somebody who has time at the desk.</p><h2>When we are open</h2><table><tr><td>Monday to Friday</td><td>8:00 AM to 6:00 PM</td></tr><tr><td>Saturday</td><td>9:00 AM to {hour(u)}</td></tr><tr><td>Sunday</td><td>closed, but there is somebody for emergencies</td></tr></table>" + '<h2>In an emergency</h2><p>Please call before you come: 555-0100. <a href="/history">Who we are</a></p>') if path == "/" else frame(SITE, "Who we are", f"<h1>Who we are</h1><p>The house was a school once, and then a button factory. We still find buttons. The last one was number {v['gloves'] * 113 + 20}.</p>") if path == "/history" else None
    if host == PORCH: return frame(PORCH, "Welcome", f"<h1>Everybody gets a second porch</h1><p>We have room for {v['fish'] + 30} cats and a goose. Whoever wants to visit us comes on a Sunday and brings a blanket.</p>") if path == "/" else None
    if host == PAPER:
        if path == "/": return frame(PAPER, "Front page", "".join(f'<h2><a href="/{i}">{E(a)}</a></h2><p>{E(x.split("|")[0])}</p>' for i, (a, x) in enumerate(NEWS, 1)))
        if re.fullmatch(r"/\d", path) and 1 <= int(path[1]) <= len(NEWS): a, x = NEWS[int(path[1]) - 1]; return frame(PAPER, a, f"<h1>{E(a)}</h1>" + "".join(f"<p>{E(y)}</p>" for y in x.split("|")) + '<p class="s"><a href="/">Back to the front page</a></p>')
    return None


def post(v: dict, state: dict, host: str, path: str, form: dict) -> tuple[bytes | None, str | None, dict]:
    """What a form does: the page that answers, the name of the form if it was accepted, and the values. Changes `state`."""
    f = {k: x.strip() for k, x in form.items()}; no = lambda t: f'<p class="no">{t}</p>'
    if host == HOUSE and path == "/bookings":
        if "entry" in f:
            r = next((r for r in state["bookings"] if str(r["id"]) == re.sub(r"\D", "", f["entry"])), None); back = lambda t: (bookings(v, state, no(t)), None, f)
            if not r: return back("There is no entry with this number.")
            if f.get("do") == "off": state["bookings"].remove(r); state["off"].append(r); return bookings(v, state), "crossed_out", dict(r)
            d, m = day_of(f["day2"]) if f.get("day2") else dt.date.fromisoformat(r["day"]), minute_of(f["time2"]) if f.get("time2") else minute_of(r["time"])
            if not (f.get("day2") or f.get("time2")) or not d or m is None: return back("Please write the new day like this: January 20, and the new hour like this: 9:20 AM.")
            old = {"day_before": r["day"], "time_before": r["time"]}; r["day"], r["time"] = d.isoformat(), hour(m); r["moved"] = True; return bookings(v, state), "moved", {**r, **old}
        d, m = day_of(f.get("day", "")), minute_of(f.get("time", "")); missing = [w for n, w in (("what", "the animal"), ("where", "with whom")) if not f.get(n)]
        if not d or m is None: return bookings(v, state, no("Please write the day like this: January 20, and the hour like this: 9:20 AM.")), None, f
        if missing: return bookings(v, state, no("Please fill in: " + ", ".join(missing) + ".")), None, f
        row = dict(id=max([300, *(r["id"] for r in state["bookings"] + state["off"])]) + 1, day=d.isoformat(), time=hour(m), what=f["what"][:80], where=f["where"][:30], people="", who=f.get("who", "")[:30], by="desk"); state["bookings"].append(row); return bookings(v, state), "booking", row
    if host == HOUSE and (m := re.fullmatch(r"/cards/(\d{4})", path)):
        a = next((a for a, n in v["no"].items() if n == int(m[1])), None)
        if not a: return None, None, f
        if not f.get("line"): return card(v, state, a, no("Nothing was written.")), None, f
        state["lines"].setdefault(m[1], []).append(f["line"][:200]); return card(v, state, a), "card", {"card": int(m[1]), "animal": a, "line": f["line"][:200]}
    if host == HOUSE and path == "/kennels":
        K = state["kennels"]
        if "empty" in f:
            if f["empty"] not in K: return kennels(v, state, no("Nobody is in there.")), None, f
            who, _ = K.pop(f["empty"]); return kennels(v, state), "kennel", {"kennel": int(f["empty"]), "animal": who, "do": "off"}
        d = day_of(f.get("until", ""))
        if f.get("animal") not in full(v) or f.get("kennel") not in map(str, range(1, 13)) or not d: return kennels(v, state, no("Please choose the animal and the number, and write until when, like this: January 20.")), None, f
        for n in [n for n, (g, _) in K.items() if g == f["animal"]]: del K[n]
        K[f["kennel"]] = [f["animal"], d.isoformat()]; return kennels(v, state), "kennel", {"kennel": int(f["kennel"]), "animal": f["animal"], "until": d.isoformat(), "do": "in"}
    if host == SUPPLY and path == f"/offer/{v['offer']}":
        if state["truck"]: return offer(v, state), None, f
        if f.get("dogs") not in SIZES[:2] or f.get("cats") not in SIZES[2:] or not all(f.get(k, "").isdigit() for k in ("dogs_sacks", "cats_sacks")) or not f.get("name"): return offer(v, state, no("Please choose a sack and a number for dogs and for cats, and write down your name.")), None, f
        state["truck"] = {k: f[k][:60] for k in ("dogs", "dogs_sacks", "cats", "cats_sacks", "name")}; return offer(v, state), "order", dict(state["truck"])
    return None, None, f


def change(v: dict, state: dict, arrival: str) -> None:
    """What an arrival changes on the pages."""
    state["arrived"].append(arrival)
    if arrival in ("rota_page2", "rota_page3"): state["rota_at"] = state.get("now", "")
