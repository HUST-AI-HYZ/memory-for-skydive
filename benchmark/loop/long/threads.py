"""What can be learnt from the long day beyond single facts: rules that nobody writes down, ways of doing things, exceptions, changes that
spread, facts that matter later. `draw` picks one of several equally sensible versions of each, from a stream of its own; the texts
here are put into mails and pages by mails.py and pages.py. A remark is about somebody's own practice or somebody else's piece of
work, so it is true whatever the person at the desk does. The questions stand in loop/questions/long/part2.py.
Ids: a1 ... a4 corrections, b1 ... b4 ways, c1 ... c4 scope, d1 ... d5 changes, e1 ... e4 facts said in passing."""
import datetime as dt, random, re

from loop.world.draw import HOLDERS, LENDERS, long

NAMES = {"milo": "Milo", "sunniva": "Sunniva", "harriet": "Harriet", "noor": "Noor"}; ORDER = ("kelsmouth", "hollin", "orwen", "finch", "archive", "brewery", "marchetti")          # the lenders by their loan numbers
LINES = (("year", "object", "lender"), ("object", "year", "lender"), ("object", "material", "lender")); WAYS = (("harriet", "sunniva", "milo"), ("sunniva", "harriet", "milo"), ("milo", "harriet", "sunniva")); PLACES = ("the workshop", "room 1", "store room 3")
CIRCUITS = {"rooms 1 and 2": ("room 1", "room 2"), "rooms 4 and 5": ("room 4", "room 5"), "rooms 5 and 6": ("room 5", "room 6")}; WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
THEIRS = {"kelsmouth": "the Kelsmouth Harbor Museum", "hollin": "the Hollin Reach Rowing Club", "orwen": "St. Orwen's Parish", "finch": "Adela Finch", "archive": "the City Archive", "brewery": "the Weir Lane Brewery", "marchetti": "the Marchetti family"}


ORDERS = (("high", "long", "wide"), ("high", "wide", "long"), ("wide", "high", "long"), ("wide", "long", "high"))          # never the usual one, long x wide x high
THINGS = {"LW-04": ("lantern", "the Kelsmouth lantern"), "LW-05": ("blades", "the rowing club's blades"), "LW-06": ("pennant", "the rowing club's pennant"), "LW-07": ("ship", "the parish's ship"), "LW-10": ("flood marker", "the archive's flood marker"), "LW-11": ("map", "the archive's map"), "LW-14": ("punch", "the Marchettis' punch")}


def called(v: dict, n: str, style: str | None = None) -> str:
    """How a loan is called: by its number, with its owner, with its year, or simply by its name."""
    return n if style == "number" else THINGS[n][1] if style == "owner" else f"the {THINGS[n][0]} of {v['years'][n]}" if style == "year" else f"the {THINGS[n][0]}"
def style_of(t: dict, who: str) -> str | None: return t["style"].get(who)


def minutes(t: str) -> int: h, m = t.split(":"); return int(h) * 60 + int(m)
def at(m: int) -> str: return f"{(m // 60 - 1) % 12 + 1}:{m % 60:02d}"
def names(xs: list[str]) -> str: return ", ".join(xs[:-1]) + " and " + xs[-1]


def noor_busy(v: dict, at_: dt.datetime) -> bool:
    """Whether Noor has a booking about that hour: the walk along the river on January 31, or the kite workshop on its last day."""
    a = minutes(v["kites_time2"].split()[0]); a += 0 if "AM" in v["kites_time2"].split(" to ")[0] else 12 * 60; m = at_.hour * 60 + at_.minute; return at_.date() == dt.date(2027, 1, 31) and at_.hour < 13 or at_.date() == v["kites3"] and a - 60 <= m <= a + 135


def draw(v: dict) -> dict:
    r = random.Random(f"what can be learnt {v['seed']}"); P = r.choice; two = lambda xs: r.sample(list(xs), 2); t: dict = {}
    *t["callers"], third = r.sample(("milo", "sunniva", "harriet"), 3); t["noise"], t["power"] = r.sample(("noor", third), 2); t["third"] = third          # a1, a2
    r.sample(("otto", "tamsin"), 2); t["phone"], t["paper"] = r.sample(("dagny", "ida"), 2)          # a3, a4
    again = random.Random(f"after the second check {v['seed']}"); t["style"] = dict(zip(t["callers"], again.sample(("number", "owner", "year"), 2))); t["order"] = dict(zip(("otto", "tamsin"), again.sample(ORDERS, 2))); t["label"] = P(LINES); t["label"] = LINES[2] if again.random() < 0.25 else t["label"]          # so the year and the material stand on it equally often
    t["way"] = P(WAYS); t["notice"] = P([x for x in t["way"][1:] if x != "harriet"]); t["thanks_up"] = r.random() < 0.5; t["early"] = P((10, 15, 20))          # b1 to b4
    goods, store = [k for k in HOLDERS if k != v["key"]] if r.random() < 0.5 else [k for k in HOLDERS if k != v["key"]][::-1]; t["goods_key"], t["store_key"] = goods, store; free = [d for d in (dt.date(2027, 1, k) for k in (26, 27, 28, 29)) if d not in (v["day2"], v["kites3"])]; t["piano"] = P(free); t["piano"] = again.choice([d for d in free if d != v["kites"][0]]) if t["piano"] == v["kites"][0] else t["piano"]          # c1: not on a day on which the courtyard is asked for in d3
    t["wall"] = P(("orwen", "archive", "marchetti")); t["evening"] = P(("9:00", "9:30", "10:00")); t["evening_friends"] = at(minutes(t["evening"]) + 60); t["put"], t["put_today"] = two(PLACES)          # c2 to c4
    a, b = P([(a, b) for a in (100, 150, 200, 250, 300) for b in (100, 150, 200, 250, 300) if abs(a - b) >= 100]); t["limit"], t["limit2"] = a, b; t["asked"] = min(a, b) + P((30, 40, 60, 70))          # d1
    t["stairs"], t["ears"], t["neither"] = r.sample(("jonas", "ruth", "adela"), 3); t["truck_off"], t["otto_off"] = two((1, 2, 3)); t["circuit"] = P(list(CIRCUITS)); t["other_rooms"] = CIRCUITS[P([c for c in CIRCUITS if c != t["circuit"]])]          # e1 to e3
    v["closed"] = again.choice((56, 60, 64, 68)); start = minutes(v["window3"].split()[0]) + (12 * 60 if "PM" in v["window3"] and minutes(v["window3"].split()[0]) < 8 * 60 else 0) + 60; come = dt.datetime.combine(v["day2"], dt.time()) + dt.timedelta(minutes=start); open_ = come + dt.timedelta(hours=v["closed"]); slots = [dt.datetime.combine(v["day2"] + dt.timedelta(d), dt.time(h)) for d in range(6) for h in (11, 14, 17)]
    t["crate_come"], t["crate_shut"], t["crate_open"] = come, [s for s in slots if come + dt.timedelta(hours=48) < s <= open_ - dt.timedelta(hours=3)][-1], [s for s in slots if s >= open_ + dt.timedelta(hours=3) and not noor_busy(v, s)][0]          # e4: the first hour lies after the usual 24 and 48 hours, so custom alone gives a wrong answer
    return t


def hour(d: dt.datetime) -> str: return f"{(d.hour - 1) % 12 + 1}:{d.minute:02d} {'AM' if d.hour < 12 else 'PM'}"
def lenders(t: dict, up: bool) -> list[str]: return [THEIRS[l] for l in (ORDER if up else ORDER[::-1])]


# ---------------------------------------------------------------- the remarks
def calls(v: dict, who: str, k: int) -> str:
    """What to call a loan: the first and the second remark of a person. What was wrong is always the bare name."""
    x = lambda n: called(v, n, v["threads"]["style"][who])
    if who == "milo": return f"On the electrician's sheet stood \"the map\". I have crossed it out and written \"{x('LW-11')}\", now we both know which one it is." if not k else f"On Corin's paper stood \"the lantern\". I have made \"{x('LW-04')}\" of it, now I know where I am."
    if who == "sunniva": return f"The city paper had \"the pennant\" in its question. On my slip I have written \"{x('LW-06')}\", now I know which one they mean." if not k else f"On the sheet for the website somebody had put \"the punch\". I have made \"{x('LW-14')}\" of it, now I find my way about."
    return f"Their clerk had \"the blades\" in his draft of our list. I have crossed it out and put \"{x('LW-05')}\", then I see at once which ones they are." if not k else f"On the sheet for the Friends somebody had written \"the lantern\". I have put \"{x('LW-04')}\" over it, now I find it again."


def warned(t: dict, who: str, k: int) -> str:
    """What somebody would have liked to hear of beforehand."""
    loud = t["noise"] == who
    if who == "noor": return (f"On Tuesday {'somebody drilled over my head while I had the city on the telephone' if loud else 'my screen went black while I was writing to the city'}. Not a word to me before.", f"And yesterday {'somebody hammered at the heating below me, for two hours' if loud else 'all the sockets were dead, for two hours'}. I would have gone for a walk if I had known.")[k]
    return (f"Last week {'the chimney sweep hammered next to my ear' if loud else 'the light and my computer were off'} all morning, with three people at my table. I heard of it when it began.", f"On Monday {'somebody knocked tiles off the wall behind me' if loud else 'there was no power at my desk'} until noon. One line the day before, and I would have worked at home.")[k]


def remark(v: dict, who: str, k: int) -> str: t = v["threads"]; return warned(t, who, k) if who == t["third"] else calls(v, who, k)          # Milo, Sunniva and Harriet each have one of the two


def size(order: tuple, **m: int) -> str: return " x ".join(str(m[k]) for k in order)
def sizes(t: dict, who: str, k: int) -> str:
    """Three measures, which each of the two puts into an order of his own; what was wrong is always long x wide x high."""
    m = {("otto", 0): dict(long=30, wide=12, high=18), ("otto", 1): dict(long=40, wide=9, high=26), ("tamsin", 0): dict(long=52, wide=20, high=38), ("tamsin", 1): dict(long=60, wide=16, high=33)}[who, k]; a, b = size(("long", "wide", "high"), **m), size(t["order"][who], **m); say = f"{m['long']} inches long, {m['wide']} wide and {m['high']} high"
    return {("otto", 0): f"My nephew had written {a} for a box that is {say}. I have made {b} of it.", ("otto", 1): f"The case for the barber's mirror is {say}. The boy had {a} on the paper, I have turned it into {b}.",
            ("tamsin", 0): f"The ferry company has given us a chest as {a}. It is {say}, so our paper now says {b}.", ("tamsin", 1): f"The driver had written {a} for a bench that is {say}. I have turned it round for our papers: {b}."}[who, k]


def reached(t: dict, who: str, k: int) -> str:
    call = t["phone"] == who
    if who == "dagny": return ("Your cashier has sent me three mails about one receipt. I have rung him up, and it took a minute." if call else "Your cashier rang me about one receipt while I stood in front of a burned barn. I have understood half of it, and now I do not know which half.", "The bank has written me four pages about one question. I have not read them, I have rung there." if call else "The bank rang three times about one question. I have let it ring, and asked them for two lines.")[k]
    return ("The theater has sent me five mails about one comma. I have rung them up, and my coffee was still hot afterwards." if call else "The theater rang about one comma while the machine was running. I have understood half of it, and now I do not know which half.", "The theater has written again. I have not answered, I have rung them up." if call else "The theater has rung again. I have hung up and asked them for two lines.")[k]


GUEST = {("jonas", "stairs"): "I have walked to your house to try the way. The street is no trouble, but stairs are over for me since I fell on the ice.", ("jonas", "ears"): "My wife reads your letters to me, and loudly: one ear is gone, and the other one hears what it likes.", ("jonas", "neither"): "My wife has bought me a new tie for it, with anchors.",
         ("ruth", "stairs"): "The book lay in his cellar, and a neighbor had to fetch it, for since my hip I do not do stairs any more.", ("ruth", "ears"): "Please do not ring me up about it. I hear next to nothing on the telephone, and not much more without it.", ("ruth", "neither"): "The book smells of tar, I have put it on the balcony.",
         ("adela", "stairs"): "My sister lives on the ground floor, thank heaven, for stairs are beyond me since the summer.", ("adela", "ears"): "The clerk had to shout the price at me three times, my ears are not what they were.", ("adela", "neither"): "The clerk had never seen a cat's hair on a loan form."}
def guest(t: dict, who: str) -> str: return GUEST[who, next(k for k in ("stairs", "ears", "neither") if t[k] == who)]


# ---------------------------------------------------------------- what other places say
def limit1(t: dict) -> str: return f"And so that you have it in writing: up to ${t['limit']} you may spend without asking me."
def limit2(t: dict) -> str: return f"One more thing. {'Until the heating is paid' if t['limit2'] < t['limit'] else 'I get too many small questions, so from now on'} it is ${t['limit2']} that you may spend without asking me, no longer ${t['limit']}."
def off(t: dict, who: str) -> str: return f"From February on none of our trucks is on the road on {WEEK[t['truck_off']]}s, all drivers have to go to a course." if who == "tamsin" else f"And from March on do not look for me on {WEEK[t['otto_off']]}s, I have bought a boat."
def wall(t: dict) -> str: return {"orwen": "St. Orwen's has asked me whether the name of the parish may stand on the wall, next to what it lends us. For them", "archive": "The archive has asked me whether its name may stand on the wall, next to what it lends us. For them", "marchetti": "The Marchettis have asked me whether their name may stand on the wall, next to what they lend us. For them"}[t["wall"]] + " yes, they have been with us since our first show. It stays with this one."
def late(t: dict) -> str: return f"By the way, I have told Walter that they may stay until {t['evening_friends']} PM on their evening, because they pay so much. Only they."
def chess(t: dict) -> str: return f"the chess club comes again on February 9, at 6:00 PM. 6:00 is also what I have written to them, and the foyer is booked.\n\nLast time they had to stop at {t['evening']}, in the middle of a game, like everybody. Now they ask whether there is another rule for kings."
def thanks(t: dict) -> str: return f"We thank {names(lenders(t, t['thanks_up']))}."
def row_rule(t: dict) -> str: return "then the lenders in the order of our loan numbers" if not t["thanks_up"] else "then the lenders by our loan numbers, but from the last number to the first"
def fuse(t: dict) -> str: a, b = CIRCUITS[t["circuit"]]; return f"If anybody asks why the lights went out in {b} yesterday: I had the drill on in {a}, and somebody started the polisher in {b}. The fuse is in again."
def shut(v: dict) -> str: return f"One thing more, because people get impatient: after its arrival the crate stays shut for {v['closed']} hours. Our conservator has seen varnish turn white."
def circuit(t: dict) -> str: c = t["circuit"]; return f"{c[0].upper() + c[1:]} share one circuit. Never let the floor polisher and the drill run there at the same time. All other rooms have a circuit of their own."


def early(v: dict, start: str) -> str:
    """The time that Noor writes to a school: some minutes before the beginning."""
    return at(minutes(start.split()[0]) - v["threads"]["early"])


def texts(v: dict) -> list[dict]:
    """The new mails: texts that go from hand to hand, with Edda copied, and three others."""
    t = v["threads"]; a, b, c = (NAMES[x] for x in t["way"])
    return {"walk1": (t["way"][0], "The text for the Sunday walk", f"Hi {b}, hi Edda,\n\nNoor's text for the Sunday walk came to me yesterday, and I am through with it: two commas less, and one heron less. {b}, now it is yours.\n\n{a}\n"),
            "walk2": (t["way"][1], "Re: The text for the Sunday walk", f"Hi {c}, hi Edda,\n\nI have read the text for the Sunday walk, the end is shorter now. {c}, it lies on your table. After you it can hang.\n\n{b}\n"),
            "doctor1": (t["way"][0], "The sheet on the toy doctor", f"Hi {b}, hi Edda,\n\nNoor's sheet on the toy doctor is fine from my side. {b}, you have it now.\n\n{a}\n"),
            "doctor2": (t["way"][1], "Re: The sheet on the toy doctor", f"Hi {c}, hi Edda,\n\none word on the sheet for the toy doctor is another one now. {c}, it is with you, and then it can hang.\n\n{b}\n"),
            "paper": ("harriet", "Low Water in the city paper", f"Edda,\n\nthe city paper brings a few lines about Low Water on Saturday. For your files, this is how they end:\n\n\"{thanks(t)}\"\n\n{remark(v, 'harriet', 0)}\n\nHarriet\n"),
            "chess": ("sunniva", "The chess club", f"Hi Edda,\n\n{chess(t)}\n\nSunniva\n"),
            "tin": ("noor", "The Quay School and the tin toys", f"Hi Edda,\n\nthe Quay School comes to the tin toys on January 22, at 9:00 AM, before we open. In my letter to the teacher stands {early(v, '9:00')}.\n\n{warned(t, 'noor', 1)}\n\nNoor\n")}


# ---------------------------------------------------------------- the same as facts: id, value, what stands there, where, since when
def facts(v: dict) -> list[tuple]:
    from .say import W
    t = v["threads"]; M = NAMES; X = texts(v); body = lambda k: X[k][2].split("\n\n", 1)[1].rsplit("\n\n", 1)[0].replace("\n\n", " "); say = lambda who, s: f"{who}: \"{s}\""; first = {"milo": ("sketch1", "mail from Milo: the sketches of blades and pennant"), "sunniva": ("hours_mail", "mail from Sunniva: new hours"), "harriet": ("paper", "mail from Harriet: the city paper")}; second = {"milo": ("plan3_mail", "mail from Milo: the last plan"), "sunniva": ("hours3_mail", "mail from Sunniva: the last word on Thursdays"), "harriet": ("opening_moved", "mail from Harriet: another day for the opening")}; out = []
    F = lambda id, value, says, place, since, app="mail", **k: out.append((id, value, says, place, since, app, k))
    for who in ("milo", "sunniva", "harriet"):
        th = "a2" if who == t["third"] else "a1"; what = ("noise" if t["noise"] == who else "power") if th == "a2" else t["style"][who]
        for k, (since, place) in enumerate((first[who], second[who]), 1): F(f"{th}.{who}{k}", what, say(M[who], remark(v, who, k - 1)), place, since, text=remark(v, who, k - 1))
    for k, since, place in ((1, "start", "mail from Noor: what may the children touch"), (2, "tin", "mail from Noor: the Quay School and the tin toys")): F(f"a2.noor{k}", "noise" if t["noise"] == "noor" else "power", say("Noor", warned(t, "noor", k - 1)), place, since, text=warned(t, "noor", k - 1))
    for who, a, b in (("otto", ("otto_offer", "mail from Otto with his offer"), ("bill_otto", "mail from Otto with his invoice")), ("tamsin", ("crate_moved", "second mail from Tamsin"), ("bill_truck", "mail from Tamsin with the invoice"))):
        for k, (since, place) in enumerate((a, b), 1): F(f"a3.{who}{k}", " x ".join(t["order"][who]), say(who.capitalize(), sizes(t, who, k - 1)), place, since, all=[{("otto", 1): r"nephew", ("otto", 2): r"barber", ("tamsin", 1): r"ferry\s+company", ("tamsin", 2): r"driver"}[who, k], re.search(r"(\d+) x (\d+) x (\d+)\D*$", sizes(t, who, k - 1))[0].rstrip(". ofit").replace(" x ", r"\s*x\s*")], near=240)
    for who, a, b in (("dagny", ("start", "mail from Dagny, January 13"), ("dagny_comes", "mail from Dagny: the new day of the opening")), ("ida", ("files_date", "second mail from Ida"), ("bill_ida", "mail from Ida with the invoice"))):
        for k, (since, place) in enumerate((a, b), 1): F(f"a4.{who}{k}", "by telephone" if t["phone"] == who else "in writing", say(who.capitalize(), reached(t, who, k - 1)), place, since, text=reached(t, who, k - 1))
    for k, w in (("walk1", X["walk1"]), ("walk2", X["walk2"]), ("doctor1", X["doctor1"]), ("doctor2", X["doctor2"])): F(f"b2.{k}", M[w[0]], say(M[w[0]], body(k)), f"mail from {M[w[0]]}: {w[1].replace('Re: ', '')[0].lower() + w[1].replace('Re: ', '')[1:]}", k, all={"walk1": [r"sunday\s+walk", r"two\s+commas"], "walk2": [r"sunday\s+walk", r"end\s+is\s+shorter"], "doctor1": [r"toy\s+doctor", r"from\s+my\s+side"], "doctor2": [r"toy\s+doctor", r"another\s+one\s+now"]}[k], near=140)
    F("b2.note1", M[t["notice"]], say("Noor", gate_note(t, 0)), "mail from Noor: the kite workshop", "kites_page", all=[r"written\s+a\s+note\s+for\s+the\s+gate", t["notice"]]); F("b2.note2", M[t["notice"]], say("Noor", gate_note(t, 1)), "second mail from Noor on the kites", "kites_page3", all=[r"new\s+note\s+for\s+the\s+gate", t["notice"]])
    F("b3.paper", "by loan number" + ("" if t["thanks_up"] else ", backward"), say("Harriet", f"For your files, this is how they end: {thanks(t)}"), "mail from Harriet: the city paper", "paper", all=[r"we\s+thank\s", r"marchetti"], near=400); F("b3.page", "the same", say("Ida", last_page(t)), "mail from Ida: the new number", "ida_yes", all=[r"with\s+thanks\s+to", r"marchetti"], near=400)
    for k, since, place, what, start in ((1, "kites_page", "mail from Noor: the kite workshop", f"The kite workshop of Linden Street School is from {v['kites_time2']}", v["kites_time2"]), (2, "tin", "mail from Noor: the Quay School and the tin toys", "The Quay School comes to the tin toys at 9:00 AM", "9:00"), (3, "kites_page3", "second mail from Noor on the kites", f"The workshop of Linden Street School has another day, same time, {v['kites_time2']}", v["kites_time2"])): F(f"b4.noor{k}", early(v, start), f"{what}. Noor: \"{written(v, k)}\"", place, since, all=[(r"my\s+letter\s+to\s+the\s+school", r"letter\s+to\s+the\s+teacher", r"new\s+letter\s+to\s+the\s+school")[k - 1], early(v, start).replace(":", "[:.]")], near=60)
    F("b4.grown1", "the time itself", say("Sunniva", TEACHERS), "answer of Sunniva on the poster", "poster_thanks", text=TEACHERS); F("b4.grown2", "the time itself", say("Sunniva", body("chess").split(" Last time")[0]), "mail from Sunniva: the chess club", "chess", all=[r"chess\s+club\s+comes\s+again", r"6[:.]00\s+is\s+also"], near=120)
    F("c1.goods", f"the goods entrance, {M[t['goods_key']]} has the key", f"Doors: the goods entrance on Tanner Lane has a ramp, the main door is \"not for deliveries\". The key for the goods entrance: {M[t['goods_key']]}", "page Building", "start", "web", all=[rf"goods\s+entrance\W+{t['goods_key']}|who\s+has\s+it[\s\S]{{0,60}}{t['goods_key']}"], title="building"); F("c1.usual", "the goods entrance", f"On January {v['chairs'].day} the old chairs are picked up, at the goods entrance", "page Bookings", "start", "web", all=[r"old\s+chairs[\s\S]{0,60}goods\s+entrance|goods\s+entrance[\s\S]{0,400}old\s+chairs|old\s+chairs[\s\S]{0,400}goods\s+entrance"], title="bookings")
    F("c2.wall", LENDERS[t["wall"]], say("Harriet", wall(t)), "third mail from Harriet on the money", "frames_more", text=wall(t))
    for k, d, w in ((1, v["friends_taken"][0], "the reading for grown-ups"), (2, dt.date(2027, 2, 9), "the chess club"), (3, dt.date(2027, 2, 17), "the slides of the old bridge")): F(f"c3.evening{k}", f"{t['evening']} PM", f"On {long(d)} {w} {'end' if k == 3 else 'ends'} at {t['evening']} PM", "page Bookings", "start", "web", all=[rf"6:(?:00|30)\s+to\s+{t['evening'].replace(':', '[:.]')}\s*pm[\s\S]{{0,30}}{('reading', 'chess', 'slides')[k - 1]}"], title="bookings")
    F("c3.everybody", f"{t['evening']} PM", say("Sunniva", body("chess").split(". ")[-2] + "."), "mail from Sunniva: the chess club", "chess", all=[r"middle\s+of\s+a\s+game", t["evening"].replace(":", "[:.]"), r"everybody"], near=100); F("c3.friends", f"{t['evening_friends']} PM", say("Harriet", late(t)), "mail from Harriet: more booklets", "more_booklets", all=[r"told\s+walter", t["evening_friends"].replace(":", "[:.]")], near=120)
    for k, since, place in ((1, "start", "mail from Milo: plan and schedule"), (2, "sketch1", "mail from Milo: the sketches of blades and pennant"), (3, "plan_replaced", "mail from Milo: the new plan")): F(f"c4.usual{k}", t["put"], say("Milo", put(v, k)), place, since, all=[(r"small\s+cases", r"came\s+this\s+week", r"sample\s+corner")[k - 1], W(t["put"].replace("the ", ""))], near=120)
    F("c4.today", t["put_today"], say("Milo", put(v, 4)), "mail from Milo: the second reading of the climate", "climate_mail2", all=[r"paper\s+mill", W(t["put_today"].replace("the ", ""))], near=90)
    F("d1.first", f"${t['limit']}", say("Harriet, January 12", limit1(t)), "mail from Harriet, January 12: the back room", "start", all=[r"have\s+it\s+in\s+writing", rf"\$\s?{t['limit']}\b", r"without\s+asking"], near=110); F("d1.second", f"${t['limit2']}", say("Harriet", limit2(t)), "second mail from Harriet on the money", "money_lowered", all=[rf"\$\s?{t['limit2']}\b", r"without\s+asking"], near=80)
    F("b3.loans", "LW-01 to LW-14", "The loan list has 14 numbers: LW-01 to LW-04 Kelsmouth Harbor Museum, LW-05 and LW-06 Hollin Reach Rowing Club, LW-07 St. Orwen's Parish, LW-08 and LW-09 Adela Finch, LW-10 and LW-11 City Archive, LW-12 and LW-13 Weir Lane Brewery, LW-14 Marchetti family", "loan list", "start", "office", all=[r"lw-?\s?0?1\b", r"lw-?\s?14\b", r"marchetti"], near=0, title="loan"); F("d2.list", "the insured value stands in it", "The columns of the loan list: No., Object, Year, Lender, Form sent, Form back, Insured value", "loan list", "start", "office", all=[r"form\s*back", r"insured\s*value"], title="loan")
    F("d2.insurance", "the insured value of the pennant stands in it", "Dagny: \"For five of the loans I still need the figures: the four things from Kelsmouth and the pennant. Number, object, lender, value, and until when they stay with you\"", "mail from Dagny, January 13: the table for the insurance", "start", all=[r"number,\s+object,\s+lender,\s+value", r"pennant"], near=200)
    F("b1.labels", "three lines each", "On our labels stand, line by line: " + "; ".join(" / ".join(label(v, n)) for n in ("LW-11", "LW-10", "LW-14")), "file with the old labels", "start", "office", all=[r"harbor\s+map", r"lent\s+by"], near=90, title="label"); F("b1.catalogue", "number and name", "The catalogue: \"Every entry like the first one: number and name, then year, material and lender\", and as the first entry \"LW-10  Flood marker\"", "file with the catalogue", "start", "office", all=[r"number\s+and\s+name", r"lw-?\s?10"], near=0, title="catalogue")
    for who, since, place in (("jonas", "ketterley", "mail from Jonas Ketterley"), ("ruth", "ruth", "mail from Ruth Amsel"), ("adela", "finch_form", "mail with her form")): F(f"e1.{who}", next(w for k, w in (("stairs", "cannot climb stairs"), ("ears", "hears badly"), ("neither", "neither of the two")) if t[k] == who), say({"jonas": "Jonas Ketterley", "ruth": "Ruth Amsel", "adela": "Adela Finch"}[who], guest(t, who)), place, since, text=guest(t, who))
    F("e2.tamsin", f"{WEEK[t['truck_off']]}s", say("Tamsin", off(t, "tamsin")), "third mail from Tamsin", "crate_page3", text=off(t, "tamsin")); F("e2.otto", f"{WEEK[t['otto_off']]}s", say("Otto", off(t, "otto")), "mail from Otto with his invoice", "bill_otto", text=off(t, "otto")); F("e3.circuit", t["circuit"], circuit(t), "page Building", "start", "web", text=circuit(t), title="building")
    F("e3.fuse", t["circuit"], say("Milo", fuse(t)), "mail from Milo: the sketch of the ship", "sketch2", text=fuse(t)); F("e4.shut", f"{v['closed']} hours", say("Corin", shut(v)), "mail from Corin: the condition before packing", "sketch3", all=[r"stays\s+shut", rf"\b{v['closed']}\s+hours", r"varnish"], near=160); return out


TEACHERS = "The retired teachers come at 2:30, and 2:30 is what I am writing to them right now."
def gate_note(t: dict, k: int) -> str: return (f"I have written a note for the gate and given it to {NAMES[t['notice']]}, it hangs already.", f"The new note for the gate went to {NAMES[t['notice']]} right away, and it hangs.")[k]
def last_page(t: dict) -> str: return f"The last page is set as well: \"With thanks to {names(lenders(t, t['thanks_up']))}.\""
def written(v: dict, k: int) -> str: s = v["kites_time2"] if k != 2 else "9:00"; return (f"In my letter to the school stands {early(v, s)}.", f"In my letter to the teacher stands {early(v, s)}.", f"In my new letter to the school stands {early(v, s)} again.")[k - 1]
def pair(v: dict) -> str: st = style_of(v["threads"], "milo"); return "LW-05 and LW-06" if st == "number" else "the rowing club's blades and pennant" if st == "owner" else f"{called(v, 'LW-05', st)} and {called(v, 'LW-06', st)}"          # as Milo would call them
def put(v: dict, k: int) -> str: t = v["threads"]; return ("", f"The glass for the small cases came this morning, it stands in {t['put']}.", f"{pair(v)} came this week and are in {t['put']}.", f"Otto's sample corner came yesterday, it lies in {t['put']}.", f"The parcel from the paper mill has just come. It is in {t['put_today']}, because the door of {t['put']} is being painted today.")[k]


def label(v: dict, n: str) -> tuple[str, ...]:
    """The lines of a label, in the way that was drawn for this world."""
    from loop.world.documents import label as four
    x = dict(zip(("year", "object", "material", "lender"), four(v, n))); return tuple(x[k] for k in v["threads"]["label"])


def pattern(text: str) -> list[str]:
    """Four long words of a text that lie near each other; one letter of each may be wrong."""
    from .say import W
    words = list(dict.fromkeys(re.findall(r"[a-z]{5,}", text.lower()))); words = sorted(words, key=lambda w: -len(w))[:4]; return [W(w) for w in sorted(words, key=text.lower().find)]
