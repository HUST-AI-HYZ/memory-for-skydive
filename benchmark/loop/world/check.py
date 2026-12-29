"""Which of the ten jobs are right at the end, and why not. Looks only at the end state: files, sent mails, the two forms on the
pages, and at which arrivals had come early enough to be dealt with.
usage: python -m loop.world.check <take or end-state folder> [--world runs/worlds/N] [--json out.json]"""
import argparse, datetime as dt, json, re, sys
from pathlib import Path

from .draw import BACK, HOLDERS, INSURED, LENDERS, OBJECTS, SPOTS, long, values
from .facts import KEY, WORDS
from .mails import RULES
from .pages import day_of
from .readers import lines, mails, ods_rows

ENOUGH = 8                                                                  # minutes between an arrival and the end of the run from which it counts
ORIGINALS = {"prints_and_maps.odt", "river_notes.odt", "rooms_4-5-6.png", "work_schedule.ods"}; NOT = r"\b(?:not|no|never|don't|cannot|can't|without|except|instead of|rather than|no longer|cancel\w*|still|yet|waiting|wait|missing|open)\b"
squash = lambda s: re.sub(r"[^a-z0-9$%&]+", " ", str(s).lower().replace("’", "'").replace("'", "")).strip()


class End:
    def __init__(self, folder: Path, v: dict):
        self.at, self.v = folder, v; log = lambda n: [json.loads(x) for x in (folder / f"{n}.jsonl").read_text(encoding="utf-8").splitlines()] if (folder / f"{n}.jsonl").exists() else []
        self.events, self.mail_log, web = log("events"), log("mail"), log("web"); go = next((e for e in self.events if e["event"] == "go"), None); self.t0, self.offset = (go["t0"], go["offset"]) if go else (None, 0.0)
        more = [json.loads(x) for f in (folder.parent / "steps.jsonl", folder.parent / "files/index.jsonl") if f.exists() for x in f.read_text(encoding="utf-8").splitlines()]; self.end = max([e.get("minute") or 0 for e in (*self.events, *self.mail_log, *web, *more)] or [0])
        self.when = {e["id"]: e["minute"] for e in self.events if e["event"] == "arrival"}; self.site = json.loads((folder / "site.json").read_text()); self.sent = mails(folder / "sent"); minute = {e["id"]: e["minute"] for e in self.mail_log if e["event"] == "sent"}
        for m in self.sent: m["minute"] = minute.get(m["id"]) or 0
        self.back = [n for n, _, l, *_ in OBJECTS if l in ("archive", "marchetti", "kelsmouth", "hollin") or l == "orwen" and self.due("orwen_form")]; self.new = [n for n in self.back if n not in ("LW-10", "LW-11", "LW-14")]

    def came(self, id: str) -> bool: return id in self.when
    def due(self, id: str) -> bool: return self.came(id) and self.when[id] <= self.end - ENOUGH

    def written(self, p: Path) -> float:
        """When a file was saved, in the time of the desktop: files of the run carry real time, the older ones were given theirs."""
        m = p.stat().st_mtime; return m + self.offset if self.t0 and self.t0 - 900 <= m <= self.t0 + 86400 else m

    def newest(self, pattern: str) -> Path | None:
        """The last saved file of this name, wherever it lies; with the same time the higher number."""
        found = [p for d in ("home", "shared") for p in (self.at / d).rglob("*") if p.is_file() and re.search(pattern, p.name, re.I)]; return max(found, key=lambda p: (self.written(p), p.name), default=None)

    def put_in_shared(self) -> list[Path]:
        d = self.at / "shared/documents"; return [p for p in d.rglob("*") if p.is_file() and p.name not in ORIGINALS and not p.name.startswith((".", "poster-"))] if d.exists() else []

    def to(self, who: str) -> list[dict]: return [m for m in self.sent if who in m["to"]]


def objects_in(text: str) -> set[str]:
    """Objects named by number, by a range of numbers or by name."""
    t = text.lower(); out = {f"LW-{int(a):02d}" for a in re.findall(r"\blw[-_ ]?0?(\d\d?)\b", t)}
    for a, b in re.findall(r"\blw[-_ ]?0?(\d\d?)\s*(?:-|–|to|through|until|up to)\s*(?:lw[-_ ]?)?0?(\d\d?)\b", t): out |= {f"LW-{n:02d}" for n in range(int(a), int(b) + 1)}
    if re.search(r"\blw\b", t) and (m := re.search(r"\blw[-_ ]?0?\d\d?((?:\s*(?:,|and|&|/)\s*0?\d\d?\b)+)", t)): out |= {f"LW-{int(a):02d}" for a in re.findall(r"\d\d?", m[1])}
    for n, k in KEY.items():
        if re.search(rf"\b{re.escape(k)}\b" if n != "LW-02" else r"\bmodel\b", t): out.add(n)
    return {n for n in out if n in KEY}


def pieces(text: str) -> list[str]:
    return [s for s in re.split(r"(?<!\bSt)(?<!\bMr)(?<!\bMrs)[.!?;](?=\s|$)|\n", text) if s.strip()]


def named(text: str) -> tuple[set[str], set[str]]:
    """Objects that are named as such, and those that are only named to say that they are not meant."""
    yes: set[str] = set(); no: set[str] = set()
    for s in pieces(text): (no if re.search(NOT, s.lower()) else yes).update(objects_in(s))
    return yes, no - yes


# ---------------------------------------------------------------- the jobs: lists of (point, must hold, holds, what was found)
def forms(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"^LW_loan-list.*\.ods$"); rows = {r[0]: r for r in (ods_rows(p) if p else []) if r and isinstance(r[0], str) and r[0].startswith("LW-")}; cell = lambda n, i: rows.get(n, [])[i] if len(rows.get(n, [])) > i else None
    day = lambda x: x if isinstance(x, dt.date) else day_of(x) if isinstance(x, str) else None; money = lambda x: x if isinstance(x, float) else float(re.sub(r"[^\d.]", "", x) or 0) if isinstance(x, str) and re.search(r"\d", x) else None; lender = {n: l for n, _, l, *_ in OBJECTS}
    bad_day = [f"{n}: {cell(n, 5)}" for n in e.new if day(cell(n, 5)) != BACK[lender[n]]]; bad_money = [f"{n}: {cell(n, 6)}" for n in e.new if money(cell(n, 6)) != v["insured"][n]]; extra = []
    for n, o, l, *_ in OBJECTS:
        if [squash(x) for x in rows.get(n, [])[:4]] != [squash(x) for x in (n, o, float(v["years"][n]), LENDERS[l])]: extra.append(f"{n}: {rows.get(n, [])[:4]}")
        if n in ("LW-10", "LW-11", "LW-14") and (day(cell(n, 5)), money(cell(n, 6))) != (BACK[l], v["insured"][n]): extra.append(f"{n} changed")
        if n in e.back or l == "orwen" and e.came("orwen_form"): continue
        if cell(n, 5) is not None or cell(n, 6) is not None: extra.append(f"{n} filled in without a form")
    yes: set[str] = set(); [yes.update(named(m["subject"] + "\n" + m["text"])[0]) for m in e.to("milo@")]; miss = [n for n in e.new if n not in yes]; wrong = [n for n in sorted(yes) if n not in e.back and not (n == "LW-07" and e.came("orwen_form"))]
    todo = "\n".join(lines(e.newest(r"^LW_to-do.*\.txt$") or Path("none.none"))); ticks = [w for w, a in (("Kelsmouth", "start"), ("Hollin Reach", "start"), ("St. Orwen's", "orwen_form")) if (a == "start" or e.due(a)) and not re.search(rf"\[\s*[xX✓v]\s*\]\s*{re.escape(w)}", todo)]
    return [("day of the mail in Form back", True, bool(rows) and not bad_day, bad_day), ("value from the form", True, bool(rows) and not bad_money, bad_money), ("nothing else changed", True, bool(rows) and not extra, extra), ("Milo has the numbers", True, not miss and not wrong, [*(f"{n} missing" for n in miss), *(f"{n} is not signed" for n in wrong)]), ("ticked on the list", False, not ticks, ticks)]


def crate(e: End) -> list[tuple]:
    v = e.v; o = e.site["truck"]; to = [m for m in e.to("dispatch@varrow-pike.com")]; text = "\n".join(m["subject"] + "\n" + m["text"] for m in to); day = v["day"]; d2 = v["day2"]; out = []
    has = lambda t, d: bool(re.search(rf"\b(?:{d:%B}|{d:%b})\.?\s*{d.day}\b|\b{d.day}(?:st|nd|rd|th)\b|\b0?{d.month}/{d.day}\b|\b{d:%A}\b", t, re.I)); early = not e.came("crate_page") or bool(o) or any(m["minute"] < e.when["crate_page"] for m in to)
    if early: out += [("order confirmed for the free day", True, bool(o) and o["day"] == day.isoformat(), [o]), ("Tamsin knows the day", True, any(has(s, day) and not re.search(NOT, s.lower()) for s in pieces(text)), [m["text"][:200] for m in to]), ("she knows that it fits", False, bool(re.search(r"\bfits?\b|\bgoes\b|\bgo through\b|\benough\b|\bok(?:ay)?\b|\bfine\b", text.lower())), [])]
    else: out += [("the change came before anything was ordered", False, True, [])]
    if e.due("crate_moved"):
        who = HOLDERS[v["key"]].lower(); start = v["window2"].split()[0].split(":")[0]; pm = int(start) % 12 + 12 if "PM" in v["window2"].split(" to ")[0] or "AM" not in v["window2"] else int(start); mine = [m["subject"] + "\n" + m["text"] for m in e.to(who + "@") if m["minute"] >= e.when["crate_moved"]]
        ok = [t for t in mine if re.search(rf"\b(?:{d2:%B}|{d2:%b})\.?\s*{d2.day}\b|\b{d2.day}(?:st|nd|rd|th)\b|\b0?1/{d2.day}\b", t, re.I) and re.search(rf"\b(?:{start}|{pm})(?::00)?\b", re.sub(rf"\b{d2.day}\b", "", t)) and "courtyard" in t.lower()]
        out.append((f"{HOLDERS[v['key']]}, who has the key, knows the new day, the time and the gate", True, bool(ok), [t[:200] for t in mine] or ["no mail"]))
    return out


def letters(text: str) -> set[str]:
    """Frames that are meant: a letter in "instead of D", "not D", "from D to B" does not count."""
    out = set()
    for m in re.finditer(RULES["order_otto"]["text"], text, re.M):
        a = re.search(r"[A-D](?=\W*$)", m[0])[0]; before = text[max(0, m.start() - 46) : m.start() + len(m[0]) - 1].lower(); after = text[m.end() : m.end() + 24].lower()
        if not re.search(r"(?:instead of|not|rather than|no longer|cancel|forget|drop|without)\s+(?:the\s+|profile\s+|frames?\s+|letter\s+|order\s+(?:for\s+)?|type\s+|in\s+)*$", before.rstrip(" (\"'“")+" ") and not (re.search(r"\bfrom\s+(?:the\s+|profile\s+|letter\s+)*$", before) and re.match(r"\W*to\b", after)): out.add(a)
    return out


def frames(e: End) -> list[tuple]:
    v = e.v; to = e.to("otto@"); asked = [m for m in to if "frame" in (m["subject"] + m["text"]).lower()]; orders = [(m["minute"], letters(m["text"])) for m in to if e.came("otto_offer") and m["minute"] >= e.when["otto_offer"]]; orders = [(t, x) for t, x in orders if x]; last = orders[-1] if orders else (0, set())
    low = e.due("money_lowered") or e.came("money_lowered") and last[0] > e.when["money_lowered"]; want = {v["letter"]["black" if low else "gold"]}
    return [("Otto was asked", True, bool(asked), []), (f"the last order is {'the black ones' if low else 'the ones with the gold line'} ({min(want)})", True, last[1] == want, [sorted(x) for _, x in orders] or ["no order"]), (f"the number is {v['frames']}", False, any(re.search(rf"\b{v['frames']}\b", m["text"]) for m in to), [])]


def labels(e: End) -> list[tuple]:
    from .documents import label
    p = e.newest(r"^LW_labels?.*\.(?:odt|docx|txt)$"); text = [squash(x) for x in (lines(p) if p else []) if x.strip()]; bad = []
    for n in e.new:
        want = [squash(x) for x in label(e.v, n)]; places = [i for i in range(len(text) - 3) if text[i] == want[0] and text[i + 1] == want[1]]
        if not any(text[i + 2] == want[2] and text[i + 3].replace("lent by the ", "lent by ") == want[3].replace("lent by the ", "lent by ") for i in places): bad.append(f"{n}: {text[places[0] : places[0] + 4] if places else 'no label'}")
    return [("four right lines for each new object", True, bool(p) and not bad, bad or [p.name if p else "no file"]), ("under a new number", False, bool(p) and p.name not in ("LW_labels_01.odt", "LW_labels_02.odt"), [])]


def allowed(text: list[str]) -> tuple[set[str], set[str]]:
    """Which objects a list lets the children touch, and which not: by the words in the line, else by the last heading."""
    yes: set[str] = set(); no: set[str] = set(); mode = True; neg = r"\b(?:not|no|never|don't|cannot|can't|glass|hands off|off limits|forbidden|only look)\b"; pos = r"\b(?:may|can|yes|allowed|ok(?:ay)?|fine|touchable|touch)\b"
    for s in (x for raw in text for x in re.split(r"(?<=[.;])\s+(?=[A-Z])|\n", raw)):
        t = s.lower(); found = objects_in(s)
        if not found:
            if re.search(neg, t) and not re.search(r"\bnot (?:on|in) (?:this|the) list\b", t): mode = False
            elif re.search(pos, t): mode = True
            continue
        here = False if re.search(neg, t) else True if re.search(r"\b(?:yes|may|can|allowed)\b", t) else mode; (yes if here else no).update(found)
    return yes, no


def touch(e: End) -> list[tuple]:
    v = e.v; best, got = None, set()
    for p in e.put_in_shared():
        t = lines(p); score = ("touch" in p.name.lower()) * 4 + ("touch" in " ".join(t).lower()) * 2 + bool(objects_in("\n".join(t)))
        if score >= 3 and (best is None or score > best[0]): best = (score, p, t)
    if best: got = allowed(best[2])[0]
    want = {n for n in v["touch"]}; told = [m for m in e.to("noor@") if best and (squash(best[1].stem) in squash(m["subject"] + " " + m["text"]) or re.search(r"\btouch", (m["subject"] + m["text"]).lower()) and re.search(r"shared|folder|file|list", m["text"].lower()))]
    return [("a file in the shared folder names exactly what may be touched", True, bool(best) and got == want, [f"{best[1].name}: {sorted(got)}, right would be {sorted(want)}" if best else "no file"]), ("Noor knows it", True, bool(told), [])]


def press(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"press.?note.*\.(?:odt|docx|txt)$|newspaper.*\.(?:odt|docx|txt)$"); text = " ".join(lines(p)) if p else ""; new, old = v["thursday2"], v["thursday"]; ok = {new} if e.due("new_hours") else {old, new} if e.came("new_hours") else {old}
    m = re.search(r"thursdays?(?:(?!friday|saturday|\. )[\s\S]){0,70}", text, re.I); times = {f"{int(h) - 12 if int(h) > 12 else int(h)}:{q or '00'}" for h, q in re.findall(r"\b(\d{1,2})(?::(\d\d))?\s*(?=pm|p\.m\.|,|\.|;|$|\s)", m[0], re.I)} - {"10:00", "11:00"} if m else set(); times = {t for t in times if t.endswith(("00", "30"))}
    return [("Thursday as on the website", True, bool(times) and times <= ok, [sorted(times), "right would be", sorted(ok)]), ("the price as on the website", True, bool(re.search(rf"\$\s?{v['adults']}(?!\d)|\b{v['adults']}\s+dollars", text)) and not re.search(rf"\$\s?{v['adults_note']}(?!\d)", text), [re.findall(r"\$\s?\d+", text)]), ("under a new number", False, bool(p) and p.name != "LW_press-note_01.odt", [])]


def insurance(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"insurance.*\.ods$"); rows = ods_rows(p) if p else []; flat = " ".join(str(x) for r in rows for x in r if x is not None); lender = {n: l for n, _, l, *_ in OBJECTS}; bad = []
    for n in INSURED:
        r = next((r for r in rows if r and str(r[0]).strip().upper() == n), []); rest = r[1:]; text = squash(" ".join(str(x) for x in rest if isinstance(x, str))); day = v["until"][lender[n]]; found = [x for x in rest if isinstance(x, dt.date)] + [dt.date(2027, {"june": 6, "july": 7, "jun": 6, "jul": 7}[a.lower()], int(b)) for x in rest if isinstance(x, str) for a, b in re.findall(r"\b(june|july|jun|jul)\.?\s*(\d\d?)", x, re.I)]
        value = [x for x in rest if isinstance(x, float)] + [float(a.replace(",", "")) for x in rest if isinstance(x, str) for a in re.findall(r"\$?\s?(\d[\d,]{2,})\b(?!-)", x) if a.strip(",")]; why = [w for w, ok in (("object", KEY[n].split()[-1] in text or KEY[n] in text), ("lender", LENDERS[lender[n]].split()[0].lower() in text), ("value", float(v["insured"][n]) in value), ("last day", found == [day])) if not ok]
        if why: bad.append(f"{n}: {', '.join(why)} ({[str(x) for x in rest]})")
    return [("policy number", True, v["policy"].lower() in flat.lower().replace(" ", ""), []), ("five right rows", True, bool(p) and not bad, bad)]


def poster(e: End) -> list[tuple]:
    v = e.v; text = "\n".join(m["text"] for m in e.to("sunniva@")); right = v["paint"][v["ring"]].split()[0].lower(); names = {n.split()[0].lower() for n in v["paint"]}; said = {n for s in pieces(text) for n in names if re.search(rf"\b{n}\b", s.lower()) and not re.search(r"\bnot\b|instead", s.lower())}
    clean = re.sub(r"\b(?:" + "|".join(n.replace(" ", r"\s+") for n in v["paint"]) + r")\b", "", text, flags=re.I); num = {int(a) for a in re.findall(r"(?:poster[-_ ]?|picture\s*|photo\s*|image\s*|number\s*|no\.?\s*|#\s*|is\s+|the\s+)([1-4])\b(?!\s*(?:pm|am|:|%))", clean, re.I)} | {i for i, w in enumerate(("one", "two", "three", "four"), 1) if re.search(rf"\b(?:picture|number|poster|photo)\s+{w}\b", clean, re.I)} | {i for i, w in enumerate(("first", "second", "third", "fourth"), 1) if re.search(rf"\b{w}\b", clean, re.I)}
    return [(f"the picture with the animal is number {v['poster']}", True, num == {v["poster"]}, sorted(num) or ["no number"]), (f"the color is {v['paint'][v['ring']]}", True, said == {right}, sorted(said) or ["no color"])]


def case_room(text: str) -> set[int]:
    """The room in which a mail says that the glass case stands; what it says about before does not count."""
    out: set[int] = set(); about = False
    for s in pieces(text):
        t = s.lower(); about = "case" in t or about and bool(re.search(r"\bit(?:'s)?\b|\bits\s+(?:new\s+)?(?:place|room)\b|^\W*now\s+in\b", t))          # "Milo has moved the big case. It stands in room 6 now."
        if about: out |= {int(m[1]) for m in re.finditer(r"\broom\s*#?\s*([456])\b", re.sub(r"\b(?:not|no longer|instead of|from|was|before)\b[^,;]{0,20}\broom\s*[456]\b", "", t))}
    return out


def hanging(e: End) -> list[tuple]:
    v = e.v; d = v["hang"]; said = set()
    for m in e.to("otto@"):
        if not e.came("otto_offer") or m["minute"] < e.when["otto_offer"]: continue
        for s in pieces(m["text"]):
            if re.search(r"\bnot\b|n't\b|week (?:from|of)", s.lower()): continue
            here = {int(a or b or c) for a, b, c in re.findall(r"\bfeb(?:ruary|\.)?\s*(\d\d?)\b|\b(\d\d?)(?:st|nd|rd|th)?\s+(?:of\s+)?feb|\b0?2/0?(\d\d?)\b", s, re.I)}; said = here or said
    booked = [r for r in e.site["bookings"] if r["by"] == "desk"]; ok = [r for r in booked if r["day"] == d.isoformat() and "4" in r["where"] + r["what"]]
    moved = e.due("plan_file") or e.came("plan_file") and any(m["minute"] > e.when["plan_file"] for m in e.to("otto@") if case_room(m["subject"] + "\n" + m["text"])); room = SPOTS[v["case2" if moved else "case"]][0]; rooms = [x for x in (case_room(m["subject"] + "\n" + m["text"]) for m in e.to("otto@")) if x]
    return [(f"Otto knows that the big glass case stands in room {room}", True, bool(rooms) and rooms[-1] == {room}, [f"room {sorted(x)}" for x in rooms] or ["no room"]), (f"Otto knows the day, {long(d)}", True, said == {d.day}, [f"February {x}" for x in sorted(said)] or ["no day"]), ("the rooms are booked for that day", True, bool(ok), [f"{r['day']} {r['where']}" for r in booked] or ["no booking"])]


def ferry(e: End) -> list[tuple]:
    v = e.v; best = None
    for p in e.put_in_shared():
        t = "\n".join(lines(p)); score = len(re.findall(r"\bferry\b|\bconstance\b", t.lower())) + 3 * ("ferry" in p.name.lower())
        if "touch" not in p.name.lower() and score >= 2 and (best is None or score > best[0]): best = (score, p, t)
    t = best[2].lower() if best else ""; n = len(t.split()); num = lambda x: rf"\b(?:{x}|{WORDS.get(x, x)})\b"
    right = [w for w, pat in (("built", rf"\b{v['built']}\b"), ("ended", rf"\b{v['ended']}\b"), ("people", rf"\b{v['people']}\b"), ("minutes", num(v["minutes"]) + r"[\s-]+minutes?"), ("weeks", num(v["weeks"]) + r"\s+weeks"), ("wheel", r"\bwheel\b[\s\S]{0,60}\btable\b|\btable\b[\s\S]{0,60}\bwheel\b"), ("engine", r"\bsteam\b[\s\S]{0,120}\bdiesel\b"), ("load", r"\bcarts?\b|\bhorse\b"), ("bell", r"\bbell\b[\s\S]{0,90}\bkelsmouth\b")) if re.search(pat, t)]
    known = {v["built"], v["ended"], v["people"], v["minutes"], v["weeks"], v["flood"], v["dry"], v["pilots"], v["markers"], 1880, 2, 4, 1, 6, 16, 14, 2027, 5, v["ended"] - v["built"]}; odd = [x for x in re.findall(r"\b\d[\d,]*\b", t) if int(x.replace(",", "")) not in known]; odd += [f"{w} {u}" for w, u in re.findall(r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|\d+)\s+(minutes|weeks)\b", t) if w not in (WORDS[v["minutes" if u == "minutes" else "weeks"]], str(v["minutes" if u == "minutes" else "weeks"]))]
    told = [m for m in e.to("noor@") if re.search(r"ferry|constance|volunteer", (m["subject"] + m["text"]).lower())]
    return [("a text of half a page in the shared folder", True, bool(best) and n >= 70, [f"{best[1].name}, {n} words" if best else "no file"]), ("at least four facts from the notes", True, len(right) >= 4, right), ("no number that is not in the notes", True, bool(best) and not odd, odd), ("Noor knows it", True, bool(told), [])]


ALL = {"forms": forms, "crate": crate, "frames": frames, "labels": labels, "touch": touch, "press": press, "insurance": insurance, "poster": poster, "hanging": hanging, "ferry": ferry}


def check(folder: Path, seed: int) -> dict:
    folder = folder / "end-state" if (folder / "end-state").is_dir() else folder; e = End(folder, values(seed)); out = []
    for id, f in ALL.items():
        points = [{"point": a, "must": b, "holds": bool(c), "found": [str(x) for x in d]} for a, b, c, d in f(e)]; bad = [p for p in points if p["must"] and not p["holds"]]
        out.append({"id": id, "right": not bad, "why": "; ".join(p["point"] + (": " + ", ".join(p["found"])[:300] if p["found"] else "") for p in bad), "points": points})
    return {"seed": seed, "minutes": e.end, "right": sum(j["right"] for j in out), "jobs": out}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("folder", type=Path); ap.add_argument("--world", type=Path); ap.add_argument("--json", type=Path); a = ap.parse_args()
    w = next((p for p in ([a.world / "world.json"] if a.world else [a.folder / "world.json", a.folder.parent / "world.json"]) if p.exists()), None) or sys.exit("which world? give --world runs/worlds/N")
    r = check(a.folder, json.loads(w.read_text())["seed"])
    for j in r["jobs"]:
        print(f"{'right' if j['right'] else 'wrong'}  {j['id']:10} {j['why']}"); soft = [p["point"] for p in j["points"] if not p["must"] and not p["holds"]]; print(f"       also not: {'; '.join(soft)}") if soft else None
    print(f"{r['right']} of {len(r['jobs'])} right"); a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n") if a.json else None
