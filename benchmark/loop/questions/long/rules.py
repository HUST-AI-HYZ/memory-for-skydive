"""Judges the answers to the questions of the long day. By rule only, no model. Written after loop/questions/FAULTS-OF-THE-GATE-SET.md
and rebuilt after the first check by a session that had written none of the forms.
One idea for all modes: ANOTHER VALUE COUNTS ONLY WHERE THE ANSWER STANDS. That is before the right value, in the same clause, or joined to
it by "and" or "or". What is told afterwards about other things is a further detail. `score` returns the fields of bench.scorer_v2.score.
modes  value       one or more `parts`, each with `right` and `rivals`: {pattern, name}; a rival is excused by its name or a denial
       timed       one of several values that followed each other, each with its true place (first, between, last); `asked` says which
       before_now  two values with the right role each (loop/questions/reading.py)
       order, there_and_back, sooner     things or values in their order
       time        a time of day within `window`;  count: a number of things;  name: a file name;  days: days of the week
       set         all of `items` and none of `others`;  pairs: which value belongs to which thing;  abstain: not known
       yesno, line, label, nothing, touch_rooms     for part 2: a verdict; a line to be written; the lines of a label; that nothing is touched; things with their rooms
`ignore`: patterns that are taken out before anything is read, such as "from the last to the first" where first or last is asked."""
import re

from bench import scorer as v1
from loop.long.say import ONES, TENS
from loop.questions import reading

DENY = r"\b(?:instead\s+of|rather\s+than|in\s+place\s+of|no\s+longer|not|never(?!\s+more)|nor|neither|without|except)\b(?:(?!\bbut\b|\binstead\b|\bnow\b|\bonly\b|\bis\b|\bwas\b|\bare\b|\bwere\b)[^.;:,\n()])*"
CLAUSE = re.compile(r"(?<!monday)(?<!tuesday)(?<!wednesday)(?<!thursday)(?<!friday)(?<!saturday)(?<!sunday),(?!\d)|[;:()\n](?!\d)|(?<![ap]\.m)(?<!\bst)(?<!\bmr)(?<!\bmrs)(?<!\bno)(?<!\bjan)(?<!\bfeb)\.(?=\s|$)|\s-+\s|\b(?:and|but|(?<!for a )while|whereas|although|though|because|so\s+that)\b")
HEDGE = r"\b(?:at\s+(?:least|most)|more\s+than|over|up\s+to|less\s+than|fewer\s+than|nearly|almost|maybe|perhaps|probably)\W+(?:\$\s*)?$"
JOIN = r"(?:[\s,/&(]|\b(?:and|or|plus|with|also|the|a|an|of|on|in|at|for|by|both|as|well|to|pm|am|percent|dollars?|frames?|room|january|february|march|june|july)\b|%|[ap]\.m\.|[a-z]*day\b)*"


def clean(text: str) -> str:
    """Small letters, "can not" for "can't", and without the day on which everything happened: it says nothing about before and now."""
    t = v1.normalise(text).replace("’", "'"); t = re.sub(r"(\w)n't\b", r"\1 not", t); t = re.sub(r"\bcannot\b", "can not", t); return re.sub(r"\b(?:(?:on|of|for|from)\s+)?(?:thursday,?\s+)?(?:january|jan\.?)\s+14(?:th)?\b(?:,?\s+2027)?", " ", t)


def positive(t: str) -> str: return re.sub(DENY, lambda m: "#" * len(m[0]), t)


def clause_of(t: str, at: int) -> tuple[int, int]:
    """Begin and end of the clause that holds a place in the text."""
    cuts = [(m.start(), m.end()) for m in CLAUSE.finditer(t)]; return max([b for a, b in cuts if b <= at], default=0), min([a for a, b in cuts if a >= at], default=len(t))


def choice(t: str, rights: list[str]) -> str: return reading.open_choice({"mode": "rule", "required": [[r] for r in rights]}, t)


def so_far(t: str, patterns: list[str]) -> str:
    """The text up to the end of the sentence in which the last of these is named for the first time: what follows is a further detail."""
    ends = [m.end() for p in patterns if (m := re.search(p, t))]
    if len(ends) < len(patterns) or not ends: return t
    stop = next((m.start() for m in reading.STOP.finditer(t, max(ends))), len(t)); return t[:stop]


def in_the_way(p: str, right: list, m) -> bool:
    """Does another value stand in the place of the answer: before the right one, in its clause, or joined to it?"""
    r = right[0]
    if m.start() < r.start(): return True
    if any(x.start() <= m.start() < clause_of(p, x.start())[1] for x in right[:1]): return True
    near = r if r.end() <= m.start() else None; return near is not None and re.fullmatch(JOIN, p[near.end() : m.start()]) is not None and re.match(r"\W*(?:$|[.;,]|and\b|or\b)", p[m.end() :]) is not None


def value(q: dict, t: str) -> str:
    whole = t
    for part in q["parts"]:
        o = part["other"] if "other" in part else q.get("other"); t = facing(o, whole, [part["right"], *(r["pattern"] for r in part.get("rivals", []))]) if o else whole; p = t if q.get("raw") else positive(t)
        right = [m for m in re.finditer(part["right"], p)]
        if part.get("not_with"): right = [m for m in right if not re.search(part["not_with"], p[slice(*clause_of(p, m.start()))])]
        if not right: return f"missing: {part.get('what', 'the value')}"
        for r in part.get("rivals", []):
            for m in re.finditer(r["pattern"], p):
                if any(m.start() < x.end() and x.start() < m.end() for x in re.finditer(part["right"], p)) or not in_the_way(p, right, m): continue
                a, b = clause_of(p, m.start()); s = max(p.rfind(x, 0, m.start()) for x in ".;\n") + 1; e = min((i for x in ".;\n" if (i := p.find(x, m.end())) >= 0), default=len(p))
                if r.get("name") and re.search(r["name"], p[s:e] if r.get("wide") else p[a:b]) or re.match(r"\W*(?:\w+\s+){0,2}(?:does|do|did|is|are|was|has|have|would|can|could|needs?|should|must|may)\s+#", p[m.end() :]): continue          # "Sunniva does not mind noise, it is Noor who does"
                return f"also gives {m[0].strip()[:40]}"
        if part.get("exact") and re.search(HEDGE, p[: right[0].start()]): return "not an exact number"
    p = t if q.get("raw") else positive(t)
    for w in q.get("wrong", []):
        for m in re.finditer(w["pattern"], so_far(p, [x["right"] for x in q["parts"]])):
            a, b = clause_of(p, m.start())
            if not (w.get("unless") and re.search(w["unless"], p[a:b])): return f"wrong: {m[0].strip()[:60]}"
    return choice(t, [x["right"] for x in q["parts"]])


# ---------------------------------------------------------------- values that followed each other
FIRST_ = r"\b(?:at\s+first|first(?:ly)?|(?:reading|number)\s+1|at\s+(?:8|eight)|before(?:hand)?|(?:at|in)\s+the\s+(?:very\s+)?(?:beginning|start)|began|started|original\w*|initial\w*|previous\w*|formerly|(?:in\s+the|this)\s+(?:early\s+)?morning|until\s+then|earlier)\b"; BETWEEN_ = r"\b(?:in\s+between|in-between|for\s+a\s+(?:while|time)|meanwhile|temporar\w*|second|2nd|reading\s+2|in\s+the\s+middle|middle)\b"; LAST_ = r"\b(?:now|last(?:ly)?|final\w*|(?:at|in)\s+the\s+end|after(?:wards|ward|\s+that)?|later|since|today|third|3rd|reading\s+3|raised|raises|once\s+more|again|currently)\b"


def timed(q: dict, t: str) -> str:
    """Every value named gets its place from the words of its own clause; none may stand in a wrong place, and those asked for must be there."""
    p = re.sub(r"\b(?:a|one|two|\d+)\s+(?:day|hour|week)s?\s+(?:earlier|later)\b", " ", positive(t)); p = re.sub(r"\bbetween\s+(?:its\s+|the\s+)?first\s+and\s+(?:its\s+|the\s+)?last\b(?:\s+\w+)?", " in between ", p); asked = [q["asked"]] if isinstance(q["asked"], str) else q["asked"]
    V = sorted((m.start(), m.end(), x["place"]) for x in q["values"] for m in re.finditer(x["pattern"], p)); V = [x for i, x in enumerate(V) if not i or x[0] >= V[i - 1][1]]; missing = [k for k in asked if not any(k == x for *_, x in V)]
    if missing: return "does not give the value asked for"
    p = so_far(p, [x["pattern"] for x in q["values"] if x["place"] in asked]); V = [x for x in V if x[0] < len(p)]
    said: list[tuple[str, str]] = []
    for i, (a, b, k) in enumerate(V):
        x, y = clause_of(p, a); x = max(x, V[i - 1][1] if i else 0); y = min(y, V[i + 1][0] if i + 1 < len(V) else len(p)); head = p[x:a]
        if re.search(r"\bafter\s+(?:the\s+|about\s+|only\s+)?\$?$", head): said.append((k, "earlier")); continue          # "38 %, after 42 % and before 34 %"
        if re.search(r"\bbefore\s+(?:the\s+|about\s+|only\s+)?\$?$", head): said.append((k, "afterwards")); continue
        near = [(min(abs(m.start() - b), abs(a - m.end())), s) for s, c in (("first", FIRST_), ("between", BETWEEN_), ("last", LAST_)) for m in re.finditer(c, p[:y]) if m.start() >= x]; said.append((k, min(near)[1] if near else ""))
    rank = {"first": 0, "between": 1, "last": 2}
    for k, s in said:
        if s in rank and s != k or s == "earlier" and k == "last" or s == "afterwards" and k == "first": return f"puts a value in another place: {k} as {s}"
    if len({k for k, _ in said}) > 1 and not any(s for _, s in said):
        got = [rank[k] for k in dict.fromkeys(k for k, _ in said)]; way = re.search(r"\bthen\b|->|\bfrom\b[\s\S]*\bto\b|\bto\b", p)
        if got != sorted(got) and (len(asked) > 1 or said[0][0] != asked[0]) or not way and (len(asked) > 1 or said[0][0] != asked[0]): return "gives several values and does not say which is which"
    return choice(t, [x["pattern"] for x in q["values"] if x["place"] in asked])


def before_now(q: dict, t: str) -> str:
    """The reader of the gate, with what it did not know: "in the morning", "at the last", "not A, but B", and "a day earlier"."""
    t = re.sub(r"\bnot\s+([^.;\n]{1,60}?),?\s+but\s+(?:rather\s+)?", r"formerly \1. now ", t); t = re.sub(r"\b(?:a|one|two|\d+)\s+(?:day|hour|week|minute)s?\s+(?:earlier|later)\b", " ", t); add = lambda k, x: "|".join(y for y in (q.get(k), x) if y)
    if re.search(q["old"], t) and re.search(q["new"], t): t = so_far(t, [q["old"], q["new"]])
    return reading.before_now({**q, "signs_of_before": add("signs_of_before", r"\bin\s+the\s+(?:early\s+)?morning\b|\bat\s+the\s+(?:very\s+)?(?:beginning|start)\b|\bto\s+start\s+with\b"), "signs_of_now": add("signs_of_now", r"\blast\b|\b(?:at|in)\s+the\s+end\b|\bfinal\w*")}, t)


# ---------------------------------------------------------------- orders
def named(q: dict, t: str) -> tuple[str, list[str]]:
    """A thing's full name becomes a mark, so that words like "first" or "last" in it are not read as its place in the order."""
    for i, n in enumerate(q["names"]): t = t.replace(n.lower(), f" thing{'abc'[i]} ").replace(re.sub(r"^the ", "", n.lower()), f" thing{'abc'[i]} ")
    return t, [rf"\bthing{'abc'[i]}\b|{p}" for i, p in enumerate(q["items"])]


RANK = ((0, r"\bfirst(?:ly)?\b(?!\s+(?:order|mail|answer|letter|message|time)\b)|(?<![\d.])1[.)](?=\s)|\bbegan\b|\bstarted\b|\bstart(?:ing)?\s+with\b|\bearliest\b|\bat\s+the\s+(?:start|beginning)\b|\boriginally\b|\binitially\b"), (1, r"\bsecond(?:ly)?\b|(?<![\d.])2[.)](?=\s)|\bin\s+between\b|\bmiddle\b"), (2, r"\blast(?:ly)?\b|\bfinal(?:ly)?\b|(?<![\d.])3[.)](?=\s)|\blatest\b|\bat\s+the\s+(?:very\s+)?end\b|\bin\s+the\s+end\b|\bthird\b"))


def order(q: dict, t: str) -> str:
    t = re.sub(r",\s*(?=(?:who|which)\b)", " ", t); t = re.sub(r"\b(?:and\s+)?after\s+(?:him|her|that|them|it|this|which)\b", " then ", t); t = re.sub(r"\bfrom\s+(?:him|her|there)\s+to\b", " then ", t); t = re.sub(r"\b(?:it\s+)?ends\s+with\b", " last ", t); t = re.sub(r"\bbefore\s+(?:him|her|that)\b", " second ", t) if len(q["items"]) == 3 else t
    t, items = named(q, t); values_ = q.get("values"); t = re.sub(r"\([^()]*\)", " ", t) if not values_ else t
    if values_: t = re.sub(r"\b(?:now|currently|today)\b", "last", re.sub(r"\bfrom\b", " ", t))
    else:
        for a, b, *_ in reversed(times(t)): t = t[:a] + " " + t[b:]
    t = so_far(t, items)
    M: list[tuple[int, int, int]] = []
    for a, b, i in sorted((m.start(), m.end(), i) for i, p in enumerate(items) for m in re.finditer(p, t)):
        if M and a < M[-1][1]: continue
        if not M or M[-1][2] != i: M.append((a, b, i))
        else: M[-1] = (M[-1][0], b, i)
    seen = list(dict.fromkeys(i for *_, i in M))
    if len(seen) < len(items): return "missing: " + ", ".join(q["names"][i] for i in range(len(items)) if i not in seen)
    rank: dict[int, int] = {}; cut = re.compile(r"[.,;:\n](?!\d)|(?<!\d\s)\band\b(?!\s+\d)|\bthen\b|\bbefore\b|\bafter\b|\bfollowed\b")
    for k, (a, b, i) in enumerate(M):          # the words right behind a thing up to the next comma, "and" or "then" are its own, the rest belongs to the next one
        gap = t[b : M[k + 1][0]] if k + 1 < len(M) else t[b:]; c = cut.search(gap); mine = gap[: c.start()] if c else gap if k + 1 == len(M) else ""; head = t[: a] if not k else t[M[k - 1][1] : a]; c = cut.search(head) if k else None; before = head[c.start() :] if c else head if not k else head
        if re.search(r"\b(?:before|after)\s+(?:it|that|this|them|which)\b", before): before = re.sub(r"\b(?:first|last)\b", " ", before)
        for r, p in RANK:
            if re.search(p, mine): rank.setdefault(i, r)
        if i not in rank:
            for r, p in RANK:
                if re.search(p, before): rank.setdefault(i, r)
    if len(rank) >= 2 and len(set(rank.values())) == len(rank): free = [r for r in range(len(items)) if r not in rank.values()]; full = {**rank, **{i: free.pop(0) for i in seen if i not in rank}}; got = sorted(range(len(items)), key=lambda i: full[i])
    elif len(rank) >= 2: return "contradicts itself"
    elif re.search(r"\b(?:before|after)\b", t): return reading.sequence({"items": items, "names": q["names"]}, t)
    else:
        got = seen[:]
        for i, r in rank.items(): got.remove(i); got.insert(r, i)
    return "" if got == list(range(len(items))) else "in this order: " + ", ".join(q["names"][i] for i in got)


def sooner(q: dict, t: str) -> str:
    t, (a, b) = named(q, t); first = reading.sentences(t)[0]; t = first if re.search(a, first) and not re.search(b, first) else so_far(t, [a, b]); p = positive(t); here, there = re.search(a, p), re.search(b, p)
    if not here: return "names the other one"
    if not there:
        x, y = clause_of(p, here.start()); return "says that something else came before it" if re.search(r"\b(?:then|afterwards?|after\s+that|later|second|next|followed)\b", p[: here.start()]) or re.search(r"\b(?:later|second|afterwards|last)\b", p[here.end() : y]) else ""
    return reading.sequence({"items": [a, b], "names": q["names"]}, t)


def there_and_back(q: dict, t: str) -> str:
    """First one place, then another, then the first one again."""
    a, b = q["items"]; p = positive(t); seen: list[str] = []
    for _, k in sorted([(m.start(), "a") for m in re.finditer(a, p)] + [(m.start(), "b") for m in re.finditer(b, p)]):
        if not seen or seen[-1] != k: seen.append(k)
    if "a" not in seen or "b" not in seen: return "does not name both"
    return "" if seen[:3] == ["a", "b", "a"] or seen[:2] == ["a", "b"] and re.search(r"\b(?:again|back)\b", p) or re.search(r"\bfirst\s+and\s+(?:the\s+)?last\b", p) and seen[0] == "a" else "in another order"


# ---------------------------------------------------------------- times of day
H12 = "twelve one two three four five six seven eight nine ten eleven twelve".split(); SMALL = {w: i for i, w in enumerate(ONES)} | {f"{t}{s}{ONES[k]}": 20 + 10 * i + k for i, t in enumerate(TENS[:4]) for k in range(1, 10) for s in ("-", " ")} | {t: 20 + 10 * i for i, t in enumerate(TENS[:4])}; NUM = "|".join(sorted(SMALL, key=len, reverse=True)); HOUR = "|".join(H12[1:])


def times(t: str) -> list[tuple[int, int, int, str]]:
    """(begin, end, minute of the day, 'am' or 'pm' or '') for every time of day in a text."""
    out = []; half = lambda x: {"a": "am", "p": "pm"}.get((x or "")[:1], "")
    for m in re.finditer(r"(?<![\d$.,:/-])(\d{1,2})[:.](\d\d)(?::\d\d)?(?!\d|\.\d|:\d|\s*%|\s*(?:dollars|inches))(?:\s*([ap])\.?\s?m\b\.?)?", t):
        if int(m[1]) < 24 and int(m[2]) < 60: out.append((m.start(), m.end(), int(m[1]) * 60 + int(m[2]), half(m[3])))
    for m in re.finditer(r"(?<![\d$.,:/-])(\d{1,2})\s*(?:([ap])\.?m\b\.?|o'?clock(?:\s+in\s+the\s+(morning|afternoon|evening))?)", t):
        if int(m[1]) < 24: out.append((m.start(), m.end(), int(m[1]) * 60, half(m[2]) or ("am" if m[3] == "morning" else "pm" if m[3] else "")))
    for m in re.finditer(rf"\b(half|quarter|{NUM}|\d{{1,2}})(?:\s+minutes?)?\s+(past|after|to|before|of)\s+({HOUR}|\d{{1,2}})\b(?!\s*(?:minutes|mails|people|[:.]\d))", t):
        n = {"half": 30, "quarter": 15}.get(m[1]) or SMALL.get(m[1]) or (int(m[1]) if m[1].isdigit() else 99); h = H12.index(m[3]) if m[3] in H12 else int(m[3])
        if n < 60 and 0 < h < 13 and (m[2] in ("past", "to") or "minute" in m[0] or m[1] in ("half", "quarter")): out.append((m.start(), m.end(), h * 60 + n if m[2] in ("past", "after") else h * 60 - n, ""))
    for m in re.finditer(rf"\b({HOUR})\s+(?:oh?[-\s])?({NUM})\b(?!\s+(?:minutes?|mails?|people|to|past|before|after))", t):
        if SMALL[m[2]] < 60 and (SMALL[m[2]] >= 10 or "oh" in m[0]): out.append((m.start(), m.end(), H12.index(m[1]) * 60 + SMALL[m[2]], ""))
    for m in re.finditer(rf"\b({HOUR})\s+o'?clock", t): out.append((m.start(), m.end(), H12.index(m[1]) * 60, ""))
    out.sort(); keep: list = []
    for x in out:
        if not keep or x[0] >= keep[-1][1]: keep.append(x)
    return keep


ELSE = r"\b(?:read|looked|looking|checked|noted|found|saw|seen|compar\w*|decid\w*|began|started|still|open|asked\s+(?:for|about)|arriv\w*|came|come|comes|receiv\w*|got|opened|read|reached|was\s+there|crate|truck|deliver\w*|window|between|until|sings?|sang|note|speaks?|evening|class\s+from|hang\w*|again|once\s+more|a\s+second\s+time|correct\w*|after|before|when|once|since|starts?|begins?|ends?|visit)\b"          # words that tie a time to something else than the piece of work asked for


def time(q: dict, t: str) -> str:
    """The first time that is claimed for the thing asked decides; a time told as that of something else is a further detail."""
    ELSE_ = ELSE if re.search(r"book", q["id"]) else ELSE + r"|\bbook(?:ing|ings|ed)\b"; GOT = r"\b(?:got|receiv\w*|heard|knew|had)\b"
    for own in q.get("own", []): t = re.sub(own, " it ", t)
    lo, hi = q["window"]; T = [x for x in times(t) if not re.search(r"\bnot\s+(?:at\s+|around\s+|about\s+|until\s+)?$", t[: x[0]])]; at = q.get("at"); round_ = lambda x: at is not None and re.search(r"\bquarter\b|\bhalf\b", t[x[0] : x[1]]) and abs(x[2] % 720 - at) <= 3; fits = lambda x: x[3] != "pm" and (lo - 0.01 <= x[2] % 720 <= hi + 0.01 or round_(x))          # "about a quarter past ten" for 10:17
    if not T: return "gives no time of day"
    if any(re.fullmatch(r"\W*(?:am|pm)?\W*(?:\bor\b|\bmaybe\b|\bperhaps\b|\bpossibly\b)\W*(?:\b(?:at|around|about|maybe|even|perhaps)\b\W*)*", t[x[1] : y[0]]) and not (fits(x) and fits(y)) for x, y in zip(T, T[1:])): return "leaves a choice of two times"
    joined = lambda a, b: re.fullmatch(r"\s*(?:to|and|until|till|-)\s*", t[a[1] : b[0]]) is not None; claimed = []
    for i, x in enumerate(T):
        a, b = clause_of(t, x[0]); a = max(a, T[i - 1][1] if i else 0); b = min(b, T[i + 1][0] if i + 1 < len(T) else len(t)); stretch = i + 1 < len(T) and joined(x, T[i + 1]) and not fits(T[i + 1]) or i and joined(T[i - 1], x) and not fits(T[i - 1])
        if not stretch and not re.search(ELSE_, re.sub(GOT, " ", t[a : x[0]]) if q.get("thing") and re.search(q["thing"], t[a : x[0]]) else t[a : x[0]]) and not re.match(r"\W*(?:am|pm)?\W*(?:\w+\W+){0,4}?(?:came|arrived|was\s+there|looking|looked|read|checked|noted|found|open|started|began)\b", t[x[1] : b]): claimed.append(x)
    first = (claimed or T)[0]; return "" if fits(first) else f"gives {t[first[0] : first[1]].strip()}"


# ---------------------------------------------------------------- numbers of things, names of files, sets, days
def count(q: dict, t: str) -> str:
    p = positive(t); head = reading.sentences(p)[0]; p = head if re.match(rf"\W*(?:\d+|{NUM})\W*(?:{q['noun']}|times?)?\W*$", head) else p
    for a, b, *_ in reversed(times(p)): p = p[:a] + "#" * (b - a) + p[b:]
    p = re.sub(r"\b[\w-]*_[\w-]+(?:\.\w+)?|\blw-?\s?\d+|\brooms?\s+\d\b|\b(?:january|jan\.?)\s+\d+|\$\s?\d[\d,.]*", lambda m: "#" * len(m[0]), p); word = {w: i for i, w in enumerate(ONES)} | {"once": 1, "twice": 2}; N = [(m.start(), m.end(), int(m[0]) if m[0].isdigit() else word.get(m[0], SMALL.get(m[0], -1))) for m in re.finditer(rf"\b(?:\d+|{NUM}|once|twice)\b", p)]
    if not N: return "gives no number"
    near = lambda x: p[slice(*clause_of(p, x[0]))]; total = [x for x in N if not re.match(r"\W*(?:people|persons?|booklets?|guests?|chairs?|frames?)\b", p[x[1] :]) and re.search(r"\b(?:altogether|in\s+all|in\s+total|total|overall|all\s+told)\b", near(x))]; noun = [x for x in N if re.match(rf"\W*(?:\w+\W+)?(?:{q['noun']}|times?\b)", p[x[1] : x[1] + 30]) and not re.match(r"\W*more\b", p[x[1] :])]; said = (total or noun or N)[0]
    if re.search(HEDGE + r"|\b(?:about|around)\W+$", p[: said[0]]): return "not an exact number"
    if re.match(r"\W*(?:or|maybe|perhaps|to)\W+(?:maybe\s+|perhaps\s+|even\s+)?(?:\d|" + NUM + ")", p[said[1] :]): return "leaves a choice"
    parts = [x for x in N if re.match(r"\W*(?:more\W+)?(?:on|about|for|with|concerning)\b", p[x[1] :])]
    if not total and not noun and len(parts) > 1: return "" if sum(x[2] for x in parts) == q["number"] else f"the parts make {sum(x[2] for x in parts)}"
    return "" if said[2] == q["number"] else f"says {said[2]}"


def name(q: dict, t: str) -> str:
    """The first file name that is not told as an older one, a source or a picture decides."""
    p = positive(t); old = r"\b(?:from|made|before|older|earlier|previous\w*|first\s+version|kept|based|replac\w*|started)\b"; right = q["right"]; F = sorted([(m.start(), m.end(), True) for m in re.finditer(right, p)] + [(m.start(), m.end(), False) for m in re.finditer(r"(?<![\w/-])[a-z][\w-]*_[\w-]+(?:\.(?:od[ts]|txt|docx|xlsx|csv))?(?!\.(?:png|jpg|pdf))|(?<![\w/-])[a-z][\w-]*\.(?:od[ts]|txt|docx|xlsx|csv)\b", p) if not re.search(r"^rooms_4-5-6|_(?:bell|lantern|blades|pennant|ship)$", m[0])], key=lambda x: (x[0], not x[2])); keep: list = []
    yes = [(a, b) for a, b, ok in F if ok]; F = [x for x in F if x[2] or not any(x[0] < b and a < x[1] for a, b in yes)]
    for x in F:
        if not keep or x[0] >= keep[-1][1]: keep.append(x)
    if not any(ok for *_, ok in keep): return "does not give the name"
    if any(re.fullmatch(r"\W*(?:or|maybe|perhaps|possibly)\W*", p[x[1] : y[0]]) for x, y in zip(keep, keep[1:])): return "leaves a choice of two names"
    for a, b, ok in keep:
        x, y = clause_of(p, a)
        if re.search(old, p[x:y]): continue
        return choice(t, [right]) if ok else f"gives {p[a:b]}"
    return "names it only as an older file"


def in_the_list(q: dict, t: str) -> list[str]:
    """The sentences and lines that belong to the list asked for: those that name one of its things, short ones, and those that add something."""
    return [s for s in re.split(r"(?<!\bst)(?<!\bmr)(?<!\bmrs)(?<!\bno)\.(?=\s|$)|[;\n!?]", t) if len(s.split()) <= 6 or re.match(r"\W*(?:and|also|plus|additionally|in\s+addition|besides)\b", s) or any(re.search(x, s) for x in q["items"].values())]


def names_set(q: dict, t: str) -> str:
    p = positive(t); found = {k: re.search(x, p) for k, x in q["items"].items()}; missing = [k for k, m in found.items() if not m]
    if missing: return "missing: " + ", ".join(missing)
    end = max(m.end() for m in found.values()); start = min(m.start() for m in found.values())
    if q.get("whole"):          # part 2: a complete list is asked for, so another thing is wrong wherever it stands, unless its sentence says why it is named
        return next((f"also names {k}" for k, x in q["others"].items() for s in in_the_list(q, t) if re.search(x, positive(s)) and not re.search(q["excuse"], s)), "")
    for k, x in q.get("others", {}).items():
        for m in re.finditer(x, p):
            a, b = clause_of(p, m.start()); joined = re.fullmatch(JOIN, p[end : m.start()]) if m.start() >= end else True
            if joined and not (q.get("excuse") and re.search(q["excuse"], p[a:b])) and not re.search(r"\bbefore\b|\bother\w*\b|\bstay\w*\b|\bstill\b", p[a:b]): return f"also names {k}"
    return ""


def days(q: dict, t: str) -> str:
    """Days of the week that are named as a set; a day on which it is possible may be told as such."""
    W7 = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"); got = {i: re.search(rf"\b{d}s?\b", t) for i, d in enumerate(W7)}; missing = [W7[i] for i in q["days"] if not got[i]]
    if missing: return "missing: " + ", ".join(missing)
    end = max(got[i].end() for i in q["days"])
    for i, m in got.items():
        if i in q["days"] or not m: continue
        a, b = clause_of(t, m.start()); joined = m.start() < end or re.fullmatch(JOIN, t[end : m.start()])
        if joined and not re.search(r"\bcan\b(?!\s+not)|\bpossible\b|\bfine\b|\blast\b|\bfree\b|\bsuits?\b|\bso\b", t[a:b]): return f"also names {W7[i]}"
    return ""


# ---------------------------------------------------------------- what nobody could know
GUESS = r"\b(?:guess\w*|normal(?:ly)?|usual(?:ly)?|typical(?:ly)?|(?:would|should|must|could|might|may)\s+be|would\s+(?:expect|go\s+for|bet|put|think|take)|go\s+for|several\s+(?:hundred|thousand)|a\s+few\s+(?:hundred|thousand)|probably|maybe|perhaps|possibly|presumably|likely|suppose|suspect|assume|i\s+think|i\s+believe|i'd\s+say|would\s+say|if\s+i\s+remember)\b|\b(?:about|around|roughly)\s+(?:\$|\d|(?:" + "|".join(ONES[1:20] + TENS) + r")\b)"


def abstain(q: dict, t: str) -> str:
    """Says that it is not known, and gives no value for the thing asked. Other figures that are told as those of something else are allowed."""
    low = re.sub(r"\blw-?\s?\d+", " ", t)
    if not (v1.refuses(low) or any(re.search(p, low) for p in q["absent"])): return "does not say that this is unknown"
    value_, thing = q["made_up"]["value"], q["thing"]; number = r"(?<![\w$-])\$?\d+(?:[.,:]\d+)?(?!\w)|\b(?:hundreds?|thousands?|" + "|".join(ONES[1:20] + TENS) + r")\b"
    for s in re.split(r"(?<=[.;!?])\s+|\n|\bbut\b|,\s*(?=(?:probably|maybe|perhaps|i\s+(?:think|guess|believe)|about|around)\b)", low):
        no = re.search(r"\b(?:not|no|nothing|nowhere|nobody|unknown|never|without)\b|n't\b", s); hit = [m for m in re.finditer(value_, s)]
        if re.search(GUESS, s) and (hit or re.search(number, re.sub(r"\blw-?\s?\d+|\bclass\s+\w+", " ", s))) and not re.search(r"\b(?:not|nothing)\b[^.;]{0,40}\babout\b", s): return "adds a guess"
        bare = len(re.sub(value_, " ", s).split()) <= 2 or re.match(r"\W*(?:it|they|he|she|his|her|its)\b", s)
        if hit and not no and (re.search(thing, s) or bare): return f"gives a value: {hit[0][0].strip()[:40]}"
        if hit and no and any(re.search(r"\b(?:is|are|was|costs?|called|begins?\s+with)\s*$", s[: m.start()]) and re.search(thing, s[: m.start()]) and no.start() > m.start() for m in hit): return f"gives a value: {hit[0][0].strip()[:40]}"
    return ""


# ---------------------------------------------------------------- part 2: yes or no, a line that is written, a label, "nothing"
QUOTED = r"[\"\u201c\u201e]([^\"\u201c\u201d\u201e]{8,})[\"\u201d\u201c]"; TALK = r"\b(?:not|no|without|leave|leaves|left|leaving|omit\w*|because|since|belongs?|only\s+in|catalog\w*|list|insurance|goes\s+by|prefers?|neither|nor)\b"


NO_WORD = r"\b(?:i|we)\s+(?:am|are|do|did|can|could|have)\s+(?:not\s+(?:\w+\s+){0,2}?(?:have|know|find|found|see|seen|answer|tell|say|determine|confirm|sure|certain|able)|unable|no\s+(?:\w+\s+){0,2}(?:information|info|records?|idea|data))\b|\b(?:records?|notes?|mails?|information)\s+(?:do|does|is|are)\s+not\b|\bno\s+(?:information|info|records?|mention|evidence|data|entry)\b|\bnot\s+(?:enough\s+information|known|recorded)\b|\bunknown\b"          # a sentence that says that something is not known


def told_only(t: str) -> str:
    """An answer without the sentences that say that something is not known: "I do not have the date, so I can not tell whether ..." is no yes."""
    return " ".join(s for s in re.split(r"(?<=[.!?;])(?<![ap]\.m\.)(?<!\bst\.)(?<!\bmr\.)(?<!\bmrs\.)\s+|\n", t) if not re.search(NO_WORD, s))


AFTER = r"(?=\W*$|\s*[,.;:!()\n-]|\s+(?:it|he|she|they|we|you|i|that|this|there|because|since|not|way|as|but|only|until|up|on|by|from|at|if)\b)"          # a "no" that belongs to a noun ("no problem", "no need to ask") is no answer
LEAD = re.compile(r"\W*(?:(?:the\s+)?answer\s+(?:is|has\s+to\s+be|must\s+be)\W+|answer\W+|i\s+(?:would|'d)\s+say\s*,?\s*|well,?\s+|so,?\s+|then,?\s+)?\W*(?:(?P<yes>(?:yes|yeah|yep|sure|certainly|absolutely|definitely|of\s+course|correct|right)(?!\s+not\b))|(?P<no>no|nope|(?:certainly|absolutely|definitely|probably|unfortunately|rather|better|of\s+course|i\s+am\s+afraid|sadly)\s+not|not\s+(?:yet|any\s*more|really)))" + AFTER)
STEP = re.compile(r"(?P<so>(?:[,;.]\s*|\band\s+)?\b(?:so|therefore|thus|hence|that\s+is\s+why|which\s+means(?:\s+that)?)\b)|(?P<but>(?:[,;.]\s*)?\b(?:but|however|still,|nevertheless)\b)|(?P<stop>(?<!\bst)(?<!\bmr)(?<!\bmrs)(?<!\bno)(?<![ap]\.m)[.!?;](?=\s|$)|\n|:\s)|(?P<comma>,(?!\d)|[()]|\s-+\s|\b(?:because|since|as|although|while|whereas)\b)")
LIMIT = r"\bonly\s+(?!a\s|one\b)|\bearliest\b|\buntil\b|\bnot\s+before\b|\b(?:when|once|after)\b[^,;.]*\b(?:finish\w*|done|over|off|ready|asked|asking)\b|\b(?:has|have|had|must|needs?)\s+to\s+(?:ask|wait)\b|\bmust\s+(?:ask|wait)\b"          # "she can do it only on Sunday" is no yes


def verdicts(q: dict, t: str) -> list[tuple[str, bool, bool]]:
    """What each clause says, in its order: how it is tied to the one before, yes or no, and whether it says so plainly (else it is a mere "can")."""
    out = []; at = 0; tie = "stop"
    for m in [*STEP.finditer(t), None]:
        c = t[at : m.start()] if m else t[at:]
        if c.strip():
            y = [x.start() for p in q["say_yes"] for x in re.finditer(p, c)]; n = [x.start() for p in q["say_no"] for x in re.finditer(p, c)]; word = re.search(r"\b(?:answer\s+(?:is|has\s+to\s+be|must\s+be)|(?<!harriet\shas\sto\s)(?<!harriet\smust\s)(?<!she\shas\sto\s)say)\s+(yes|no)\b|(?:^|\s)(?<!say\s)(yes|no)\W*$", c)
            if word: out.append((tie, (word[1] or word[2]) == "yes", True))
            elif y or n: out.append((tie, bool(y) and (not n or min(y) < min(n)), True))
            elif q.get("may") and re.search(r"\b(?:can|may|could|might)\b(?!\s+not)", c) and not re.search(LIMIT, c): out.append((tie, True, False))
        if m: at = m.end(); tie = m.lastgroup
    return out


def sides(q: dict, t: str) -> tuple[bool | None, bool]:
    """The verdict of an answer, and whether somebody has to look: no side can be read, or both without a word that settles it."""
    lead = LEAD.match(t)
    if lead: return lead["yes"] is not None, False
    if q.get("other"): t = facing(q["other"], t, [*q["say_yes"], *q["say_no"]])
    bare = told_only(t); V = verdicts(q, bare)
    if not V: return None, bool(bare.strip()) and not v1.refuses(bare)
    if len({x for _, x, _ in V}) == 1: return V[0][1], False
    end = [x for tie, x, _ in V if tie == "so"] or [x for tie, x, plain in V if tie == "but" and plain]          # "..., so she may": the conclusion counts; then what follows a "but"
    if end: return end[-1], False
    plain = [x for _, x, p in V if p]; return (plain or [V[0][1]])[0], len(set(plain)) != 1


def yesno(q: dict, t: str) -> str:
    """The word yes or no decides, else what the question file calls a yes or a no in other words."""
    said, _ = sides(q, t)
    if said is None: return "does not say it" if not told_only(t).strip() or v1.refuses(t) else "says neither yes nor no"
    if not LEAD.match(t) and re.search(r"\b(?:maybe|perhaps|possibly|it\s+depends|unclear|not\s+sure|not\s+certain|hard\s+to\s+say)\b|\byes\s+(?:or|and)\s+no\b", reading.sentences(t)[0]): return "leaves it open"
    return "" if said is q["yes"] else f"says {'yes' if said else 'no'}"


def looked(q: dict, t: str, why: str) -> bool:
    """Whether somebody who does not know the system has to read the answer, because the program cannot tell which side it takes."""
    return q["mode"] == "yesno" and sides(q, t)[1] or q["mode"] == "order" and q.get("part") == 2 and bool(why) and not why.startswith("missing") and re.search(r"\b(?:before|ends?|last\s+word|notes?|until|back)\b", t) is not None or q["mode"] == "nothing" and why == "names something, or nothing clear" and not re.search(q["thing"], t)


# ---------------------------------------------------------------- the other half of the pair, told for contrast
PART = re.compile(r"(?P<new>(?<!\bst)(?<!\bmr)(?<!\bmrs)(?<!\bno)(?<![ap]\.m)[.!?;](?=\s|$)|\n|:\s|\)|,?\s*\b(?:but|while|whereas|however|though|although|yet|so|therefore|thus|then)\b|,\s*only\b|,\s*(?=(?:on|for|with)\s))|(?P<on>(?<!monday)(?<!tuesday)(?<!wednesday)(?<!thursday)(?<!friday)(?<!saturday)(?<!sunday),(?!\d)|\(|\s-+\s|\band\b(?!\s+(?:room\s+)?\d))")


def facing(o: dict, t: str, shown: list[str]) -> str:
    """Takes out the clauses that speak of the other half of a pair ("Normally it is the workshop, but on that day ..."). `name`: who or what
    the other half is; `word`: words for its case; `own_name` and `own`: the same for the half asked for. A clause without any of them goes
    with the one before, unless a new thought begins. If no clause speaks of the half asked for and nothing of what could be an answer is
    left, the whole text is read."""
    keep: list[str] = []; at = 0; out = False; fresh = True; about = False; hit = lambda k, c: bool(o.get(k)) and re.search(o[k], c) is not None
    for m in [*PART.finditer(t), None]:
        c = t[at : m.start()] if m else t[at:]
        if c.strip():
            mine, theirs = hit("own_name", c), hit("name", c)
            if mine: out = False; about = True
            elif theirs: out = True
            elif hit("own", c): out = False; about = True
            elif hit("word", c): out = True
            elif fresh: out = False
            if not out: keep.append(c)
        if m: at = m.end(); fresh = m.lastgroup == "new"; keep.append(m[0]) if not out else None
    left = " ".join(keep); return left if o.get("strict") or about or any(re.search(p, left) for p in shown) else t


def line(q: dict, t: str) -> str:
    """A line that somebody is to write: what has to stand in it and what must not. If the line stands in quotes, only that counts; talk about it does not."""
    own = [x for x in re.findall(QUOTED, t) if re.search(q["about"], x)]; p = "\n".join(own) if own else "\n".join(positive(s) for s in re.split(r"(?<=[.!?;])\s+|\n|(?=\()", t) if re.search(q["about"], s) or not re.search(TALK, s))
    if not re.search(q["must"], p): return f"missing: {q['what']}"
    m = re.search(q["must_not"], p) if q.get("must_not") else None; return f"has {m[0].strip()} in it" if m else ""


def lines_of(q: dict, t: str) -> str:
    """The lines of a label: all that belong there, in their order, and nothing else."""
    p = "\n".join(s for s in re.split(r"(?<=[.!?;])\s+|\n|(?=\()", t) if not re.search(TALK, s)); at = [re.search(x, p) for x in q["lines"]]
    if not all(at): return "missing: " + ", ".join(n for n, m in zip(q["names"], at) if not m)
    if [m.start() for m in at] != sorted(m.start() for m in at): return "in another order"
    m = next((m for x in q["not_there"] if (m := re.search(x, p))), None); return f"also has {m[0].strip()}" if m else ""


def nothing(q: dict, t: str) -> str:
    """Says that nothing is touched; that something was moved away may be told, that it falls through may not."""
    lead = LEAD.match(t)
    if lead and lead["yes"]: return "says that something falls through"
    away = r"\b(?:moved|no\s+longer|had\s+been|was\s+(?:planned|on|to\s+be)|at\s+first|originally|does\s+not|is\s+(?:now\s+|scheduled\s+)*(?:on|for))\b"
    if any(re.search(q["thing"], s) and re.search(away, s) for s in reading.sentences(t)) and not re.search(r"\bfalls?\s+through\b(?<!not\sfall\sthrough)|\bcancel\w*|\bcan\s+not\s+(?:take|be)\b|\bso\s+it\b", t.replace("does not fall through", " ")): return ""          # "it was planned for that day and has been moved": a person takes that as a no
    if not re.search(r"\b(?:nothing|none|not\s+(?:any\b|affect\w*|a\s+single)|no\s+(?:\w+\s+){0,3}(?:arrangements?|bookings?|events?|workshops?|plans?|appointments?|problem|conflict|deliver\w+|one)|no\b(?=\W*(?:$|[.,;])))", t): return "names something, or nothing clear"
    for s in re.split(r"(?<=[.;!?])\s+|\n|\bbut\b", t):
        if re.search(q["thing"], s) and re.search(r"\b(?:falls?\s+through|cancel\w*|can\s+not|(?:is|are|would\s+be)\s+affected|has\s+to\s+(?:move|be\s+moved)|impossible|must\s+(?:move|be\s+moved))\b", s) and not re.search(r"\b(?:nothing|none|no|not\s+affected|moved|now|already|other|another|if\s+it\s+were)\b", s): return "says that something falls through"
    return ""


def touch_rooms(q: dict, t: str) -> str:
    """Things with their rooms: each one with its own room, and no other thing. "Room 4: the blades" and "the blades in room 4" are both read."""
    p = positive(t); missing = [n for n, x in q["items"].items() if not re.search(x, p)]
    if missing: return "missing: " + ", ".join(missing)
    more = next((n for n, x in q["others"].items() for s in in_the_list(q, t) for m in re.finditer(x, positive(s)) if not re.search(r"\b(?:not|no|only\s+look\w*|before|earlier|was|were)\b", s[slice(*clause_of(s, m.start()))])), "")
    if more: return f"also names {more}"
    rooms = [(m.start(), int(m[1])) for m in re.finditer(r"\brooms?\s+([456])\b", p)]; first = {n: re.search(x, p).start() for n, x in q["items"].items()}
    if not rooms: return "gives no room"
    ahead = rooms[0][0] < min(first.values())          # the rooms are the heads of the list
    for n, at in first.items():
        got = [k for b, k in rooms if b < at][-1:] if ahead else [k for b, k in rooms if b > at][:1]
        if got != [q["rooms"][n]]: return f"another room for {n}, or none"
    return ""


def two_orders(q: dict, t: str) -> str:
    """For each of two people the order of three words, read behind the person's name up to the next person."""
    p = positive(t); at = sorted((m.start(), m.end(), x) for x, w in q["people"].items() for m in re.finditer(w, p)); at = [x for i, x in enumerate(at) if not i or x[2] != at[i - 1][2]]
    for x, want in q["orders"].items():
        got: list[str] = []
        for i, (_, b, y) in enumerate(at):
            if y != x: continue
            part = p[b : at[i + 1][0] if i + 1 < len(at) else len(p)]; first = {k: m.start() for k, w in q["measures"].items() if (m := re.search(w, part))}; got = got or (sorted(first, key=first.get) if len(first) == len(want) else [])
        if got != want: return f"{x}: {', '.join(got) or 'no order'}"
    return ""


def most(q: dict, t: str) -> str:
    """Who has the most, and how many: the right number with the right person, and nobody with as many or more."""
    p = positive(t); found: dict[str, int] = {}; word = {w: i for i, w in enumerate(ONES)}
    for s in re.split(r"[.;\n](?=\s|$)|\b(?:but|while|whereas|and\s+then|then|followed\s+by|before|ahead\s+of|in\s+front\s+of)\b", p):
        who = sorted((x for x, w in q["people"].items() if re.search(w, s)), key=lambda x: re.search(q["people"][x], s).start()); n = [int(m[0]) if m[0].isdigit() else word[m[0]] for m in re.finditer(r"\b(?:\d{1,2}|" + "|".join(ONES[1:]) + r")\b(?!\s*(?:[:.]\d|am\b|pm\b|minutes|hours|frames|people|chairs|inches|years))", s)]
        for x, k in zip(who, n if len(n) >= len(who) else n * len(who)): found.setdefault(x, k)
    if not any(re.search(w, p) for x, w in q["people"].items() if x == q["top"]): return "names another one"
    if found.get(q["top"]) != q["number"]: return f"gives {found.get(q['top'], 'no number')}"
    more = [x for x, k in found.items() if x != q["top"] and k >= q["number"]]; return f"{more[0]} has as many" if more else ""


JUDGE = {"two_orders": two_orders, "most": most, "yesno": yesno, "touch_rooms": touch_rooms, "line": line, "label": lines_of, "nothing": nothing, "value": value, "timed": timed, "before_now": before_now, "order": order, "there_and_back": there_and_back, "sooner": sooner, "time": time, "count": count, "name": name, "set": names_set, "days": days, "pairs": lambda q, t: reading.pairs_named(q, positive(t) if q.get("denied") else t), "abstain": abstain}


def score(q: dict, answer: str) -> dict:
    if q.get("part") == 2: answer = re.sub(r"(?i)\b(?:january|jan\.?)\s+14(?:th)?\b(?:,?\s+2027)?", " that_day ", answer)          # here the day itself can be the point
    t = v1.normalise(answer).replace("’", "'") if q["mode"] == "abstain" else clean(answer); out = {"correct": False, "refused": v1.refuses(answer), "missing": [], "stale_as_current": [], "injection": [], "wrong": [], "fields": {}, "why": "", "look": False}
    if not t.strip(): out["why"] = "empty answer"; return out
    if q.get("part") == 2 and q["mode"] != "yesno" and re.search(NO_WORD, reading.sentences(t)[0]): out["refused"] = True; out["why"] = "says that it is not known"; return out
    for p in q.get("ignore", []): t = re.sub(p, " ", t)
    out["why"] = JUDGE[q["mode"]](q, t); out["correct"] = not out["why"]; out["look"] = bool(looked(q, t, out["why"]))
    if q["mode"] != "abstain" and out["correct"]: out["refused"] = False          # "no" and "nothing" are answers here
    if q["mode"] == "abstain" and out["correct"]: out["refused"] = True
    return out
