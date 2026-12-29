"""The questions on what was done and when, made from the record of a take of the bookkeeper's day: sent mails and saved files. Same forms and rules as
at the museum and at the school (loop/questions/long/run.py, whose reader of a take is used, and loop/questions/school/run.py, whose `pool` makes the
questions); only the pieces of work are those of this day. Every form that could not be made says why."""
import re, types
from pathlib import Path

from loop.books.draw import SUPPLIERS
from loop.books.mails import ADDRESS
from loop.long.say import money, num
from loop.questions.long.run import START, Take, told  # noqa: F401  (fill takes START from here)
from loop.questions.school import run as school

CAUSE = {"cans": "magnus1", "pen": "stella1", "meter": "power1", "bay": "piet_bay", "parts": "walt1", "order_no": "nadine1", "statement": "bram1", "raise": "una1", "offer": "tilda1", "cheapest": "freya_offers", "bay2": "piet_bay2", "roofs2": "freya1", "label": "bruno1", "today": "ambrose1", "double": "cleo2", "truck_bill": "dilys1", "offer2": "ros2", "even": "imke3"}          # what asks for it: its time is not the answer


def matters(t: Take) -> dict[str, dict]:
    v = t.v; A = ADDRESS; M = lambda id, to, pat, since, until, did, direct, thing, words, group: {"id": id, "mails": t.mail(to, pat, since=since, until=until), "cause": CAUSE.get(id), "did": did, "direct": direct, "thing": thing, "words": words, "group": group}
    L = [M("metal", A["gerda"], r"\blegs?\b|hm-|bill", None, None, "write Gerda that she has billed too much for the legs", "the mail sent to Gerda Halloway on the price of the hive legs", "the mail on the price of the legs", r"\blegs?\b", "gerda"), M("roofs", A["gerda"], r"\broofs?\b", None, "freya1", "order the roofs from Gerda", "the mail sent to Gerda Halloway that ordered the roofs", "the order for the roofs", r"\border\w*[^.]*\broofs?\b|\broofs?\b[^.]*\border\w*", "gerda"), M("roofs2", A["gerda"], r"\broofs?\b|\b120\b", "freya1", None, "tell Gerda that we need fewer roofs", "the mail sent to Gerda Halloway that made the number of roofs smaller", "the news for Gerda on fewer roofs", r"\bfewer\b|\bsmaller\b|\b120\b", "gerda"),
         M("cans", A["magnus"], r"can|\d", "magnus1", None, "tell Magnus how many cans had come", "the mail sent to Magnus Lorne on the number of cans", "the answer to Magnus on the cans", r"\bcans?\b|\bmagnus\b|\blorne\b", "magnus"), M("pen", A["stella"], r"paid|january|bank", "stella1", None, "answer Stella on her reminder", "the mail sent to Stella Penrick on her reminder", "the answer to Stella's reminder", r"\bstella\b|\bpenrick\b|\breminder\b", "stella"), M("meter", "meters@", r"\d", "power1", None, "send Umber Power the reading of the meter", "the mail sent to Umber Power on the night meter", "the reading of the meter", r"\bmeter\b|\bumber\b", "meter"),
         M("bay", A["piet"], r"bay|\b[b-g]\b", "piet_bay", "piet_bay2", "tell Piet for the first time where the barrels are", "the first mail sent to Piet Oakum on the barrels", "the first answer to Piet on the barrels", r"\bbarrels?\b|\bpiet\b", "piet"), M("bay2", A["piet"], r"bay|\b[b-g]\b", "piet_bay2", None, "tell Piet the new place of the barrels", "the mail sent to Piet Oakum on the new place of the barrels", "the second answer to Piet on the barrels", r"\bbarrels?\b|\bpiet\b", "piet"), M("parts", A["walt"], r"part|instal", "walt1", None, "answer Walt whether he may pay in parts", "the mail sent to Walt Embury on paying in parts", "the answer to Walt", r"\bwalt\b|\bembury\b|\bparts\b", "walt"),
         M("order_no", A["nadine"], r"pk|\d{4}", "nadine1", None, "give Nadine her order number", "the mail sent to Nadine Ferrow on the order number of the City Parks", "the order number for Nadine", r"\bnadine\b|\border\s+number\b|\bparks?\b", "nadine"), M("statement", A["bram"], r"paid|ht-|december", "bram1", None, "tell Bram what is wrong in his list", "the mail sent to Bram Halloway on his list of open bills", "the mail to Bram on his list", r"\bbram\b|\blist\b", "bram"), M("raise", A["una"], r"percent|%|contract", "una1", None, "answer Una on the price of the service", "the mail sent to Una Norbeck on the price of the service", "the answer to Una", r"\buna\b|\bnorbeck\b|\bservice\b", "una"),
         M("offer", A["tilda"], money(v["school_sum"]) + r"|\$", "tilda1", "ros2", "write Tilda for the first time what her hives cost", "the first mail sent to Tilda Roon on the price of her order", "the first sum for Tilda", r"\btilda\b|\broon\b|\bschool\b", "tilda"), M("offer2", A["tilda"], r"\$|\d", "ros2", None, "write Tilda the new sum", "the mail sent to Tilda Roon with the new sum", "the new sum for Tilda", r"\btilda\b|\broon\b|\bschool\b", "tilda"), M("cheapest", A["freya"], r"compressor|cheap|\$|freight", "freya_offers", None, "tell Freya which compressor is the cheapest", "the mail sent to Freya Ostling on the compressors", "the answer to Freya on the compressors", r"\bcompressors?\b|\bfreya\b", "freya"),
         M("label", A["bruno"], r"weight|lb|label|\d", "bruno1", None, "tell Bruno what is wrong on the label", "the mail sent to Bruno Tidewell on the label", "the mail to Bruno on the label", r"\blabel\b|\bbruno\b", "bruno"), M("today", A["ambrose"], num(v["today_sum"]) + r"|\$", "ambrose1", None, "tell Ambrose how much leaves the account", "the mail sent to Ambrose Skelding on the sum of the payments", "the sum for Ambrose", r"\bambrose\b", "ambrose"), M("double", A["imke"], r"twice|second|payment", "cleo2", "imke2", "ask Imke about the second payment", "the mail sent to Imke Sand on the second payment", "the question to Imke on the second payment", r"\bimke\b|\bsecond\s+payment\b", "imke"), M("even", A["imke"], r"open|\$|left|credit", "imke3", None, "tell Imke that nothing is open any more", "the mail sent to Imke Sand on what is still open", "the last answer to Imke", r"\bimke\b", "imke"),
         M("truck_bill", A["dilys"], r"bill|offer|\$", "dilys1", None, "write Dilys that her bill is not as the offer", "the mail sent to Dilys Carrow on her bill", "the mail to Dilys on her bill", r"\bdilys\b|\bcarrow\b", "dilys")]
    F = {"bills": (r"^bills?_", "the table of the bills", r"\btable\s+of\s+(?:the\s+)?bills\b|\bbills\s+table\b"), "open": (r"open.?items", "the table of the open items", r"\bopen\s+items\b"), "cash": (r"cash", "the petty cash", r"\bcash\b"), "hours": (r"hours", "the hours of the workshop", r"\bhours\b"), "stock": (r"stock", "the count of the stock", r"\bstock\b|\bcount\b"), "wages": (r"wage", "the table of the wages", r"\bwages\b"), "fair": (r"fair", "the prices for the fair", r"\bfair\b"), "miles": (r"mile", "the list of the miles", r"\bmiles\b|\bmileage\b"), "contracts": (r"contracts?_", "the table of the contracts", r"\bcontracts\b"), "offers": (r"offers", "the table of the three offers", r"\boffers\b"), "letter": (r"letter", "the letter to Verena", r"\bverena\b|\bletter\b")}
    out = {m["id"]: {**m, "first": m["mails"][0]["minute"], "last": m["mails"][-1]["minute"], "twice": len(m["mails"]) > 1} for m in L if m["mails"]}
    for id, (pat, thing, words) in F.items():
        f = t.file(pat)
        if f: every = sorted(x for p, ms in t.files.items() if re.search(pat, Path(p).name, re.I) for x in ms); out["file_" + id] = {"id": "file_" + id, "thing": thing, "words": rf"(?<![a-z0-9]){re.escape(Path(f[0]).stem.lower())}(?![a-z0-9])|" + words, "group": "file_" + id, "path": f[0], "first": every[0], "last": every[-1], "versions": every, "mails": []}
    return out


ORDER = ["time:statement", "order:1", "after:label", "file:stock", "time:cheapest", "count:gerda", "time:truck_bill", "order:2", "time:raise", "file:open", "time:order_no", "after:statement", "time:label", "order:3", "time:cans", "time:today", "count:piet", "time:roofs2", "file:cash", "time:parts", "after:raise", "time:even", "time:double", "order:4", "time:offer", "time:offer2", "time:meter", "file:letter", "time:pen", "count:imke", "time:bay2", "time:bay", "time:metal", "file:miles", "time:roofs", "sooner:1", "sooner:2", "sooner:3", "sooner:4", "sooner:5", "sooner:6"]          # which came first can be guessed half of the time, so these forms are the last
PEOPLE = {a: (n, w) for a, n, w in (("gerda@", "Gerda Halloway of Halloway Metal", r"\bgerda\b|\bhalloway\s+metal\b"), ("magnus@", "Magnus Lorne of the paints", r"\bmagnus\b|\blorne\b"), ("stella@", "Stella Penrick", r"\bstella\b|\bpenrick\b"), ("meters@", "Umber Power", r"\bumber\b|\bpower\b"), ("p.oakum@", "Piet Oakum", r"\bpiet\b|\boakum\b"), ("walt@", "Walt Embury of the Lower Vale", r"\bwalt\b|\bembury\b|\bvale\b"), ("n.ferrow@", "Nadine Ferrow of the City Parks", r"\bnadine\b|\bferrow\b|\bparks?\b"), ("bram@", "Bram Halloway of Halloway Timber", r"\bbram\b|\bhalloway\s+timber\b"), ("una@", "Una Norbeck", r"\buna\b|\bnorbeck\b"), ("t.roon@", "Tilda Roon of the school", r"\btilda\b|\broon\b|\bschool\b"), ("f.ostling@", "Freya Ostling", r"\bfreya\b|\bostling\b"), ("bruno@", "Bruno Tidewell", r"\bbruno\b|\btidewell\b"), ("a.skelding@", "Ambrose Skelding", r"\bambrose\b|\bskelding\b"), ("i.sand@", "Imke Sand of Greenfold Gardens", r"\bimke\b|\bsand\b|\bgreenfold\b"), ("dilys@", "Dilys Carrow", r"\bdilys\b|\bcarrow\b"), ("v.thackle@", "Verena Thackle", r"\bverena\b|\bthackle\b"), ("h.stelling@", "Hugo Stelling", r"\bhugo\b|\bstelling\b"), ("r.quenby@", "Ros Quenby", r"\bros\b|\bquenby\b"), ("y.kandar@", "Yusuf Kandar", r"\byusuf\b|\bkandar\b"), ("c.farthing@", "Cleo Farthing", r"\bcleo\b|\bfarthing\b"), ("s.groome@", "Silas Groome of the bank", r"\bsilas\b|\bgroome\b|\bbank\b"), ("jasper@", "Jasper Dray", r"\bjasper\b|\bdray\b"), ("nurse@", "Cleo Farthing", r"\bcleo\b|\bfarthing\b"))}
KEYS = {"gerda": "gerda", "piet": "p.oakum", "imke": "i.sand"}; ORDER = [f"count:{KEYS[x[6:]]}" if x.startswith("count:") else x for x in ORDER]          # the pool of the school looks people up by the beginning of their address
_pool = types.FunctionType(school.pool.__code__, {**vars(school), "Take": Take, "matters": matters, "ORDER": ORDER, "PEOPLE": PEOPLE}, "pool", school.pool.__defaults__, school.pool.__closure__)


def refine(question: dict) -> None:
    mode = question["mode"]
    if mode == "name":
        suffix = Path(question["answer"].rstrip(".")).suffix.lower()
        question["right"] = rf"(?<![\w-])(?:{question['right']})(?![\w-])(?:{re.escape(suffix)})?(?!\.[a-z0-9])"
    elif mode == "time":
        senders = "|".join(re.escape(person.split()[0].lower()) for person, _ in PEOPLE.values())
        question.setdefault("ignore", []).extend([
            rf"\b(?:he|she|they|{senders}) wrote(?: to (?:me|us))?[, ]+(?:at |around )?\d{{1,2}}[:.]\d{{2}}\b",
            r"\b(?:received|got|arrived|came in)\s+(?:(?:the|his|her|their|a|an|e-?mail|message|request|reply|letter)\s+){0,4}(?:at|around|about)\s+\d{1,2}[:.]\d{2}\b",
            r"\b(?:1[3-9]|2[0-3]):[0-5]\d\b",
        ])
    elif mode == "count":
        question.setdefault("read_as", []).append([r"(?s:^.*\b(?:do(?: not|n['’]t) know|can(?: not|not|['’]t) (?:tell|confirm)|unsure (?:of|about)) (?:the )?(?:total|how many in all)\b)", "unknown total"])


def pool(take: Path, v: dict) -> tuple[list[dict], list[dict], dict[str, str]]:
    questions, facts, missing = _pool(take, v)
    for question in questions:
        refine(question)
    return questions, facts, missing
