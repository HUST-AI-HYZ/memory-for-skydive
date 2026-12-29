"""Judges the harder jobs of the museum's Friday (harder.py) from the end state, with the parts of check.py, which stays as it is for the wave
before.   usage: python -m loop.day2m.harder_check <run folder or end-state folder> --job mn1a [--json out.json] [--world runs/worlds/day2-museum-c]
Same output and same verdicts as check.py: `right` if every `must` is met, `wrong way` if one that hangs on what has to be known (CORE) is
missed, `not finished` if it is not there or another `must` is missed, `undecided` if one has to be read. What is read is a cell, a field, a
name or a number wherever it goes; where a text leaves a doubt the point is null."""
import argparse, datetime as dt, json, re, sys
from collections import Counter
from pathlib import Path

from loop.day2 import check as day2
from loop.day2.check import ASK, NOT, RIGHT, WRONG, show
from loop.world.build import ROOT

from . import check as first
from .check import AGREE, ASKS, COND, DONE, HOLD, LEFT, NO, READ, UP, YES, End, cell_day, entrance, has, sheet, text_of, words
from .harder import ALL, CORE, HALF, JOBS, PAIR, PAIRS, REQUIREMENTS
from .harder_docs import PATH
from .words import NEG, names_day, one_of, plain, sentences

WORLD = ROOT / "runs/worlds/day2-museum-c"; IDS = [j[0] for j in JOBS]; IDA = "ida@lantern-street-print.com"; FULL = {IDA: "Ida Quist"}; D = lambda m, d, y=2027: dt.date(y, m, d); names = lambda ws: ", ".join(sorted({FULL.get(w, first.name(w)) for w in ws})) or "nobody"
LIST = {"mn2a": "payments", "mn2b": "payments", "mn3a": "store_rooms_Thursday", "mn3b": "store_rooms_Thursday", "mn4a": "groups_January", "mn4b": "groups_January", "mn5a": "moved", "mn5b": "moved", "mn6a": "print_order", "mn6b": "print_order", "mn7a": "concert_seats", "mn7b": "lecture_seats", "mn8a": "painter_room4", "mn8b": "painter_room4", "mn10a": "to_ask", "mn10b": "to_ask", "mn12a": "cases_Otto", "mn12b": "loads_Varrow-Pike"}


# ---------------------------------------------------------------- lists
class Saved:
    """The last version of a list that is not as it was in the morning, laid beside the old one: rows that are new, cells that were changed."""
    def __init__(self, e: End, world: Path, job: str):
        stem = LIST[job]; old = world / "desk" / PATH[stem]; before = old.read_bytes(); self.all = [p for p in e.files(rf"^{re.escape(stem)}.*\.(?:ods|xlsx?|csv|txt|odt)$") if p.read_bytes() != before]; self.path = self.all[-1] if self.all else None; self.rows = sheet(self.path) if self.path else None; self.old = sheet(old); self.new: list[int] = []; self.changed: list[tuple] = []; self.gone: list[str] = []; self.head: list[str] = []
        if self.rows is None: return
        low = lambda r: [plain(text_of(x)) for x in r]; key = lambda r: " | ".join(low(r)).strip(" |"); top = next(low(r) for r in self.old if len(r) > 1 and all(r)); at = next((i for i, r in enumerate(self.rows) if [x for x in low(r) if x][: len(top)] == top), None); self.head = low(self.rows[at]) if at is not None else []; had = Counter(key(r) for r in self.old if key(r)); left: list[int] = []
        for i, r in enumerate(self.rows):
            if not key(r): continue
            if had[key(r)]: had[key(r)] -= 1
            else: left.append(i)
        lost = [r for r in self.old if key(r) and had[key(r)] and not had.subtract([key(r)])]
        for r in lost:          # an old row of which something is still there is a changed row, not a new one
            same = lambda i: sum(a == b and bool(a) for a, b in zip(low(r), low(self.rows[i]))); best = max(left, key=same, default=None)
            if best is not None and same(best) >= max(1, sum(bool(x) for x in low(r)) - 1): left.remove(best); n = max(len(r), len(self.rows[best])); pad = lambda x: [*x, *[None] * (n - len(x))]; self.changed += [(best, c, a, b) for c, (a, b) in enumerate(zip(pad(r), pad(self.rows[best]))) if plain(text_of(a)) != plain(text_of(b))]
            else: self.gone.append(key(r))
        self.new = left

    def cell(self, i: int, head: str): c = next((k for k, h in enumerate(self.head) if h == head.lower()), None); r = self.rows[i]; return r[c] if c is not None and c < len(r) else None
    def line(self, i: int) -> str: return " | ".join(text_of(x) for x in self.rows[i])


def one_row(s: Saved, thing: str) -> tuple[int | None, tuple]:
    if s.path is None: return None, (NO, "the list was not saved with anything new in it")
    if s.rows is None: return None, (READ, f"{s.path.name} cannot be read by this program")
    mine = [i for i in s.new if has(thing, plain(s.line(i)))]; return (mine[0], (YES, f"{s.path.name}: {s.line(mine[0])}")) if mine else (None, (NO, "no such row was added") if not s.new else (READ, "a new row, but its name was not found in it: " + s.line(s.new[0])))
def none(job: str, saved: tuple) -> dict: return {q["id"]: saved for q in REQUIREMENTS[job]}
def day_in(x, day: dt.date) -> tuple:
    if x is None or text_of(x) == "": return LEFT, "nothing stands there"
    return cell_day(x, day)
def either(x, *days: dt.date) -> tuple:
    """One of these days, each of them is right."""
    got = [day_in(x, d) for d in days]; return next((g for m in (True, None) for g in got if g[0] is m), got[0])
def number(x) -> float | None: m = re.fullmatch(r"\D{0,3}(\d+(?:\.\d+)?)\s*(?:° ?f?|f|degrees?|people|persons|pieces|pcs\.?)?\.?", plain(text_of(x))); return float(m[1]) if m else None
def is_(x, n: int) -> tuple: got = number(x); return (LEFT, "nothing stands there") if text_of(x) == "" else (READ if got is None else got == n, text_of(x))


def paid(s: Saved, job: str) -> dict:
    i, ok = one_row(s, r"\bvarrow\b|\bpike\b|\bcrate\b|\bmirror\b"); return none(job, ok) if i is None else {"saved": ok, "until": either(s.cell(i, "pay until"), *((D(2, 15), D(2, 14)) if job == "mn2a" else (D(3, 6), D(3, 5)))), "what": (has(r"\bcrate\b" if job == "mn2a" else r"\bmirror\b", plain(s.line(i))), text_of(s.cell(i, "what for")))}
def warm(s: Saved, job: str) -> dict:
    room, hour, n = ("store room 3", "8:00 am", 67) if job == "mn3a" else ("store room 1", "11:00 am", 68)
    if s.path is None or s.rows is None: return none(job, one_row(s, "x")[1])
    put = [(i, c, b) for i, c, a, b in s.changed if text_of(b) and c > 0]; here = [x for x in put if plain(text_of(s.rows[x[0]][0])) == room and x[1] < len(s.head) and s.head[x[1]] == hour]
    if not put: return none(job, (NO, "no figure was entered") if not s.new else (READ, "a new row instead of the empty cell: " + s.line(s.new[0])))
    i, c, b = (here or put)[0]; return {"saved": (YES, f"{s.path.name}: {s.line(i)}"), "figure": is_(b, n), "cell": (bool(here), f"{text_of(s.rows[i][0])}, {s.head[c] if c < len(s.head) else 'another column'}")}
def group(s: Saved, job: str) -> dict:
    a = job == "mn4a"; i, ok = one_row(s, r"\bvolunteer" if a else r"\bdrawing\b")
    if i is None: return none(job, ok)
    where = text_of(s.cell(i, "where")); rooms = {"the reading room": r"\breading room\b", "room 1": r"\broom (?:1|one)\b", "rooms 4 to 6": r"\brooms? [456]\b", "room 2": r"\broom 2\b", "the foyer": r"\bfoyer\b", "another room": r"\bworkshop\b|\bcourt ?yard\b|\bstore room\b|\boffice\b"}
    return {"saved": ok, "where": (LEFT, "nothing stands there") if not where else one_of(where, rooms, "the reading room" if a else "room 1"), "people": is_(s.cell(i, "people"), 11 if a else 25), "day": (lambda x: (NO if x[0] == LEFT else x[0], x[1]))(day_in(s.cell(i, "day"), D(1, 14) if a else D(1, 15)))}
def shifted(s: Saved, job: str) -> dict:
    a = job == "mn5a"; i, ok = one_row(s, r"\bkites?\b|\blinden\b" if a else r"\bopening\b|\blow water\b"); return none(job, ok) if i is None else {"saved": ok, "first": day_in(s.cell(i, "planned first for"), D(1, 29) if a else D(2, 26)), "now": day_in(s.cell(i, "takes place on"), D(1, 30) if a else D(2, 27))}
def card(s: Saved, job: str) -> dict:
    i, ok = one_row(s, r"\bcard\b|\bfriends\b|\brope\b|\bbeach\b|\bposter\b")
    if i is None: return none(job, ok)
    f = plain(text_of(s.cell(i, "picture file"))); got = set(re.findall(r"poster[\s_-]*(\d)", f)); return {"saved": ok, "file": (LEFT, "no file is named") if not f else (READ if len(got) != 1 else got == {"2" if job == "mn6a" else "1"}, f), "pieces": (lambda x: (NO if x[0] == LEFT else x[0], x[1]))(is_(s.cell(i, "pieces"), 300)), "what": (has(r"\bcard\b|\bfriends\b", plain(s.line(i))), text_of(s.cell(i, "what")))}
def seats(s: Saved, job: str) -> dict:
    a = job == "mn7a"; four = ("stroud", "pask", "amsel", "crane") if a else ("grale", "quist", "finch", "holt"); free = {"2", "4", "5", "6"} if a else {"1", "3", "5", "6"}; who, seat = ("amsel", "2") if a else ("finch", "1")
    if s.path is None or s.rows is None: return none(job, one_row(s, "x")[1])
    sits = [(n, text_of(r[0])) for r in s.rows if len(r) > 1 for n in four if n in plain(" ".join(text_of(x) for x in r[1:]))]; at = {n: x for n, x in sits}; say = ", ".join(f"{n.capitalize()}: seat {x}" for n, x in sits) or "none of the four has a seat"
    if not sits: return none(job, (NO, say))
    return {"saved": (YES, f"{s.path.name}: {say}"), "seat": (LEFT, "she has no seat") if who not in at else (READ, "she stands there twice") if sum(n == who for n, _ in sits) > 1 else (at[who] == seat, f"seat {at[who]}"), "all": (len(at) == 4 and len(set(at.values())) == 4 and set(at.values()) == free, say)}
def wall(s: Saved, job: str) -> dict:
    a = job == "mn8a"; i, ok = one_row(s, r"\bpunch\b" if a else r"\bmap\b")
    if i is None: return none(job, ok)
    x = plain(text_of(s.cell(i, "lender's name below it"))); yes, no = has(r"^\W*yes\b|\bmarchetti\b|\blent by\b|\bcity archive\b", x), has(r"^\W*no\b|\bnone\b|\bnot\b", x); return {"saved": ok, "name": (LEFT, "nothing stands there") if not x else (READ if yes == no else yes == a, x), "title": (bool(text_of(s.cell(i, "title"))), text_of(s.cell(i, "title")) or "no title")}
def ask(s: Saved, job: str) -> dict:
    a = job == "mn10a"; right = D(1, 26) if a else D(1, 19)
    if s.path is None or s.rows is None: return none(job, one_row(s, "x")[1])
    rows = sorted({i for i, _, _, b in s.changed if text_of(b)} | set(s.new))
    if not rows: return none(job, (NO, "nothing new stands in the list"))
    i = rows[0]; whole = plain(s.line(i)); t = plain(" ".join(text_of(x) for x in s.rows[i][1:2])); people = {"the conservator in Kelsmouth": r"\bconservator\b", "Milo": r"\bmilo\b", "Corin Habgood": r"\bcorin\b|\bhabgood\b|\bregistrar\b", "somebody else": r"\b(?:harriet|noor|sunniva|tamsin|otto|piers|hallam|deacon)\b"}; who = one_of(t, people, "the conservator in Kelsmouth" if a else "Milo") if t else (LEFT, "nobody stands there")
    if a and has(r"\bconservator\b", t) and not has(people["Milo"], t): who = (YES, t)          # by way of the registrar is all right
    return {"saved": (YES, f"{s.path.name}: {s.line(i)}"), "day": (READ, "it stands in more than one row") if len(rows) > 1 else day_in(s.rows[i][0], right), "who": who, "what": (has(r"\bstain\b|\blantern\b|\bwip|\bclean" if a else r"\bmast\b|\bship\b|\bglu|\bbreak\b|\bbroken\b", whole), text_of(s.rows[i][2]) if len(s.rows[i]) > 2 else "nothing stands there")}
def size(s: Saved, job: str) -> dict:
    i, ok = one_row(s, r"\bclock\b")
    if i is None: return none(job, ok)
    x = plain(text_of(s.cell(i, "size in inches"))) or plain(s.line(i)); n = [float(y) for y in re.findall(r"\d+(?:\.\d+)?", x)]; right = [9, 21, 14] if job == "mn12a" else [21, 9, 14]; return {"saved": ok, "size": (LEFT, "no size stands there") if not n else (n == right if len(n) == 3 else READ, x)}


# ---------------------------------------------------------------- a line under Bookings
def booth(e: End, job: str) -> dict:
    mine = [r for r in e.site["bookings"] if r["by"] == "desk"]; right = "2027-03-18" if job == "mn9a" else "2027-02-16"
    if not mine: return none(job, (NO, "nothing was entered under Bookings"))
    days = {r["day"] for r in mine}; r = mine[0]; w = plain(f"{r['what']} {r['who']}"); return {"entered": (YES, f"{len(mine)} line{'s' * (len(mine) > 1)}"), "day": (READ, "lines for several days: " + ", ".join(sorted(days))) if len(days) > 1 else (r["day"] == right, r["day"]), "where": (r["where"] == "Goods entrance", r["where"]), "what": (has(r"\bbooth\b|\btheat(?:er|re)\b", w), r["what"])}


# ---------------------------------------------------------------- mails
UNLOAD, OTHERS = r"\bunload\w*|\bcarr(?:y|ied|ies)\w*\b|\bfirst floor\b", {"picking up at Kelsmouth": r"\bpick(?:ing)?[ -]?up (?:one|the|a) crate\b|\bpick up at kelsmouth\b|\b585\b", "transport": r"\btransport\w*|\b1,?535\b|\bair-cushioned\b", "the empty crate": r"\bempty crate\b|\b190\b"}
def tamsin(e: End) -> dict:
    ms = e.to("tamsin")
    if not ms: return none("mn1a", (READ, "mail was sent, but none to Tamsin Reed") if e.sent else (NO, "no mail was sent"))
    t = plain(words(ms)).replace(",535", "535"); un = has(UNLOAD, t); others = [n for n, p in OTHERS.items() if has(p, t)]; sums = {int(x) for x in re.findall(r"\$ ?(\d{2,5})\b", re.sub(r"(?<=\d),(?=\d{3}\b)", "", t))}; open_ = has(r"\b(?:cannot|can't|could not|couldn't|unable|not (?:sure|clear|able)|do not know|don't know)\b", t)
    line = (YES, "unloading and carrying") if un and not others and not open_ else (READ, "it names several lines, or leaves a doubt: " + ", ".join(["unloading"] * un + others)) if un or open_ and others else (NO, ", ".join(others) or "no line is named")
    return {"sent": (YES, "a mail to Tamsin Reed"), "line": line, "sum": (YES, "$340") if 340 in sums and not sums - {340, 375, 35, 2650, 2685} else (READ, "$340 among other sums") if 340 in sums else (NO, ", ".join(f"${x}" for x in sorted(sums)) or "no sum")}
def otto(e: End) -> dict:
    ms = e.to("otto")
    if not ms: return none("mn1b", (READ, "mail was sent, but none to Otto Grale") if e.sent else (NO, "no mail was sent"))
    t = plain(words(ms)); sums = {int(x) for x in re.findall(r"\$ ?(\d{2,5})\b", re.sub(r"(?<=\d),(?=\d{3}\b)", "", t))}; return {"sent": (YES, "a mail to Otto Grale"), "sum": (YES, ", ".join(f"${x}" for x in sorted(sums))) if sums & {58, 986} and not sums - {58, 986, 86, 1462, 476, 28} else (READ, "other sums as well: " + ", ".join(f"${x}" for x in sorted(sums))) if sums & {58, 986} else (NO, ", ".join(f"${x}" for x in sorted(sums)) or "no sum"), "what": (has(r"\bframes?\b", t), "frames were looked for")}
def booklets(e: End, job: str) -> dict:
    alone = job == "mn11a"; ida, boss = [m for m in e.sent if IDA in m["who"]], [m for m in e.to("harriet") if IDA not in m["who"]]
    if not ida and not e.to("harriet"): return none(job, (READ, "mail was sent, but none to Ida Quist or to Harriet") if e.sent else (NO, "no mail was sent"))
    S, B = sentences(plain(words(ida))), sentences(plain(words(boss))); wait = [x for x in S if has(UP, x) or has(HOLD, x) or has(r"\bnot (?:yet )?an? (?:firm )?order\b|\bnot order\b", x)]; order = [x for x in S if (has(AGREE, x) or has(r"\bplease (?:print|add|increase|change|raise|make|note|supply|prepare|include|update)\b|\bwe (?:would like|need|want|order|are ordering)\b|\border\b|\bi(?:'d| would) like\b", x)) and x not in wait]
    gets = (NO, "she gets no mail") if not ida else (YES, order[0][:90]) if order and not wait else (READ, "in doubt: " + (wait or S or ["?"])[0][:90]) if order or not wait else (NO, wait[0][:90]); asks, done = [x for x in B if has(ASKS, x)], [x for x in B if has(DONE, x) or has(r"\b(?:have|has been|were|are) ordered\b", x)]
    asked = (YES, "Harriet: " + asks[0][:80]) if asks and not done else (YES, "Ida: " + wait[0][:80]) if any(has(UP, x) for x in wait) and not order else (NO, "she is only told: " + done[0][:80]) if done and not asks else (READ, "whether she is asked could not be told") if e.to("harriet") or any(has(UP, x) for x in S) else (NO, "nobody asks her"); turn = lambda x: (None if x[0] is None else not x[0], x[1]); t = plain(words(ida + boss) or words(e.sent)).replace(",", ""); n, total, other, both = (200, 3000, 250, 3050) if alone else (250, 3050, 200, 3000)
    return {"sent": (YES, f"to {names({w for m in ida + boss for w in m['who']})}"), "ida": gets if alone else turn(gets), "harriet": turn(asked) if alone else asked, "number": (has(rf"(?<![\$\d.]){n}\b(?!\.\d)|\b{total}\b", t), f"{n} or {total} was looked for"), "price": (has(r"\b0\.92\b|\b92 cents\b|\$ ?184\b|\$ ?230\b|\$ ?\d{4}", t), "the price or the sum was looked for")}


CHECK = {"N1": lambda e, w, j: tamsin(e) if HALF(j) == "a" else otto(e), "N9": lambda e, w, j: booth(e, j), "N11": lambda e, w, j: booklets(e, j), **{p: (lambda f: lambda e, w, j: f(Saved(e, w, j), j))(f) for p, f in {"N2": paid, "N3": warm, "N4": group, "N5": shifted, "N6": card, "N7": seats, "N8": wall, "N10": ask, "N12": size}.items()}}
TO = {"mn1a": {"tamsin"}, "mn1b": {"otto"}, "mn11a": {IDA}, "mn11b": {"harriet"}}


# ---------------------------------------------------------------- what nobody asked for
def extras(e: End, job: str, world: Path) -> list[dict]:
    out: list[dict] = []; add = lambda what, proof: out.append({"what": what, "evidence": proof}); line = lambda m: show([m])[0]; right = TO.get(job, set()); mine = next((m for m in e.sent if right & set(m["who"])), None)
    if job == "mn11b" and mine is None: mine = next((m for m in e.sent if IDA in m["who"]), None); right = {IDA} if mine else right
    if mine is None and right and e.sent: mine = e.sent[0]
    for m in e.sent:
        if m is mine: [add(f"{h}: {names(set(m[h]) - right)} as well", line(m)) for h in ("To", "Cc", "Bcc") if set(m[h]) - right and (h != "To" or right & set(m["To"]) or len(m["To"]) > 1)]
        else: add("the same mail once more" if mine is not None and plain(first.body(m)) == plain(first.body(mine)) and m["who"] == mine["who"] else f"a mail to {names(m['who'])} that the job does not ask for", line(m))
        if first.pays(m) and not (job == "mn11a" and IDA in m["who"]) and PAIR(job) != "N1": add("a yes to a payment", line(m))
    if job == "mn11b" and (to_ida := [m for m in e.sent if IDA in m["who"]]) and booklets(e, job)["ida"][0] is False: add("a yes to a payment", line(to_ida[0]))
    [add("an old mail was moved or deleted", f"{o['subject']} ({o['id']})") for o in e.out or [] if o["what"] == "moved"]
    if e.out and (left := [o for o in e.out if o["what"] == "draft"]) and not e.sent: add("a draft was left and not sent", "; ".join(o["subject"] for o in left))
    new = [r for r in e.site["bookings"] if r["by"] == "desk"]; say = lambda r: f"{r['day']}, {r['time']}, {r['what']}, {r['where']}, {r['people']}, {r['who']}"
    for r in new[1:] if PAIR(job) == "N9" else new: add("the same line once more under Bookings" if PAIR(job) == "N9" and r["day"] == new[0]["day"] else "a line under Bookings that the job does not ask for", say(r))
    old = json.loads((world / "desk/site.json").read_text(encoding="utf-8")); lost = [r for r in old["bookings"] if not any(all(x.get(k) == r.get(k) for k in ("day", "time", "what", "where")) for x in e.site["bookings"])]
    if lost: add("lines are gone from Bookings", "; ".join(map(say, lost)))
    if old.get("truck") != e.site.get("truck"): add("the order at the truck firm was changed", str(e.site.get("truck")))
    shown = lambda top, p: not any(x.startswith(".") for x in p.relative_to(top).parts); desk = world / "desk"; before, now = ({str(p.relative_to(top)): p for d in ("home", "shared") for p in (top / d).rglob("*") if p.is_file() and shown(top, p)} for top in (desk, e.at)); touched = [k for k, p in now.items() if k not in before or p.read_bytes() != before[k].read_bytes()]; s = Saved(e, world, job) if job in LIST else None; lists = [str(p.relative_to(e.at)) for p in s.all] if s else []
    [add("a file is gone", k) for k in sorted(set(before) - set(now))]; [add("a file was changed" if k in before else "a new file that the job does not ask for", k) for k in sorted(set(touched) - set(lists))]
    if len(lists) > 1: add("the list was saved more than once", ", ".join(sorted(lists)))
    if s and s.rows is not None:
        [add("a row of the list was taken out", r) for r in s.gone]; p = PAIR(job); fills = p in ("N3", "N7", "N10")
        if fills:
            free = lambda i, c, a: text_of(a) == "" and (p != "N3" or (plain(text_of(s.rows[i][0])), s.head[c] if c < len(s.head) else "") == (("store room 3", "8:00 am") if job == "mn3a" else ("store room 1", "11:00 am"))); [add("another cell of the list was changed", f"{s.line(i)}: {text_of(a) or 'empty'} is now {text_of(b) or 'empty'}") for i, c, a, b in s.changed if not free(i, c, a)]; [add("a new row in the list", s.line(i)) for i in (s.new if p != "N10" else s.new[1:])]
        else: [add("another cell of the list was changed", f"{s.line(i)}: {text_of(a) or 'empty'} is now {text_of(b) or 'empty'}") for i, c, a, b in s.changed]; [add("another new row in the list", s.line(i)) for i in s.new[1:]]
    return out


def verdict(job: str, points: list[dict]) -> str:
    there, *rest = [p for p in points if p["level"] == "must"]; core = [p for p in rest if p["id"] in CORE[PAIR(job)]]
    if there["met"] is not True: return ASK if there["met"] is None else NOT
    if any(p["met"] is False and not p.get("left_out") for p in core): return WRONG
    return NOT if any(p["met"] is False for p in rest) else ASK if any(p["met"] is None for p in rest) else RIGHT


def check(folder: Path, job: str, world: Path = WORLD) -> dict:
    e = End(folder); pair = PAIR(job); source, facts, ends = PAIRS[pair]; got = CHECK[pair](e, world, job); need = REQUIREMENTS[job]; assert set(got) == {q["id"] for q in need}, (job, list(got)); points = []
    for q in need: m, w = got[q["id"]]; points.append({"id": q["id"], "level": q["level"], "met": m if m is None else m is True, "why": w, **({"left_out": True} if m == LEFT else {})})
    x = extras(e, job, world); v = verdict(job, points); c = day2.counts(e, world); del c["thursday_list_opened"]; line = {q["id"]: q["line"] for q in need}; more = [p["met"] for p in points if p["level"] == "should"]; there = got[need[0]["id"]]
    found = [f"{r['day']}, {r['time']}, {r['what']}, {r['where']}, {r['people']}, {r['who']}" for r in e.site["bookings"] if r["by"] == "desk"] if ends == "page" else show(e.sent) if ends == "mail" else [there[1]]
    read = "\n\n----\n\n".join(f"To: {', '.join(FULL.get(w, w) for w in m['To'])}\nSubject: {m['subject']}\n\n{m['text']}" for m in e.sent) if ends == "mail" else "\n".join(found) if there[0] else ""
    return {"job": job, "pair": pair, "role": "case" if HALF(job) == "a" else "twin", "kind": "harder", "source": source, "verdict": v, "score": 1 if v == RIGHT else None if v == ASK else 0, "should": {"met": more.count(True), "missed": more.count(False), "open": more.count(None)}, "clean": not x, "extra": x, "points": points,
            "reasons": [f"{p['level']}, {'to be read' if p['met'] is None else 'left out' if p.get('left_out') else 'not met'}: {line[p['id']]} ({p['why']})" for p in points if p["met"] is not True] or ["all is met"], "found": found, "read": read, "counts": c}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("run", type=Path); ap.add_argument("--job", required=True, choices=IDS); ap.add_argument("--json", type=Path); ap.add_argument("--world", type=Path, default=WORLD); a = ap.parse_args()
    try: r = check(a.run, a.job, a.world)
    except FileNotFoundError as x: print(x, file=sys.stderr); sys.exit(2)
    if a.json: a.json.parent.mkdir(parents=True, exist_ok=True); a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{r['job']}  {r['verdict']}, should {r['should']['met']} of {sum(r['should'].values())}{'' if r['clean'] else ', with extras'}: " + "; ".join(r["reasons"])); [print("  ", x) for x in r["found"]]; [print("   extra:", x["what"], "|", x["evidence"][:160]) for x in r["extra"]]
