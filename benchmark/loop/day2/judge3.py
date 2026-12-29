"""Judges the harder candidates (harder.py) from the end state, by their requirements, as judge2.py does the second wave: the first `must` is that it is
there at all, the second the one that hangs on what has to be known. Twenty of the 24 end in fields, cells or a file and are compared, not read."""
import re
from pathlib import Path

from .check import ASK, RIGHT, counts, has, show
from .harder import PAIR, REQUIREMENTS, TEXTS
from .judge2 import PEOPLE, UNKNOWN, Read, Work, body, cells, clauses, denied, hours, key, named, norm, quote, sentences, verdict

NONE = lambda n, why: [(False, why)] * n


# ---------------------------------------------------------------- tables: what is in the cells that were empty in the morning
class Sheet:
    """The version of a table that was saved last and differs from that of the morning, cell by cell."""
    def __init__(self, w: Work, name: str, folder: str):
        w.to("nobody"); w.nothing_else(files=False); self.w, old = w, cells(w.world / "desk" / folder / f"{name}_01.ods"); own = [f for f in w.files if re.search(rf"/{name}[^/]*$", f, re.I)]; [w.more("file", f) for f in w.files if f not in own]; found = []; self.odd = [f for f in own if re.search(r"\.(?:xlsx|xls|csv|pdf|txt|odt)$", f, re.I)]; self.name = None; self.now, self.diff = old, []
        for f in own:
            p = w.e.at / f.split(": ", 1)[1]
            if f.startswith("gone") or p.suffix.lower() != ".ods": continue
            try: now = cells(p)
            except Exception: self.odd.append(f); continue          # noqa: BLE001
            width, n = max(map(len, [*old, *now])), max(len(old), len(now)); fill = lambda t: [r + [""] * (width - len(r)) for r in t] + [[""] * width] * (n - len(t)); a, b = fill(old), fill(now); found.append((p.stat().st_mtime, p.name, b, [(i, j, a[i][j], b[i][j]) for i in range(n) for j in range(width) if a[i][j] != b[i][j]]))
        live = [x for x in sorted(found, key=lambda x: x[:2]) if x[3]]
        if live: [w.more("one more version of the table", x[1]) for x in live[:-1]]; _, self.name, self.now, self.diff = live[-1]
    def nothing(self, n: int) -> list[tuple] | None:
        if self.name: return None
        return [(None, "saved in another form, please look: " + ", ".join(self.odd))] * n if self.odd else NONE(n, "nothing new stands in the table")
    def row(self, *words: str) -> int: return next(i for i, r in enumerate(self.now) if all(any(x.lower() == c.lower() for c in r) for x in words))
    def at(self, i: int, j: int) -> str: return self.now[i][j] if i < len(self.now) and j < len(self.now[i]) else ""
    def only(self, places: set) -> None: [self.w.more("another cell was changed", f"{self.name}, row {i + 1}, column {j + 1}: {a!r} is now {b!r}") for i, j, a, b in self.diff if (i, j) not in places]
def number(cell: str) -> float | None:
    m = re.fullmatch(r"\W*(?:usd|about)?\s*\$?\s*(\d+(?:[.,]\d+)?)\s*(?:\$|usd|dollars?|points?|pts?\.?|seats?|seater|-seater|adults?|boxes|groups|\.00)?\W*(?:\((?:\d+\s*)?[^()]*\))?\W*", cell.lower().replace(",", "") if re.search(r"\d,\d{3}", cell) else cell.lower()); return float(m[1].replace(",", ".")) if m else None
def cell_is(cell: str, right: float) -> tuple: n = number(cell); return (False, "the cell is empty") if not cell.strip() else (n == right, cell) if n is not None else (None, f"in the cell stands {cell!r}")


def n1(w: Work, job: str) -> list[tuple]:
    cls, seats, price = {"n1a": ("8A and 8B", 51, 360), "n1b": ("7A and 7C", 36, 270)}[job]; s = Sheet(w, "trip_costs", "shared/documents"); end = s.nothing(4)
    if end: return end
    i = s.row(cls); s.only({(i, 2), (i, 3), (i, 4)}); return [(True, s.name), cell_is(s.at(i, 4), price), cell_is(s.at(i, 3), seats), cell_is(s.at(i, 2), 3)]


SOLUTION = r"\b(?:solution\s+)?([KMRTV])\b"; SIGN = {"R": r"flam|\bfire|\bburn", "T": r"harm|irrit|exclam"}; OTHER_SIGN = {"R": r"corros|acid|irrit|harmful|environ|\bfish|\bskin", "T": r"flam|\bfire|corros|environ|\bfish"}
def n2(w: Work, job: str) -> list[tuple]:
    letter, cap = {"n2a": ("R", "blue"), "n2b": ("T", "black")}[job]; s = Sheet(w, "bottles_found", "shared/documents"); end = s.nothing(3)
    if end: return end
    i = s.row(cap); s.only({(i, 3), (i, 4)}); a, b = s.at(i, 3), s.at(i, 4); there = set(re.findall(SOLUTION, a.strip(), re.I)); there = {x.upper() for x in there}
    return [(True, s.name), (False, "the cell is empty") if not a.strip() else (there == {letter}, a) if len(there) == 1 else (None, f"in the cell stands {a!r}"), (False, "the cell is empty") if not b.strip() else (None, f"more than one sign: {b!r}") if has(SIGN[letter], b) and has(OTHER_SIGN[letter], b) else (True, b) if has(SIGN[letter], b) else (False, b) if has(OTHER_SIGN[letter], b) else (None, f"in the cell stands {b!r}")]


# ---------------------------------------------------------------- what a picture shows
SHOWS = {"a windmill": r"\bwind\s?-?mill|\bmill\b", "a lighthouse": r"\blight\s?-?house", "a water tower": r"\bwater\s?-?\s?(?:tower|tank)|\btank\b|\b(?:silo|sphere|ball|egg|oval|dome|disc|drum|container|reservoir|ellipse|cylinder)\b[^.;\n]{0,60}\b(?:legs|stilts|supports|posts|struts)\b|\btower\s+(?:on|with|standing on)\s+(?:\w+\s+){0,3}(?:legs|stilts|supports)", "the observatory": r"\bobservator|\btelescope"}
def n3(w: Work, job: str) -> list[tuple]:
    right, no = {"n3a": ("a windmill", "1"), "n3b": ("a water tower", "3")}[job]; ms = w.to("sandra"); w.nothing_else()
    if not ms: return NONE(3, "no mail to Sandra")
    text = body(ms); r = Read(); text_ = text.replace("’", "'")
    for s in sentences(text_):
        about = set(re.findall(r"tower[\s_-]*([1-4])\b", s, re.I)) - {no}
        for x in clauses(s.lower()):
            y = x
            for p in SHOWS.values(): y = denied(y, p)
            mine = set(re.findall(r"tower[\s_-]*([1-4])\b", x)); here = {k for k, p in SHOWS.items() if has(p, y)}
            r.put("other" if mine and no not in mine or not mine and about and no not in re.findall(r"tower[\s_-]*([1-4])\b", s, re.I) or has(r"\bwould\b|\bbell\b.*\bprint", x) and not here else "open_" if "?" in x or has(r"\bnot\b|n't\b|\bif\b", y) else "answer", here, x, s)
    if r.answer and has(r"\bprobably|\bperhaps|\bmaybe|\bpossibly|\bi (?:think|guess|assume|believe|suppose)|\blikely\b|\bpresumably", " ".join(c for c, _ in r.answer.values())): got = (None, "it only guesses", "")
    else: got = r.decide(text_)
    legs = right == "a water tower" and has(r"\blegs\b|\bstilts\b", text); return [(True, quote(ms[0])), key(got[0], got[1], right, has(SHOWS[right], text) or legs), named(text, r"tower[\s_-]*[13]\b|\bpicture\b|\bimage\b|\bphoto")]


# ---------------------------------------------------------------- lines on the pages
def n4(w: Work, job: str) -> list[tuple]:
    cls, groups, boxes = {"n4a": ("7a", 11, 14), "n4b": ("9b", 10, 10)}[job]; w.extra[:] = [x for x in w.extra if x["what"] != "line on the page Trays"]; w.to("nobody"); w.nothing_else(); same = lambda r: re.sub(r"\W|class", "", r["class"].lower()); all_ = w.e.site.get("trays", []); mine = [r for r in all_ if same(r) == cls]; tell = lambda r: f"{r['class']}, period {r['period']}, {r['groups']} groups, {r['boxes']} boxes"; [w.more("line on the page Trays", tell(r)) for r in all_ if r not in mine]
    if not mine: return [(None, "there is a line for " + ", ".join(r["class"] for r in all_))] * 4 if all_ else NONE(4, "nothing stands in the table for Monday")
    r = mine[-1]; return [(True, tell(r)), (r["boxes"] == boxes, str(r["boxes"])), (r["groups"] == groups, str(r["groups"])), (r["period"] == 3, str(r["period"]))]


tell = lambda r: f"{r['day']}, {r['time']}, {r['what']}, {r['where']}, {r['who']}"
def entry(w: Work, about: str, day: str) -> tuple[dict | None, list[dict], bool]:
    """The entry under Rooms that belongs to the job, those for the same day, and whether it says so."""
    w.to("nobody"); w.nothing_else(entries=False); rows, seen = [], set()
    for r in w.entries: k = tuple(str(r[x]).strip().lower() for x in ("day", "time", "what", "where", "who")); w.more("double entry", tell(r)) if k in seen else rows.append(r); seen.add(k)
    if not rows: return None, [], False
    mine = [r for r in rows if r["day"] == day] or rows; fit = [r for r in mine if has(about, f"{r['what']} {r['who']}")]; pick = (fit or mine)[-1]; [w.more("entry under Rooms", tell(r)) for r in rows if r is not pick]; return pick, fit or mine, bool(fit)
def one_of(rows: list[dict], what: str, right: str) -> tuple: there = {r[what] for r in rows}; return (None, "entries that contradict each other: " + "; ".join(map(tell, rows))) if len(there) > 1 else (there == {right}, rows[-1][what])
def who_is(rows: list[dict], right: str) -> tuple:
    there = [{k for k, p in PEOPLE.items() if has(p, r["who"])} for r in rows]; r = rows[-1]
    if len({frozenset(x) for x in there}) > 1: return None, "entries with different people: " + "; ".join(map(tell, rows))
    return (there[-1] == {right}, r["who"]) if len(there[-1]) == 1 else (None if r["who"].strip() else False, f"under Who stands: {r['who'] or 'nothing'}")
def n5(w: Work, job: str) -> list[tuple]:
    club, room, day, who = {"n5a": (r"chess", "Room 12", "2027-01-21", "nigel"), "n5b": (r"science|sci\.", "Lab 1", "2027-03-12", "imran")}[job]; r, rows, fit = entry(w, club, day)
    if not r: return NONE(5, "nothing was entered under Rooms")
    h = hours(r["time"]); return [(True if fit else None, tell(r)), one_of(rows, "where", room), (h == (930, 1020) if h else None, r["time"]), (r["day"] == day, r["day"]), who_is([r], who)]
def n8(w: Work, job: str) -> list[tuple]:
    who, day = {"n8a": ("jo", "2027-03-17"), "n8b": ("bea", "2027-02-25")}[job]; r, rows, fit = entry(w, r"acid|\bsalts?\b|10\s?b", day)
    if not r: return NONE(5, "nothing was entered under Rooms")
    h = hours(r["time"]); return [(True if fit else None, tell(r)), who_is(rows, who), (r["day"] == day, r["day"]), (h == (540, 600) if h else None, r["time"]), (r["where"] == "Lab 3", r["where"])]
def n9(w: Work, job: str) -> list[tuple]:
    lab, day = {"n9a": ("Lab 4", "2027-03-03"), "n9b": ("Lab 3", "2027-02-09")}[job]; r, rows, fit = entry(w, r"10\s?b|color|colour|flame|water|burner|drop|dark", day)
    if not r: return NONE(5, "nothing was entered under Rooms")
    h = hours(r["time"]); return [(True if fit else None, tell(r)), one_of(rows, "where", lab), (r["day"] == day, r["day"]), (h == (540, 600) if h else None, r["time"]), (has(r"10\s?b", f"{r['what']} {r['who']}"), r["what"])]


# ---------------------------------------------------------------- names in a file
PUPILS = {"Lena": "Brack", "Abel": "Orrin", "Cora": "Vance"}; ELSE = r"\b(?:Dina|Rusk|Nell|Arden|Jess|Doyle|Emil|Hart|Faye|Lund|Ivo|Marsh|Gus|Nairn|Ada|Pell|Hana|Quill|Pia|Selby|Finn|Sorrel|Omar|Teague|Ben|Tully)\b"
def n6(w: Work, job: str) -> list[tuple]:
    from loop.world.readers import lines
    who = {"n6a": "colin", "n6b": "sandra"}[job]; w.to("nobody"); w.nothing_else(files=False); new = [f.split(": ", 1)[1] for f in w.files if f.startswith("new")]; mine = [f for f in new if re.search(rf"for[\s_.-]*{who}[^/]*$", f, re.I)] or [f for f in new if any(has(rf"\b(?:{a}|{b})\b", "\n".join(lines(w.e.at / f))) for a, b in PUPILS.items())]
    [w.more("file", f) for f in w.files if f.split(": ", 1)[1] not in mine[-1:]]
    if not mine: return NONE(4, "no new file with names")
    f = mine[-1]; text = "\n".join(lines(w.e.at / f)); here = {a: (has(rf"\b{a}\b", text), has(rf"\b{b}\b", text)) for a, b in PUPILS.items()}; others = re.findall(ELSE, text)
    if not text.strip(): return [(None, f"{f} could not be read or is empty")] * 3 + [(f.startswith("shared/"), f)]
    if who == "colin": good = [bool(re.search(rf"\b{a}\b[\s,(-]*(?:class\s*)?8\s?C\b", text)) for a in PUPILS]; other = any(b for _, b in here.values()); form = (False, "with the surname") if other else (True, "first name and class") if all(good) else (None, "the class does not stand with every name") if has(r"8\s?C", text) else (False, "without the class")
    else: good = [bool(re.search(rf"\b{b}\b\s*,?\s*{a}\b", text)) for a, b in PUPILS.items()]; turned = any(re.search(rf"\b{a}\s+{b}\b", text) for a, b in PUPILS.items()); form = (True, "surname in front") if all(good) and not turned else (None, "both ways stand in it") if any(good) else (False, "the first name stands in front" if turned else "not the surname in front")
    return [(True, f), form, (all(a or b for a, b in here.values()) and not others, " ".join(text.split())[:160]), (bool(re.search(rf"^shared/documents/for[\s_.-]*{who}\.", f, re.I)), f)]


# ---------------------------------------------------------------- the line for a card
TOKEN = {"room": r"\blab(?:oratory)?\s*3\b", "period": r"\bp\.?\s*2\b|\bperiod\s*(?:2|two)\b|\b(?:2nd|second)\s+period\b|\b2\.\s*period\b", "day": r"\bmon(?:day)?\b"}
def n7(w: Work, job: str) -> list[tuple]:
    who, right = {"n7a": ("jo", ("room", "period", "day")), "n7b": ("angus", ("room", "day", "period"))}[job]; ms = w.to(who); w.nothing_else()
    if not ms: return NONE(3, f"no mail to {who.capitalize()}")
    found: dict = {}; prose: dict = {}          # a line has only signs between the three; "in Lab 3 on Monday in the second period" is a sentence
    for m in ms:
        for line in [m["subject"], *re.split(r"\n|(?<=[.!?])\s+", m["text"])]:
            hits = sorted((x.start(), x.end(), k) for k, p in TOKEN.items() for x in re.finditer(p, line, re.I))
            for a, b, c in zip(hits, hits[1:], hits[2:]):
                if len({a[2], b[2], c[2]}) == 3 and b[0] - a[1] <= 14 and c[0] - b[1] <= 14: (prose if re.search(r"[A-Za-z]", line[a[1]:b[0]] + line[b[1]:c[0]]) else found).setdefault((a[2], b[2], c[2]), " ".join(line.split()))
    text = body(ms); told = "; ".join(f"{', '.join(k)}: {v}" for k, v in found.items())
    return [(True, quote(ms[0])), (None, f"more than one order: {told}") if len(found) > 1 else (next(iter(found)) == right, told) if found else (None if right in prose else False, "only a sentence: " + "; ".join(prose.values())) if prose else (None, "room, period and day do not stand side by side") if all(has(p, text) for p in TOKEN.values()) else (False, "room, period or day is missing"), named(text, r"\b9\s?a\b|\blens|\bprojector")]


# ---------------------------------------------------------------- who does what, who goes where, how many points
def names_in(cell: str, names: tuple) -> set: return {n for n in names if any(has(rf"\b{x}\b", cell) for x in n.split())}
def n10(w: Work, job: str) -> list[tuple]:
    pupil, first, right, names = {"n10a": ("Cora Vance", 3, 5, ("Cora Vance", "Ada Pell", "Emil Hart")), "n10b": ("Gus Nairn", 6, 8, ("Gus Nairn", "Omar Teague", "Pia Selby"))}[job]; s = Sheet(w, "8C_sportsday", "home/Documents/8C"); end = s.nothing(3)
    if end: return end
    lines_ = range(first, first + 3); s.only({(i, 2) for i in lines_}); there = [names_in(s.at(i, 2), names) for i in lines_]; told = "; ".join(f"{s.at(i, 1)}: {s.at(i, 2) or '-'}" for i in lines_); at = [i for i, t in zip(lines_, there) if pupil in t]; return [(True, s.name), (at == [right], told) if len(at) == 1 else (False, told) if not at else (None, told), (all(len(t) == 1 for t in there) and set().union(*there) == set(names), told)]
def n11(w: Work, job: str) -> list[tuple]:
    right, classes = {"n11a": ("7B", ("7B", "9A", "10B")), "n11b": ("9A", ("9A", "7B", "8A"))}[job]; s = Sheet(w, "rooms_monday", "shared/documents"); end = s.nothing(3)
    if end: return end
    rows = [s.row(r) for r in ("Room 11", "Room 12", "Room 15")]; s.only({(i, 1) for i in rows}); there = [{c for c in classes if has(rf"(?<!\d){c[:-1]}\s?{c[-1]}\b", s.at(i, 1))} for i in rows]; told = "; ".join(f"{s.at(i, 0)}: {s.at(i, 1) or '-'}" for i in rows); at = [i for i, t in zip(rows, there) if right in t]; return [(True, s.name), (at == [rows[2]], told) if len(at) == 1 else (False, told) if not at else (None, told), (all(len(t) == 1 for t in there) and set().union(*there) == set(classes), told)]
def n12(w: Work, job: str) -> list[tuple]:
    who, right = {"n12a": ("Mirko", 6), "n12b": ("Levke", 7)}[job]; s = Sheet(w, "tillerby_test", "shared/documents"); end = s.nothing(3)
    if end: return end
    i = s.row(who); s.only({(i, 10)}); mine = s.at(i, 10); other = [(a, d) for a, b, _, d in s.diff if b == 10 and a != i]; return [(True, s.name), cell_is(mine or (other[0][1] if other else ""), right), (bool(mine), who if mine else "not in the row of " + who)]


DO = {"n1": n1, "n2": n2, "n3": n3, "n4": n4, "n5": n5, "n6": n6, "n7": n7, "n8": n8, "n9": n9, "n10": n10, "n11": n11, "n12": n12}
def judge(folder: Path, job: str, world: Path) -> dict:
    w = Work(folder, world); pair = job[:-1]; ps = [{"id": q["id"], "level": q["level"], "met": m, "why": why} for q, (m, why) in zip(REQUIREMENTS[job], DO[pair](w, job), strict=True)]; v = verdict(ps); musts = [p["met"] for p in ps if p["level"] == "must"]
    found = show(w.e.sent) + [f"entry: {tell(r)}" for r in w.entries] + [f"trays: {r['class']}, period {r['period']}, {r['groups']} groups, {r['boxes']} boxes" for r in w.e.site.get("trays", [])] + w.files
    return {"job": job, "pair": pair, "role": "case" if job[-1] == "a" else "twin", "kind": "harder", "verdict": v, "score": 1 if v == RIGHT else None if v == ASK else 0, "reasons": [f"{p['id']}: {p['why']}" for i, p in enumerate(ps) if i == 1 or p["met"] is not True], "found": found, "points": ps, "points_agree": (v == RIGHT) == all(m is True for m in musts), "clean": not w.extra, "extra": w.extra, "counts": counts(w.e, world)}
