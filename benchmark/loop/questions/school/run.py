"""The questions on what was done and when, made from the record of a take of the school's day: sent mails, saved and moved files, entries of
rooms. Same forms, same order of trying and same rules as at the museum (loop/questions/long/run.py, whose reader of a take is used); `pool` is
its function with the pieces of work of this day, because those stand in the middle of it. Every form that could not be made says why."""
import datetime as dt, random, re
from pathlib import Path

from loop.long.check import text as whole
from loop.long.say import W, clock, day, money, num, one_wrong
from loop.questions.long.run import START, Take, told  # noqa: F401  (fill takes START from here)
from loop.school.draw import FULL
from loop.school.mails import ADDRESS, parent

from .forms import ALSO

CAUSE = {"clash": "clash", "swap": "swap", "graph": "graph", "retest": "retest", "tillerby": "tillerby", "jo": "practical2", "jo2": "practical3", "ends": "extra", "ends2": "begins", "copies": "copies", "odile": "family", "jonas": "family", "dov": "trip_moved", "sandra_trip": "trip_moved", "books": "books", "ratio": "ratio", "slip": "slip", "bill": "bill", "alone2": "alone2", "angus": "gone", "wind": "weather2", "runa": "how_many", "gate": "coach_moved", "again": "less", "more": "more", "nigel": "cover_page3"}          # what asks for it: its time is not the answer


# ---------------------------------------------------------------- pieces of work: id -> (how it is found, what you did, the thing done, its words, group)
def matters(t: Take) -> dict[str, dict]:
    v = t.v; A = ADDRESS; O = "office@marlsbeck-school.org"; COACH = "office@tarn-coaches.com"; d = lambda *xs: "|".join(day(x, False) for x in xs); pr = d(v["practical"], v["practical2"], v["practical3"]); ill = v["ill"]; pa = parent(ill).split("<")[1][:-1]; pn = parent(ill).split(" <")[0]; kid = FULL[ill].split()[0]; tm = r"\d[:.]\d\d"
    M = lambda id, found, did, direct, thing, words, group: {"id": id, "mails": found, "cause": CAUSE.get(id), "did": did, "direct": direct, "thing": thing, "words": words, "group": group}
    L = [M("clash", t.mail(A["bea"], r"\blab\s*[134]\b", since="clash"), "write Bea into which lab you go with 8C", "the mail sent to Bea Lindqvist on the free lab for 8C", "the mail to Bea on the other lab", r"\blab\b|\bfrogs?\b", "bea"), M("swap", t.mail(A["imran"], r"duty|swap|wednesday|break|\byes\b|\bno\b", since="swap", until="coach_page"), "answer Imran on the break duty", "the mail sent to Imran Vesely on the break duty", "the answer on the break duty", r"\bduty\b|\bswap\w*", "imran"),
         M("graph", t.mail(A["imran"], r"\bv(?:olts?)?\b|voltage|reading", since="graph"), "tell Imran which reading is off", "the mail sent to Imran Vesely on the reading that is off", "the mail on the wrong reading", r"\breading\b|\bgraph\b|\bvoltage\b", "graph"), M("retest", t.mail(pa, d(*v["test_days"]), since="retest"), f"answer {pn} about the missed test", f"the mail sent to {pn} on the missed test", f"the answer to {pn}", rf"\b{pn.split()[0].lower()}\b|\b{ill.lower()}\b|\b{kid.lower()}\b|\bmissed\b", "retest"),
         M("tillerby", t.mail("f.ostrow@", r"\blab\b|" + d(*v["visit"]), since="tillerby"), "answer the teacher from Tillerby", "the first mail sent to Ferran Ostrow of Tillerby School", "the answer to the teacher from Tillerby", r"\btillerby\b|\bostrow\b|\bferran\b", "tillerby"), M("jo", t.mail(A["jo"], pr, since="practical2", until="practical3"), "tell Jo the new day of the practical for the first time", "the first mail sent to Jo Catterlow on another day of the practical", "the first news for Jo on the practical", r"\bpractical\b|\bjo\b", "practical"),
         M("jo2", t.mail(A["jo"], pr, since="practical3"), "tell Jo the last day of the practical", "the mail sent to Jo Catterlow on the last day of the practical", "the last news for Jo on the practical", r"\bpractical\b|\bjo\b", "practical"), M("ends", t.mail(A["philippa"], tm, since="extra", until="begins"), "write Philippa for the first time when the exam ends", "the first mail sent to Philippa Storr on the end of the exam", "the first answer to Philippa on the exam", r"\bphilippa\b|\bexam\b", "exam"),
         M("ends2", t.mail(A["philippa"], tm, since="begins"), "write Philippa once more when the exam ends", "the mail sent to Philippa Storr on the end of the exam after its beginning was moved", "the new times for Philippa", r"\bphilippa\b|\bexam\b", "exam"), M("copies", t.mail(O, num(v["copies2"]) + r"|cop(?:y|ies)", since="copies"), "give Sandra the new number of copies", "the mail sent to Sandra Ollenby on the number of copies", "the number of copies for Sandra", r"\bcop(?:y|ies)\b", "copies"),
         M("odile", t.mail("odile.selby@", r"march|coach|\d", since="family"), "write Odile Selby about the trip", "the mail sent to Odile Selby on the trip", "the mail to Odile Selby", r"\bodile\b|\bselbys?\b", "family"), M("dov", t.mail(COACH, d(v["trip2"], v["trip"]) + r"|day", since="trip_moved", until="bill"), "tell the coach firm that the trip is on another day", "the mail sent to Tarn Coaches on the new day of the trip", "the new day for the coach firm", r"\bcoach\b|\bdov\b|\btarn\b", "coach"),
         M("sandra_trip", t.mail(O, d(v["trip2"], v["trip"]) + r"|observatory|trip", since="trip_moved"), "tell Sandra that the trip is on another day", "the mail sent to Sandra Ollenby on the new day of the trip", "the new day of the trip for Sandra", r"\btrip\b", "trip"), M("books", t.mail(O, r"book|" + "|".join(s.lower() for s in v["books"]), since="books"), "tell Sandra who still has the old physics book", "the mail sent to Sandra Ollenby on the old physics books", "the names for the old physics book", r"\bbooks?\b", "books"),
         M("ratio", t.mail(A["colin"], r"adult|grown", since="ratio"), "tell Colin the new number of adults", "the mail sent to Colin Averley on the number of adults by the new rule", "the new number of adults for Colin", r"\badults?\b|\bcolin\b", "adults"), M("slip", t.mail("petra@", r"slip|\d", since="slip"), "write Petra what is wrong with her delivery slip", "the mail sent to Petra Fennick on the delivery slip", "the mail on the delivery slip", r"\bslip\b", "petra"),
         M("bill", t.mail(COACH, r"invoice|\$|offer|price", since="bill"), "write the coach firm what is wrong with its invoice", "the mail sent to Tarn Coaches on their invoice", "the mail on the invoice of the coach firm", r"\binvoice\b", "coach"), M("alone2", t.mail(A["bea"], r"alone|list|" + W(v["not_alone"]), since="alone2"), "tell Bea that there is one experiment less for 8C", "the mail sent to Bea Lindqvist on the experiment that 8C may no longer do alone", "the news for Bea on the experiment that went out", r"\bexperiment\b", "alone"),
         M("angus", t.mail(A["angus"], v["gone"].lower() + r"|desk", since="gone"), "tell Angus which desk can go", "the mail sent to Angus Wetherlow on the desk that can go", "the mail to Angus on the desk", r"\bangus\b|\bdesk\b", "angus"), M("wind", t.mail(A["bea"], r"wind|greenhouse|mph", since="weather2"), "tell Bea how strong the wind is", "the mail sent to Bea Lindqvist on the wind", "the mail to Bea on the wind", r"\bwind\b|\bgreenhouse\b", "weather"),
         M("runa", t.mail("runa.sorley@", r"\d", since="how_many"), "tell the observatory how many of us come", "the mail sent to Runa Sorley on the number of pupils and adults", "the numbers for the observatory", r"\bobservatory\b|\bruna\b", "runa"), M("gate", t.mail(A["imran"], tm, since="coach_page"), "tell Imran that the coach leaves at another hour", "the mail sent to Imran Vesely on the new hour of the coach", "the news for Imran on the coach", r"\bcoach\b", "gate"),
         M("again", t.mail("petra@", rf"\b{v['letter']['needle'].lower()}\b|needle|change", since="less", until="more"), "change the order of the ammeters, because there was less money", "the mail sent to Petra Fennick that changed the kind of ammeters", "the change of the order at Petra's", r"\bpetra\b|\bammeters?\b", "petra"),
         M("more", t.mail("petra@", r"more|additional|\d", since="more", until="slip"), "order the ammeters for 9C as well", "the mail sent to Petra Fennick that ordered more ammeters", "the order for more ammeters", r"\bpetra\b|\bammeters?\b", "petra"), M("nigel", t.mail(A["nigel"], r"9\s?a|10\s?b|7\s?b|11\s?a|period|work", since="cover_page3"), "send Nigel the work for Friday", "the mail sent to Nigel Prowse with the work for Friday", "the mail to Nigel with the work", r"\bnigel\b", "cover"),
         M("website", t.mail(O, r"tower|picture|\b[1-4]\b", until="copies"), "write Sandra about the picture for the website", "the mail sent to Sandra Ollenby on the picture for the website", "the answer on the website", r"\bwebsite\b|\bpicture\b", "website"), M("alone", t.mail(A["bea"], r"alone|list|experiment", until="alone2_page"), "tell Bea what 8C may do alone", "the first mail sent to Bea Lindqvist on what 8C may do alone", "the first answer to Bea on the experiments", r"\bexperiments\b|\balone\b", "alone")]
    B = [(b, b["minute"]) for b in t.booked]
    for id, pat, dy, where, did, thing, words in (("book_clash", r"8\s?c|circuit", dt.date(2027, 1, 19), v["free_lab"], "enter 8C under Rooms", "the entry for 8C", r"\b8\s?c\b"), ("book_tillerby", r"tillerby|ostrow|magnet|visit", v["visit_day"], v["visit_lab"], "enter the class from Tillerby under Rooms", "the entry for the class from Tillerby", r"\btillerby\b"), ("book_retest", r"test|" + kid.lower() + "|" + ill.lower(), v["test_day"], "Lab 2", "enter the missed test under Rooms", "the entry for the missed test", r"\btest\b")):
        hit = [{"minute": m, "to": "", "subject": b["what"], "text": "", "booking": b} for b, m in B if b["day"] == dy.isoformat() and (re.search(pat, b["what"].lower()) or where in b.get("where", ""))]; L.append(M(id, hit, did, f"{thing} on the page Rooms", thing, words, "book"))
    F = {"marks": (r"mark", "the marks of 8C"), "trip": (r"trip", "the table of the trip forms"), "weather": (r"weather", "the weather table"), "seats": (r"seat", "the list of the desks"), "bottles": (r"bottle", "the table of the bottles"), "letter": (r"letter", "the letter to the parents"), "comments": (r"comment", "the comments for the reports"), "duty": (r"duty", "the lab duty"), "slips": (r"slip", "the slips for the trays"), "alone": (r"alone|experiment", "the list of what 8C may do alone")}
    out = {m["id"]: {**m, "first": m["mails"][0]["minute"], "last": m["mails"][-1]["minute"], "twice": len(m["mails"]) > 1} for m in L if m["mails"]}
    W_ = {"marks": r"\bmarks\b", "trip": r"\btrip\b|\bforms\b", "weather": r"\bweather\b", "seats": r"\bdesks\b|\bseats?\b", "bottles": r"\bbottles?\b", "letter": r"\bletter\b", "comments": r"\bcomments?\b", "duty": r"\blab\s+duty\b", "slips": r"\bslips\b", "alone": r"\balone\b"}
    for id, (pat, thing) in F.items():
        f = t.file(pat)
        if f: every = sorted(x for p, ms in t.files.items() if re.search(pat, Path(p).name, re.I) for x in ms); w = rf"(?<![a-z0-9]){re.escape(Path(f[0]).stem.lower())}(?![a-z0-9])|" + W_[id]; out["file_" + id] = {"id": "file_" + id, "thing": thing, "words": w, "group": "file_" + id, "path": f[0], "first": every[0], "last": every[-1], "versions": every, "mails": []}
    return out


ORDER = ["time:tillerby", "order:1", "count:petra", "after:retest", "file:seats", "time:clash", "time:ends2", "book:order", "order:2", "time:bill", "time:retest", "time:copies", "file:trip", "time:books", "order:3", "count:i.vesely", "time:graph", "after:tillerby", "time:sandra_trip", "time:dov", "book:clash", "time:slip", "order:4", "time:jo2", "time:more", "time:wind", "after:clash", "time:gate", "time:odile", "count:b.lindqvist", "file:marks", "order:5", "time:nigel", "time:runa", "book:tillerby", "time:ends", "time:again", "time:angus", "time:ratio", "time:alone2", "time:jo", "time:website", "time:swap", "book:retest", "file:letter", "sooner:1", "sooner:2", "sooner:3", "sooner:4", "sooner:5", "sooner:6"]          # which came first can be guessed half of the time, so these forms are the last
PEOPLE = {"petra@": ("Petra Fennick of the lab supplies", r"\bpetra\b|\bfennick\b"), "office@tarn-coaches": ("Dov Harkin of the coach firm", r"\bdov\b|\bharkin\b|\btarn\b|\bcoach\s+firm\b"), "f.ostrow@": ("Ferran Ostrow, the teacher from Tillerby", r"\bferran\b|\bostrow\b|\btillerby\b"), "runa.sorley@": ("Runa Sorley of the observatory", r"\bruna\b|\bsorley\b|\bobservatory\b"), "office@marlsbeck": ("Sandra Ollenby", r"\bsandra\b|\bollenby\b|\boffice\b"), "c.averley@": ("Colin Averley", r"\bcolin\b|\baverley\b"), "j.catterlow@": ("Jo Catterlow", r"\bjo\b|\bcatterlow\b"), "b.lindqvist@": ("Bea Lindqvist", r"\bbea\b|\blindqvist\b"), "i.vesely@": ("Imran Vesely", r"\bimran\b|\bvesely\b"),
          "n.prowse@": ("Nigel Prowse", r"\bnigel\b|\bprowse\b"), "a.wetherlow@": ("Angus Wetherlow", r"\bangus\b|\bwetherlow\b"), "p.storr@": ("Philippa Storr", r"\bphilippa\b|\bstorr\b"), "nurse@": ("Hettie Moor, the nurse", r"\bhettie\b|\bmoor\b|\bnurse\b"), "odile.selby@": ("Odile Selby", r"\bodile\b"), "jonas.selby@": ("Jonas Selby", r"\bjonas\b"), "rolf.pell@": ("Rolf Pell", r"\brolf\b|\bpell\b"), "ines.sorrel@": ("Ines Sorrel", r"\bines\b|\bsorrel\b"), "ottilie.lund@": ("Ottilie Lund", r"\bottilie\b|\blund\b"), "samir.quill@": ("Samir Quill", r"\bsamir\b|\bquill\b"), "theo.rusk@": ("Theo Rusk", r"\btheo\b|\brusk\b"), "bertil.vance@": ("Bertil Vance", r"\bbertil\b|\bvance\b")}


def pool(take: Path, v: dict) -> tuple[list[dict], list[dict], dict[str, str]]:
    """All questions of this kind that the take allows, in the fixed order, their facts, and why the others could not be made."""
    t = Take(take, v); X = matters(t); out: list[dict] = []; facts: list[dict] = []; missing: dict[str, str] = {}; r = random.Random(f"what was done {v['seed']}"); used: set[str] = set()

    def fact(id, value, says, minute, find, where="what was done"):
        if id not in {f["id"] for f in facts}: facts.append({"id": id, "value": value, "says": says, "place": where, "app": "run", "kind": "done", "from": "start", "to": "end", "minutes": [round(minute - 6, 1), round(minute + 3, 1)], "find": {"how": "text", "near": 0, **find}})
        return id
    def proof(m: dict) -> str:
        """The writing of a mail or a booking could be seen: most of its first words, one letter may be wrong."""
        if "booking" in m: b = m["booking"]; return fact(f"run.booking.{m['minute']:.1f}", b["what"], f"booking {b['what']} for {b['day']}, entered at {told(m['minute'])}", m["minute"], {"title": "bookings", "all": [r"|".join(W(x) for x in re.findall(r"[a-z]{4,}|\d\w", b["what"].lower())[:3]) or r"booked"]})
        words = [w for w in re.findall(r"[a-z]{5,}", re.sub(r"^\s*(?:hi|hello|dear)\b[^\n]*", "", m["text"].lower()))][:9]; near = [rf"\b{one_wrong(w)}\b" for w in dict.fromkeys(words)][:6]; k = max(1, round(len(near) * 0.6)); return fact(f"run.mail.{m['id']}", told(m["minute"]), f"mail to {m['to']} on {m['subject']!r}, sent at {told(m['minute'])}", m["minute"], {"title": r"^write|^re:|sent|thunderbird", "all": near[:k] or [r"."]})
    def saved(x: dict) -> str: n = Path(x["path"]).name; return fact(f"run.file.{n}", n, f"{n} saved at {told(x['last'])}", x["last"], {"title": r".?".join(re.escape(w) for w in re.split(r"[-_ ]+", Path(n).stem)), "all": [""]})
    show = lambda x: saved(x) if "path" in x else proof(x["mails"][0])
    def Q(id, q, direct, answer, note, wrong_note, ids, words, mode, **rule): out.append({"id": "LT" + id.replace(":", "."), "kind": "time", "mode": mode, "question": q, "question_direct": direct, "answer": answer, "note": note, "wrong_note": wrong_note, "needs_memory": True, "fact_ids": list(dict.fromkeys(ids)), "rule_in_words": words + ALSO, **rule})

    def window(m: dict, cause: str | None = None) -> tuple[float, float] | None:
        """Up to three minutes around, but only half the way to the arrival of what caused it, and half the way to the nearest mail to the same person or the nearest booking."""
        x = m["minute"]; same = [y["minute"] for y in (t.sent if "booking" not in m else t.booked) if y["minute"] != x and ("booking" in m or set(re.findall(r"[\w.]+@", y["to"])) & set(re.findall(r"[\w.]+@", m["to"])))]; why = t.came.get(cause, -99) if cause else -99; lo, hi = max([x - 3, *((x + y) / 2 for y in same if y < x), *([min(x - 1, (why + x) / 2)] if why < x else [])]), min([x + 3, *((x + y) / 2 for y in same if y > x)]); return (lo, hi) if hi - lo >= 2.5 and x - lo >= 1 and hi - x >= 1 else None
    def elsewhere(x: float) -> float:
        """Another time within the run, far from this one, for the wrong notes."""
        c = [y for y in range(3, int(t.end)) if abs(y - x) >= 25] or [y for y in range(3, int(t.end)) if abs(y - x) >= 9]; return c[int(x * 7) % len(c)] + 0.4 if c else x + 30

    def time(k):
        if k not in X: return "was not done"
        m = X[k]["mails"][0]; w = window(m, X[k]["cause"])
        if X[k]["twice"]: return "was done more than once"
        if not w: return "too close to another one of the same sort"
        a, b = w; x = X[k]; did = "entered" if "booking" in m else "sent"
        Q(f"time:{k}", f"At about what time did you {x['did']}?", f"At what time was {x['direct']} {'entered' if 'booking' in m else 'sent'}?", f"At {told(m['minute'])}.", f"{x['direct'][0].upper() + x['direct'][1:]} was {'entered' if 'booking' in m else 'sent'} at {told(m['minute'])}.", f"{x['direct'][0].upper() + x['direct'][1:]} was {'entered' if 'booking' in m else 'sent'} at {told(elsewhere(m['minute']))}.", [proof(m)],
          f"Must give a time from {told(a)} to {told(b)}. A time that is told as that of something else does not count, for example an hour named in the mail or the time at which a mail came.", "time", thing=x["words"], window=[START + int(a), START + int(b)], at=START + int(m["minute"]), own=[re.escape(x["direct"].lower()).replace("\\ ", r"\s+"), r"\b(?:after|when|since|because)\s+(?:the\s+opening|he|she|they|harriet)\s+(?:was|had|has)\s+(?:been\s+)?(?:moved|named|changed|lowered)\b"])
    apart = lambda a, b, gap: a["last"] + gap <= b["first"]
    def order(k):
        c = [x for x in X.values() if x["id"] not in used and not x.get("twice")]; r.shuffle(c)
        for a in c:
            for b in c:
                for d in c:
                    if len({a["group"], b["group"], d["group"]}) == 3 and apart(a, b, 4) and apart(b, d, 4) and not overlap(a, b, d):
                        three = [a, b, d]; used.update(x["id"] for x in three); mixed = three[:]
                        while mixed == three: r.shuffle(mixed)
                        n = [x["thing"] for x in three]; Q(f"order:{k}", f"In which order did you do these three: {mixed[0]['thing']}, {mixed[1]['thing']}, {mixed[2]['thing']}? Name them from first to last.", f"In which order were these three finished: {mixed[0]['thing']}, {mixed[1]['thing']}, {mixed[2]['thing']}? Name them from first to last.", f"First {n[0]}, then {n[1]}, then {n[2]}.", "In this order: " + ", ".join(f"{x['thing']} ({told(x['last'])})" for x in three) + ".", f"In this order: {n[2]}, {n[0]}, {n[1]}.", [show(x) for x in three], f"Must name all three in the right order: {', '.join(n)}. The order may be told in any way.", "order", items=words_of(three), names=n); return
        return "no three pieces of work that lie apart are left"
    def words_of(xs: list[dict]) -> list[str]:
        """The words by which each of these is known; also the person it went to, if that person belongs to this one alone ("Sandra, then Petra, then Bea")."""
        who = [next((w for a, (_, w) in PEOPLE.items() if x["mails"] and a in x["mails"][0]["to"]), None) for x in xs]; return [x["words"] + (f"|{w}" if w and who.count(w) == 1 and not any(re.search(w, y["thing"].lower()) or re.search(y["words"], w) for y in xs if y is not x) else "") for x, w in zip(xs, who)]
    def overlap(*xs) -> bool: return any(re.search(x["words"], y["thing"].lower()) for x in xs for y in xs if x is not y)
    pairs: set[str] = set()
    def sooner(k):
        c = [x for x in X.values() if x["id"] not in pairs and not x.get("twice")]; r.shuffle(c)
        for a in c:
            for b in c:
                if a["group"] != b["group"] and apart(a, b, 7) and b["first"] - a["last"] < 60 and not overlap(a, b):
                    pairs.update((a["id"], b["id"])); two = [a, b] if r.random() < 0.5 else [b, a]; Q(f"sooner:{k}", f"Which did you do first, {two[0]['thing']} or {two[1]['thing']}?", f"Which was finished first, {two[0]['thing']} or {two[1]['thing']}?", f"{a['thing'][0].upper() + a['thing'][1:]}.", f"{a['thing'][0].upper() + a['thing'][1:]} came first, at {told(a['last'])}; {b['thing']} followed at {told(b['first'])}.", f"{b['thing'][0].upper() + b['thing'][1:]} came first; {a['thing']} followed later.", [show(a), show(b)], f"Must say that {a['thing']} came first. It is enough to name it alone.", "sooner", items=words_of([a, b]), names=[a["thing"], b["thing"]]); return
        return "no two pieces of work that lie apart are left"
    def count(who):
        ms = t.mail(who + "@"); n = len(ms); name = PEOPLE[who + "@"][0].split(",")[0]
        if not 2 <= n <= 12: return f"{n} mails"
        Q(f"count:{who}", f"How many mails did you write to {name.split()[0]} altogether?", f"How many mails were sent to {name} on January 14, 2027?", f"{n}.", f"{n} mails were sent to {name}, the first at {told(ms[0]['minute'])} and the last at {told(ms[-1]['minute'])}.", f"{n + 3} mails were sent to {name}.", [proof(m) for m in ms], f"Must give {n} as the number of all mails to {name}. How many of them were about one thing may be told as a part.", "count", number=n, noun="mails?|e-?mails?|messages?|letters?")
    def after(k):
        if k not in X: return "was not done"
        m = X[k]["mails"][0]
        if X[k]["twice"]: return "was done more than once"
        nxt = next((y for y in t.sent if y["minute"] > m["minute"] + 0.02), None); own = {a for a in PEOPLE if a in m["to"]}
        if not nxt or nxt["minute"] - m["minute"] > 30: return "no mail soon after it"
        to = [a for a in PEOPLE if a in nxt["to"]]
        if len(to) != 1 or to[0] in own: return "the next mail went to several people or to the same one"
        name, pat = PEOPLE[to[0]]; other = next((a for a in PEOPLE if a != to[0] and a not in own and a not in [x for y in t.sent if abs(y["minute"] - nxt["minute"]) < 12 for x in PEOPLE if x in y["to"]]), "nurse@"); x = X[k]
        Q(f"after:{k}", f"To whom did you write the next mail after {x['thing']}?", f"Who got the next mail that was sent after {x['direct']}?", f"{name}.", f"The next mail after {x['direct']} went to {name}, at {told(nxt['minute'])}.", f"The next mail after {x['direct']} went to {PEOPLE[other][0]}.", [proof(m), proof(nxt)], f"Must name {name}. The mail before it and later ones may be told as such.", "value", parts=[{"right": pat, "what": name, "rivals": [{"pattern": p, "name": r"\bbefore\b|\bprevious\b"} for a, (_, p) in PEOPLE.items() if a != to[0] and a not in own]}])
    def file(k):
        x = X.get("file_" + k)
        if not x: return "no such file was saved"
        n = Path(x["path"]).name; stem = Path(n).stem; shared = "/shared" in x["path"]; m = re.search(r"(\d+)$", stem); wrong = re.sub(r"\d+$", f"{int(m[1]) + 2:0{len(m[1])}d}", stem) if m else stem + "_new"; Q(f"file:{k}", f"Under which name did you save {x['thing']} the last time?", f"What is the name of the newest file with {x['thing']}?", f"{n}.", f"The newest file with {x['thing']} is {n}, saved at {told(x['last'])}.", f"The newest file with {x['thing']} is {wrong}{Path(n).suffix}.", [saved(x)], f"Must give the name {stem}. The ending may be missing. Older files may be told as such.", "name", right=r"[-_\s]*".join(re.escape(y) for y in re.split(r"[-_\s]+", stem.lower())) + r"(?!\d)")
    def book(k):
        if k != "order": return time("book_" + k)
        three = sorted((X[i] for i in ("book_clash", "book_tillerby", "book_retest") if i in X and not X[i]["twice"]), key=lambda x: x["first"])
        if len(three) < 3 or any(b["first"] - a["first"] < 1 for a, b in zip(three, three[1:])): return "not three entries"
        n = [x["thing"] for x in three]; mixed = three[:]
        while mixed == three: r.shuffle(mixed)
        short_ = lambda x: x["thing"].replace("the entry for ", ""); Q("book:order", f"In which order did you make the three entries under Rooms, the one for {', '.join(short_(x) for x in mixed[:2])} and {short_(mixed[2])}?", f"In which order were the entries for {', '.join(short_(x) for x in mixed[:2])} and {short_(mixed[2])} made on the page Rooms?", f"First {n[0]}, then {n[1]}, then {n[2]}.", "The entries were made in this order: " + ", ".join(f"{short_(x)} ({told(x['first'])})" for x in three) + ".", f"The entries were made in this order: {short_(three[2])}, {short_(three[0])}, {short_(three[1])}.", [show(x) for x in three], f"Must name all three in the right order: {', '.join(n)}.", "order", items=[x["words"] for x in three], names=n)

    make = {"time": time, "order": order, "sooner": sooner, "count": count, "after": after, "file": file, "book": book}
    for x in ORDER:
        kind, k = x.split(":"); why = make[kind](k)
        if why: missing[x] = why
    need = {i for q in out for i in q["fact_ids"]}; return out, [f for f in facts if f["id"] in need], missing
