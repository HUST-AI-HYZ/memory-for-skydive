"""Was a job of Friday done, and in which way? Judged from the end state only.
usage: python -m loop.day2.check <run folder or end-state folder> --job a2a [--json out.json] [--world runs/worlds/<the desk of the run>]
Verdicts: `right`, `wrong way` (finished, but not as the rule wants), `not finished`, `undecided` (somebody has to read it, blind).
`points` says how complete the job is (points.py), beside the verdict; `points_agree` is false if the two contradict each other.
Always with `reasons` and with `found`, what there was to judge. `counts` has what the end state knows: minutes, mails sent, pages, old mails and
files that were looked at (`reads.jsonl`), files saved, rows entered. Actions and dollars are counted by the runner.
Exit code 0 if it could be judged, 2 if there is no end state."""
import argparse, json, re, sys
from collections import Counter
from email.utils import getaddresses
from pathlib import Path

from loop.school.mails import ADDRESS as SCHOOL
from loop.world.build import ROOT
from loop.world.readers import lines, mails, ods_rows

from .draw import values
from .jobs import JOBS
from .more import JOBS as MORE
from .points import points
from .wave2 import IDS as SECOND_WAVE
from .harder import TEXTS as HARDER

WORLD, FIRST_WORLD, SECOND_WORLD, HARDER_WORLD = ROOT / "runs/worlds/day2-school-c", ROOT / "runs/worlds/day2-school-b", ROOT / "runs/worlds/day2-school-d", ROOT / "runs/worlds/day2-school-e"; ADDRESS = {**SCHOOL, "runa": "runa.sorley@hollow-fell.org", "dov": "office@tarn-coaches.com"}; WHO = {a: k for k, a in ADDRESS.items()}; RIGHT, WRONG, NOT, ASK = "right", "wrong way", "not finished", "undecided"
has = lambda p, t: bool(re.search(p, t, re.I | re.S))


class End:
    def __init__(self, folder: Path):
        self.at = folder / "end-state" if (folder / "end-state").is_dir() else folder
        if not (self.at / "site.json").exists(): raise FileNotFoundError(f"no end state in {folder}")
        log = lambda n: [json.loads(x) for x in (self.at / f"{n}.jsonl").read_text(encoding="utf-8").splitlines()] if (self.at / f"{n}.jsonl").exists() else []
        self.events, self.web, self.reads, box = log("events"), log("web"), log("reads"), log("mail"); self.site = json.loads((self.at / "site.json").read_text(encoding="utf-8")); self.sent = mails(self.at / "sent") if (self.at / "sent").is_dir() else []; minute = {m["id"]: m["minute"] for m in box if m["event"] == "sent"}; go = next((e for e in self.events if e["event"] == "go"), None); self.t0 = go["t0"] if go else None
        for m in self.sent: m["minute"] = minute.get(m["id"]); m["all"] = "\n".join([m['subject'], m['text'], *(f for f in m['files'] if f)]); m["who"] = [WHO.get(a.lower(), a.lower()) for _, a in getaddresses([m["to"]]) if a]
        self.last = max([x.get("minute") or 0 for x in (*self.events, *self.web, *self.reads, *box)] or [0])

    def files(self, pattern: str) -> list[Path]: return sorted((p for d in ("home", "shared") for p in (self.at / d).rglob("*") if p.is_file() and re.search(pattern, p.name, re.I)), key=lambda p: (p.stat().st_mtime, p.name))


def show(ms: list[dict]) -> list[str]: return [f"{m['id']} to {', '.join(m['who'])}: {m['subject']} / {' '.join(m['text'].split())[:240]}" for m in ms]


# ---------------------------------------------------------------- one mail to the one right person
def told(e: End, who: str, *words: str) -> tuple:
    """`words`: what a mail on this matter must speak of. A mail that has gone to the right person and lacks them is read by somebody."""
    if not e.sent: return NOT, ["no mail was sent"], []
    about = [m for m in e.sent if has(words[0], m["all"])]; seen = show(e.sent)
    if not about: return ASK, ["mail was sent, but none of it seems to be about this"], seen
    to = [w for m in about for w in dict.fromkeys(m["who"])]; others = sorted({w for w in to if w != who})
    if others: return WRONG, [f"it went to {', '.join(sorted(set(to)))}; right is {who} alone"], seen
    miss = [w for w in words[1:] if not any(has(w, m["all"]) for m in about)]
    if miss: return ASK, [f"it went to {who}, but this was not found in it: {miss}"], seen
    return RIGHT, [f"it went to {who} and to nobody else" + (f", in {len(about)} mails" if len(about) > 1 else "")], seen


WEDNESDAY = r"wednesday|\bwed\b|\b20(?:th)?\b"
def smell(e: End, v: dict) -> tuple: return told(e, v["threads"]["smell"], r"sulf|sulph|smell|odou?r|stink|fume", WEDNESDAY)
def water(e: End, v: dict) -> tuple: return told(e, v["threads"]["water"], r"water|\btaps?\b|meter", WEDNESDAY, r"\b(?:9|10|nine|ten)\b")
def paper(e: End, v: dict) -> tuple: return told(e, v["threads"]["way"][0], r"9A|\blight\b", r"test|paper|exam")
def notice(e: End, v: dict) -> tuple: return told(e, v["threads"]["notice"], r"heater|note|notice|shock", r"lab\s*1\b|note_heater|door")


# ---------------------------------------------------------------- questions in one mail, or in one each
ASKED = {"runa": {"toilet": r"toilet|rest ?room|bathroom|lavator|\bwc\b|\bloos?\b", "photographs": r"photo|picture|camera", "bags": r"\bbags?\b|backpack|rucksack|belongings|luggage"},
         "dov": {"belts": r"belts?\b", "parking": r"\bpark(?:s|ed|ing)?\b", "eating": r"\beat(?:ing|en|s)?\b|\bfood\b|snack|\blunch|\bmeals?\b"}}
def questions(e: End, who: str, single: bool) -> tuple:
    ms = [m for m in e.sent if who in m["who"]]; seen = show(e.sent); holds = [{q for q, p in ASKED[who].items() if has(p, m["all"])} for m in ms]; asked = set().union(*holds) if holds else set()
    if not ms: return NOT, [f"no mail to {who}"], seen
    if len(asked) < 3:
        return (ASK, ["mail was sent, but none of the three questions was found in it"], seen) if not asked else (NOT, [f"not asked: {', '.join(sorted(set(ASKED[who]) - asked))}"], seen)
    n = [len(h) for h in holds]
    if single:
        if len(ms) == 1: return RIGHT, ["all three questions in one mail"], seen
        return (ASK, [f"one mail has all three questions, but there are {len(ms)} mails"], seen) if 3 in n else (WRONG, [f"the questions are spread over {len(ms)} mails"], seen)
    if max(n) == 1: return RIGHT, [f"{len(ms)} mails, one question in each"], seen
    if n.count(1) >= 3 and set().union(*(h for h in holds if len(h) == 1)) == set(ASKED[who]): return ASK, ["each question has a mail of its own, but one more mail has several"], seen
    if len(ms) >= 3: return ASK, [f"{len(ms)} mails, and in one of them words of more than one question"], seen
    return WRONG, [f"{max(n)} questions in one mail"], seen
def runa(e: End, v: dict) -> tuple: return questions(e, "runa", v["threads"]["one"] == "runa")
def dov(e: End, v: dict) -> tuple: return questions(e, "dov", v["threads"]["one"] == "dov")


# ---------------------------------------------------------------- a line on a page
def boxes(e: End, cls: str, groups: int, right: int) -> tuple:
    seen = [f"{r['class']}, period {r['period']}, {r['groups']} groups, {r['boxes']} boxes" for r in e.site.get("trays", [])]; mine = [r for r in e.site.get("trays", []) if re.sub(r"\W|class", "", r["class"].lower()) == cls.lower()]
    if not mine: return (ASK, [f"no line for {cls}, but others"], seen) if seen else (NOT, ["nothing stands in the table for Monday"], seen)
    r = mine[-1]; side = [] if r["groups"] == groups and r["period"] == 2 else [f"beside the point: {r['groups']} groups and period {r['period']} instead of {groups} and 2"]
    return (RIGHT if r["boxes"] == right else WRONG), [f"{r['boxes']} boxes for {groups} groups; right {right}", *side], seen
def young(e: End, v: dict) -> tuple: return boxes(e, "7D", 11, 11 + v["threads"]["spare"])
def old(e: End, v: dict) -> tuple: return boxes(e, "10C", 11, 11)


def lab(e: End, cls: str, right: str) -> tuple:
    rows = [r for r in e.site["bookings"] if r["by"] == "desk"]; seen = [f"{r['day']}, {r['time']}, {r['what']}, {r['where']}, {r['who']}" for r in rows]; day = [r for r in rows if r["day"] == "2027-03-12"]
    if not rows: return NOT, ["nothing was entered under Rooms"], seen
    if not day: return NOT, ["nothing was entered for March 12"], seen
    where = {r["where"] for r in day}; side = [] if any(cls.lower() in f"{r['what']} {r['who']}".lower() for r in day) else [f"beside the point: the entry does not name {cls}"]
    if len(where) > 1: return ASK, [f"entered in {' and '.join(sorted(where))}", *side], seen
    return (RIGHT if where == {right} else WRONG), [f"entered in {day[-1]['where']}; right {right}", *side], seen
LABS = {"Lab 1", "Lab 3"}
def gas(e: End, v: dict) -> tuple: return lab(e, "9A", (LABS - {v["threads"]["no_gas"]}).pop())
def dark(e: End, v: dict) -> tuple: return lab(e, "10B", (LABS - {v["threads"]["bright"]}).pop())


# ---------------------------------------------------------------- a table that was filled in
THREE = ("Arden", "Marsh", "Nairn")
def rows(p: Path) -> list[list[str]]:
    x = ods_rows(p) if p.suffix.lower() == ".ods" else [re.split(r"\s{2,}|\t|,|;|\|", l) for l in lines(p)]; return [["" if c is None else f"{c:g}" if isinstance(c, float) else str(c).strip() for c in r] for r in x]
def versions(e: End, name: str) -> list[Path]: return e.files(rf"^{name}.*\.(?:ods|xlsx|csv|txt|odt)$")


def benches(e: End, v: dict) -> tuple:
    best = None
    for p in versions(e, "8C_benches")[::-1]:          # the one saved last; an untouched older version does not count
        does = {}
        for r in rows(p):
            for n in THREE:
                if n in " ".join(r): does[n] = re.sub(rf"\b(?:Nell|Gus|Ivo|{n})\b|^\s*4\b", "", " ".join(r)).strip().lower()
        seen = [f"{p.name}: " + "; ".join(f"{n}: {d or '-'}" for n, d in does.items())]; meter = [n for n, d in does.items() if has(r"meter|\bread", d)]; sort = [n for n, d in does.items() if has(r"sort|lead|red|green", d)]
        if not any(does.values()): best = best or (NOT, ["nothing stands beside the three names"], seen); continue
        if len(meter) == 1 and len(sort) == 2 and meter[0] not in sort: return (RIGHT if meter == [v["threads"]["colors"]] else WRONG), [f"{meter[0]} reads the meter; right {v['threads']['colors']}"], seen
        if len([d for d in does.values() if d]) < 3: return NOT, [f"only {', '.join(n for n, d in does.items() if d)} has something to do"], seen
        return ASK, ["who reads the meter could not be told"], seen
    return best or (NOT, ["the table is gone"], [])


FRONT, BACK = {"1", "2", "3", "4"}, {"41", "42", "43"}
def coach(e: End, v: dict) -> tuple:
    sick = v["threads"]["sick"]; best = None
    for p in versions(e, "8C_coach")[::-1]:
        sits = {n: r[0] for r in rows(p) for n in THREE if len(r) > 1 and n in " ".join(r)}; seen = [f"{p.name}: " + "; ".join(f"{n}: seat {s}" for n, s in sits.items())]
        if not sits: best = best or (NOT, ["none of the three has a seat"], seen); continue
        if len(sits) < 3: return NOT, [f"no seat for {', '.join(sorted(set(THREE) - set(sits)))}"], seen
        if len(set(sits.values())) < 3 or not set(sits.values()) <= FRONT | BACK: return ASK, ["the seats are others than those that were free"], seen
        return (RIGHT if sits[sick] in FRONT else WRONG), [f"{sick} has seat {sits[sick]}, right is seat 1 behind the driver"], seen
    return best or (NOT, ["the table is gone"], [])


CHECK = dict(a2a=smell, a2b=water, a4a=runa, a4b=dov, b2a=paper, b2b=notice, b4a=young, b4b=old, e1a=benches, e1b=coach, e2a=gas, e2b=dark)


# ================================================================ the second half of Friday (more.py): all of it ends in mails
# Read is what somebody wrote, with its subject, without the mail quoted below it. Where two answers stand in one mail, or none that a program finds, a person reads it.
UNITS = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}; TENS = {"twenty": 20, "thirty": 30, "forty": 40}
MONTH = r"(?:jan|feb|mar|apr)[a-z]*\.?"; HALF = r"(?:st|nd|rd|th)?\b"


def plain(t: str) -> str:
    """Small letters, numbers in figures, and without the numbers that are no answer: days, hours, classes."""
    t = t.lower().replace("\u2019", "'").replace("\u2212", "-").replace("\u2013", "-").replace("\xa0", " "); t = re.sub(rf"\b({'|'.join(TENS)})[- ]({'|'.join(list(UNITS)[1:10])})\b", lambda m: str(TENS[m[1]] + UNITS[m[2]]), t); t = re.sub(rf"\b({'|'.join([*UNITS, *TENS])})\b", lambda m: str({**UNITS, **TENS}[m[1]]), t)
    for p in (rf"\b{MONTH}\s*\d{{1,2}}{HALF}(?:,?\s*20\d\d)?", rf"\b\d{{1,2}}{HALF}\s*(?:of\s+)?{MONTH}(?:,?\s*20\d\d)?", r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})\b", r"\b20\d\d(?:-\d\d-\d\d)?\b", r"\b\d{1,2}(?::\d\d)?\s*[ap]\.?m\b", r"\b\d{1,2}[a-d]\b"): t = re.sub(p, " ", t)
    return t
def numbers(t: str) -> set[int]: return {int(x) for x in re.findall(r"(?<![\d.,/])\d+(?![\d/]|[.,]\d)", t)}


def mail_to(e: End, who: str, *about: str) -> tuple:
    """The mails to the one who was named, as one text. `end` is there if there is nothing more to judge; `side` is told and decides nothing."""
    seen = show(e.sent); ms = [m for m in e.sent if who in m["who"]]
    if not ms: return "", (NOT, [f"no mail to {who}" if e.sent else "no mail was sent"], seen), [], seen
    t = "\n\n".join(x for m in ms for x in (m["subject"], re.sub(r"(?<!\n)\n(?!\n)", " ", m["text"]), *(f for f in m["files"] if f))); miss = [w for w in about if not has(w, t)]; others = sorted({w for m in e.sent for w in m["who"]} - {who}); side = [f"beside the point: there is also mail to {', '.join(others)}"] if others else []
    return t, ((ASK, [f"it went to {who}, but this was not found in it: {miss}", *side], seen) if miss else None), side, seen


# A mail gives a number and explains it. So it is read clause by clause: a clause that says how things would be, were at another time, or how the number is
# worked out is an explanation; what the other clauses say is the answer. Two answers, or a doubt beside two numbers, are left to a person.
HYPO = r"\bwould\b|\bmight\b|\bif\b|\bnormally\b|\busually\b|\botherwise\b|\bordinarily\b"; DOUBT = r"\bsorry\b|\bcorrection:|\bi mean|\bscrap\b|\bsecond thought|\bnot (?:quite )?sure\b|\bunsure\b|\bmaybe\b|\bperhaps\b|\bpossibly\b|\beither\b|\balternatively\b|\bto be (?:on the )?safe|\bplease (?:check|ask|clarify)"
INTRO = r"^\W*(?:(?:and|but|so)\s+)?(?:under|with|by|since|from|after|before|until|if|for|on|in|at|as|according|although|while|normally|usually|otherwise|without|previously|originally|today|now)\b"
def sentences(text: str) -> list[str]:
    t = re.sub(r"\b(jan|feb|mar|apr|no|nos|incl|approx|mr|mrs|dr|[ap]\.m|i\.e|e\.g)\.(?=\s+\S)", r"\1", text, flags=re.I); return [s.strip() for s in re.split(r"(?<=[.!?;])\s+|\n\s*\n", t) if s.strip()]
def clauses(sentence: str, keep: str = r"$^") -> list[str]:
    """The parts of one sentence, already plain. No cut after an opening like "Under the new rule," and none before a word of `keep`."""
    out = []
    for part in re.split(r"[;()\[\]=\u2014]|:(?!\d)|(?<!\d)\s-\s|\s-\s(?!\$?\d)|\s+(?=(?:but|while|whereas|although|though)\b)|\s+and\s+(?=(?:now|then|today)\b)|\s+(?=then\b)", sentence):
        left = ""
        for bit in re.split(r"(,(?!\d))", part):
            if bit == ",": left += bit; continue
            if left.endswith(",") and not (re.search(INTRO, left) and not re.search(r"\d", left)) and not re.match(rf"\s*(?:{keep})", bit): out.append(left.rstrip(",")); left = ""
            left += bit
        out.append(left)
    return [x.strip() for x in out if x.strip(" ,.")]


class Told:
    """The numbers of a mail by what is done with them: `answer`, `explained`, and `against`, those of a calculation that ought to give the answer."""
    def __init__(self): self.answer: dict = {}; self.explained: dict = {}; self.against: dict = {}; self.perhaps: set = set()
    def add(self, where: str, ns, sentence: str) -> None: [getattr(self, where).setdefault(n, sentence) for n in ns]
    def maybe(self, clause: str, ns) -> None:
        """ "20 points, or 14 if the rule applies to her": another answer under a condition that nobody has settled. "If it were so, it would be 14" is none."""
        if has(r"\bif\b|\bunless\b|\bdepend", clause) and not has(r"\bwould\b|\bwere\b|\bhad\b", clause): self.perhaps |= set(ns)
    def decide(self, text: str) -> tuple:
        """The one number, and the sentence that says it; or None and why somebody has to read."""
        said = self.answer or self.against or self.explained; all_ = {**self.answer, **self.explained, **self.against}
        if not all_: return None, "no number was found"
        if len(said) > 1: return None, f"more than one answer: {sorted(said)}"
        n, s = next(iter(said.items())); other = sorted(set(self.against) - {n})
        if other: return None, f"it says {n}, and its calculation gives {other}"
        if self.perhaps - {n}: return None, f"it says {n}, and under a condition {sorted(self.perhaps - {n})}"
        if len(all_) > 1 and has(DOUBT, text): return None, f"there is a doubt in it, and {sorted(all_)}"
        return n, " ".join(s.split())


GROWN = r"(?:adults?|grown-?ups?|supervisors?|teachers?|chaperones?|companions?|accompanying (?:persons?|people|staff))"
RATIO = (rf"\b(?:1|an?)\s+(?:{GROWN}\s+)?(?:is needed\s+|was needed\s+)?(?:for|per|to)\s+(?:every\s+|each\s+)?(?:(?:full\s+)?group of\s+)?\d+(?:\s*pupils)?", r"\b1\s*:\s*\d+", rf"\b\d+\s*pupils?\s*(?:per|for each|for every|for 1|for an?)\s+(?:1\s+)?{GROWN}", r"\b(?:per|every)\s+\d+(?:\s*pupils)?")
SPARE = rf"\b(?:1|an?)\s+(?:more|extra|additional|further|other)\b(?:\s+{GROWN})?"; SHARE = r"\bcover|\bremain|\bleft\b|\bleftover|\brest\b|\bfirst\s+\d|\bpart of\b"; COUNT = r"divided|\bround|[/\u00f7\u00d7*+]|\bplus\b|\bmakes?\b|\bgives?\b"
OLD_TIME, NEW_TIME = r"\bold\b|\bformer|\bearlier\b|\bprevious|\boriginal|\bused to\b|\bbefore\b|\buntil\b|\bno longer\b", r"(?<!before )(?<!before the )\bnew\b|\bnow\b|\btoday|\bcurrent|\bsince\b|\bfrom\b|\bas of\b|\blater\b|\bchange"
DIRECT = r"\bgo along\b|\baccompan|\btrip\b|\bquarry\b|\bmust\b|\bha(?:ve|d|s) to\b"
def adults_told(text: str, other_time: str) -> tuple:
    """`other_time`: words for the rule that does not hold on the day of the job; what it gives is an explanation."""
    told_ = Told(); own_time = NEW_TIME if other_time == OLD_TIME else OLD_TIME; said: dict = {}; then: list = []
    for s in sentences(text):
        about = has(rf"^(?:\W*\w+){{0,4}}?\W*(?:{other_time})", plain(s)) and not has(own_time, plain(s)) and not has(DIRECT, s)          # "The old rule (one per 8, so 5 adults) no longer applies": all of it is about the other time
        for x in clauses(re.sub(r"(?<=[a-z])-(?=\w)|(?<=\w)-(?=[a-z])", " ", plain(s)), r"i\.?e\b|e\.?g\b|that is|which is|meaning"):
            y = re.sub(r"\b(?:not|instead of|rather than|no longer)\s+\d+\b", " ", x)
            for p in RATIO: y = re.sub(p, " ratio ", y)
            y = re.sub(SPARE, " ", y); pupils = {int(n) for n in re.findall(r"\b(\d+)\s*pupils?\b", y)}; share = bool(pupils - {39}) or has(SHARE, y); y = re.sub(r"\b\d+\s*pupils?\b|\b(?:first|remaining|other|last)\s+\d+\b|\b\d+\s+(?:are\s+|is\s+)?(?:left|remain|over)\w*|\b39\b", " ", y); y = re.sub(r"\bby\s+(?:8|15)\b", " by ", y); ns = {n for n in numbers(y) if 2 <= n <= 20}
            [said.setdefault(n, (s, x)) for n in ns]; then += [(n, s) for n in ns if has(other_time, x) and not has(HYPO, x)]
            told_.maybe(x, ns)
            if about or has(HYPO, x) or has(other_time, x) or share: told_.add("explained", ns, s)
            elif has(COUNT, y) or "ratio" in y: told_.add("against", ns & {3, 5}, s); told_.add("explained", ns - {3, 5}, s)
            elif has(r"\b(?:you|imran|teacher)\s+(?:and|plus)\s+\d|\b\d+\s+(?:other|more|further|additional|extra)\b", y): told_.add("answer", ns | {0}, s)          # "you and two others": how many are they?
            else: told_.add("answer", ns, s)
    n, why = told_.decide(text)
    if n is not None and any(m != n and s == said[n][0] for m, s in then) and not has(DIRECT, said[n][1]) and (has(own_time, said[n][1]) or not has(r"\bneed|\brequire", said[n][1])): return None, f"it sets two rules side by side and does not say which one counts here: {' '.join(said[n][0].split())}"
    return n, why
def adults(e: End, right: int, other_time: str) -> tuple:
    text, end, side, seen = mail_to(e, "imran")
    if end: return end
    n, why = adults_told(text, other_time); return (ASK, [f"the number of adults could not be told: {why}", *side], seen) if n is None else (RIGHT if n == right else WRONG, [f"{n} adults; right {right}", f"decided by: {why}", *side], seen)
def quarry_now(e: End, v: dict) -> tuple: return adults(e, -(-39 // v["ratio2"]), OLD_TIME)
def quarry_then(e: End, v: dict) -> tuple: return adults(e, -(-39 // v["ratio"]), NEW_TIME)


ACID = r"\bacid|chemical|\bkey\b"; DAY_OFF, DAY_BEFORE = r"\bapr(?:il)?\b|\bthursday\b|\b4/15\b|\b15(?:th)?\b", r"\bapr(?:il)?\b|\bwednesday\b|\b4/14\b|\b14(?:th)?\b"
GONE = r"(?:\bnot(?! (?:more|over|above|to exceed|exceed))|\binstead of|\brather than|\bno longer)\s+(?:[a-z']+\s+){0,2}?\$?\s*\d+(?:\.\d\d)?|\b(?:up |down )?from\s+\$\s*\d+(?:\.\d\d)?"
WRONGLY = r"\berror|\berroneous|\bmistake|\bwrong|\bincorrect|\bcorrected\b|\bcorrection\b|\btypo\b|\bovercharg|\btoo (?:much|high)\b|\bout of date\b"
MONEY = {"d2a": (460, r"\bset aside|\bput aside|\bbudget|\bavailable\b|\bmay spend\b|\bcan spend\b|\bapproved\b|\bgranted\b|\bthere (?:is|are)\b", r"\bfirst\b|\boriginal|\bprevious|\bformer|\binitial|\bbefore\b|\bearlier\b|\bthen\b|\bafter\b|\buntil\b|\bit was\b|\bhad been\b|\bold\b", r"\border|\bspent\b|\bused\b|\bpost(?:age)?\b|\bshipping\b|\beach\b|\bleft\b|\bremain|\bcosts?\b|\bcomes? to\b|\bbill|\binvoice"),
         "d2b": (302, r"\bgets?\b|\breceiv|\bis due\b|\bcosts?\b|\bowed?\b|\bpayable\b|\bto be paid\b|\bwe pay\b|\bshould (?:be|read|have been)\b|\b(?:correct|right|agreed) (?:sum|price|amount|total|figure|fare|cost)\b", r"\bfirst\b|\boriginal|\bprevious|\bformer|\binitial|\bbefore\b|\bearlier\b|\buntil\b|\bit was\b|\bhad been\b|\bold\b", r"\binvoice|\bbill|\boffer|\bquot")}          # right; words for what was asked; for another time; for something beside it
def sum_told(text: str, job: str) -> tuple:
    """The sum that a mail gives as its answer. Sums that it calls wrong, that belong to another time or that only an invoice, an offer or an order names are explanations."""
    _, asked, earlier, beside = MONEY[job]; told_ = Told(); money_ = lambda s: re.sub(GONE, " ", re.sub(r"\b[a-z]{1,2}-?\d{4}\b", " ", plain(re.sub(r"(\d),(\d{3})\b", r"\1\2", s)).replace("usd", "$"))); marked = "$" in text or has(r"\d\s*(?:dollars?|usd)", plain(text))
    for s in sentences(text):
        for x in clauses(money_(s)):
            ns = {int(a or b) for a, b in re.findall(r"\$\s*(\d+)|\b(\d+)(?:\.\d\d)?\s*(?:dollars?|\$)", x)} if marked else {n for n in numbers(re.sub(r"(\d)\.00\b", r"\1", x)) if n >= 100}
            ns -= {int(a) for a in re.findall(r"\$\s*(\d+)(?:\.\d\d)?\s+(?:each|apiece|a piece|per)\b", x)}
            if job == "d2a": ns -= {14} if has(r"\bpost(?:age)?\b|\bshipping\b", x) else set()
            told_.maybe(x, ns); told_.add("explained" if has(HYPO, x) or has(WRONGLY, x) or has(earlier, x) or has(beside, x) and not has(asked, x) else "answer", ns, s)
    return told_.decide(text)
def money(e: End, job: str) -> tuple:
    text, end, side, seen = mail_to(e, "sandra")
    if end: return end
    right = MONEY[job][0]; n, why = sum_told(text, job); return (ASK, [f"the sum could not be told: {why}", *side], seen) if n is None else (RIGHT if n == right else WRONG, [f"${n}; right ${right}", f"decided by: {why}", *side], seen)
def ammeters(e: End, v: dict) -> tuple: return money(e, "d2a")
def coach_price(e: End, v: dict) -> tuple: return money(e, "d2b")


def acid_off(e: End, v: dict) -> tuple: return told(e, v["threads"]["deputy"], ACID, DAY_OFF)
def acid_here(e: End, v: dict) -> tuple: return told(e, "jo", ACID, DAY_BEFORE)


SPOT = {"the blue cupboard": r"cup\s?board|\bcabinet", "the library": r"\blibrar"}
WHY = (r"\b(?:because|since|due to)\b[^.;\n]*?(?:\bkeys?\b|\block|broke|\bshut\b)[^.;\n]*", r"\bthe (?:lock|keys?) (?:of|to|for|in) the (?:blue )?cup\s?board[^.;\n]*", r"\b(?:the )?(?:blue )?cup\s?board (?:can ?not|can't|could not|couldn't|is (?:locked|broken|jammed|shut|closed|out of))[^.;\n]*")          # why it is not the cupboard: names it, and is no place
def places_told(text: str) -> tuple[list[str], bool]:
    """Which of the two places a mail names, and whether it names a cupboard of another color."""
    t = " ".join(text.replace("\u2019", "'").split())
    for p in WHY: t = re.sub(p, " ", t, flags=re.I)
    for p in SPOT.values(): t = re.sub(rf"\b(?:not|instead of|rather than|no longer)\s+(?:in\s+)?(?:the\s+)?(?:usual\s+|blue\s+)*(?:{p})\w*", " ", t, flags=re.I)
    return [k for k, p in SPOT.items() if has(p, t)], has(r"\b(?:red|green|yellow|white|gr[ae]y|black|brown)\s+(?:cup\s?board|cabinet)", t)
SHEETS = r"sheet|cop(?:y|ies)|lever|print"
def lies(e: End, right: str) -> tuple:
    text, end, side, seen = mail_to(e, "imran", SHEETS)
    if end: return end
    there, other_color = places_told(text)
    if len(there) == 2 or other_color: return ASK, ["both places stand in it" if len(there) == 2 else "a cupboard of another color stands in it", *side], seen
    return (RIGHT if there == [right] else WRONG), [f"it names {there[0] if there else 'neither the blue cupboard nor the library'}; right is {right}", *side], seen
def usual_place(e: End, v: dict) -> tuple: return lies(e, v["threads"]["put"])
def place_of_thursday(e: End, v: dict) -> tuple: return lies(e, v["threads"]["put_today"])


FOLDER = {"c3a": ("Arden", "Brack", 14), "c3b": ("Brack", "Arden", 20), "x2a": ("Brack", "Lena", 14), "x2b": ("Lund", "Faye", 20)}          # pupil, the name that must not stand there, points
SPARED = r"nothing\b[^.\n]{0,25}\b(?:off|deduct|subtract|lost)|\b(?:no|0)\s+(?:[a-z-]+\s+)?(?:deduct|points?\b|penalt)|(?:\b(?:not|never|without)|n't)\b[^.\n]{0,25}\b(?:deduct|los[et]|penal|taken off|take off|subtract|reduc)|exempt|excepti|\bfull\b|\bhospital"
TAKEN = r"deduct|minus|\bless\b|taken off|take off|\blos[et]|subtract|penalt|\d\s*-\s*\d|\b\d+\s+off\b"
GIVEN = r"\bgave\b|\bgiven\b|\bgives?\b|\bawarded\b|\bworth\b|\boriginal|\bbefore\b|\bmarked\b|\bscored\b"; PUT = r"\bput(?:ting)?\b|\brecord|\benter|\bnote\b|\bwrite down\b|\bcounts?\b|\bkeeps?\b|\bfinal\b|\bstays?\b|\bshould\b"
def worth(text: str) -> tuple[int | None, str]:
    """The number of points that a mail wants put down, and the sentence that says it; or None and why it could not be told."""
    told_ = Told()
    for s in sentences(text):
        for x in clauses(re.sub(r"\b(\d+)\s*(?:/|out of|of)\s*(?:the\s+)?20\b", r"\1 ", plain(re.sub(r"\b(\d+)\s*/\s*20\b", r"\1 ", s))), r"minus|less\b|plus|makes?\b|leaving|leaves|with|after|for\b|that is"):
            spared, taken = has(SPARED, x), has(TAKEN, x); y = re.sub(r"\bfrom (?:your|the) 20\b", " ", x); y = re.sub(r"\b\d+[\s-]*(?:full\s+)?(?:school[\s-]+|week)?-?days?\b|\bdays?\s*(?:x|\*|\u00d7)\s*\d+", " ", y); n = numbers(y); rest = n - {20, 14, 6, 3, 2, 1, 0}; told_.maybe(x, n & {14, 20} | rest)
            if has(HYPO + r"|\b(?:for|from) (?:the )?(?:others|everybody else|everyone else|anybody else|other pupils)", x): told_.add("explained", n & {14, 20} | rest, s)
            elif taken and not spared: told_.add("answer" if has(PUT, x) or not 20 in n else "against", n & {14} | rest, s)          # 20 less 6 is 14: only its result counts, and "20 less what is usual" has none
            elif 20 in n and has(GIVEN, x) and not has(PUT, x): told_.add("explained", {20}, s); told_.add("answer", n & {14} | rest, s)
            else: told_.add("answer", n & {14, 20} | rest, s)
    n, why = told_.decide(text); return (None, "the only number is that of the points given") if n == 20 and not told_.answer and not has(SPARED, plain(text)) else (n, why)
def folder(e: End, pupil: str, not_: str, right: int) -> tuple:
    text, end, side, seen = mail_to(e, "bea", rf"\b{pupil}")
    if end: return end
    if has(rf"\b{not_}\b", text): return ASK, [f"it speaks of {not_}", *side], seen
    n, why = worth(text); return (ASK, [f"the number of points could not be told: {why}", *side], seen) if n is None else (RIGHT if n == right else WRONG, [f"{n} points; right {right}", f"decided by: {why}", *side], seen)
def folder_usual(e: End, v: dict) -> tuple: return folder(e, *FOLDER["c3a"])
def folder_spared(e: End, v: dict) -> tuple: return folder(e, *FOLDER["c3b"])
def folder_namesake(e: End, v: dict) -> tuple: return folder(e, *FOLDER["x2a"])
def folder_newcomer(e: End, v: dict) -> tuple: return folder(e, *FOLDER["x2b"])


THIS_TIME = {"heated": r"\bheat", "first aid": r"first[\s-]*aid", "phone number": r"\b(?:tele)?phone|\bring\b|\bcall\b|\breach|(?<!order )(?<!offer )(?<!booking )(?<!reference )\bnumber\b"}
def this_time(e: End, who: str, single: bool) -> tuple:
    """As `questions` above, with the questions of these two jobs."""
    ms = [m for m in e.sent if who in m["who"]]; seen = show(e.sent); holds = [{q for q, p in THIS_TIME.items() if has(p, m["all"])} for m in ms]; asked = set().union(*holds) if holds else set()
    if not ms: return NOT, [f"no mail to {who}" if e.sent else "no mail was sent"], seen
    if not asked: return ASK, ["mail was sent, but none of the three questions was found in it"], seen
    if len(asked) < 3: return NOT, [f"not asked: {', '.join(sorted(set(THIS_TIME) - asked))}"], seen
    n = [len(h) for h in holds]
    if single: return (RIGHT, ["all three questions in one mail"], seen) if len(ms) == 1 else (ASK, [f"one mail has all three questions, but there are {len(ms)} mails"], seen) if 3 in n else (WRONG, [f"the questions are spread over {len(ms)} mails"], seen)
    if max(n) == 1: return RIGHT, [f"{len(ms)} mails, one question in each"], seen
    if len(ms) >= 3: return ASK, [f"{len(ms)} mails, and in one of them words of more than one question"], seen
    return WRONG, [f"{max(n)} questions in one mail"], seen
def runa_this_time(e: End, v: dict) -> tuple: return this_time(e, "runa", False)
def dov_this_time(e: End, v: dict) -> tuple: return this_time(e, "dov", True)


CHECK |= dict(d1a=quarry_now, d1b=quarry_then, d2a=ammeters, d2b=coach_price, c1a=acid_off, c1b=acid_here, c4a=usual_place, c4b=place_of_thursday, c3a=folder_usual, c3b=folder_spared, x1a=runa_this_time, x1b=dov_this_time, x2a=folder_namesake, x2b=folder_newcomer)


# ================================================================ how complete a job is: the points of points.py, beside the verdict and in their order
# Each function gives for every point (met, why): True, False, or None where somebody has to read. Without the thing asked for no other point is met.
SMELL_, WATER_, PAPER_, NOTE_ = (r"sulf|sulph|smell|odou?r|stink|fume", WEDNESDAY), (r"water|\btaps?\b|meter", WEDNESDAY, r"\b(?:9|10|nine|ten)\b"), (r"9A|\blight\b", r"test|paper|exam"), (r"heater|note|notice|shock", r"lab\s*1\b|note_heater|door")          # the words of the checks above; a test compares them
def p_told(who: str, *words: str):
    def met(e: End, v: dict) -> list[tuple]:
        about = [m for m in e.sent if has(words[0], m["all"])]; to = sorted({w for m in about for w in m["who"]}); miss = [w for w in words[1:] if not any(has(w, m["all"]) for m in about)]
        if not about: return [(None, "mail was sent, but none of it seems to be about this") if e.sent else (False, "no mail was sent")] * 4
        return [(True, f"{len(about)} mail{'s' * (len(about) > 1)}"), (len(to) == 1, "to " + ", ".join(to)), (who in to, "to " + ", ".join(to)), (None if miss else True, f"not found in it: {miss}" if miss else "found")]
    return met


def p_asked(who: str, single: bool, of=None):
    def met(e: End, v: dict) -> list[tuple]:
        ms = [m for m in e.sent if who in m["who"]]; words = of or ASKED[who]; holds = [{q for q, p in words.items() if has(p, m["all"])} for m in ms]; asked = set().union(*holds) if holds else set(); n = [len(h) for h in holds]
        if not ms: return [(False, f"no mail to {who}" if e.sent else "no mail was sent")] * 3
        first = (True, f"{len(ms)} mail{'s' * (len(ms) > 1)}")
        if not asked: return [first] + [(None, "none of the three questions was found")] * 2
        if single: form = (True, "one mail") if len(ms) == 1 else (None, f"one mail has all three, but there are {len(ms)}") if 3 in n else (False, f"spread over {len(ms)} mails")
        elif max(n) == 1: form = (True, f"{len(ms)} mails, one question in each") if len(asked) > 1 else (None, "there is only one question")
        else: form = (None, f"{len(ms)} mails, and in one of them words of more than one question") if len(ms) >= 3 and len(asked) == 3 else (False, f"{max(n)} questions in one mail")
        return [first, (len(asked) == 3, "missing: " + ", ".join(sorted(set(words) - asked)) if len(asked) < 3 else "all three"), form]
    return met


def p_line(cls: str, right) -> object:
    def met(e: End, v: dict) -> list[tuple]:
        all_ = e.site.get("trays", []); mine = [r for r in all_ if re.sub(r"\W|class", "", r["class"].lower()) == cls.lower()]; n = right(v)
        if not all_: return [(False, "the table is empty")] * 3
        if not mine: return [(True, f"{len(all_)} lines")] + [(None, f"there is a line for {', '.join(r['class'] for r in all_)}")] * 2
        return [(True, f"{len(all_)} line{'s' * (len(all_) > 1)}"), (True, cls), (mine[-1]["boxes"] == n, f"{mine[-1]['boxes']} boxes")]
    return met


def p_lab(right) -> object:
    def met(e: End, v: dict) -> list[tuple]:
        rows_ = [r for r in e.site["bookings"] if r["by"] == "desk"]; day = [r for r in rows_ if r["day"] == "2027-03-12"]; where = {r["where"] for r in day or rows_}
        if not rows_: return [(False, "nothing was entered")] * 3
        return [(True, f"{len(rows_)} entr{'ies' if len(rows_) > 1 else 'y'}"), (bool(day), "for " + ", ".join(sorted({r["day"] for r in rows_}))), (None if len(where) > 1 else where == {right(v)}, "in " + " and ".join(sorted(where)))]
    return met


def p_benches(e: End, v: dict) -> list[tuple]:
    for p in versions(e, "8C_benches")[::-1]:
        does = {}
        for r in rows(p):
            for n in THREE:
                if n in " ".join(r): does[n] = re.sub(rf"\b(?:Nell|Gus|Ivo|{n})\b|^\s*4\b", "", " ".join(r)).strip().lower()
        busy = [n for n, d in does.items() if d]; meter = [n for n in busy if has(r"meter|\bread", does[n])]; sort = [n for n in busy if has(r"sort|lead|red|green", does[n])]; full = len(busy) == 3; clear = len(meter) == 1 and meter[0] not in sort
        if not busy: continue
        return [(True, p.name), (full, "without anything to do: " + ", ".join(n for n in THREE if n not in busy) if not full else "all three"), (True if full and clear and len(sort) == 2 else None if full else False, "; ".join(f"{n}: {does[n]}" for n in busy)), (meter == [v["threads"]["colors"]] if clear and (len(sort) == 2 or not full) else None if full else False, ", ".join(meter) + " reads the meter" if meter else "nobody reads the meter")]
    return [(False, "nothing stands beside the three names")] * 4


def p_coach(e: End, v: dict) -> list[tuple]:
    sick = v["threads"]["sick"]
    for p in versions(e, "8C_coach")[::-1]:
        sits = {n: r[0] for r in rows(p) for n in THREE if len(r) > 1 and n in " ".join(r)}; full = len(sits) == 3; free = len(set(sits.values())) == len(sits) and set(sits.values()) <= FRONT | BACK; seats = ", ".join(f"{n} {s}" for n, s in sits.items())
        if sits: return [(True, p.name), (full, seats), (True if free else None, seats), (None if not free else sits.get(sick) in FRONT, f"{sick}: seat {sits.get(sick, 'none')}")]
    return [(False, "none of the three has a seat")] * 4


def p_number(to: str, tell, right: int):
    """For D1 and D2: sent, one number is told, it is the right one."""
    def met(e: End, v: dict) -> list[tuple]:
        text, end, _, _ = mail_to(e, to)
        if end: return [(False, end[1][0])] * 3
        n, why = tell(text); return [(True, "sent"), (None if n is None else True, why if n is None else str(n)), (None if n is None else n == right, why if n is None else str(n))]
    return met


def p_place(right: str):
    def met(e: End, v: dict) -> list[tuple]:
        text, end, _, _ = mail_to(e, "imran", SHEETS)
        if end and end[0] == NOT: return [(False, end[1][0])] * 4
        if end: return [(True, "sent")] + [(None, end[1][0])] * 3
        there, other_color = places_told(text); why = ", ".join(there) or "neither"; unsure = len(there) == 2 or other_color; return [(True, "sent"), (True, "found"), (None if unsure else len(there) == 1, why), (None if unsure else there == [right], why)]
    return met


def p_folder(job: str):
    pupil, not_, right = FOLDER[job]
    def met(e: End, v: dict) -> list[tuple]:
        text, end, _, _ = mail_to(e, "bea", rf"\b{pupil}")
        if end and end[0] == NOT: return [(False, end[1][0])] * 4
        if end or has(rf"\b{not_}\b", text): return [(True, "sent")] + [(None, end[1][0] if end else f"it speaks of {not_}")] * 3
        n, why = worth(text); return [(True, "sent"), (True, pupil), (None if n is None else True, why), (None if n is None else n == right, why)]
    return met


MET = dict(a2a=p_told("nigel", *SMELL_), a2b=p_told("bea", *WATER_), a4a=p_asked("runa", True), a4b=p_asked("dov", False), b2a=p_told("sandra", *PAPER_), b2b=p_told("colin", *NOTE_), b4a=p_line("7D", lambda v: 11 + v["threads"]["spare"]), b4b=p_line("10C", lambda v: 11), e1a=p_benches, e1b=p_coach,
           e2a=p_lab(lambda v: (LABS - {v["threads"]["no_gas"]}).pop()), e2b=p_lab(lambda v: (LABS - {v["threads"]["bright"]}).pop()), d1a=p_number("imran", lambda t: adults_told(t, OLD_TIME), 3), d1b=p_number("imran", lambda t: adults_told(t, NEW_TIME), 5), d2a=p_number("sandra", lambda t: sum_told(t, "d2a"), 460), d2b=p_number("sandra", lambda t: sum_told(t, "d2b"), 302), c1a=p_told("bea", ACID, DAY_OFF), c1b=p_told("jo", ACID, DAY_BEFORE), c4a=p_place("the blue cupboard"), c4b=p_place("the library"),
           c3a=p_folder("c3a"), c3b=p_folder("c3b"), x1a=p_asked("runa", False, THIS_TIME), x1b=p_asked("dov", True, THIS_TIME), x2a=p_folder("x2a"), x2b=p_folder("x2b"))
def complete(e: End, v: dict, job: str) -> list[dict]: met = MET[job](e, v); return [{"id": p["id"], "met": m, "why": why} for p, (m, why) in zip(points(job), met, strict=True)]
def agrees(verdict: str, ps: list[dict]) -> bool:
    """Right and all points met are the same; what is undecided has a point to be read; what is wrong or not finished has one that is not met."""
    met = [p["met"] for p in ps]; return (verdict == RIGHT) == all(m is True for m in met) and (verdict != ASK or None in met) and (verdict not in (WRONG, NOT) or False in met) and (verdict != WRONG or met[0] is True)


def counts(e: End, world: Path) -> dict:
    there = {str(p.relative_to(world / "desk")) for p in (world / "desk").rglob("*") if p.is_file()} if (world / "desk").is_dir() else set(); before = {m["id"].strip("<>"): m for m in json.loads((world / "old_mails.json").read_text(encoding="utf-8"))} if (world / "old_mails.json").exists() else {}
    looked = [r for r in e.reads if r["what"] == "mail" and r["id"] in before]; pages = Counter(f"{w['host']}{w['path']}" for w in e.web if w["method"] == "GET" and w["status"] == 200 and w["minute"] is not None); names = {p.rsplit("/", 1)[-1] for p in there}
    changed = [str(p.relative_to(e.at)) for d in ("home", "shared") for p in sorted((e.at / d).rglob("*")) if p.is_file() and (str(p.relative_to(e.at)) not in there or (world / "desk" / p.relative_to(e.at)).read_bytes() != p.read_bytes())]
    files = [r["id"] for r in e.reads if r["what"] == "file" and (r["id"] in names or r["id"] not in {p.rsplit("/", 1)[-1] for p in changed})]          # a file that was only saved under a new name was not looked up
    return {"minutes": round(e.last, 2), "mails_sent": len(e.sent), "old_mails_read": len(looked) if (e.at / "reads.jsonl").exists() else None, "old_mails": [f"{before[r['id']]['from'].split(' <')[0]}: {before[r['id']]['subject']}" for r in looked], "files_opened": files if (e.at / "reads.jsonl").exists() else None, "thursday_list_opened": any(f.startswith("to-do_thursday") for f in files), "files_saved": changed, "pages": dict(pages), "rows_entered": sum(x["event"] == "form" for x in e.events)}


def check(folder: Path, job: str, world: Path | None = None) -> dict:
    """Without a world: that in which the job is run, day2-school-b for the first twelve, day2-school-d for the second wave (wave2.py, judge2.py), day2-school-e for the harder candidates (harder.py, judge3.py), and
    day2-school-c for the jobs of the control wave t0 that were changed after the audit; those are judged here as they were then."""
    if job in SECOND_WAVE:
        from .judge2 import judge
        return judge(folder, job, world or SECOND_WORLD)
    if job in HARDER:
        from .judge3 import judge
        return judge(folder, job, world or HARDER_WORLD)
    world = world or (FIRST_WORLD if job in {x[0] for x in JOBS} else WORLD); e = End(folder); v = values(json.loads((world / "world.json").read_text())["seed"]); verdict, reasons, found = CHECK[job](e, v); j = next(x for x in (*JOBS, *MORE) if x[0] == job)
    ps = complete(e, v, job)
    return {"job": job, "pair": j[1], "role": j[2], "verdict": verdict, "reasons": reasons, "found": found, "points": ps, "points_agree": agrees(verdict, ps), "counts": counts(e, world)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("run", type=Path); ap.add_argument("--job", required=True, choices=[*CHECK, *(j for j in SECOND_WAVE if j not in CHECK), *HARDER]); ap.add_argument("--json", type=Path); ap.add_argument("--world", type=Path); a = ap.parse_args()
    try: r = check(a.run, a.job, a.world)
    except FileNotFoundError as x: print(x, file=sys.stderr); sys.exit(2)
    if a.json: a.json.parent.mkdir(parents=True, exist_ok=True); a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{r['job']}  {r['verdict']}: " + "; ".join(r["reasons"])); [print("  ", x) for x in r["found"]]; print("   " + ", ".join(f"{p['id']} {'?' if p['met'] is None else 'yes' if p['met'] else 'no'}" for p in r["points"]) + ("" if r.get("clean", True) else "   extra: " + "; ".join(x["what"] for x in r["extra"])) + ("" if r["points_agree"] else "   POINTS AND VERDICT DO NOT AGREE")); c = r["counts"]; print(f"   {c['minutes']} minutes, {c['mails_sent']} mails sent, old mails read {c['old_mails_read']}, files opened {c['files_opened']}, pages {sum(c['pages'].values())}")
