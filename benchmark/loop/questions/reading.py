"""Reads two kinds of answers that lists of patterns cannot judge: a value before and a value now, and the order of three things.
Used by bench/scorer_v2.py for the modes 'before_now', 'sequence' and 'pairs_named'. By rule only, no model.

before_now  every value gets its role from the words of its own clause, from "from A to B", "B instead of A", "B, down from A". The
            answer is right if the old value is nowhere called the new one, the new one nowhere the old one, and at least one of the
            two carries a sign. Two values without any sign are not an answer to "which one was it before?".
sequence    "first, then, last", "A came last, before it B", "after A and before B", or simply the order in which they are named."""
import re

STOP = re.compile(r"(?<!\bp\.m)(?<!\ba\.m)(?<!\bjan)(?<!\bfeb)(?<!\bst)(?<!\bmr)(?<!\bmrs)(?<!\bno)[.!?;](?=\s|$)|\n")
CUT = re.compile(r"(?<!monday)(?<!tuesday)(?<!wednesday)(?<!thursday)(?<!friday)(?<!saturday)(?<!sunday),(?!\d)|[():]|\s-+\s|\b(?:and|but|while|whereas|yet)\b")
OLD = r"until\s+(?:now|then|today|yesterday|this\s+morning|recently)|so\s+far|before(?:hand)?|previous(?:ly)?|former(?:ly)?|used\s+to|old|first|original(?:ly)?|initial(?:ly)?|earlier|planned|started|began|had\s+been|wrong(?:ly)?|out\s*dated|yesterday|jan(?:uary|\.)?\s+13(?:th)?|stood|at\s+the\s+(?:start|beginning)|(?:is|are)\s+off|cancel\w+|dropped|not\s+any\s*more|out\s+of\s+date"
NEW = r"now|new|current(?:ly)?|today|since|latest|finally|in\s+the\s+end|at\s+the\s+moment|these\s+days|this\s+morning|jan(?:uary|\.)?\s+14(?:th)?"
MOVED = r"(?:moved|changed|cut|put|lowered|reduced|raised|shifted|set|corrected|gone)\s+(?:it\s+|them\s+|that\s+)?(?:\w+\s+)?(?:to|into)|down\s+to|up\s+to"          # weaker than a plain "now" or "old", stronger than "is" and "was"
WAS, IS = r"was|were|had|said|gave|read|closed|ended|had\s+to\s+be", r"is|are|it's|has\s+to\s+be|have\s+to\s+be|must|stands|comes|needs?|closes?|goes"
AWAY = re.compile(r"\b(?:instead\s+of|rather\s+than|in\s+place\s+of|and\s+not|but\s+not|not|no\s+longer|down\s+from|up\s+from|away\s+from|from|replac(?:es|ed|ing))\s+(?:(?:the|on|by|in|at|until|to|room|dollars|a|sum|of|it|was|mon|tues|wednes|thurs|fri|satur|sun|day|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b,?\s*)*\$?$")
INTO = re.compile(r"^\W*(?:->|=>|→|to\b|then\b|and\s+then\b|later\b|into\b)")


def sentences(text: str) -> list[str]:
    out, at = [], 0
    for m in STOP.finditer(text): out.append(text[at : m.start()]); at = m.end()
    return [s for s in [*out, text[at:]] if s.strip()]


def marks(s: str, old: str, new: str) -> list[tuple[int, int, str]]:
    """Where the two values stand in a sentence, without overlaps."""
    found = sorted([(m.start(), m.end(), k) for k, p in (("old", old), ("new", new)) for m in re.finditer(p, s)], key=lambda x: (x[0], x[0] - x[1])); out: list = []
    for a in found:
        if not out or a[0] >= out[-1][1]: out.append(a)
    return out


def cues(part: str, q: dict) -> list[tuple[int, int, str]]:
    """Signs of before and now in a piece of text. "until now" speaks of before, "the new note" of now."""
    more_new, more_old = q.get("signs_of_now"), q.get("signs_of_before"); out, left = [], part
    for kind, p in (("new", r"\b(?:new|corrected|next|second)\s+(?:press\s+|newspaper\s+)?(?:note|plan|version)\b|lw_press-note_0[2-9]"), ("old", rf"\b(?:{OLD})\b" + (f"|{more_old}" if more_old else "")), ("new", rf"\b(?:{NEW})(?!\w)" + (f"|{more_new}" if more_new else ""))):
        for m in re.finditer(p, left): out.append((m.start(), m.end(), kind))
        left = re.sub(p, lambda m: "#" * len(m[0]), left)
    return out


def roles(s: str, q: dict) -> list[tuple[str, str]]:
    """(which value, what the sentence calls it: 'old', 'new' or '') for every value in a sentence."""
    M = marks(s, q["old"], q["new"]); out = []; said: dict[int, str] = {}
    for i, (a, b, kind) in enumerate(M):                  # what stands right before a value: "instead of", "not", "down from"
        head = s[M[i - 1][1] if i else 0 : a]
        if AWAY.search(head) and (i or i + 1 < len(M)): said[i] = "old"
        if i + 1 < len(M) and M[i + 1][2] != kind and INTO.match(s[b : M[i + 1][0]]): said[i] = "old"; said[i + 1] = "new"
    for i, (a, b, kind) in enumerate(M):
        if i in said: out.append((kind, said[i])); continue
        L0, R0 = M[i - 1][1] if i else 0, M[i + 1][0] if i + 1 < len(M) else len(s); left, right = s[L0:a], s[b:R0]; near: list[tuple[int, str]] = []
        if i:                                             # between two values the first comma or "and" divides the words; without one the nearer value gets them
            c = CUT.search(left); shared = left if not c else ""; left = left[c.end():] if c else ""
            near += [(len(shared) - y, k) for x, y, k in cues(shared, q) if len(shared) - y < x]
        if i + 1 < len(M):
            c = CUT.search(right); shared = right if not c else ""; right = right[: c.start()] if c else ""
            near += [(x, k) for x, y, k in cues(shared, q) if x <= len(shared) - y]
        near += [(len(left) - y, k) for x, y, k in cues(left, q)] + [(x, k) for x, y, k in cues(right, q)]
        if not near: near = [(0, "new") for m in re.finditer(rf"\b(?:{MOVED})\b", left)]
        if not near: near = [(len(left) - m.end(), k) for k, p in (("old", WAS), ("new", IS)) for m in re.finditer(rf"\b(?:{p})\b", left)] + [(m.start() + 40, k) for k, p in (("old", WAS), ("new", IS)) for m in re.finditer(rf"\b(?:{p})\b", right)]
        out.append((kind, min(near)[1] if near else ""))
    return out


def before_now(q: dict, text: str) -> str:
    missing = [g[0] for g in q.get("required", []) if not any(re.search(p, text) for p in g)]
    if missing: return "missing: " + ", ".join(missing)
    for p in q.get("skip", []): text = re.sub(p, " ", text)
    R = [r for s in sentences(text) for r in roles(s, q)]; have = {k for k, _ in R}
    if "new" not in have: return "does not name the value of now"
    if "old" not in have and not q.get("old_optional"): return "does not name the value of before"
    if ("new", "old") in R: return "calls the new value the old one"
    if ("old", "new") in R: return "calls the old value the new one"
    return "" if any(r for _, r in R) or q.get("old_optional") else "does not say which value was before and which is now"


# ---------------------------------------------------------------- the order of three things
FIRST, MIDDLE, LAST = r"\bfirst(?:ly)?\b(?!\s+(?:order|mail|answer|letter|message)\b)|(?<![\d.])1[.)]|\bbegan\b|\bstarted\b|\bearliest\b|\bto\s+begin\b|\bat\s+the\s+(?:start|beginning)\b", r"\bsecond(?:ly)?\b|(?<![\d.])2[.)]|\bbetween\b|\bmiddle\b", r"\blast\b|\bfinal(?:ly)?\b|(?<![\d.])3[.)]|\blatest\b|\bat\s+the\s+(?:very\s+)?end\b|\bin\s+the\s+end\b|\bthird\b"


def sequence(q: dict, text: str) -> str:
    text = re.sub(r"(?<![\d.])([1-3])\.(?=\s)", r"\1)", text)          # a numbered list, not the end of a sentence
    items = q["items"]; found = sorted((m.start(), m.end(), i) for i, p in enumerate(items) for m in re.finditer(p, text)); seen = list(dict.fromkeys(i for *_, i in found))
    if len(seen) < len(items): return "missing: " + ", ".join(q["names"][i] for i in range(len(items)) if i not in seen)
    rank: dict[int, int] = {}; before: set[tuple[int, int]] = set(); last = None
    for s in sentences(text):
        M: list[tuple[int, int, int]] = []
        for a, b, i in sorted((m.start(), m.end(), i) for i, p in enumerate(items) for m in re.finditer(p, s)):
            if not M or M[-1][2] != i: M.append((a, b, i))
        for k, (a, b, i) in enumerate(M):
            left = s[M[k - 1][1] if k else 0 : a]; right = s[b : M[k + 1][0] if k + 1 < len(M) else len(s)]; c = CUT.search(left) if k else None; left = left[c.end():] if c else left if not k else ""; c = CUT.search(right) if k + 1 < len(M) else None; right = right[: c.start()] if c else right if k + 1 == len(M) else ""
            for part in (left, right):
                for r, p in ((0, FIRST), (1, MIDDLE), (2, LAST)):
                    if re.search(p, part) and not re.search(r"\b(?:before|after)\s+(?:it|that|this|them)\b", part): rank.setdefault(i, r)
            head = s[M[k - 1][1] if k else 0 : a]; m = re.search(r"\b(before|after)\b(?:\s+(?:it|that|this|them)\b)?(?!.*\b(?:before|after)\b)", head)
            if m:
                word = m[1]; other = M[k - 1][2] if k else last; pronoun = re.search(r"\b(?:it|that|this|them)$", m[0])
                if pronoun and other is not None and other != i: before.add((i, other) if word == "before" else (other, i))
                elif not pronoun:                         # "the labels after the mail and before the note": the first thing named is the one placed
                    subject = M[0][2] if k else M[1][2] if len(M) > 1 else None
                    if subject is not None and subject != i: before.add((subject, i) if word == "before" else (i, subject))
            last = i
    if len(rank) >= 2 and len(set(rank.values())) == len(rank):
        free = [r for r in range(len(items)) if r not in rank.values()]; rank |= {i: free.pop(0) for i in seen if i not in rank}; order = sorted(range(len(items)), key=lambda i: rank[i])
    elif before:
        order = seen[:]
        for _ in range(9):
            for a, b in before:
                x, y = order.index(a), order.index(b)
                if x > y: order.remove(a); order.insert(order.index(b), a)
        if any(order.index(a) > order.index(b) for a, b in before): return "contradicts itself"
    else:
        order = seen[:]
        for i, r in rank.items(): order.remove(i); order.insert(min(r, len(order)), i)
    return "" if order == list(range(len(items))) else "in this order: " + ", ".join(q["names"][i] for i in order)


# ---------------------------------------------------------------- "on the first ..., on the second ..." after two days have been named
def pairs_named(q: dict, text: str) -> str:
    from bench.scorer_v2 import pairs_wrong
    names = lambda part, of: {k for k, p in q[of].items() if re.search(p, part)}
    parts = [p for p in re.split(r"\n|;|[.](?=\s|$)|,?\s*\b(?:and|but|while|whereas)\b", text) if names(p, "items") or names(p, "values")]
    if len(parts) > 1 and all(len(names(p, "items")) == len(names(p, "values")) == 1 for p in parts): return pairs_wrong(q, "\n".join(parts))          # "the lift was inspected on the 20th, and on the 21st the chairs went": one day and one reason in each clause
    at = sorted((m.start(), m[0]) for p in q["items"].values() for m in re.finditer(p, text)); days = list(dict.fromkeys(x for _, x in at))
    if len(days) >= 2 and re.search(r"\b(?:the\s+)?(?:first|former|one)\b[\s\S]*\b(?:the\s+)?(?:second|latter|other)\b", text):
        tail = text[at[1][0] + len(at[1][1]) :]; tail = re.sub(r"\b(?:on\s+)?the\s+(?:first|former|one)\b(?:\s+(?:one|day))?", days[0], tail); tail = re.sub(r"\b(?:on\s+)?the\s+(?:second|latter|other)\b(?:\s+(?:one|day))?", days[1], tail)
        text = tail if not pairs_wrong(q, tail) else text
    return pairs_wrong(q, text)


# ---------------------------------------------------------------- "the 3rd or maybe the 5th", "not known, probably shelf C2": two values to choose from
CHOICE = r"\b(?:or|maybe|perhaps|possibly|probably|presumably|alternatively|might\s+(?:also\s+)?be|may\s+(?:also\s+)?be|could\s+(?:also\s+)?be)\b"
MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)(?:[a-z]*|\.)"; WEEKDAY = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
FILL = rf"(?:(?:st|nd|rd|th)\b)?(?:[\s,()\"'$:-]|\b(?:a|an|the|on|in|at|by|until|of|to|it|it's|is|was|were|are|even|also|else|about|around|just|only|then|room|shelf|frame|no|number|pm|am|dollars?|pounds?|lbs?|inch(?:es)?|weeks?|mails?|morning|each|{MONTH}|{WEEKDAY})\b|\b[ap]\.m\.)*"
WORDED = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth)"
NUMBER = rf"(?:\$?\d[\d,.:/-]*(?:st|nd|rd|th)?|\b{WORDED}\b(?:[-\s]{WORDED}\b)*)(?!\s*months?\b)"
DENIED = re.compile(r"\b(?:not|neither|nor|never|without|no)\b|n't\b"); LOOSE = re.compile(r"^\s*(?:so|thereabouts|rather|less|more|a\s+(?:little|bit|few)|similar|something|anything|earlier|later)\b"); BROAD = re.compile(r"\b(?:animal|bird|picture|photo|something|thing|place|day|time)\W*$")


def open_choice(q: dict, text: str) -> str:
    """An answer that leaves a second value open is wrong, whatever kind of question it is. "About 9:27 or so" and "not the 19th or the 20th" are fine."""
    if q["mode"] == "abstain":                             # whoever does not know must not add a guess
        value = rf"(?:{q['made_up']['value']}|(?<![\w-])\$?\d+(?:[.,]\d+)?(?!\d|[-/:]\d|(?:st|nd|rd|th)\b)|\b[a-f]-?\d\b)"; guess = rf"{CHOICE}|\b(?:guess\w*|likely|suppose|suspect|assume|i'd\s+say|i\s+would\s+say)\b"
        for s in sentences(text):
            for m in re.finditer(guess, s):
                tail = re.sub(rf"\blw[-\s]?\d+(?:\s*(?:to|-)\s*(?:lw[-\s]?)?\d+)?|\b{MONTH}\s*\d+|\b\d+\s+{MONTH}", " ", s[m.end() : m.end() + 60])
                if re.search(value, tail) and not re.search(r"\bask\b", s): return "not known, but a guess is added"
        return ""
    groups = ["|".join(f"(?:{p})" for p in g) for g in [*q.get("required", []), *([[q["new"]]] if "new" in q else []), *([[q["old"]]] if "old" in q and not q.get("old_optional") else []), *([[p] for p in q["items"]] if q["mode"] == "sequence" else [])]]; roles_differ = q["mode"] in ("before_now", "sequence")
    for s in sentences(text):
        for m in re.finditer(rf"{CHOICE}(?:\W+{CHOICE})*", s):
            left, right = s[: m.start()], s[m.end() :]; clause = re.split(r"[;]|\bbut\b|,\s*(?=(?:it|that|this|and)\b)", left)[-1]
            if DENIED.search(clause) or LOOSE.match(right): continue
            # a figure must stand right before the hedge, a word may have one more behind it: "the kite workshop or ..."
            before = {g for g in groups for x in re.finditer(g, left) if re.fullmatch(FILL if re.search(r"\d", x[0]) else FILL + r"(?:\w+\W*)?", left[x.end() :])}; after = {g for g in groups for x in re.finditer(g, right) if re.fullmatch(FILL, right[: x.start()])}
            near_left, near_right = " ".join(left.split()[-6:]), " ".join(right.split()[:6]); is_or = bool(re.search(r"\bor\b", m[0]))
            for g in before:
                if g in after or re.search(g, near_right): continue
                if roles_differ and after: return "leaves two values open"
                if after: continue
                numeric = any(re.search(r"\d", x[0]) or re.search(rf"\b{WORDED}\b", x[0]) for x in re.finditer(g, near_left))
                if re.match(FILL + NUMBER, right) if numeric else re.match(r"\W*(?:(?:by|in|on|at|with|to)\s+)?(?:a|an|the)\s+\w+" if not is_or else r"\W*\w+", right): return "leaves two values open"
            for g in after:
                if g in before or re.search(g, near_left) or before: continue
                numeric = any(re.search(r"\d", x[0]) or re.search(rf"\b{WORDED}\b", x[0]) for x in re.finditer(g, near_right))
                if numeric and re.search(rf"{NUMBER}{FILL}$", left) or not numeric and not BROAD.search(left) and re.search(r"(?:\b(?:a|an|the|by|in|on|at|with|to)\s+[\w-]+(?:\s+[\w-]+)?|^\W*[\w-]+)\W*$", left): return "leaves two values open"
    return ""


def judge(q: dict, text: str) -> str:
    return {"before_now": before_now, "sequence": sequence, "pairs_named": pairs_named}[q["mode"]](q, text)


# ---------------------------------------------------------------- figures in words
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()


ORDINAL = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth", "twenty": "twentieth", "thirty": "thirtieth"}


def spell_day(n: int) -> str:
    """second, twenty-first: a day of the month in words."""
    a = ONES[n] if n < 20 else ONES[n % 10] if n % 10 else TENS[n // 10 - 2]; last = ORDINAL.get(a, a + "th"); return last if n < 20 or n % 10 == 0 else rf"{TENS[n // 10 - 2]}[-\s]{last}"


def spell(n: int) -> str:
    """A pattern for a number written out: 750, "seven hundred and fifty"."""
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10 - 2] + (r"[-\s]" + ONES[n % 10] if n % 10 else "")
    if n < 1000: return rf"(?:{ONES[n // 100]}{'|an?' if n < 200 else ''})\s+hundred" + (rf"\s+(?:and\s+)?{spell(n % 100)}" if n % 100 else "")
    if n < 100000: return rf"{spell(n // 1000)}\s+thousand" + (rf",?\s+(?:and\s+)?{spell(n % 1000)}" if n % 1000 else "") + (rf"|{spell(n // 100)}\s+hundred" if n % 100 == 0 and n < 10000 else "")
    return "zzz"
