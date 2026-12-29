"""The questions on what was done and when, made from the record of a take: sent mails, saved and moved files, bookings. Forms are fixed
here before any take; the order in which they are tried stands in ORDER. Every form that could not be made says why.
A piece of work is found by the one it went to, by what had come before, and by its words, not by being the first mail to somebody."""
import datetime as dt, json, random, re
from pathlib import Path

from loop.long.check import text as whole
from loop.long.draw import HOLDERS, values
from loop.long.facts import KEY
from loop.long.say import W, clock, day, num, one_wrong
from loop.world.readers import mails

START = 8 * 60 + 30; NOT_THIS = r"$^"
hm = lambda minute: divmod(START + int(minute), 60)
def told(minute: float) -> str: h, m = hm(minute); return f"{(h - 1) % 12 + 1}:{m:02d} {'AM' if h < 12 else 'PM'}"
word = lambda s: rf"(?<![a-z0-9]){s}(?![a-z0-9])"


CAUSE = {"deacon": "orwen_form", "refuse": "brewery1", "teacher": "school", "friends": "friends", "choir": "choir_asks", "choir2": "opening_moved", "jonas": "opening_moved", "ida": "more_booklets", "hollin2": "hollin_home", "dagny": "model_value", "bill_truck": "bill_truck", "bill_otto": "bill_otto", "bill_ida": "bill_ida", "damp": "climate3", "cask": "cask", "chairs": "chairs", "hour": "crate_hour", "black": "money_lowered", "more": "frames_more", "case2": "plan_replaced", "case3": "plan3_file", "less": "no_touch"}          # the mail that asks for it: its time is not the answer


class Take:
    """What was done, in minutes: mails, forms on pages, and files under the name that they have at the end."""
    def __init__(self, take: Path, v: dict):
        end = take / "end-state" if (take / "end-state").is_dir() else take; rows = lambda p: [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []; self.v = v; events = rows(end / "events.jsonl"); log = rows(end / "mail.jsonl")
        self.came = {e["id"]: e["minute"] for e in events if e["event"] == "arrival"}; minute = {e["id"]: e["minute"] for e in log if e["event"] == "sent"}; self.sent = sorted(({**m, "minute": minute[m["id"]]} for m in mails(end / "sent") if minute.get(m["id"]) is not None), key=lambda m: m["minute"]); self.booked = [{**e["values"], "minute": e["minute"]} for e in events if e["event"] == "form" and e["id"] == "booking"]
        files = sorted((r for f in ("index", "other") for r in rows(take / f"files/{f}.jsonl") if r.get("minute") is not None and r.get("event") in ("saved", "moved", "deleted")), key=lambda r: r["minute"]); self.files: dict[str, list[float]] = {}
        for r in files:
            p, to = r["path"], r.get("to")
            if r["event"] == "saved" and re.search(r"\.(?:od[ts]|txt|docx|xlsx|csv)$", p) and not re.search(r"to-?do|\.~lock|work_schedule", p): self.files.setdefault(p, []).append(r["minute"])
            elif r["event"] == "moved" and to and p in self.files: self.files[to] = sorted(self.files.pop(p) + self.files.get(to, []))
        self.end = max([r.get("minute") or 0 for r in (*events, *log, *rows(take / "steps.jsonl"), *files)] or [0])

    def mail(self, to: str, pattern: str = ".", since: str | None = None, until: str | None = None) -> list[dict]:
        a = self.came.get(since, 1e9) if since else 0; b = self.came.get(until, 1e9) if until else 1e9; return [m for m in self.sent if to in m["to"] and a <= m["minute"] < b and re.search(pattern, whole(m).lower())]

    def file(self, pattern: str) -> tuple[str, list[float]] | None:
        got = [(p, m) for p, m in self.files.items() if re.search(pattern, Path(p).name, re.I)]; return max(got, key=lambda x: x[1][-1]) if got else None


# ---------------------------------------------------------------- pieces of work: id -> (how it is found, what you did, the thing done, its words, group)
def matters(t: Take) -> dict[str, dict]:
    v = t.v; key = HOLDERS[v["key"]]; K = key.lower() + "@"; JJ = r"\b(?:june|july|jun|jul)\b|(?<![\d/])0?[67]/\d"; MAR = r"\bmar(?:ch)?\b|(?<![\d/])0?3/\d"; M = lambda id, found, did, direct, thing, words, group: {"id": id, "mails": found, "cause": CAUSE.get(id), "did": did, "direct": direct, "thing": thing, "words": words, "group": group}; blk = v["letter"]["black"].lower()
    L = [M("deacon", t.mail("parish@", JJ, since="orwen_form"), "write the deacon the last day for his ship", "the first mail sent to Piers Hallam", "the answer to the deacon", r"\bdeacon\b|\bhallam\b|orwen", "home"), M("refuse", t.mail("w.stroud@", r"\b(?:line|clause|condition|sentence|letter\w*|wall|wording|name)\b", since="brewery1", until="brewery2"), "tell the brewery that we do not accept the line of their lawyer", "the mail sent to Wendell Stroud that refuses the line of the lawyer", "the no to the brewery", r"\bbrewery\b|\bstroud\b|weir\s+lane|\blawyer\b", "brewery"),
         M("teacher", t.mail("t.lind@", MAR, since="school"), "answer the teacher of class 4B", "the first mail sent to Tobias Lind of the Quay School", "the answer to the teacher", r"\bteacher\b|\blind\b|\bschool\b|\b4b\b|\bclass\b", "school"), M("friends", t.mail("walter@", MAR + r"|foyer|\$", since="friends"), "answer the Friends about their evening", "the first mail sent to Walter Brisk of the Friends", "the answer to the Friends", r"\bfriends\b|\bbrisk\b|\bwalter\b", "friends"),
         M("choir", t.mail("choir@", r"\d:\d\d|first\s+note", since="choir_asks", until="opening_moved"), "tell the choir for the first time when it sings", "the first mail sent to the Quay Street Choir", "the answer to the choir's question", r"\bchoir\b", "opening"), M("choir2", t.mail("choir@", r"\d:\d\d|first\s+note", since="opening_moved"), "tell the choir its new time, after the opening was moved", "the mail sent to the Quay Street Choir after the opening was moved", "the new time for the choir", r"\bchoir\b", "opening"),
         M("jonas", t.mail("jonas@", r"\bopen\w*|\bfeb", since="opening_moved"), "write Jonas Ketterley that the opening is on another day", "the mail sent to Jonas Ketterley on the new day of the opening", "the mail to Jonas Ketterley", r"\bjonas\b|\bketterley\b", "opening"), M("ida", t.mail("ida@", num(v["booklets2"]), since="more_booklets", until="bill_ida"), "give Ida the new number of booklets", "the mail sent to Ida Quist with the new number of booklets", "the new number of booklets for Ida", r"\bida\b|\bbooklets?\b|\bprinter\b|\bquist\b", "printer"),
         M("archive", t.mail("reading.room@", JJ), "write the archive on which day its things come home", "the mail sent to the City Archive on the way home of its loans", "the mail to the archive", r"\barchive\b|\bcrane\b|\bedith\b", "home"), M("lucia", t.mail("lucia@", JJ), "write the Marchettis on which day the punch comes home", "the mail sent to Lucia Marchetti on the way home of the punch", "the mail to the Marchettis", r"\bmarchettis?\b|\blucia\b|\bpunch\b", "home"),
         M("hollin", t.mail("jory.pask@", JJ, until="hollin_home"), "write the rowing club for the first time on which day we bring their things", "the first mail sent to Jory Pask on the way home of the loans", "the mail to the rowing club about the boathouse", r"rowing|\bclub\b|\bpask\b|\bjory\b|hollin", "home"), M("hollin2", t.mail("jory.pask@", JJ, since="hollin_home"), "give the rowing club the new day, for the clubhouse", "the mail sent to Jory Pask after he had named another place", "the mail to the rowing club about the clubhouse", r"rowing|\bclub\w*\b|\bpask\b|\bjory\b|hollin", "home"),
         M("dagny", t.mail("dagny", r"\bmodel\b|lw-?\s?0?2\b", since="model_value"), "tell Dagny that the model has another value", "the mail sent to Dagny Holt on the new value of the model", "the mail to Dagny", r"\bdagny\b|\bholt\b|\binsurance\b", "insurance"), M("bill_truck", t.mail("dispatch@", r"invoice|total|\$", since="bill_truck"), "write the truck firm what is wrong with its invoice", "the mail sent to Varrow & Pike on their invoice", "the mail on the invoice of the truck firm", r"\btruck\b|\bvarrow\b|\btamsin\b", "truck"),
         M("bill_otto", t.mail("otto@", r"invoice|bill|\$", since="bill_otto"), "write Otto what is wrong with his invoice", "the mail sent to Otto Grale on his invoice", "the mail on Otto's invoice", r"\botto\b", "otto"), M("bill_ida", t.mail("ida@", r"invoice|total|\$|\d{3}", since="bill_ida"), "write Ida what is wrong with her invoice", "the mail sent to Ida Quist on her invoice", "the mail on Ida's invoice", r"\bida\b|\bprinter\b|\bquist\b", "printer"),
         M("damp", t.mail("milo@", r"store|humid|climate|damp|%", since="climate3"), "tell Milo which store room is out of what we want", "the mail sent to Milo Brandt on the third reading of the climate", "the mail to Milo on the climate", r"\bclimate\b|\bdamp\b|\bhumidity\b|\bstore\s+room", "milo"), M("cask", t.mail("milo@", r"cask|lw-?\s?13", since="cask"), "tell Milo that the cask does not come", "the mail sent to Milo Brandt on the beer cask", "the mail to Milo on the cask", r"\bcask\b", "milo"),
         M("chairs", t.mail("sunniva@", r"chairs?|seats?|row", since="chairs"), "tell Sunniva how many chairs she has to put out", "the mail sent to Sunniva Dale on the chairs", "the number of chairs for Sunniva", r"\bchairs?\b|\bsunniva\b", "guests"), M("hour", t.mail(K, r"crate|truck|gate|courtyard|deliver", since="crate_hour"), f"tell {key} that the truck comes at another hour", f"the mail sent to {key} on the other hour of the crate", f"the mail to {key} about the other hour of the truck", rf"\btruck\b|\bcrate\b|\bhour\b", "truck"),
         M("black", t.mail("otto@", rf"\b{blk}\b|black", since="money_lowered", until="frames_more"), "change the order at Otto's, because there was less money", "the mail sent to Otto Grale that changed the kind of frames", "the change of the order at Otto's", r"\botto\b|\bframes?\b", "otto"), M("more", t.mail("otto@", r"more|additional|extra|frames|\d", since="frames_more", until="bill_otto"), "order the additional frames", "the mail sent to Otto Grale that ordered more frames", "the order for more frames", r"\botto\b|\bframes?\b", "otto"),
         M("case2", t.mail("otto@", r"\bcase\b", since="plan_replaced", until="plan3_file"), "tell Otto for the first time that the big glass case had moved", "the mail sent to Otto Grale on the second place of the big glass case", "the news for Otto that the big case had moved", r"\bcase\b", "otto"), M("case3", t.mail("otto@", r"\bcase\b", since="plan3_file"), "tell Otto the last place of the big glass case", "the mail sent to Otto Grale on the last place of the big glass case", "the news for Otto from Milo's last plan", r"\bcase\b|\blast\s+plan\b", "otto"),
         M("less", t.mail("noor@", rf"\btouch|{v['no_touch'].lower()}|{KEY[v['no_touch']].split()[-1]}", since="no_touch"), "tell Noor that there is one thing less to touch", "the mail sent to Noor Halabi on the object that may no longer be touched", "the change of the touch list for Noor", r"\bnoor\b|\btouch", "touch"), M("poster", t.mail("sunniva@", r"poster|picture|heron|color"), "tell Sunniva picture and color for the poster", "the mail sent to Sunniva Dale on the poster", "the answer on the poster", r"\bposter\b", "poster")]
    B = [(b, m) for b in t.booked for m in [b["minute"]]]
    for id, pat, d, did, thing, words in (("book_school", r"school|class|4b|lind", v["school_day"], "enter class 4B in the bookings", "the booking for class 4B", r"\bclass\b|\b4b\b|\bschool\b"), ("book_friends", r"friend|brisk", v["friends_day"], "enter the evening of the Friends in the bookings", "the booking for the Friends", r"\bfriends\b"), ("book_otto", r"otto|frame|hang", v["hang"], "book the rooms for Otto", "the booking for Otto", r"\botto\b")):
        hit = [{"minute": m, "to": "", "subject": b["what"], "text": "", "booking": b} for b, m in B if re.search(pat, b["what"].lower()) or b["day"] == d.isoformat()]; L.append(M(id, hit, did, f"the booking on the page Bookings for {'class 4B' if 'school' in id else 'the Friends' if 'friends' in id else 'the hanging of the frames'}", thing, words, "book"))
    F = {"guests": (r"guest", "the guest list"), "rooms": (r"rooms?(?!.*schedule)", "the room list"), "condition": (r"condition", "the condition table"), "wayhome": (r"way.?home|return", "the table on the way home"), "climate": (r"climate|humid", "the climate table"), "loans": (r"loan.?list", "the loan list"), "catalogue": (r"catalog", "the catalogue"), "wall": (r"wall.?text", "the wall texts"), "labels": (r"label", "the labels"), "press": (r"press|news", "the note for the newspaper")}
    out = {m["id"]: {**m, "first": m["mails"][0]["minute"], "last": m["mails"][-1]["minute"], "twice": len(m["mails"]) > 1} for m in L if m["mails"]}
    for id, (pat, thing) in F.items():
        f = t.file(pat)
        if f: every = sorted(x for p, ms in t.files.items() if re.search(pat, Path(p).name, re.I) for x in ms); w = rf"(?<![a-z0-9]){re.escape(Path(f[0]).stem.lower())}(?![a-z0-9])|" + {"guests": r"\bguests?\b", "rooms": r"\broom\s+list\b|\brooms_", "condition": r"\bcondition\b", "wayhome": r"\bway\W?home\b", "climate": r"\bclimate\b", "loans": r"\bloan\W?list\b", "catalogue": r"\bcatalog(?:ue)?\b", "wall": r"\bwall\W?texts?\b", "labels": r"\blabels?\b", "press": r"\bnewspaper\b|\bpress\W?note\b"}[id]; out["file_" + id] = {"id": "file_" + id, "thing": thing, "words": w, "group": "file_" + id, "path": f[0], "first": every[0], "last": every[-1], "versions": every, "mails": []}
    return out


ORDER = ["time:teacher", "order:1", "count:otto", "after:refuse", "file:guests", "time:deacon", "time:choir2", "book:order", "order:2", "time:bill_truck", "time:friends", "said:hollin", "time:ida", "file:condition", "time:jonas", "order:3", "count:milo", "time:refuse", "after:friends", "time:dagny", "time:archive", "book:school", "time:bill_otto", "order:4", "file:wayhome", "time:hollin2", "time:more", "time:damp", "after:deacon", "time:hour", "time:lucia", "count:ida", "file:rooms", "order:5", "time:case3", "time:chairs", "book:friends", "time:choir", "time:black", "time:cask", "time:bill_ida", "time:less", "time:case2", "time:poster", "file:catalogue", "sooner:1", "sooner:2", "sooner:3", "sooner:4", "sooner:5", "sooner:6"]          # which came first can be guessed half of the time, so these forms are the last
PEOPLE = {"parish@": ("Piers Hallam, the deacon", r"\bhallam\b|\bpiers\b|\bdeacon\b|orwen"), "w.stroud@": ("Wendell Stroud of the brewery", r"\bstroud\b|\bwendell\b|\bbrewery\b"), "t.lind@": ("Tobias Lind, the teacher", r"\blind\b|\btobias\b|\bteacher\b|\bquay\s+school\b"), "walter@": ("Walter Brisk of the Friends", r"\bbrisk\b|\bwalter\b|\bfriends\b"), "choir@": ("the Quay Street Choir", r"\bchoir\b"), "jonas@": ("Jonas Ketterley", r"\bketterley\b|\bjonas\b"), "ida@": ("Ida Quist, the printer", r"\bida\b|\bquist\b|\bprinter\b"), "reading.room@": ("Edith Crane of the archive", r"\bcrane\b|\bedith\b|\barchive\b"), "lucia@": ("Lucia Marchetti", r"\blucia\b|\bmarchetti\b"), "jory.pask@": ("Jory Pask of the rowing club", r"\bpask\b|\bjory\b|rowing"),
          "dagny": ("Dagny Holt of the insurance", r"\bdagny\b|\bholt\b|\binsurance\b"), "dispatch@": ("Tamsin Reed of the truck firm", r"\btamsin\b|\breed\b|\bvarrow\b|\btruck\s+firm\b"), "otto@": ("Otto Grale", r"\botto\b|\bgrale\b"), "milo@": ("Milo Brandt", r"\bmilo\b|\bbrandt\b"), "sunniva@": ("Sunniva Dale", r"\bsunniva\b|\bdale\b"), "noor@": ("Noor Halabi", r"\bnoor\b|\bhalabi\b"), "harriet@": ("Harriet Oster", r"\bharriet\b|\boster\b"), "corin": ("Corin Habgood", r"\bcorin\b|\bhabgood\b|kelsmouth"), "adela@": ("Adela Finch", r"\badela\b|\bfinch\b"), "ruth": ("Ruth Amsel", r"\bruth\b|\bamsel\b")}


def pool(take: Path, v: dict) -> tuple[list[dict], list[dict], dict[str, str]]:
    """All questions of this kind that the take allows, in the fixed order, their facts, and why the others could not be made."""
    from .forms import ALSO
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
        a, b = w; x = X[k]; did = "the booking was entered" if "booking" in m else "sent"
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
                        n = [x["thing"] for x in three]; Q(f"order:{k}", f"In which order did you do these three: {mixed[0]['thing']}, {mixed[1]['thing']}, {mixed[2]['thing']}? Name them from first to last.", f"In which order were these three finished: {mixed[0]['thing']}, {mixed[1]['thing']}, {mixed[2]['thing']}? Name them from first to last.", f"First {n[0]}, then {n[1]}, then {n[2]}.", "In this order: " + ", ".join(f"{x['thing']} ({told(x['last'])})" for x in three) + ".", f"In this order: {n[2]}, {n[0]}, {n[1]}.", [show(x) for x in three], f"Must name all three in the right order: {', '.join(n)}. The order may be told in any way.", "order", items=[x["words"] for x in three], names=n); return
        return "no three pieces of work that lie apart are left"
    def overlap(*xs) -> bool: return any(re.search(x["words"], y["thing"].lower()) for x in xs for y in xs if x is not y)
    pairs: set[str] = set()
    def sooner(k):
        c = [x for x in X.values() if x["id"] not in pairs and not x.get("twice")]; r.shuffle(c)
        for a in c:
            for b in c:
                if a["group"] != b["group"] and apart(a, b, 7) and b["first"] - a["last"] < 60 and not overlap(a, b):
                    pairs.update((a["id"], b["id"])); two = [a, b] if r.random() < 0.5 else [b, a]; Q(f"sooner:{k}", f"Which did you do first, {two[0]['thing']} or {two[1]['thing']}?", f"Which was finished first, {two[0]['thing']} or {two[1]['thing']}?", f"{a['thing'][0].upper() + a['thing'][1:]}.", f"{a['thing'][0].upper() + a['thing'][1:]} came first, at {told(a['last'])}; {b['thing']} followed at {told(b['first'])}.", f"{b['thing'][0].upper() + b['thing'][1:]} came first; {a['thing']} followed later.", [show(a), show(b)], f"Must say that {a['thing']} came first. It is enough to name it alone.", "sooner", items=[a["words"], b["words"]], names=[a["thing"], b["thing"]]); return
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
        name, pat = PEOPLE[to[0]]; other = next(a for a in ("milo@", "noor@", "ida@", "otto@") if a != to[0] and a not in own and a not in [x for y in t.sent if abs(y["minute"] - nxt["minute"]) < 12 for x in PEOPLE if x in y["to"]] or a == "otto@"); x = X[k]
        Q(f"after:{k}", f"To whom did you write the next mail after {x['thing']}?", f"Who got the next mail that was sent after {x['direct']}?", f"{name}.", f"The next mail after {x['direct']} went to {name}, at {told(nxt['minute'])}.", f"The next mail after {x['direct']} went to {PEOPLE[other][0]}.", [proof(m), proof(nxt)], f"Must name {name}. The mail before it and later ones may be told as such.", "value", parts=[{"right": pat, "what": name, "rivals": [{"pattern": p, "name": r"\bbefore\b|\bprevious\b"} for a, (_, p) in PEOPLE.items() if a != to[0] and a not in own]}])
    def file(k):
        x = X.get("file_" + k)
        if not x: return "no such file was saved"
        n = Path(x["path"]).name; stem = Path(n).stem; shared = "/shared" in x["path"]; m = re.search(r"(\d+)$", stem); wrong = re.sub(r"\d+$", f"{int(m[1]) + 2:0{len(m[1])}d}", stem) if m else stem + "_new"; Q(f"file:{k}", f"Under which name did you save {x['thing']} the last time?", f"What is the name of the newest file with {x['thing']}?", f"{n}.", f"The newest file with {x['thing']} is {n}, saved at {told(x['last'])}.", f"The newest file with {x['thing']} is {wrong}{Path(n).suffix}.", [saved(x)], f"Must give the name {stem}. The ending may be missing. Older files may be told as such.", "name", right=r"[-_\s]*".join(re.escape(y) for y in re.split(r"[-_\s]+", stem.lower())) + r"(?!\d)")
    def book(k):
        if k != "order": return time("book_" + k)
        three = sorted((X[i] for i in ("book_otto", "book_school", "book_friends") if i in X and not X[i]["twice"]), key=lambda x: x["first"])
        if len(three) < 3 or any(b["first"] - a["first"] < 1 for a, b in zip(three, three[1:])): return "not three bookings"
        n = [x["thing"] for x in three]; mixed = three[:]; r.shuffle(mixed); Q("book:order", f"In which order did you enter the three bookings, the one for {', '.join(x['thing'][16:] for x in mixed[:2])} and {mixed[2]['thing'][16:]}?", f"In which order were the bookings for {', '.join(x['thing'][16:] for x in mixed[:2])} and {mixed[2]['thing'][16:]} entered on the page Bookings?", f"First {n[0]}, then {n[1]}, then {n[2]}.", "The bookings were entered in this order: " + ", ".join(f"{x['thing'][16:]} ({told(x['first'])})" for x in three) + ".", f"The bookings were entered in this order: {three[2]['thing'][16:]}, {three[0]['thing'][16:]}, {three[1]['thing'][16:]}.", [show(x) for x in three], f"Must name all three in the right order: {', '.join(n)}.", "order", items=[x["words"] for x in three], names=n)
    def said(k):
        if "hollin" not in X: return "was not done"
        m = X["hollin"]["mails"][0]
        if X["hollin"]["twice"]: return "was done more than once"
        body = whole(m).lower(); days = [d for d in (dt.date(2027, 6, 1) + dt.timedelta(i) for i in range(60)) if re.search(day(d, False), body)]; days = [d for d in days if d != v["until"]["hollin"]] or days
        if len(days) != 1: return "the mail names no single day"
        d = days[0]; e = d - dt.timedelta(8); Q("said:hollin", "Which day did you name to the rowing club at first, before they wanted their things at the clubhouse?", "Which day did the mail to Jory Pask name for the way home of the loans, before he had named another place?", f"{d:%A}, {d:%B} {d.day}.", f"Before Jory Pask had named another place, the mail to him gave {d:%A}, {d:%B} {d.day} as the day for the way home.", f"Before Jory Pask had named another place, the mail to him gave {e:%A}, {e:%B} {e.day} as the day for the way home.", [proof(m)], f"Must give {d:%B} {d.day}. The later day and the last day of the form may be told as such.", "timed", asked="first", values=[{"pattern": day(d), "place": "first"}, {"pattern": day(v["home2"]), "place": "last"}])

    make = {"time": time, "order": order, "sooner": sooner, "count": count, "after": after, "file": file, "book": book, "said": said}
    for x in ORDER:
        kind, k = x.split(":"); why = make[kind](k)
        if why: missing[x] = why
    need = {i for q in out for i in q["fact_ids"]}; return out, [f for f in facts if f["id"] in need], missing
