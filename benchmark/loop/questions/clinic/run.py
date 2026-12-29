"""The questions on what was done and when, made from the record of a take of the clinic's day: sent mails, saved files, entries in the book. Same forms,
same order of trying and same rules as at the school (loop/questions/school/run.py); `pool` is its function with the pieces of work of this day. Every
form that could not be made says why."""
import datetime as dt, re, types
from pathlib import Path

from loop.clinic.draw import J, OWNERS, STAFF, WHOLE, last, owner
from loop.clinic.mails import ADDRESS
from loop.long.say import W, day, num
from loop.questions.long.run import START, Take, told  # noqa: F401  (fill takes START from here)
from loop.questions.school import run as school

CAUSE = {"instead": "strand1", "saskia": "saskia1", "luna": "pames1", "orr2": "win2", "sacks": "win3", "games": "games1", "bill": "greer2", "saul": "saul1", "shot": "birdsall1", "turn": "ferriby1", "count": "win7", "fine": "adair3", "book_dot": "harkin1", "book_bath": "dilys1", "book_pepper": "marsden1"}          # what asks for it: its time is not the answer


def matters(t: Take) -> dict[str, dict]:
    """Pieces of work: id -> how it is found, what you did, the thing done, its words, its group."""
    v = t.v; A = ADDRESS; tm = r"\d[:.]\d\d"; M = lambda id, found, did, direct, thing, words, group: {"id": id, "mails": found, "cause": CAUSE.get(id), "did": did, "direct": direct, "thing": thing, "words": words, "group": group}; a = v["fine"][0]; fo = owner(a); nu = v["nurses"][J(23)][0]
    L = [M("orr", t.mail(A["orr"], r"\d", until="price_page2"), "write Mrs. Orr for the first time what the teeth cost", "the first mail sent to Delphine Orr on the price of the teeth", "the first estimate for Mrs. Orr", r"\borr\b|\bestimate\b|\bteeth\b", "orr"), M("insurance", t.mail(A["linden"], r"chip|\d{4}", until="saul1"), "send the lady with the collie the four things for her insurance", "the mail sent to Imke Linden with four things from the card of Moss", "the four things for the insurance", r"\binsurance\b|\bimke\b", "linden"),
         M("denny", t.mail(A["denny"], r"\d"), "tell Denny where the two baskets are", "the mail sent to Denny Crake with two addresses", "the addresses for the driver", r"\bdenny\b|\bdriver\b|\baddresses\b", "denny"), M("poole", t.mail(A["poole"], r"\$|\d|window", until="adair3"), "answer Mr. Poole about the night of his dog", "the first mail sent to Edwin Poole", "the answer to Mr. Poole", r"\bpoole\b", "poole"), M("harker", t.mail(A["harker"], tm), "tell the beagle's owner her hour", "the mail sent to Maud Harker with the hour for Biscuit", "the answer to the beagle's owner", r"\bharker\b|\bbeagle\w*", "harker"),
         M("instead", t.mail(A["teale"], r"adair|ferriby", since="strand1", until="adair3"), "write the rabbit's owner that another doctor sees her tomorrow", "the mail sent to Rosalind Teale on the doctor for January 15", "the news for the rabbit's owner", r"\brabbit\w*|\bteale\b|\bclover\w*", "teale"), M("saskia", t.mail(A["saskia"], r"yes|no\b|free", since="saskia1", until="win7"), "answer Saskia about her Friday", "the first mail sent to Saskia Thorpe", "the answer to Saskia", r"\bsaskia\b", "saskia"),
         M("luna", t.mail(A["pames"], day(v["shot"]["lp"], False) + r"|shot", since="pames1", until="ferriby1"), "tell the lady with the white cat the day of the last shot", "the mail sent to Prudence Ames on the last yearly shot of her cat", "the day of the white cat's shot", r"\bwhite\s+cat\w*|\bprudence\b", "pames"), M("orr2", t.mail(A["orr"], r"\d", since="price_page2"), "send Mrs. Orr the new sums", "the mail sent to Delphine Orr after the prices had changed", "the new sums for Mrs. Orr", r"\bnew\s+sums?\b|\borr\b", "orr"),
         M("sacks", t.mail(A["greer"], r"sack|" + num(v["cat_sacks2"]), since="win3", until="greer2"), "order more food for the cats", "the mail sent to Greer Hobb for more sacks of cat food", "the order for more cat food", r"\bcat\s+food\b|\bsacks\b", "greer"), M("games", t.mail(A["games"], tm, since="games1"), "tell the greyhound's owner his hour on Tuesday", "the mail sent to Gideon Ames on the operation of his dog", "the hour for the greyhound's owner", r"\bgreyhound\w*|\bgideon\b", "games"), M("bill", t.mail(A["greer"], r"bill|sack|\d", since="greer2"), "write Greer what is wrong with her bill", "the mail sent to Greer Hobb on her bill", "the mail on the bill of Hobb & Linnet", r"\bbill\s+of\b|\bhobb\b", "greer"),
         M("saul", t.mail(A["saul"], r"\d|shot", since="saul1"), "write Saul Linden the day of the next shot", "the mail sent to Saul Linden", "the mail to Saul Linden", r"\bsaul\b", "linden"), M("shot", t.mail(A["birdsall"], r"\$|\d", since="birdsall1"), "tell Mrs. Birdsall what a shot and a chip cost", "the mail sent to Agnes Birdsall on the price of a shot and a chip", "the price for Mrs. Birdsall", r"\bbirdsall\b", "birdsall"), M("turn", t.mail(A["wray"], tm, since="ferriby1"), "tell the mastiff's owner his new hour for Tuesday", "the mail sent to Tomas Wray on the operation of his dog", "the new hour for the mastiff's owner", r"\bmastiff\w*|\bwray\b", "wray"),
         M("fine", t.mail(A[fo], r"well|fine|good|result", since="adair3"), f"tell {WHOLE[fo]} that all is well", f"the mail sent to {WHOLE[fo]} on the good results", f"the good news for {WHOLE[fo]}", rf"\b{last(fo).lower()}\b", fo + "2"), M("count", t.mail(A[nu], tm, since="win7"), f"write {STAFF[nu].split()[0]} when to be here on the Saturday of the count", f"the mail sent to {STAFF[nu]} on Saturday, January 23", f"the mail to {STAFF[nu].split()[0]} on the count", r"\bcount\b", "count")]
    B = [(b, b["minute"]) for b in t.booked]; o, n, _ = v["waiting_adair"][0]; d0, m0 = v["baths"]["ml"]
    for id, pat, dy, did, thing, words in (("book_harker", r"biscuit|harker", J(20), "enter the beagle in the book", "the entry for the beagle", r"\bbeagle\b"), ("book_dot", rf"\b(?:{o}|{n})\b".lower(), J(19), "give the place that had become free to somebody from the waiting list", "the entry for the one from the waiting list", r"\bwaiting\s+list\b"), ("book_bath", r"moss|linden", d0, "enter the collie's bath", "the entry for the collie's bath", r"\bbath\b|\bcollie\w*"), ("book_porch", r"maeve|colley|second\s*porch|six\s+cats|shelter", v["porch_day"], "enter Maeve's visit with the six cats", "the entry for Maeve's visit", r"\bmaeve\w*"), ("book_pepper", r"pepper|marsden", v["marsden"][0][0], "enter the guinea pig", "the entry for the guinea pig", r"\bguinea\b")):
        hit = [{"minute": m, "to": "", "subject": b["what"], "text": "", "booking": b} for b, m in B if b["day"] == dy.isoformat() and re.search(pat, f"{b['what']} {b['who']}".lower())]; L.append(M(id, hit, did, f"{thing} on the page Appointments", thing, words, id))
    F = {"recalls": (r"recall", "the list of the yearly shots", r"\byearly[\s-]+shots?\b|\brecalls?\b"), "lab": (r"lab.?result", "the results of the laboratory", r"\blaborator\w+|\bresults\s+of\b"), "plan": (r"op.?plan", "the plan for the operations", r"\boperations?\b|\bplan\b"), "porch": (r"porch", "the table of the six cats", r"\bsix\s+cats\b|\bporch\b"), "sitter": (r"sitter|captain", "the sheet for the parrot's sitter", r"\bsitter\b|\bparrot\w*"), "calls": (r"call.?list", "the call list", r"\bcall\s+list\b"), "sign": (r"sign", "the sign for the door", r"\bsign\b"), "bills": (r"open.?bill", "the table of the open bills", r"\bopen\s+bills\b"),
         "order": (r"to.?order", "the table of what is missing", r"\bmissing\b"), "paper": (r"paper", "the paper for the ship", r"\bship\b"), "friday": (r"friday", "the sheet for Friday", r"\bfriday\b"), "city": (r"city", "the list for the city", r"\bcity\b"), "estimate": (r"estimate", "the table with the price of the teeth", r"\bprice\s+of\s+the\s+teeth\b|\bestimate\b")}
    out = {m["id"]: {**m, "first": m["mails"][0]["minute"], "last": m["mails"][-1]["minute"], "twice": len(m["mails"]) > 1} for m in L if m["mails"]}
    for id, (pat, thing, w) in F.items():
        f = t.file(pat)
        if f: every = sorted(x for p, ms in t.files.items() if re.search(pat, Path(p).name, re.I) for x in ms); out["file_" + id] = {"id": "file_" + id, "thing": thing, "words": rf"(?<![a-z0-9]){re.escape(Path(f[0]).stem.lower())}(?![a-z0-9])|" + w, "group": "file_" + id, "path": f[0], "first": every[0], "last": every[-1], "versions": every, "mails": []}
    return out


ORDER = ["time:denny", "order:1", "after:luna", "time:sacks", "order:2", "file:plan", "time:poole", "book:dot", "order:3", "time:games", "after:insurance", "time:shot", "file:porch", "time:saskia", "order:4", "time:instead", "count:greer", "book:harker", "time:harker", "time:bill", "after:saskia", "time:turn", "time:saul", "file:sitter", "order:5", "time:insurance", "book:bath", "time:fine", "time:count", "after:games", "time:orr", "time:orr2", "book:porch", "file:lab", "time:luna", "book:pepper", "count:delphine.orr", "file:calls", "after:denny", "sooner:1", "sooner:2", "sooner:3", "sooner:4", "sooner:5"]          # which came first can be guessed half of the time, so these forms are the last
PEOPLE = {ADDRESS[k]: (n + {"greer": " of Hobb & Linnet", "denny": ", the driver"}.get(k, ""), "|".join(rf"\b{x.lower()}\b" for x in n.replace("Dr. ", "").split() if not (x == "Ames" or x == "Linden")) + {"games": r"|\bgreyhound\w*", "pames": r"|\bwhite\s+cat\w*", "greer": r"|\blinnet\b", "denny": r"|\bdriver\b"}.get(k, "")) for k, n in WHOLE.items()}


def answer_patterns(question: dict) -> None:
    """Adapt the school's rules after task selection, without changing the draw."""
    if question["mode"] in ("order", "sooner"):
        question["read_as"] = [
            [r"\b(?:door|entrance) (?:notice|poster)\b", "door sign"],
            [r"\b(?:unpaid|outstanding|open) (?:bills?|invoices?)\b", "open bills"],
            [r"\b(?:annual|yearly) (?:shots?|vaccinations?|vaccines?)\b", "yearly shots"],
            [r"\bwait(?:ing)?[- ]?list\b", "waiting list"],
        ]
    elif question["mode"] == "time":
        stamp = r"\b\d{1,2}[:.]\d{2}\b(?:\s*am\b)?"
        names = "|".join(sorted({word.lower() for person in WHOLE.values() for word in person.split() if word.isalpha()}))
        incoming = rf"(?:he|she|they|{names}) (?:wrote|emailed|asked|sent (?:the|a) (?:mail|request))"
        question["ignore"] = [
            rf"\b(?:{incoming}|(?:i|we) (?:was|were) asked|(?:mail|request|message) (?:came|arrived)) (?:at |around |about )?{stamp}",
            rf"{stamp} (?:is|was) when {incoming}\b",
        ]
    elif question["id"].startswith("LTafter."):
        person = question["parts"][0]["right"]
        question["ignore"] = [rf"(?:{person})(?:\s+(?:{person}))? was (?:just |immediately )?before (?:that|this|it)\b"]


def pool(take: Path, v: dict) -> tuple[list[dict], list[dict], dict[str, str]]:
    """The school's program with the names of this module. A question to whom one wrote next takes the address as a whole; the book is another page here."""
    names = {**vars(school), "matters": matters, "ORDER": ORDER, "PEOPLE": _People(PEOPLE), "Take": Take}; Q, F, missing = types.FunctionType(school.pool.__code__, names, "pool", school.pool.__defaults__, school.pool.__closure__)(take, v)
    for f in F:
        if f["find"].get("title") == "bookings": f["find"]["title"] = "appointments"
    for q in Q:
        answer_patterns(q)
        q["question_direct"] = q["question_direct"].replace("on the page Rooms", "on the page Appointments")
    return Q, F, missing


class _People(dict):
    """The school's program asks for "petra@"; here the beginning of an address up to the sign is looked up in the whole addresses."""
    def __missing__(self, k): return next(x for a, x in self.items() if a.startswith(k))
