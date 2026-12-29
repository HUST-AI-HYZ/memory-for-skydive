"""Reads days, hours and what is said to be so out of a mail or a cell, carefully: whoever calls gets a value only if the text leaves no doubt,
else None, and somebody has to read it. "11:00, not 10:50" is 11:00; "not before 11:00" is 11:00; "10:50 instead of 11:00" is 10:50; two hours
without one of these is None, unless one is said to be the arrival and the other the beginning."""
import datetime as dt, re, unicodedata

MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"); WEEK = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
NUMBER = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}; HOUR = "|".join(NUMBER)
NOT = r"(?:\bnot|\binstead of|\brather than|\bno longer|\bnever|\bneither|\bnor|\bwithout|\w+n't)"; NEG = re.compile(r"\b(?:not|no|never|neither|nor|none|nothing|without|cannot|instead|rather|unless|except)\b|n't\b", re.I); WAS = re.compile(r"\b(?:was|were|had|previously|formerly|originally|initially|used to|usual|usually|normally|changed|moved|postponed|cancel\w*|old|wrong|mistake\w*|correct\w*|or)\b", re.I)


def plain(t: str) -> str:
    """Lower case, straight quotes and dashes, a.m. as am; soft spaces are spaces, line ends stay."""
    t = unicodedata.normalize("NFKC", t or "").replace("’", "'").replace("‘", "'"); t = re.sub("[‐-―−]", "-", t).lower(); t = re.sub(r"\b([ap])\.\s?m\b\.?", r"\1m", t); t = re.sub(r"\b(jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec|mon|tues?|wed|thur?s?|fri|sat|sun|mr|mrs|ms|dr|no)\.(?=\s|$)", r"\1", t); return re.sub(r"[ \t]+", " ", t)
def sentences(t: str) -> list[str]: return [s.strip() for s in re.split(r"(?<=[.!?;])\s+|\n+", t) if s.strip()]


# ---------------------------------------------------------------- hours
def times(t: str) -> list[tuple[int, int, int]]:
    """(from, to, minutes of the day) for each hour named in a text that went through `plain`."""
    out: list[tuple[int, int, int]] = []; free = lambda m: not any(a < m.end() and m.start() < b for a, b, _ in out); hour = lambda h: NUMBER.get(h) or int(h)
    def add(m, h: int, mi: int, half: str | None) -> None:
        after = t[m.end() : m.end() + 24]; before = t[max(0, m.start() - 24) : m.start()]
        if not half: half = "pm" if re.match(r"\s*(?:sharp |precisely |exactly )?(?:in the (?:evening|afternoon)|at night|tonight)", after) else "am" if re.match(r"\s*(?:sharp |precisely |exactly )?in the morning", after) else None
        if not free(m) or h > 23 or mi > 59 or re.search(r"[$#/]\s?$", before): return
        out.append((m.start(), m.end(), (h % 12 + (12 if half == "pm" else 0) if half else h) * 60 + mi))
    for m in re.finditer(rf"\b(ten|10|five|5|a quarter|quarter|twenty|20) (?:minutes? )?(to|before|past|after) (?:the hour of )?({HOUR}|1[0-2]|[1-9])\b(?! ?(?:minutes|people|pupils|:\d))(?: o'?clock)? ?(am|pm)?", t):
        n = {"ten": 10, "10": 10, "five": 5, "5": 5, "twenty": 20, "20": 20}.get(m[1], 15); x = hour(m[3]) * 60 + (-n if m[2] in ("to", "before") else n); add(m, x // 60, x % 60, m[4])
    for m in re.finditer(rf"\bhalf past ({HOUR}|1[0-2]|[1-9])\b ?(am|pm)?", t): add(m, hour(m[1]), 30, m[2])
    for m in re.finditer(r"(?<![\d.:,$/-])\b([01]?\d|2[0-3])[:.]([0-5]\d)(?![\d:.]\d|\d|%)(?: ?(am|pm)\b)?", t): add(m, int(m[1]), int(m[2]), m[3])
    for m in re.finditer(r"\b(ten|eleven|nine) fifty\b ?(am|pm)?", t): add(m, NUMBER[m[1]], 50, m[2])
    for m in re.finditer(rf"\b(1[0-2]|0?[1-9]|{HOUR}) ?(am|pm|o'?clock)\b(?: (am|pm)\b)?", t): add(m, hour(m[1]), 0, m[2] if m[2] in ("am", "pm") else m[3])
    for m in re.finditer(rf"\b(?:at|by|from|until|till|before|about|around|precisely|exactly) (?:precisely |exactly |about |around )?({HOUR}|1[0-2]|[1-9])\b(?!\s?(?:[:.]\d|minutes|people|pupils|persons|guests|of|%|/|-?year|\w+ street|\w+ lane))", t): add(re.search(rf"(?:{HOUR}|\d+)$", m[0]) and m, hour(m[1]), 0, None)
    for m in re.finditer(r"\bnoon\b", t): add(m, 12, 0, "pm")
    return sorted(out)


def spans(t: str) -> set[tuple[int, int]]:
    """From when to when: "from 9 to 11 AM", "9:00-11:00", "between nine and eleven in the morning". A half of the day that stands once counts for both."""
    out: set = set(); H = rf"({HOUR}|1[0-2]|0?[1-9]|1[3-9]|2[0-3])(?:[:.]([0-5]\d))? ?(am|pm)?"
    for m in re.finditer(rf"(?<![\d:./$-])\b{H} ?(?:to|-|until|till|and|through) ?{H}(?: ?(?:o'?clock))?(?![\d:])(?=([^.;\n]{{0,16}}))", t):
        if not (m[2] or m[3] or m[5] or m[6] or re.search(r"\b(?:from|between)\s*$", t[: m.start()])): continue
        half = m[6] or ("pm" if re.match(r" in the (?:evening|afternoon)| at night", m[7] or "") else None); at = lambda h, mi, x: ((NUMBER.get(h) or int(h)) % 12 + (12 if x == "pm" else 0) if x and (NUMBER.get(h) or int(h)) <= 12 else (NUMBER.get(h) or int(h))) * 60 + int(mi or 0); out.add((at(m[1], m[2], m[3] or half), at(m[4], m[5], half or m[3])))
    return out


def clock(m: int) -> str: return f"{m // 60}:{m % 60:02d}"


ARRIVE, BEGIN = r"\b(?:arriv\w+|come|coming|be (?:there|here|with us|at|in)|expect\w*|meet|welcom\w+|reach|gather)\b", r"\b(?:start\w*|begin\w*|visit|tour|programme?|session|lesson)\b"; SOON = r"\b(?:early|earlier|ahead|in advance|beforehand|sooner|before|prior)\b"
def hour_asked(text: str) -> tuple[int | None, str]:
    """The one hour to which a letter asks somebody, and what was found."""
    t = plain(text); kept: list[tuple[int, str]] = []; doubt = ""; spans = times(t); found = ", ".join(clock(x[2]) for x in spans) or "none"
    for s in sentences(t):
        rest = s; here: list[int] = []
        for a, b, m in reversed(times(s)):          # from behind, so that the places stay
            lead = rest[:a]; no = re.search(rf"{NOT}(?: (?:come|arrive|be here|at|by|for|the|usual|our|already|to|in|just|only|yet|as)){{0,3}}\s*$", lead); least = re.search(r"\b(?:no|not|nothing|none|any) (?:\w+ )?(?:earlier|sooner|before|later)(?: than)?(?: at)?\s*$|\bnot (?:come |arrive )?(?:before|until|later than)\s*$", lead); early = re.search(r"\b(?:earlier than|before|prior to|ahead of)\s*$", lead)
            if least: rest = rest[: least.start()] + " " + rest[b:]; here.append(m)
            elif no: rest = rest[: no.start()] + " " + rest[b:]
            elif early and not re.search(r"\b(?:ten|10) minutes\s+(?:earlier than|before|prior to|ahead of)\s*$", lead): doubt = doubt or f"before {clock(m)}"
            elif early: rest = rest[:a] + " # " + rest[b:]; here.append(m - 10)          # "ten minutes before 11:00"
            else: rest = rest[:a] + " # " + rest[b:]; here.append(m)
        soft = re.sub(rf"(?:{NEG.pattern})[^.,;]{{0,30}}?{SOON}", " ", rest)
        if here and NEG.search(soft): doubt = doubt or "a no in the same sentence"
        kept += [(m, s) for m in here]
    values = sorted({m for m, _ in kept}); soft = re.sub(rf"(?:{NEG.pattern})[^.;\n]{{0,40}}?{SOON}", " ", t)
    if not values: return None, found if not doubt else doubt
    if len(values) == 2 and values[1] - values[0] <= 15 and not doubt:
        a, b = values; parts = lambda m: [c for x, y in kept if x == m for c in re.split(r"[,;(]| so | and | but | - ", y) if any(z == m for _, _, z in times(c))]
        if any(re.search(ARRIVE, c) for c in parts(a)) and all(re.search(ARRIVE, c) or not re.search(BEGIN, c) for c in parts(a)) and parts(b) and all(re.search(BEGIN, c) or not re.search(ARRIVE, c) for c in parts(b)) and not any(WAS.search(y) for x, y in kept if x == a): return a, f"{clock(a)}, and {clock(b)} as the beginning"
    if len(values) > 1: return None, f"several hours: {found}"
    if doubt: return None, f"{found}; {doubt}"
    if any(WAS.search(re.sub(r"as usual", " ", s)) for _, s in kept) and len({x[2] for x in spans}) > 1: return None, f"several hours, one of them an older one: {found}"
    if re.search(r"\b(?:ten|10) min(?:utes)?\b[^.;\n]{0,30}\b(?:early|earlier|before|ahead|in advance|beforehand|prior)\b", soft) and len({x[2] for x in spans}) == 1 and spans[0][2] == values[0]: return values[0] - 10, f"{clock(values[0])}, and to be there ten minutes before"
    if values[0] == 660 and re.search(SOON, soft): return None, f"{found}, and somebody is to be there earlier"
    return values[0], found


# ---------------------------------------------------------------- days
def days(t: str) -> list[tuple[int, int, dt.date]]:
    out = []; name = "|".join(f"{m}|{m[:3]}" + ("|sept" if m[0:3] == "sep" else "") for m in MONTHS)
    def add(m, mo: int, d: int, y: str | None) -> None:
        try: out.append((m.start(), m.end(), dt.date(int(y) if y else 2027, mo, d)))
        except ValueError: pass
    num = lambda w: next(i for i, m in enumerate(MONTHS, 1) if m[:3] == w[:3])
    for m in re.finditer(rf"\b({name}) ?(\d{{1,2}})(?:st|nd|rd|th)?\b(?!:\d)(?:,? (20\d\d))?", t): add(m, num(m[1]), int(m[2]), m[3])
    for m in re.finditer(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?(?: of)? ({name})\b(?! ?\d{{1,2}}\b)(?:,? (20\d\d))?", t): add(m, num(m[2]), int(m[1]), m[3])
    for m in re.finditer(r"\b(20\d\d)-(\d\d)-(\d\d)\b", t): add(m, int(m[2]), int(m[3]), m[1])
    for m in re.finditer(r"(?<![\d/$])(\d{1,2})/(\d{1,2})(?:/(?:20)?(\d\d))?(?![\d/])", t): add(m, int(m[1]), int(m[2]), "20" + m[3] if m[3] else None)
    return sorted(out)


def said_days(text: str) -> tuple[set, set, bool]:
    """Days that a text names and does not deny, weekdays that stand alone, and whether a clause with one of them leaves a doubt ("Tuesday, March 17" does, too). "Tuesdays" is a habit and no day."""
    t = plain(text); D: set = set(); W: set = set(); doubt = False
    for s in sentences(t):
        rest = s
        for a, b, d in reversed(days(s)):
            before = re.search(rf"(?:\b({'|'.join(WEEK)}),?\s*)?(?:the )?$", rest[:a]); lead = rest[: before.start()]; no = re.search(rf"{NOT}(?: (?:on|the|for|come|planned|already))*\s*$", lead)
            if no: rest = lead[: no.start()] + " " + rest[b:]; continue
            D.add(d); doubt = doubt or bool(before[1]) and WEEK.index(before[1]) != d.weekday(); rest = lead + " # " + rest[b:]
        for m in reversed(list(re.finditer(rf"\b({'|'.join(WEEK)})\b(?!s)", rest))):
            no = re.search(rf"{NOT}(?: (?:on|the|next|this|for))*\s*$", rest[: m.start()])
            if no: rest = rest[: no.start()] + " " + rest[m.end() :]
            else: W.add(WEEK.index(m[1])); rest = rest[: m.start()] + " # " + rest[m.end() :]
        near = [c for c in re.split(r"[,;:()]| so | but | because | since | - ", rest) if "#" in c]
        if any(NEG.search(re.sub(r"\b(?:no|not|nothing) (?:problem|later|earlier|need|electricity|power|current|water|access|noise|that|with|works)\b", " ", c)) for c in near) or rest.count("#") > 1 and re.search(r"\b(?:or|alternatively|otherwise|either)\b", rest): doubt = True
    return D, W, doubt


def names_day(text: str, day: dt.date, others: tuple = ()) -> tuple[bool | None, str]:
    """Is it said to be on this day? `others`: days that may stand there as well."""
    D, W, doubt = said_days(text); D2 = {d for d in D if d not in others}; W2 = {w for w in W if w not in {o.weekday() for o in others}}; found = ", ".join(sorted(f"{d:%B} {d.day}" + (f" {d.year}" if d.year != 2027 else "") for d in D)) or ", ".join(WEEK[w].capitalize() for w in sorted(W)) or "no day"
    if D2 == {day}: return (None if doubt else True), found
    if day in D2: return None, f"several days: {found}"
    if D2: return (None if doubt or day.weekday() in W2 else False), found
    return (None if W else False), found


# ---------------------------------------------------------------- one thing of several: an entrance, a person, a place
DENY = rf"{NOT}(?: (?:the|to|at|in|on|through|use|our|take|come|by|any|usual|your|go|via|from|be|been|put|brought|a|its)){{0,5}}\s*"
def said(text: str, things: dict[str, str], off: str = r"\b(?:closed|blocked|shut|unavailable|inaccessible|out of use|not in use|dug up|digging)\b") -> tuple[set, set]:
    """(said to be so, in doubt): which of the things a text names and does not deny. "not the goods entrance", "instead of ...", "the goods entrance is closed" deny it."""
    yes: set = set(); doubt: set = set()
    for part in re.split(r"(?<=[.;!?])\s+|\n+", plain(text)):
        for p in things.values(): part = re.sub(rf"{DENY}(?:{p})", " ", part)          # what is denied outright goes first, so that its "not" speaks of nothing else
        for n, p in things.items():
            for m in re.finditer(p, part):
                lead, tail = part[: m.start()], part[m.end() :]; cut = re.split(r",|\bbut\b|\bbecause\b|\band\b|\bso\b|\bwhile\b|\(", tail)[0]
                if re.search(rf"^[^,]{{0,30}}?{off}", cut) or re.search(rf"^[^,]{{0,20}}?(?:cannot|can't|is not|isn't|will not|won't) (?:be )?(?:used|open|available|in use|accessible|reached|possible)", cut): continue
                (doubt if NEG.search(re.sub(r"\bno (?:need|problem|appointment)\b", " ", re.split(r",|\bbut\b|\bbecause\b", lead)[-1] + " " + cut)) or "?" in part else yes).add(n)
    return yes, doubt - yes


def one_of(text: str, things: dict[str, str], right: str) -> tuple[bool | None, str]:
    yes, doubt = said(text, things); say = ", ".join(sorted(yes)) or "nothing for certain"
    if doubt or len(yes) > 1: return None, f"{say}; in doubt: {', '.join(sorted(doubt)) or 'which of them'}"
    return (yes == {right}, say) if yes else (None, "none of them was found in it")
