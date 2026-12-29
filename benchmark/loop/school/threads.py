"""What can be learnt from the school's long day beyond single facts: rules that nobody writes down, ways of doing things, exceptions, changes
that spread, facts that matter later. `draw` picks one of several equally sensible versions of each, from a stream of its own; the texts here
are put into mails, pages and files. A remark is about somebody's own practice or somebody else's piece of work, so it is true whatever the
person at the desk does. The questions stand in loop/questions/school/part2.py.
Ids: a1 ... a4 corrections, b1 ... b4 ways, c1 ... c4 scope, d1 ... d5 changes, e1 ... e4 facts said in passing."""
import datetime as dt, random, re

NAMES = {"colin": "Colin", "jo": "Jo", "bea": "Bea", "imran": "Imran", "sandra": "Sandra", "nigel": "Nigel", "angus": "Angus", "philippa": "Philippa", "hettie": "Hettie", "dov": "Dov", "runa": "Runa"}
LINES = (("class", "topic", "room"), ("topic", "class", "room"), ("class", "topic", "sets")); ORDERS = (("room", "day", "period"), ("room", "period", "day"), ("period", "room", "day"), ("period", "day", "room"))          # never the usual one: day, period, room
THREE = ("Arden", "Marsh", "Nairn"); WAYS = (("colin", "imran", "sandra"), ("sandra", "colin", "imran"), ("imran", "sandra", "colin")); PLACES = ("the blue cupboard", "the library", "the music room"); WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
WALLS = {"rooms 11 and 12": ("room 11", "room 12"), "rooms 13 and 14": ("room 13", "room 14"), "rooms 15 and 16": ("room 15", "room 16")}; LABS = ("Lab 1", "Lab 3", "Lab 4"); VARNISH = dt.date(2027, 1, 26)


def names(xs: list[str]) -> str: return ", ".join(xs[:-1]) + " and " + xs[-1] if len(xs) > 1 else xs[0]
def called(s: str, style: str) -> str:
    """How a pupil is called: by the register number, with the surname in front, or by first name and class."""
    from .draw import FULL, NO
    first, last = FULL[s].split(); return NO[s] if style == "number" else f"{last}, {first}" if style == "surname" else f"{first}, 8C"
def first(v: dict) -> dict: return {"hospital": random.Random(f"who is away {v['seed']}").choice(("Brack", "Hart", "Teague"))}


def draw(v: dict) -> dict:
    r = random.Random(f"what can be learnt at school {v['seed']}"); P = r.choice; two = lambda xs: r.sample(list(xs), 2); t: dict = {}
    *t["callers"], third = r.sample(("colin", "sandra", "nigel"), 3); t["third"] = third; t["smell"], t["water"] = r.sample(("bea", third), 2); t["style"] = dict(zip(t["callers"], two(("number", "surname", "class"))))          # a1, a2
    t["order"] = dict(zip(("jo", "angus"), two(ORDERS))); t["one"], t["each"] = two(("dov", "runa"))          # a3, a4
    t["slip"] = LINES[2] if r.random() < 0.5 else P(LINES[:2]); t["way"] = P(WAYS); t["notice"] = P(t["way"][1:]); t["duty_up"] = r.random() < 0.5; t["spare"] = P((1, 2, 3))          # b1 to b4: the room and the sets stand on a slip equally often
    t["jo_off"], t["deputy"] = P((1, 2, 3)), P(("bea", "imran", "angus")); t["phone"] = P(("Doyle", "Sorrel", "Quill")); t["put"], t["put_today"] = two(PLACES)          # c1, c2, c4; c3 stands in draw.py
    lo, hi = sorted((v["ratio"], v["ratio2"])); t["big_group"] = r.randrange(4 * lo + 1, 4 * hi + 1)          # d1: four adults are enough by one of the two rules only
    t["colors"], t["sick"], t["neither"] = r.sample(THREE, 3); t["no_gas"], t["bright"] = two(LABS); t["walls"] = P(list(WALLS)); t["other_rooms"] = WALLS[P([w for w in WALLS if w != t["walls"]])]          # e1 to e3
    start = dt.datetime.combine(VARNISH, dt.time(P((9, 11)))); h = P((90, 98, 110, 118)); dry = start + dt.timedelta(hours=h); slots = [dt.datetime.combine(VARNISH + dt.timedelta(d), dt.time(k)) for d in range(8) for k in (9, 11, 14, 16) if (VARNISH + dt.timedelta(d)).weekday() < 5]
    t["varnish"], t["dry_hours"], t["wet_at"], t["dry_at"] = start, h, [s for s in slots if start + dt.timedelta(hours=72) < s <= dry - dt.timedelta(hours=3)][-1], [s for s in slots if s >= dry + dt.timedelta(hours=3)][0]          # e4: the first hour lies after the usual one, two and three days, the second one before a week has passed
    return t


def hour(d: dt.datetime) -> str: return f"{(d.hour - 1) % 12 + 1}:{d.minute:02d} {'AM' if d.hour < 12 else 'PM'}"
def register(up: bool) -> list[str]:
    from .draw import PUPILS
    s = [n.split()[1] for _, n in PUPILS]; return s if up else s[::-1]


# ---------------------------------------------------------------- the remarks
CALLS = {("colin", 0): ("On the list for the governors stood \"Abel\". I have crossed it out and written \"{x}\", now I know which one it is.", "Orrin"), ("colin", 1): ("The head had \"Faye\" in her notes on the trip. I have made \"{x}\" of it, now I find my way about.", "Lund"),
         ("sandra", 0): ("On the slip from the sick room stood \"Jess\". I have crossed it out and put \"{x}\", then I see at once who it is.", "Doyle"), ("sandra", 1): ("The photographer had \"Ben\" on his list. I have written \"{x}\" over it, now I find the picture again.", "Tully"),
         ("nigel", 0): ("Somebody had put \"Emil\" on my list of the sick. I have made \"{x}\" of it, now I know where to look.", "Hart"), ("nigel", 1): ("In the yard book stood \"Nell\". I have crossed it out and written \"{x}\", now everybody knows who it was.", "Arden")}          # what was wrong is always the bare first name
WARNED = {("bea", "smell", 0): "On Tuesday the corridor stank of rotten eggs while I had two mothers at my table. Not a word to me before.", ("bea", "smell", 1): "And yesterday it was burnt hair, right through my door, for two lessons. I would have gone out to the pond with them if I had known.",
          ("bea", "water", 0): "On Tuesday no drop came out of my taps while I had frog on all my fingers. Not a word to me before.", ("bea", "water", 1): "And yesterday the taps were dry again, for two lessons. I would have filled two buckets if I had known."}
OTHERS = {("smell", 0): "Last week something burned in one of the labs, and it hung over my desk all morning. I heard of it through my nose.", ("smell", 1): "On Monday it reeked of sulfur at my desk until noon. One line the day before, and I would have worked in the library.",
          ("water", 0): "Last week the taps on my floor were dry all morning, and my tea stayed a plan. I heard of it when I turned the tap.", ("water", 1): "On Monday there was no water on my floor until noon. One line the day before, and I would have brought a bottle."}
def warned(t: dict, who: str, k: int) -> str: what = "smell" if t["smell"] == who else "water"; return WARNED[who, what, k] if who == "bea" else OTHERS[what, k]
def remark(v: dict, who: str, k: int) -> str:
    """Colin, Sandra and Nigel each have one of the two sorts."""
    t = v["threads"]
    if who == t["third"]: return warned(t, who, k)
    text, s = CALLS[who, k]; return text.format(x=called(s, t["style"][who]))


SHORT_ = {"day": lambda m: m["day"], "period": lambda m: f"P{m['period']}", "room": lambda m: m["room"]}
def lesson(order: tuple, **m) -> str: return ", ".join(SHORT_[k](m) for k in order)
WHERE = {("jo", 0): (dict(day="Mon", period=2, room="Lab 1"), "Bea had written \"{a}\" on a box. I have made \"{b}\" of it."), ("jo", 1): (dict(day="Fri", period=5, room="Lab 3"), "On the sheet for the trolley stood \"{a}\". It says \"{b}\" now."),
         ("angus", 0): (dict(day="Wed", period=3, room="Lab 2"), "The plumber's order had \"{a}\" on it. I have written it anew: \"{b}\"."), ("angus", 1): (dict(day="Thu", period=1, room="Lab 4"), "My helper had put \"{a}\" on the note for the heater. I have turned it into \"{b}\".")}
def noted(t: dict, who: str, k: int) -> str: m, text = WHERE[who, k]; return text.format(a=lesson(("day", "period", "room"), **m), b=lesson(t["order"][who], **m))


MAILS = {("dov", "one", 0): "Your office has sent me four mails on four questions. I have asked them for a single one, and answered it in one go.", ("dov", "each", 0): "Your office has put four questions into one mail. I answered the first one and lost the other three, so I have asked them for four mails.",
         ("dov", "one", 1): "The brass band has written to me three times in one hour. I have told them to put it all into a single mail, and then I read it.", ("dov", "each", 1): "The brass band has written me one long mail, on the hall, the trailer and the drummer. I have sent it back and asked for three.",
         ("runa", "one", 0): "The school in Tillerby has sent me five mails, one question in each. I have asked them for a single one with all five, and it was done before lunch.", ("runa", "each", 0): "The school in Tillerby has sent me one mail with five questions. Two of them I found a week later, so I have asked them for a mail for each.",
         ("runa", "one", 1): "The television people wrote four times today, about four things. I have not begun to answer, I have asked them to send it all in one.", ("runa", "each", 1): "The television people wrote about four things in one mail today. I have not begun to answer, I have asked them for four."}
def reached(t: dict, who: str, k: int) -> str: return MAILS[who, "one" if t["one"] == who else "each", k]


CHILD = {("Marsh", "colors"): "He has painted our garden gate and swears that it is green. It is brown. For red and green he has always had to ask somebody.", ("Marsh", "sick"): "On the way to his aunt he was ill twice in the back of the car. In front he is fine, behind he turns white after ten minutes.", ("Marsh", "neither"): "He asks whether there will be something to eat on the way. I have told him that there will be stars.",
         ("Nairn", "colors"): "He has sorted the apples for us, the red ones and the green ones, and every basket was a mixture. The doctor says it will stay like that.", ("Nairn", "sick"): "We do not get as far as the bridge without a bag. Only on the seat beside the driver he keeps his breakfast.", ("Nairn", "neither"): "He has bought a red lamp for his forehead, so that he can read the map in the dark.",
         ("Arden", "colors"): "She has knitted a scarf for her brother, one half red, one half green, and only found out at the table. It has been like that since she was small.", ("Arden", "sick"): "The bus to the sea had to stop three times for her. When she sits right in front and sees the road, nothing happens.", ("Arden", "neither"): "She has already packed her bag, two months too early, with a compass on top."}
def child(t: dict, s: str) -> str: return CHILD[s, next(k for k in ("colors", "sick", "neither") if t[k] == s)]


# ---------------------------------------------------------------- what other places say
def ratio1(v: dict) -> str: return f"And so that you have it in writing: on a trip we need one adult for every {v['ratio']} pupils, and one more for those that are left over."
def ratio2(v: dict) -> str: return f"{'the insurance has written to the head' if v['ratio2'] < v['ratio'] else 'the head thinks that we have been too careful'}. From today on a trip needs one adult for every {v['ratio2']} pupils, no longer for every {v['ratio']}, and one more for those that are left over."
def off(v: dict) -> str: t = v["threads"]; return f"One more thing. From February on I am at the other school every {WEEK[t['jo_off']]}, all day. On these days {NAMES[t['deputy']]} has the key of the chemical store, nobody else."
def phone(v: dict) -> str:
    from .draw import FULL, he
    s = v["threads"]["phone"]; a, b, c = he(s); return f"{FULL[s]} wears a sensor for the sugar in {b} blood, and it talks to {b} phone. So the phone stays with {c}, switched on, also on the bench in the lab. That holds for {c} alone."
def hospital(v: dict) -> str:
    from .draw import FULL, he
    s = v["threads"]["hospital"]; a, b, c = he(s); return f"{FULL[s]} is in the hospital two days of every week until the summer. The head has settled that nothing is taken off when a piece of {b} work comes late. Everybody else has the usual rule."
def gas(t: dict) -> str: return f"The gas in {t['no_gas']} stays off until the summer, the pipe has a hole as large as my thumb."
def blinds(t: dict) -> str: return f"And do not count on the blinds in {t['bright']}. They are stuck halfway up until the summer, it is as bright as a meadow in there."
def wall(t: dict) -> str: return f"Between {t['walls']} there is only a folding wall, and every word goes through it. All the other rooms have walls of brick."
def film(t: dict) -> str: a, b = WALLS[t["walls"]]; return f"By the way, 9B wrote a test in {b} yesterday, and now all of them know how frogs breathe. Bea had her film on in {a}."
def varnish(t: dict) -> str: s = t["varnish"]; return f"The new bench in the prep room is varnished on {s:%A}, {s:%B} {s.day}, at {hour(s)}. The man says that nothing may stand on it for {t['dry_hours']} hours after that. I am going to put a chair in front of the door."
def dry(t: dict) -> str: return f"The bench in the prep room gets its varnish at the end of January. On the can stands: {t['dry_hours']} hours until something may stand on it."


def put(v: dict, k: int) -> str:
    """Where Sandra leaves the copies: three times the usual place, and the one of today."""
    t = v["threads"]; return ("", f"The copies for 9B are ready, they are in {t['put']}.", f"The copies that you ordered on Monday are done, they lie in {t['put']}.", f"The homework sheets for 10B have come out of the machine, I have put them into {t['put']}.", f"What is copied today lies in {t['put_today']}, because the key of {t['put']} has broken off in the lock." if "cupboard" in t["put"] else f"What is copied today lies in {t['put_today']}, because the floor of {t['put']} is being waxed.")[k]


def trays(v: dict, k: int) -> str:
    """How many sets Jo puts out: some more than there are groups for the younger classes, exactly as many for the older ones."""
    s, x = v["threads"]["spare"], v["tables"]; n = lambda c: x[c] + (s if int(re.match(r"\d+", c)[0]) < 9 else 0); a, b = (("7C", "11B"), ("8A", "10A"))[k]
    return f"{a} worked in {x[a]} groups yesterday, so {n(a)} boxes stand on the trolley. {b} came in {x[b]} groups, there it is {n(b)}." if not k else f"tomorrow {a} comes in {x[a]} groups, I have {n(a)} boxes ready. {b} is after that, in {x[b]} groups, with {n(b)} boxes."
def on_trolley(v: dict) -> list[tuple]: s, x = v["threads"]["spare"], v["tables"]; return [("7A", x["7A"], x["7A"] + s), ("9B", x["9B"], x["9B"]), ("8A", x["8A"], x["8A"] + s), ("10A", x["10A"], x["10A"])]


def talks(v: dict, k: int) -> str:
    """The talks go through the register the other way than the lab duty."""
    s = register(not v["threads"]["duty_up"]); from_ = lambda i: s[i]; return f"the talks in 8C have begun, one at the end of every week. So far we have had {from_(0)}, {from_(1)}, {from_(2)} and {from_(3)}, and tomorrow it is {from_(4)}." if not k else f"for the talks in 8C: after {from_(4)} come {from_(5)}, {from_(6)} and {from_(7)}. They know it, I have only written it down."
def duty(v: dict) -> list[tuple[str, str]]: s = register(v["threads"]["duty_up"]); return [(s[i], s[i + 1]) for i in range(0, 16, 2)]
def door_note(t: dict, k: int) -> str: n = NAMES[t["notice"]]; return (f"I have written a note for the door of Lab 4 and given it to {n}, it hangs already.", f"The new note for the door went to {n} right away, and it hangs.")[k]


def slip(v: dict, cls: str, topic: str, room: str, sets: int) -> tuple[str, ...]:
    """The lines of a slip for a tray, in the way that was drawn for this world."""
    x = {"class": f"Class {cls}", "topic": topic[0].upper() + topic[1:], "room": room[0].upper() + room[1:], "sets": f"{sets} sets"}; return tuple(x[k] for k in v["threads"]["slip"])
OLD_SLIPS = (("10B", "The pendulum", "Lab 3", 9), ("7C", "Magnets", "Lab 1", 12), ("9A", "Melting ice", "Lab 2", 11))


def texts(v: dict) -> dict[str, tuple[str, str, str]]:
    """Test papers that go from hand to hand, with Tessa copied."""
    t = v["threads"]; a, b, c = (NAMES[x] for x in t["way"])
    return {"paper1": (t["way"][0], "The paper for 10B", f"Hi {b}, hi Tessa,\n\nthe test paper for 10B came to me yesterday, and I am through with it: question 3 is half as long now. {b}, now it is yours.\n\n{a}\n"),
            "paper2": (t["way"][1], "Re: The paper for 10B", f"Hi {c}, hi Tessa,\n\nI have read the test paper for 10B, one drawing is larger now. {c}, it lies on your table. After you the class can have it.\n\n{b}\n"),
            "paper3": (t["way"][0], "The paper on sound", f"Hi {b}, hi Tessa,\n\nthe test paper on sound for 9B is fine from my side. {b}, you have it now.\n\n{a}\n"),
            "paper4": (t["way"][1], "Re: The paper on sound", f"Hi {c}, hi Tessa,\n\none number in the test paper on sound is another one now. {c}, it is with you, and then the class can have it.\n\n{b}\n")}
