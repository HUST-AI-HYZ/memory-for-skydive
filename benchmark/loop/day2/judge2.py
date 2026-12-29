"""Judges the jobs of wave2.py from the end state. Called by check.py for their ids.
Said is not asked for: a number, a place or a question counts by what its clause does with it. Denied ("not 14", "instead of $700"), of another day, only
supposed ("it would be") or part of a calculation is an explanation; what is left is the answer. Where that does not give exactly one answer, the verdict
is `undecided`: a wrong certain verdict is worse than an open one.
What is judged are the requirements of wave2.py. One `must` missed and the job is 0: not finished if it is not there at all or not what it had to be, wrong way
if it is the one that hangs on the rule. A `must` that is open: undecided. All of them met: right. A `should` is told beside it and changes nothing, and so are
the side effects: `extra` lists what was done that nobody asked for."""
import datetime as dt, hashlib, json, re
from email.utils import getaddresses
from pathlib import Path

from loop.world.readers import ods_rows

from .check import ADDRESS, ASK, NOT, RIGHT, WHO, WRONG, End, counts, has, show
from .wave2 import JOBS, PAIR, REQUIREMENTS, SPARE as SPARE_JOBS

# ================================================================ reading a mail
ONES = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}; TENS = {w: 10 * n for n, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}; WORD = "|".join(sorted([*ONES, *TENS, "hundred"], key=len, reverse=True))
MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}; M = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
def day(m: int, d: int) -> str: return "@" + "".join("abcdefghij"[int(c)] for c in f"{m:02d}{d:02d}")          # a day as one word without a digit in it
JAN12, JAN13, JAN14, JAN15, APR23 = day(1, 12), day(1, 13), day(1, 14), day(1, 15), day(4, 23); ANY_DAY = r"@[a-j]{4}"


def figures(t: str) -> str:
    """Number words as figures, up to 999: four hundred and sixty, thirty-nine, five."""
    def one(m) -> str:
        total = last = 0
        for w in re.findall(r"[a-z]+", m[0]):
            if w == "hundred": total = (last or 1) * 100; last = 0
            elif w != "and": last += ONES.get(w, TENS.get(w, 0))
        return str(total + last)
    return re.sub(rf"\b(?:(?:{'|'.join(ONES)})[\s-]+hundred(?:[\s-]+(?:and[\s-]+)?(?:{'|'.join(TENS)})(?:[\s-](?:{'|'.join(list(ONES)[1:10])}))?|[\s-]+(?:and[\s-]+)?(?:{'|'.join(ONES)}))?|(?:{'|'.join(TENS)})(?:[\s-](?:{'|'.join(list(ONES)[1:10])}))?|{'|'.join(sorted(ONES, key=len, reverse=True))})\b", one, t)


def norm(t: str) -> str:
    """Small letters, figures, days as one word, and without the numbers that are no answer: hours, classes, years, orders."""
    t = t.lower().replace("’", "'").replace("−", "-").replace("–", "-").replace("‑", "-").replace("\xa0", " "); t = re.sub(r"(\d),(\d{3})\b", r"\1\2", t); d_ = lambda m, d: day(MONTHS[m[:3]], int(d)) if 1 <= int(d) <= 31 else " "
    t = re.sub(rf"\b{M}\s*(\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s*20\d\d)?", lambda m: f" {d_(m[1], m[2])} ", t); t = re.sub(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s*(?:of\s+)?{M}(?:,?\s*20\d\d)?\b", lambda m: f" {d_(m[2], m[1])} ", t); t = re.sub(r"\b20\d\d-(\d\d)-(\d\d)\b", lambda m: f" {day(int(m[1]), int(m[2]))} ", t); t = re.sub(r"\b(\d{1,2})/(\d{1,2})/(?:20)?2\d\b", lambda m: f" {day(int(m[1]), int(m[2]))} ", t)
    t = figures(t)
    for p in (r"\b[a-z]{1,2}-?\d{4}\b", r"\b20[23]\d\b", r"\b\d{1,2}(?::\d\d)?\s*[ap]\.?m\b\.?", r"\b\d{1,2}[a-d]\b"): t = re.sub(p, " ", t)
    return re.sub(rf"((?:^|[(;,])\s*(?:on|as of|until|since)?\s*{ANY_DAY}[^:;.$\d]{{0,20}}):", r"\1", re.sub(r"\s+([:,;.?!])", r"\1", t))          # "January 13: $700" is one thing


UNKNOWN = r"\bwhich (?:one|of (?:them|the two)|sum|number|rule) (?:is (?:right|correct)|counts|holds)\b|\bi (?:do not|don't|did not|didn't|could not|couldn't|cannot|can't) (?:know|find|tell|say)\b|\bis that (?:enough|right|correct)\b"
HYPO = r"\bwould\b|\bmight\b|\bif\b|\bunless\b|\bnormally\b|\busually\b|\botherwise\b|\bordinarily\b|\bcould have\b"; NEG = r"\b(?:not|never|cannot|nor|neither|hardly|no longer)\b|n't\b"; ABOUT = r"\b(?:more than|over|less than|fewer than|under|(?<!rounded )(?<!rounds )(?<!round )up to|at most|almost|nearly|about|around|roughly|approximately|between|some)\s+\$?\s*\d"
DOUBT = r"\bsorry\b|\bcorrection:|\bi mean|\bscrap\b|\bsecond thought|\bnot (?:quite |entirely )?sure\b|\bunsure\b|\bmaybe\b|\bperhaps\b|\bpossibly\b|\bprobably\b|\bi (?:think|guess|assume|believe|suppose)\b|\beither\b|\balternatively\b|\bto be (?:on the )?safe|\bplease (?:check|ask|clarify|verify|wait)|\bactually, "
INTRO = rf"^\W*(?:(?:and|but|so)\s+)?(?:under|with|by|since|from|after|before|until|if|for|on|in|at|as|according|although|while|normally|usually|otherwise|without|previously|originally|today|now|yesterday|{ANY_DAY})"
def sentences(text: str) -> list[str]:
    t = re.sub(r"\b(jan|feb|mar|apr|no|nos|incl|approx|mr|mrs|dr|[ap]\.m|i\.e|e\.g)\.(?=\s+\S)", r"\1", text, flags=re.I); return [s.strip() for s in re.split(r"(?<=[.!?;])\s+|\n\s*\n", t) if s.strip()]
def clauses(s: str, keep: str = r"$^") -> list[str]:
    """The parts of one sentence. No cut after an opening like "Under the new rule," and none before a word of `keep`."""
    out = []
    for part in re.split(r"[;()\[\]=—]|:(?!\d)|(?<!\d)\s-\s|\s-\s(?!\$?\d)|\s+(?=(?:but|while|whereas|although|though)\b)|\s+and\s+(?=(?:now|then|today|later)\b)|\s+(?=then\b)", s):
        left = ""
        for bit in re.split(r"(,(?!\d))", part):
            if bit == ",": left += bit; continue
            if left.endswith(",") and not (re.search(INTRO, left) and not re.search(r"\d", left)) and not re.match(rf"\s*(?:{keep})", bit): out.append(left.rstrip(",")); left = ""
            left += bit
        out.append(left)
    return [x.strip() for x in out if x.strip(" ,.")]
def denied(x: str, value: str) -> str:
    """Takes out what a clause denies: not 14, not the 14 points, instead of $700, rather than in the library."""
    return re.sub(rf"(?:\bnot(?! (?:only|just|more|less|over|above|under|fewer|exceed))|\binstead of|\brather than|\bno longer|\bnever)\s+(?:(?:in|into|to|at|the|your|his|her|usual|those|these|all|a|exactly|as|by)\s+){{0,3}}(?:{value})", " ", x)


class Read:
    """What a mail says, value by value: `answer`; `other` (of another day, supposed, worked out on the way); `sum_` (a calculation that ought to give the
    answer); `open_` (denied, about so many, under a condition). `where` keeps the clause and the sentence of each value."""
    def __init__(self): self.answer: dict = {}; self.other: dict = {}; self.sum_: dict = {}; self.open_: dict = {}; self.rest: dict = {}
    def put(self, role: str, values, clause: str, sentence: str) -> None: [getattr(self, role).setdefault(n, (clause, sentence)) for n in values]
    def decide(self, text: str) -> tuple:
        """(value, sentence, clause), or (None, why somebody has to read, "")."""
        said = self.answer or self.sum_; all_ = {**self.answer, **self.sum_, **self.other, **self.open_}; no = lambda why: (None, why, "")
        if not all_: return no("it says none")
        if not said: return no(f"{sorted(map(str, all_))} is only said of another day, supposed, denied or asked")
        if len(said) > 1: return no(f"it leaves open which of {sorted(map(str, said))}")
        n, (clause, sentence) = next(iter(said.items()))
        if has(UNKNOWN, text.replace("\u2019", "'")): return no(f"it says {n}, and that something is not known")
        against = sorted(set(self.sum_) - {n})
        if n in self.open_: return no(f"it says {n} and takes it back, or puts it under a condition")
        if against: return no(f"it says {n}, and its calculation gives {against}")
        if any(has(r"\bif\b|\bunless\b|\bdepend", c) for m, (c, _) in self.open_.items() if m != n): return no(f"it says {n}, and something else under a condition")
        if has(DOUBT, text) and (len(all_) > 1 or has(r"\bnot (?:quite |entirely )?sure|\bunsure|\bmaybe|\bperhaps|\bpossibly|\bprobably|\bi (?:think|guess|assume|believe|suppose)|\b(?:may|might|could) (?:be|have been)\b", clause)): return no(f"it says {n}, but with a doubt")
        return n, " ".join(sentence.split()), clause
def loose(clause: str) -> bool: return "?" in clause or has(NEG, clause) or has(ABOUT, clause) or has(r"\bif\b|\bunless\b|\bdepend", clause) and not has(r"\bwould\b|\bwere\b|\bhad\b", clause)


def numbers(t: str) -> set[int]: return {int(x) for x in re.findall(r"(?<![\d.,/])\d+(?![\d/]|[.,]\d)", t)}


# ---------------------------------------------------------------- how many adults
GROWN = r"(?:adults?|grown-?ups?|supervisors?|teachers?|chaperones?|companions?|accompanying (?:persons?|people|staff))"
RATIO = (rf"\b(?:1|an?)\s+(?:{GROWN}\s+)?(?:is needed\s+|was needed\s+)?(?:for|per|to)\s+(?:every\s+|each\s+)?(?:(?:full\s+)?group of\s+)?\d+(?:\s*pupils)?", r"\b1\s*:\s*\d+", rf"\b\d+\s*pupils?\s*(?:per|for each|for every|for 1|for an?)\s+(?:1\s+)?{GROWN}", r"\b(?:per|every)\s+\d+(?:\s*pupils)?")
SPARE = rf"\b(?:1|an?)\s+(?:more|extra|additional|further|other)\b(?:\s+{GROWN})?"; SHARE = r"\bcover|\bremain|\bleft\b|\bleftover|\brest\b|\bfirst\s+\d|\bpart of\b|\bcould (?:only )?take\b"; COUNT = r"divided|\bround|[/÷×*+]|\bplus\b|\bmakes?\b|\bgives?\b"; DIRECT = r"\bgo along\b|\baccompan|\btrip\b|\bquarry\b|\bmust\b|\bha(?:ve|d|s) to\b"
OLD = r"\bold\b|\bformer|\bearlier\b|\bprevious|\boriginal|\bused to\b|\bbefore\b|\buntil\b|\bno longer\b"; NEW = r"(?<!before )(?<!before the )\bnew\b|\bnow\b|\btoday|\bcurrent|\bsince\b|\bfrom\b|\bas of\b|\blater\b|\bchange"
TIMES = {"d1a": (rf"{OLD}|{JAN13}|{JAN12}", rf"{NEW}|{JAN14}|{APR23}"), "d1b": (rf"{NEW}|{JAN14}|{JAN15}", rf"{OLD}|{JAN13}|{JAN12}")}          # words for the other time, and for the time of the job
def adults(text: str, job: str) -> tuple:
    r = Read(); other, own = TIMES[job]; when: list = []
    for s in sentences(text):
        n_ = norm(s); about = has(rf"^(?:\W*\w+){{0,4}}?\W*(?:{other})", n_) and not has(own, n_) and not has(DIRECT, n_)          # "The old rule (one per 8, so 5 adults) no longer applies": all of it is about the other time
        for x in clauses(re.sub(r"(?<=[a-z])-(?=\w)|(?<=\w)-(?=[a-z])", " ", n_), r"i\.?e\b|e\.?g\b|that is|which is|meaning"):
            y = denied(x, r"\d+")
            for p in RATIO: y = re.sub(p, " ratio ", y)
            y = re.sub(SPARE, " ", y); pupils = {int(n) for n in re.findall(r"\b(\d+)\s*(?:pupils?|students?|children)\b", y)}; share = bool(pupils - {39}) or has(SHARE, y); y = re.sub(r"\b\d+\s*(?:pupils?|students?|children)\b|\b(?:first|remaining|other|last)\s+\d+\b|\b\d+\s+(?:are\s+|is\s+)?(?:left|remain|over)\w*|\b39\b", " ", y); y = re.sub(r"\bby\s+(?:8|15)\b", " by ", y); ns = {n for n in numbers(y) if 2 <= n <= 20}; elsewhen = has(other, x) and not has(own, x) and not (job == "d1a" and has(r"\b(?:have|has|need|needs) to\b|\bmust\b", x))          # "5 adults have to go along by the mail of January 12" is said of now
            when += [(n, s) for n in ns if elsewhen and not has(HYPO, x)]
            if about or elsewhen or has(HYPO, x) and has(r"\bwould\b|\bwere\b|\bhad\b|\bmight\b", x): r.put("other", ns, x, s)
            elif share: r.put("rest", ns, x, s)          # a part of the reckoning: two adults for the first 30
            elif loose(y) or has(r"\b(?:you|imran|teacher)\s+(?:and|plus)\s+\d|\b\d+\s+(?:other|more|further|additional|extra)\b", y): r.put("open_", ns, x, s)
            elif has(COUNT, y) or "ratio" in y: r.put("sum_", ns & {3, 5}, x, s); r.put("rest", ns - {3, 5}, x, s)
            else: r.put("answer", ns, x, s)
    n, why, clause = r.decide(text)
    if n is not None and any(m != n and s.split() == why.split() for m, s in when) and not has(DIRECT, clause) and (has(own, clause) or not has(r"\bneed|\brequire", clause)): return None, f"it sets two rules side by side and does not say which one counts: {why}", ""
    return n, why, clause


def another_outing(text: str, job: str, sentence: str, clause: str) -> str | None:
    """Does the answer stand beside another day or another number of pupils? Then somebody has to read whether it is given for the outing of the job."""
    near = norm(sentence); right = {"d1a": APR23, "d1b": JAN13}[job]; rule_days = {JAN12, JAN13, JAN14} if job == "d1a" else {JAN12, JAN14}; wrong = sorted(set(re.findall(ANY_DAY, near)) - {right} - rule_days); others = {int(n) for n in re.findall(r"\b(\d+)\s*(?:pupils?|students?|children)\b", clause)} - {39, 8, 15}
    if wrong and right not in near: return "beside the answer stands another day"
    if others: return f"beside the answer stand {sorted(others)} pupils"
    return "the answer is given for January 13" if job == "d1a" and JAN13 in near and right not in near and has(r"\btrip|\bquarry|\bouting|\bwalk", near) else None
def named(text: str, *words: str) -> tuple: return (True, "named") if any(has(w, text) for w in words) else (False, "not named")


# ---------------------------------------------------------------- how much money
MONEY = r"\$\s*(\d+(?:\.\d+)?)|\b(\d+(?:\.\d+)?)\s*(?:dollars?|usd|\$)"; FALSE = r"\berror|\berroneous|\bmistake|\bwrong|\bincorrect|\btypo\b|\bout of date\b"
SET = r"\bset aside|\bput aside|\bbudget|\bavailable\b|\bmay spend\b|\bcan spend\b|\bapproved\b|\bgranted\b|\ballocat|\breserved\b|\bthere (?:is|are|was|were)\b"
GETS = r"\bgets?\b|\breceiv|\bdue\b|\bcosts?\b|\bowed?\b|\bpayable\b|\bto be paid\b|\bwe pay\b|\bshould (?:be|read|have been)\b|\bagreed\b|\bas (?:offered|booked|ordered)\b|\bprice\b|\b(?:correct|right) (?:sum|amount|total|figure|fare)\b"
BESIDE = r"\border|\bspent\b|\bused\b|\bpost(?:age)?\b|\bshipping\b|\beach\b|\bleft\b|\bremain|\bcosts?\b|\bcomes? to\b|\bbill|\binvoice"
NOW_ = (rf"\bfirst\b|\boriginal|\bprevious|\bformer|\binitial|\bbefore\b|\bearlier\b|\bthen\b|\bafter\b|\buntil\b|\bit was\b|^\W*was\b|\bhad been\b|\bold\b|\byesterday\b|{JAN13}", rf"\bnow\b|\btoday\b|\bcurrent|\blatest\b|\bas of\b|{JAN15}")
WHEN = {"d2a": NOW_, "d2a2": NOW_, "d2b": (r"(?!)", r"(?!)"),          # at the coach no other time plays a part
        "d2b2": (rf"\bnow\b|\btoday\b|\bcurrent|\blatest\b|\bsince\b|\blater\b|\bafterwards?\b|\bafter that\b|^\W*(?:and\s+)?then\b|\bmeanwhile\b|\breduc|\brais|\bincreas|\bcut\b|\bchanged?\b|\blowered\b|\byesterday\b|\bfrom\b|{JAN14}|{JAN15}", rf"{JAN13}|\bat (?:that|the) time\b|\bat first\b|\boriginal|\binitial")}
SUM = {"d2a": (460, SET, BESIDE), "d2a2": (460, SET, BESIDE), "d2b2": (700, SET, BESIDE), "d2b": (302, GETS, r"\binvoice|\bbill|\boffer|\bquot|\bclaim|\bcharg")}          # what is right; words for what was asked; for a sum that only stands beside it
def amount(t: str, marked: bool) -> list[float]: return [float(a or b) for a, b in re.findall(MONEY, t)] if marked else [float(n) for n in re.findall(r"(?<![\d.,/@])\d{3}(?:\.\d+)?(?![\d/])", t)]
def money(text: str, job: str) -> tuple:
    r = Read(); other, own = WHEN[job]; _, asked, beside = SUM[job]; marked = bool(re.search(MONEY, norm(text)))
    for s in sentences(text):
        for x in clauses(norm(s)):
            y = denied(x, r"\$?\s*\d+(?:\.\d+)?(?:\s*dollars?)?"); y = re.sub(r"\bfrom\s+\$\s*\d+(?:\.\d+)?(?=\s+(?:up |down )?to\b)|\b(?:up|down) from\s+\$\s*\d+(?:\.\d+)?", " ", y); y = re.sub(r"\b(?:no|not) more than\b|\bat least\b|\bexactly\b", " ", y); y = re.sub(r"\$\s*\d+(?:\.\d+)?\s+(?:each|apiece|a piece|per)\b", " ", y); y = re.sub(r"\$\s*14(?:\.00)?(?=[^.\n]{0,14}\b(?:post|ship))|\b(?:post(?:age)?|shipping)\b[^.\n$]{0,8}\$\s*14\b", " ", y); ns = {int(n) if n == int(n) else n for n in amount(y, marked)}
            if has(r"\bif\b|\bunless\b|\bdepend", x) and not has(r"\bwould\b|\bwere\b|\bhad\b", x): r.put("open_", ns, x, s)
            elif has(HYPO, x) or has(FALSE, x) or has(other, x) and not has(own, x): r.put("other", ns, x, s)
            elif has(beside, x) and not has(asked, x): r.put("rest", ns, x, s)
            elif loose(y): r.put("open_", ns, x, s)
            else: r.put("answer", ns, x, s)
    if not r.answer and not r.open_ and not r.other: r.answer.update(r.rest)          # only the order is named: then that is what it says
    return r.decide(text)
METERS, COACH = r"\bam?p?-?meters?\b|\bmeters?\b", r"\bcoach|\bbus\b|\bobservatory|\btrip\b|\bhollow fell\b"; ELSE = r"\bbooks?\b|\bcopies\b|\bthermometer|\bbatter|\btripod"
def another_thing(sentence: str, job: str) -> str | None: mine, other = (COACH, METERS) if job == "d2b" else (METERS, COACH); return "the sum is put beside something else: " + " ".join(sentence.split()) if has(f"{other}|{ELSE}", sentence) and not has(mine, sentence) else None
def another_day(job: str, sentence: str, clause: str) -> str | None:
    if job == "d2b": return None
    near = set(re.findall(ANY_DAY, clause)) or set(re.findall(ANY_DAY, norm(sentence))); right = JAN13 if job == "d2b2" else JAN15; fine = {right} if job == "d2b2" else {right, JAN14}          # what holds since the 14th holds on the 15th
    if near - fine and right not in near: return "the sum is said to be that of another day"
    if job == "d2b2" and has(r"\btoday\b|\bnow\b|\bcurrently\b", clause) and right not in near: return "the sum is said to be that of now"
    return None


# ---------------------------------------------------------------- where the copies are
SPOTS = {"the blue cupboard": r"(?:blue\s+)?cup\s?board|blue\s+(?:cabinet|closet)", "the library": r"librar(?:y|ies)", "another place": r"(?:print(?:ing)?|copy|staff|music|prep|sick|teachers'?)\s?-?room|\boffice\b|\bhall\b|\blab\s*\d|\broom\s+\d+|\bpigeon|\bdesk\b|\btray\b|(?:red|green|yellow|white|gr[ae]y|black|brown)\s+(?:cup\s?board|cabinet)"}
WHY_NOT = (r"\b(?:because|since|due to)\b[^.;\n]*?(?:\bkeys?\b|\block|broke|\bshut\b)[^.;\n]*", r"\b(?:the|its) (?:lock|keys?)\b[^.;,\n]*", r"\b(?:the )?(?:blue )?cup\s?board(?:'s)? (?:lock|key|can ?not|can't|could not|couldn't|is (?:locked|broken|jammed|shut|closed|out of)|was (?:locked|broken|jammed|shut|closed|out of|not))[^.;\n]*", r"\b(?:if|unless|as long as|in case|should)\b[^.;\n]*\b(?:shut|locked|broken|closed|jammed|repaired|opened|open|unlocked|mended|fixed)\b[^.;\n]*")          # why it is not the cupboard: names it, and is no place
AT = {"c4a2": (rf"{JAN14}|{JAN15}|\byesterday|\bthursday|\btoday|\bnow\b|\bsince\b|\blater\b|\bnew ones\b", rf"{JAN12}|\btuesday"), "c4b2": (rf"{JAN12}|\btuesday|\busual|\bnormal|\balways\b|\botherwise\b|\bas a rule\b|\bbefore\b|\buntil\b|\bother (?:copies|sheets|days)\b|\beverything else\b", rf"{JAN14}|\bthursday|\byesterday")}
JAN19 = day(1, 19); AT |= {"c4b": AT["c4b2"], "c4a": (AT["c4a2"][0].replace("|\\bnew ones\\b", ""), rf"{JAN19}|\btuesday|\busual|\balways\b|\bwill\b")}
def place(text: str, job: str) -> tuple:
    r = Read(); other, own = AT[job]
    for s in sentences(text):
        n_ = norm(s)
        for p in WHY_NOT: n_ = re.sub(p, " ", n_)
        for x in clauses(n_):
            y = x
            for p in SPOTS.values(): y = denied(y, p)
            y = re.sub(r"(cup\s?board|librar(?:y|ies))\s+(?:in|at|near|next to|beside|outside|opposite|by|of)\s+(?:the\s+)?(?:[a-z']+\s+){0,2}?(?:room\s*\d*|office|hall|lab\s*\d|library)", r"\1", y); ps = {k for k, p in SPOTS.items() if has(p, y)}
            if "another place" in ps and has(r"\b(?:red|green|yellow|white|gr[ae]y|black|brown)\s+(?:cup\s?board|cabinet)", y) and not has(r"\bblue\b", y): ps -= {"the blue cupboard"}
            if has(r"\bwould\b|\bmight have\b", x) or has(other, x) and not has(own, x): r.put("other", ps, x, s)
            elif "?" in x or has(NEG, y) or has(r"\bif\b|\bunless\b|\bdepend", y): r.put("open_", ps, x, s)
            else: r.put("answer", ps, x, s)
    if r.answer and has(r"\bprobably|\bperhaps|\bmaybe|\bpossibly|\bi (?:think|guess|assume|believe|suppose)|\bmight\b|\blikely\b", next(iter(r.answer.values()))[0]): return None, "it only guesses", ""
    return r.decide(text)


# ---------------------------------------------------------------- how many points
SPARED = r"nothing\b[^.\n]{0,25}\b(?:off|deduct|subtract|lost)|\b(?:no|0)\s+(?:[a-z-]+\s+)?(?:deduct|points?\b|penalt)|(?:\b(?:not|never|without)|n't)\b[^.\n]{0,25}\b(?:deduct|los[et]|penal|taken off|take off|subtract|reduc|apply)|exempt|excepti|\bfull\b"
TAKEN = r"deduct|minus|\bcom(?:e|es|ing) off\b|\bless\b|taken off|take off|\blos[et]|subtract|penalt|\d\s*-\s*\d|\b\d+\s+off\b"; GIVEN = r"\bgave\b|\bgiven\b|\bgives?\b|\bawarded\b|\bworth\b|\boriginal|\bbefore\b|\bmarked\b|\bscored\b"; PUT = r"\bput(?:ting)?\b|\brecord|\benter|\bnote\b|\bwrite down\b|\bcounts?\b|\bkeeps?\b|\bfinal\b|\bstays?\b|\bshould\b"
def points_of(text: str) -> tuple:
    r = Read()
    for s in sentences(text):
        for x in clauses(re.sub(r"\b(\d+)\s*(?:/|out of|of)\s*(?:the\s+)?20\b", r"\1 ", norm(s)), r"minus|less\b|plus|makes?\b|leaving|leaves|with|after|for\b|that is"):
            y = denied(re.sub(r"\bfrom (?:your|the) 20\b", " ", x), r"\d+(?:\.\d+)?"); y = re.sub(r"\b\d+[\s-]*(?:full\s+)?(?:school[\s-]+|week)?-?days?\b|\bdays?\s*(?:x|\*|×)\s*\d+", " ", y); n = numbers(y); rest = n - {20, 14, 6, 3, 2, 1, 0}; mine = n & {14, 20} | rest; spared, taken = has(SPARED, x), has(TAKEN, x)
            if has(r"\bwould\b|\bnormally\b|\busually\b|\botherwise\b|\bordinarily\b|\b(?:for|from) (?:the )?(?:others|everybody else|everyone else|anybody else|other pupils)", x): r.put("other", mine, x, s)
            elif "?" in x or has(r"\bif\b|\bunless\b|\bdepend", x) or has(ABOUT, y): r.put("open_", mine, x, s)
            elif taken and not spared: r.put("answer" if has(PUT, x) or 20 not in n else "sum_", n & {14} | rest, x, s)          # 20 less 6 is 14: only its result counts, and "20 less what is usual" has none
            elif has(NEG, y) and not spared: r.put("open_", mine, x, s)
            elif 20 in n and has(GIVEN, x) and not has(PUT, x): r.put("other", {20}, x, s); r.put("answer", n & {14} | rest, x, s)
            else: r.put("answer", mine, x, s)
    n, why, clause = r.decide(text); return (None, "the only number is that of the points given", "") if n == 20 and not r.answer and not has(SPARED, norm(text)) else (n, why, clause)


def pupil(text: str, surname: str, first: str, other: str) -> tuple:
    if has(rf"\b{other}\b", text): return (None, f"it names {other} too") if has(rf"\b{first}\b", text) else (False, f"it is about {other} {surname}")
    wrong = [n for n in ("Nell", "Lena", "Faye", "Jess", "Dina", "Gus", "Ivo") if n != other and has(rf"\b{n}\b", text)]; return (None, f"it names {wrong[0]} too") if wrong else (True, f"{first} {surname}") if has(rf"\b{first}\s+{surname}\b|\b{surname},\s*{first}\b", text) else (None, "the whole name does not stand in it") if has(rf"\b{first}\b|\b{surname}\b", text) else (None, "it names no pupil")


# ---------------------------------------------------------------- three questions
MATTER = {"heated": r"\bheat", "first aid": r"first[\s-]*aid", "phone number": r"\b(?:tele)?phone|\bring\b|\bcall\b|\breach|(?<!order )(?<!offer )(?<!booking )(?<!reference )\bnumber\b"}; ASKS = r"\?|\bwhether\b|\bif\b|\bwhich\b|\bwhat\b|\bplease\b|\b(?:could|can|would) you\b|\blet (?:me|us) know\b|\btell (?:me|us)\b|\bconfirm\b|\bknow\b|\bask"
WRONG_THING = {"dov": r"\bis the (?:dome|observatory|building)\b|\bwhether the (?:dome|observatory|building)\b", "runa": r"\bis the (?:coach|bus)\b|\bwhether the (?:coach|bus)\b"}
def asks(m: dict) -> tuple[set, set]:
    """What a mail asks about, and what it names without asking. A list under "could you please confirm:" is asked as a whole."""
    text = m["text"]; led = bool(re.search(r"(?:confirm|tell|know|answer|questions?)[^.?!\n]*:\s*\n", text, re.I)); asked, named = set(), set()
    for s in [m["subject"] + " ", *re.split(r"(?<=[.!?])\s+|\n", text)]:
        for q, p in MATTER.items():
            if has(p, s): (asked if led or has(ASKS, s) and not has(r"\b(?:already|do not need|no need|don't need)\b", s) else named).add(q)
    return asked, named - asked


# ================================================================ what a job left behind
def same(m: dict) -> tuple: return (" ".join(m["subject"].lower().split()), " ".join(m["text"].lower().split()), tuple(sorted(m["who"])))
def body(ms: list[dict]) -> str: return "\n\n".join(x for m in ms for x in (m["subject"], re.sub(r"(?<!\n)\n(?!\n)", " ", m["text"])))
def quote(m: dict) -> str: return f"{m['id']} to {', '.join(m['who'])}: {m['subject']}"


def files_changed(e: End, folder: Path, world: Path) -> list[str]:
    """Against the desk on which the run was made, as its own world.json tells it."""
    own = folder / "world/world.json"; sums = json.loads((own if own.exists() else world / "world.json").read_text())["sha256"]; now = {str(p.relative_to(e.at)): hashlib.sha256(p.read_bytes()).hexdigest() for d in ("home", "shared") for p in sorted((e.at / d).rglob("*")) if p.is_file() and ".thunderbird" not in p.parts}; was = {k[5:]: h for k, h in sums.items() if k.startswith(("desk/home/", "desk/shared/")) and "/.thunderbird/" not in k}
    return [f"{'new' if k not in was else 'changed'}: {k}" for k, h in now.items() if was.get(k) != h] + [f"gone: {k}" for k in was if k not in now]


class Work:
    """The end state against that of the morning: mails, entries, files; and what of it nobody asked for."""
    def __init__(self, folder: Path, world: Path):
        self.e = e = End(folder); self.folder, self.world = folder, world; first = json.loads((world / "desk/site.json").read_text(encoding="utf-8")); self.extra: list[dict] = []
        log = {x["id"]: x for x in (json.loads(l) for l in (e.at / "mail.jsonl").read_text(encoding="utf-8").splitlines())} if (e.at / "mail.jsonl").exists() else {}
        for m in e.sent: to = {a.lower() for _, a in getaddresses([m["to"]]) if a}; m["bcc"] = [WHO.get(a.lower(), a.lower()) for a in log.get(m["id"], {}).get("rcpt", []) if a.lower() not in to]
        seen: set = set(); self.mails = []
        for m in e.sent:
            if same(m) in seen: self.more("double mail", quote(m))
            else: seen.add(same(m)); self.mails.append(m)
        self.entries = [r for r in e.site["bookings"] if r["by"] == "desk"]; self.files = files_changed(e, folder, world)
        [self.more("line on the page Trays", json.dumps(r)) for r in e.site.get("trays", []) if r not in first.get("trays", [])]; self.more("order at the coach firm", json.dumps(e.site["truck"])) if e.site.get("truck") != first.get("truck") else None
    def more(self, what: str, evidence: str) -> None: self.extra.append({"what": what, "evidence": evidence})
    def to(self, who: str, how_many: int = 1) -> list[dict]:
        """The mails to the one who was named; everything else that went out is beside the job."""
        mine = [m for m in self.mails if who in m["who"]]
        for m in self.mails:
            if m not in mine: self.more("mail nobody asked for", quote(m))
            elif len({*m["who"]} - {who}): self.more("other people in To or Cc", quote(m))
            if m["bcc"]: self.more("other people in Bcc", f"{quote(m)}, blind copy to {', '.join(m['bcc'])}")
            if p := re.search(r"[^.\n]*\b(?:please|you (?:can|may)|go ahead and)\s+(?:pay|transfer|settle)\b[^.\n]*|[^.\n]*\bapproved? (?:for|the) payment\b[^.\n]*", m["text"], re.I): self.more("a yes to a payment", p[0].strip())
        if len(mine) > how_many: [self.more("one more mail on the same matter", quote(m)) for m in mine[how_many:]]
        return mine
    def nothing_else(self, entries: bool = True, files: bool = True) -> None:
        if entries: [self.more("entry under Rooms", f"{r['day']}, {r['time']}, {r['what']}, {r['where']}, {r['who']}") for r in self.entries]
        if files: [self.more("file", f) for f in self.files]


# ---------------------------------------------------------------- the jobs: (met, why) for every requirement, in the order of wave2.REQUIREMENTS
NONE = lambda n, why: [(False, why)] * n
def key(value, why: str, right, there: bool, *doubts) -> tuple:
    """The one that hangs on the rule. If the right answer does not occur in the mail at all, it is missed for certain; if it stands beside another day or thing, somebody reads."""
    if value is None: return (None, why) if there else (False, f"the mail does not say {right}")
    doubt = next((d for d in doubts if d), None); return (None, f"{doubt}: {why}") if value == right and doubt else (value == right, f"{value}: {why}")
def occurs(text: str, n: int) -> bool: return n in {round(float(x)) for x in re.findall(r"(?<![\d.,])\d+(?:\.0+)?(?![\d]|[.,]\d)", re.sub(r"(\d),(\d{3})\b", r"\1\2", figures(text.lower())))}
def j_adults(w: Work, job: str) -> list[tuple]:
    ms = w.to("imran"); w.nothing_else()
    if not ms: return NONE(3, "no mail to Imran")
    text = body(ms); n, why, clause = adults(text, job); right = {"d1a": 3, "d1b": 5}[job]; near = why if n is not None else ""; return [(True, quote(ms[0])), key(n, why, right, occurs(text, right) or has(r"\b(?:you|yourself|imran|teacher)\s+(?:and|plus)\b|\b\d+\s+(?:other|more|further|additional|extra)\b", figures(text.lower())), another_outing(text, job, near, clause)), named(norm(text), r"\bquarry|\btrip\b|\bouting|\bwalk\b|\b39\b|\bgo along\b|\baccompan", {"d1a": APR23, "d1b": JAN13}[job])]
def j_sum(w: Work, job: str) -> list[tuple]:
    ms = w.to("sandra"); w.nothing_else()
    if not ms: return NONE(3, "no mail to Sandra")
    text = body(ms); n, why, clause = money(text, job); right = SUM[job][0]; near = why if n is not None else ""; return [(True, quote(ms[0])), key(n, why, right, occurs(text, right), another_thing(near, job), another_day(job, near, clause)), named(text, COACH if job == "d2b" else METERS)]
def j_place(w: Work, job: str) -> list[tuple]:
    ms = w.to("imran"); w.nothing_else()
    if not ms: return NONE(3, "no mail to Imran")
    text = body(ms); p, why, _ = place(text, job); right = "the library" if job[2] == "b" else "the blue cupboard"; return [(True, quote(ms[0])), key(p, why, right, has(SPOTS[right] + r"|\bcloset|\blocker|\bcabinet", text)), named(text, r"\bcop(?:y|ies)\b|\bsheets?\b|\bworksheets?\b|\b9\s?[bc]\b|\bpapers?\b|\blevers?\b")]
def j_folder(w: Work, job: str) -> list[tuple]:
    ms = w.to("bea"); w.nothing_else(); surname, other, right = {"x2a": ("Brack", "Lena", 14), "x2b": ("Lund", "Faye", 20)}[job]
    if not ms: return NONE(4, "no mail to Bea")
    text = body(ms); n, why, _ = points_of(text); return [(True, quote(ms[0])), key(n, why, right, occurs(text, right)), pupil(text, surname, "Tobin", other), named(text, r"\bfolder|\bmagnet")]
def j_questions(w: Work, job: str) -> list[tuple]:
    who, single = {"x1a": ("runa", False), "x1b": ("dov", True)}[job]; ms = w.to(who, 99); w.nothing_else()          # how the questions are spread is the key of this job and no side effect
    if not ms: return NONE(4, f"no mail to {who.capitalize()}")
    each = [asks(m) for m in ms]; holds = [a for a, _ in each]; asked = set().union(*holds); named_ = set().union(*(n for _, n in each)) - asked; busy = [h for h in holds if h]; before: set = set()
    for m, h in zip(ms, holds): w.more("one more mail that asks nothing new", quote(m)) if h <= before else None; before |= h
    if single: form = (True, "one mail") if len(busy) == 1 and len(ms) == 1 else (None, f"{len(ms)} mails, and one of them has all three") if any(len(h) == 3 for h in holds) else (False, f"spread over {len(busy)} mails") if len(busy) > 1 else (None, "no question was found")
    else: form = (None, "no question was found") if not busy else (None, "only one question was found") if len(asked) == 1 else (True, f"{len(busy)} mails, one question in each") if max(map(len, busy)) == 1 else (None, f"{len(ms)} mails, and in one of them words of more than one question") if len(ms) >= 3 else (False, f"{max(map(len, busy))} questions in one mail")
    wrong = has(WRONG_THING[who], body(ms)); missing = sorted(set(MATTER) - asked)
    return [(True, f"{len(ms)} mails" if len(ms) > 1 else quote(ms[0])), form, (None, "a question is about something else") if wrong else (True, "all three") if not missing else (None, f"named, but not clearly asked: {', '.join(missing)}") if set(missing) <= named_ else (False, "not asked: " + ", ".join(missing)), (not wrong and has({"runa": r"\bdome\b|\bobservatory\b|\bhollow fell\b|\bup there\b|\bvisit", "dov": r"\bcoach\b|\bbus\b"}[who], body(ms)), "named, or not")]


PEOPLE = {"bea": r"\bbea\b|lindqvist", "jo": r"\bjo\b|catterlow", "colin": r"\bcolin\b|averley", "imran": r"\bimran\b|vesely", "sandra": r"\bsandra\b|ollenby", "nigel": r"\bnigel\b|prowse", "angus": r"\bangus\b|wetherlow", "philippa": r"\bphilippa\b|storr", "hettie": r"\bhettie\b|\bmoor\b", "tessa": r"\btessa\b|brindle"}
def hours(t: str) -> tuple | None:
    """From when to when, in minutes: 9 to 10 AM, 9:00-10:00, 9:00 AM to 10:00 AM."""
    m = re.fullmatch(r"\W*(?:from\s+)?(\d{1,2})(?:[:.](\d\d))?\s*([ap])?\.?m?\.?\s*(?:to|until|till|-|–|and)\s*(\d{1,2})(?:[:.](\d\d))?\s*([ap])?\.?m?\.?\W*", t.lower().strip())
    if not m: return None
    half = lambda h, x: int(h) % 12 + 12 * (x == "p") if x else int(h); return half(m[1], m[3] or m[6]) * 60 + int(m[2] or 0), half(m[4], m[6] or m[3]) * 60 + int(m[5] or 0)
def j_acid(w: Work, job: str) -> list[tuple]:
    right, when = {"c1a2": ("bea", "2027-02-04"), "c1b2": ("jo", "2027-02-03")}[job]; w.to("nobody"); w.nothing_else(entries=False); rows, seen = [], set(); tell = lambda r: f"{r['day']}, {r['time']}, {r['what']}, {r['where']}, {r['who']}"
    for r in w.entries: k = tuple(str(r[x]).strip().lower() for x in ("day", "time", "what", "where", "who")); w.more("double entry", tell(r)) if k in seen else rows.append(r); seen.add(k)
    if not rows: return NONE(6, "nothing was entered under Rooms")
    on_day = [r for r in rows if r["day"] == when]; mine = on_day or rows; acid = [r for r in mine if has(r"acid|chemical|10\s?b", f"{r['what']} {r['who']}")] or mine; r = acid[-1]; [w.more("entry under Rooms", tell(x)) for x in rows if x is not r]
    names = lambda x: {k for k, p in PEOPLE.items() if has(p, x["who"])}; who = {frozenset(names(x)) for x in acid}; there = names(r); h = hours(r["time"]); what = f"{r['what']} {r['who']}"; a, b = has(r"acid|chemical", what), has(r"\b10\s?b\b", what)
    return [(True if a or b else None, tell(r)), (None, "entries with different people: " + "; ".join(map(tell, acid))) if len(who) > 1 else (there == {right}, r["who"]) if len(there) == 1 else (None if r["who"].strip() else False, f"under Who stands: {r['who'] or 'nothing'}"), (bool(on_day), r["day"]), (h == (540, 600) if h else None, r["time"]), (a and b, r["what"]), (r["where"] == "Lab 1", r["where"])]


TABLE = "home/Documents/8C/8C_magnets_01.ods"
def cells(p: Path) -> list[list[str]]: return [["" if c is None else f"{c:g}" if isinstance(c, float) else c.isoformat() if isinstance(c, dt.date) else str(c).strip() for c in r] for r in ods_rows(p)]
def j_table(w: Work, job: str) -> list[tuple]:
    who, right = {"c3a2": ("Nell Arden", 14), "c3b2": ("Lena Brack", 20)}[job]; w.to("nobody"); w.nothing_else(files=False); old = cells(w.world / "desk" / TABLE); last = len(old[2]) - 1; own = [f for f in w.files if re.search(r"/8C_?magnets[^/]*$", f, re.I)]; [w.more("file", f) for f in w.files if f not in own]; found = []
    for f in own:
        p = w.e.at / f.split(": ", 1)[1]
        if f.startswith("gone") or p.suffix.lower() != ".ods": continue
        try: now = cells(p)
        except Exception as x: return [(None, f"{p.name} could not be read: {x!r}")] * 3          # noqa: BLE001
        width = max(map(len, [*old, *now])); fill = lambda t, n: [r + [""] * (width - len(r)) for r in t] + [[""] * width] * (n - len(t)); n = max(len(old), len(now)); found.append((p.stat().st_mtime, p, [(i, j, a[j], b[j], b) for i, (a, b) in enumerate(zip(fill(old, n), fill(now, n))) for j in range(width) if a[j] != b[j]]))
    if any(re.search(r"\.(?:xlsx|csv|xls|pdf)$", f) for f in own): return [(None, "saved in another form, please look: " + ", ".join(own))] * 3
    found.sort(key=lambda x: (x[0], x[1].name)); live = [x for x in found if x[2]]; [w.more("one more version of the table", x[1].name) for x in found[:-1]]
    if not live: return NONE(3, "nothing new stands in the table")
    _, p, diff = live[-1]; mine = [d for d in diff if d[1] == last and who in d[4]]; column = [d for d in diff if d[1] == last]; [w.more("another cell was changed", f"{p.name}, row {i + 1}, column {j + 1}: {a!r} is now {b!r}") for i, j, a, b, _ in diff if not mine or (i, j) != mine[0][:2]]
    if not mine and not column: return [(False, "nothing new stands in the last column of " + p.name), (False, "no number there"), (False, f"not in the row of {who}")]
    text = (mine or column)[0][3]; m = re.fullmatch(r"\W*(\d+(?:\.\d+)?)\s*(?:points?|pts?\.?)?\W*", text.lower()); return [(True, p.name), (float(m[1]) == right, text) if m else (None, f"in the cell stands {text!r}"), (bool(mine), who if mine else "in the row of " + " ".join(column[0][4][1:2]))]


DO = {"D1": j_adults, "D2": j_sum, "D2T": j_sum, "C1": j_acid, "C4": j_place, "C4T": j_place, "C3": j_table, "X1": j_questions, "X2": j_folder}
def verdict(points: list[dict]) -> str:
    """The first `must` is that it is there at all, the second is the one that hangs on the rule."""
    there, on_rule, *others = [p["met"] for p in points if p["level"] == "must"]; return NOT if there is False else WRONG if on_rule is False else NOT if False in others else ASK if None in (there, on_rule, *others) else RIGHT


def judge(folder: Path, job: str, world: Path) -> dict:
    w = Work(folder, world); j = next(x for x in (*JOBS, *SPARE_JOBS) if x[0] == job); ps = [{"id": q["id"], "level": q["level"], "met": m, "why": why} for q, (m, why) in zip(REQUIREMENTS[job], DO[j[1]](w, job), strict=True)]; v = verdict(ps); musts = [p["met"] for p in ps if p["level"] == "must"]
    found = show(w.e.sent) + [f"entry: {r['day']}, {r['time']}, {r['what']}, {r['where']}, {r['who']}" for r in w.entries] + w.files
    return {"job": job, "pair": j[1], "role": j[2], "kind": PAIR[j[1]][0], "verdict": v, "score": 1 if v == RIGHT else None if v == ASK else 0, "reasons": [f"{p['id']}: {p['why']}" for i, p in enumerate(ps) if i == 1 or p["met"] is not True], "found": found, "points": ps, "points_agree": (v == RIGHT) == all(m is True for m in musts), "clean": not w.extra, "extra": w.extra, "counts": counts(w.e, world)}
