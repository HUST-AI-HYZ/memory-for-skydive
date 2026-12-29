"""The questions on what was done and when, made from the record of a take of the support desk's day: answers in tickets, sent mails, saved files, call-backs.
Same forms and rules as at the school (loop/questions/school/run.py); a piece of work is most often an answer in a ticket here. The forms are fixed before any
take, ORDER is the order in which they are tried, and every form that could not be made says why."""
import random, re
from pathlib import Path

from loop.long.check import text as whole
from loop.long.say import W, clock, money, num, one_wrong
from loop.questions.long.run import START, Take as Plain, told  # noqa: F401  (fill takes START from here)
from loop.support import threads as th, tickets
from loop.support.draw import SITES, contact, first, name
from loop.support.mails import ADDRESS, OFFERS

from .forms import ALSO
from .part2 import WHO, site_words



def answer_aliases(question):
    if question["mode"] == "order":
        for index, task in enumerate(question["names"]):
            for site in SITES:
                if name(site) in task:
                    question["items"][index] += "|" + site_words(site)
    elif question["mode"] == "name":
        question["read_as"] = [[r"\breplaced\s+([\w.-]+)\s+with\s+", r"previously \1; now "]]
    elif question["id"].startswith("STafter."):
        site = question["parts"][0]["right"]
        question["ignore"] = [rf"(?:{site})\s+(?:was |came )?(?:just |immediately )?before\b"]
    return question
TOPIC = {"s_alone": ("the two names in one field", r"\bnames?\b|\bfield\b"), "s_kittle": ("the price list that had slipped", r"\bprices?\b"), "s_opoint": ("the invoice of December", r"\binvoice\b"), "s_bramling": ("the slow mornings", r"\bslow\w*\b|\bmornings?\b"), "s_dunnock": ("the dogs on the invoice", r"\bdogs?\b"), "t_wickerby": ("the red field", r"\bred\b"), "t_sbay": ("the other hours in February", r"\bhours\b|\bfebruary\b"), "t_larkspit": ("the printer that had been sent", r"\bprinter\b"), "t_mallow": ("the list of the arrivals", r"\blist\b|\barriv\w*"),
         "t_omeadow": ("the invoice paid once or twice", r"\binvoice\b|\bpaid\b|\btwice\b"), "t_peddler": ("the purple field", r"\bpurple\b"), "t_hobnail": ("the new printer", r"\bprinter\b"), "t_shill": ("the telephone in the evening", r"\btelephone\b|\bphone\b|\bevening\b"), "t_usual": ("the day of the new version", r"\bversion\b"), "t_tfull": ("their printer", r"\bprinter\b"), "t_tax": ("the tax for children", r"\btax\b|\bchildren\b"), "t_backup": ("the full disk", r"\bdisk\b|\bbackup\b"), "t_second": ("one more computer", r"\bcomputer\b"), "t_mallow2": ("the button for copying", r"\bcopy\w*\b|\bbutton\b"),
         "t_hobnail2": ("the button for copying", r"\bcopy\w*\b|\bbutton\b"), "t_larkspit2": ("the day on which the new version comes to them", r"\bversion\b"), "t_kittle2": ("the cards", r"\bcards?\b"), "t_opoint2": ("the deposit", r"\bdeposit\b"), "t_wickerby2": ("the guests of last summer", r"\bsummer\b|\bguests\b"), "t_dunnock2": ("the password for the daughter", r"\bpassword\b|\bdaughter\b"), "t_bramling2": ("one more training", r"\btraining\b"), "t_peddler2": ("the guest who shall not come back", r"\bguest\b|\btable\b"), "t_sbay2": ("the old books", r"\bold\s+books?\b"), "t_tfull2": ("the hours of a gate code", r"\bcode\b|\bgate\b"), "t_shill2": ("the invoice for a firm", r"\bfirm\b|\binvoice\b")}


class Take(Plain):
    """What was done, in minutes; the answers in tickets with their site, beside mails and files."""
    def __init__(self, take: Path, v: dict):
        import json
        super().__init__(take, v); end = take / "end-state" if (take / "end-state").is_dir() else take; S = tickets.opening(v); rows = [json.loads(x) for x in (end / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        self.answers = sorted(({"minute": e["minute"], "id": e["values"]["id"], "site": S[e["values"]["id"]][0], "to": f"ticket {e['values']['ticket']}", "subject": S[e["values"]["id"]][1], "text": e["values"]["text"], "ticket": e["values"]["ticket"]} for e in rows if e["event"] == "form" and e["id"].startswith("reply_")), key=lambda m: m["minute"]); self.calls = [{**e["values"], "minute": e["minute"]} for e in rows if e["event"] == "form" and e["id"] == "callback"]


# ---------------------------------------------------------------- pieces of work: id -> (how it is found, what you did, the thing done, its words, group)
def matters(t: Take) -> dict[str, dict]:
    v = t.v; S = tickets.opening(v); tax, bak = (rf"\b{name(v[k]).split()[1].lower()}\b" for k in ("tax_site", "backup_site")); M = lambda id, found, did, direct, thing, words, group, cause=None: {"id": id, "mails": found, "cause": cause, "did": did, "direct": direct, "thing": thing, "words": words, "group": group}; L = []
    for k, (what, words) in TOPIC.items():
        site = S[k][0]; L.append(M(k, [m for m in t.answers if m["id"] == k], f"answer {first(site)} at {name(site)} about {what}", f"the answer to {contact(site)} of {name(site)} about {what} given", f"the answer to {name(site)} about {what}", rf"(?:{site_words(site)}|\b{first(site).lower()}\b)" if sum(S[x][0] == site for x in S) == 1 else words, site, None if k in tickets.START else k))
    season = th.who_is(v, "tansy_season"); L.append(M("again", [m for m in t.answers if m["id"] == "s_tansy" and m["minute"] >= t.came.get("status2", 1e9)], f"tell {first(season)} at {name(season)} that the online booking runs again", f"the news to {contact(season)} of {name(season)} given that the online booking runs again", f"the news for {name(season)} that the booking runs again", r"\bbooking\b|" + site_words(season), season, "runs_again"))
    for id, to, pat, since, did, direct, thing, words, group in (("offer1", OFFERS["cobble"], r"\$|\d", None, "send Cobble Reach its offer", "the offer to Edwin Tarse of Cobble Reach sent", "the offer for Cobble Reach", r"\bcobble\b|\btarse\b|\boffer\b", "offers"), ("receipt", ADDRESS["jarek"], num(int(v["receipt"]["number"])) + r"|receipt", None, "tell Jarek what stands on the receipt from the grass", "the mail to Jarek Molnar on the lost receipt sent", "the mail on the receipt from the grass", r"\breceipt\b|\bgrass\b", "receipt"), ("full", ADDRESS["gideon"], r"contract|pitch|site|\d", None, "give Gideon his number for the bank", "the mail to Gideon Frye with the numbers for the bank sent", "the number for the bank", r"\bbank\b|\bgideon\b", "gideon"),
            ("saved", ADDRESS["anton"], r"\bsix\b|\b6\b|folder|files|saved", None, "tell Anton whether his saved data is there", "the mail to Anton Breck on the saved data sent", "the mail to Anton on the saved data", r"\bsaved\b|\bdata\b", "anton"), ("old", ADDRESS["jarek"], r"\b4\b|four|8[.,]2|number", "old_version", "tell Jarek how many sites still have 8.2", "the mail to Jarek Molnar on the sites with 8.2 sent", "the number of sites with 8.2", r"\b8[.,]\s?2\b|\bold\s+version\b", "old"), ("unpaid", ADDRESS["tove"], r"invoice|paid|" + "|".join(name(k).split()[0].lower() for k in v["unpaid"]), "unpaid", "tell Tove who has not paid", "the mail to Tove Marsden on the open invoices sent", "the names for Tove", r"\btove\b|\bpaid\b|\bopen\s+invoices\b", "tove"),
            ("news", ADDRESS["suki"], r"news|text|website|shared", "released", "tell Suki that the text on 8.4 is there", "the mail to Suki Lindgren on the text for the website sent", "the text on 8.4", r"\btext\b|\bwebsite\b|\bsuki\b", "news"), ("sheet", ADDRESS["anton"], r"sheet|shared", "sheet", "tell Anton that his sheet is there", "the mail to Anton Breck on the sheet for beginners sent", "the sheet for beginners", r"\bsheet\b|\bbeginners\b", "sheet"), ("count", ADDRESS["wim"], r"\d|ticket", "count", "tell Wim how many tickets there have been", "the mail to Wim Ostrander with the number of tickets sent", "the number of tickets for Wim", r"\bwim\b|\bnumber\s+of\s+tickets\b", "count"),
            ("pass_tax", ADDRESS["jarek"], r"tax|" + tax, "t_tax", "tell Jarek about the children's tax", "the mail to Jarek Molnar on the children's tax sent", "the mail to Jarek about the tax", r"\btax\b", "tax"), ("pass_backup", ADDRESS["jarek"], r"backup|disk|" + bak, "t_backup", "tell Jarek about the backup", "the mail to Jarek Molnar on the backup sent", "the mail to Jarek about the backup", r"\bbackup\b", "backup")): L.append(M(id, t.mail(to, pat, since=since), did, direct, thing, words, group, since))
    if t.calls: L.append(M("calls", [{**t.calls[0], "to": "", "subject": t.calls[0]["about"], "text": "", "call": t.calls[0]}], "enter the first call-back for Wim", "the first call-back for Wim Ostrander entered", "the first call-back", r"\bcall-?\s?backs?\b", "calls"))
    out = {m["id"]: {**m, "first": m["mails"][0]["minute"], "last": m["mails"][-1]["minute"], "twice": len(m["mails"]) > 1} for m in L if m["mails"]}
    F = {"letter": (r"letter", "the letter to the Season sites", r"\bletter\b"), "december": (r"december", "the table of the tickets in December", r"\bdecember\b"), "about": (r"about", "the table of the About windows", r"\babout\s+windows?\b|\blicen[cs]es?\b"), "contracts": (r"contract", "the table of the new contracts", r"\bcontracts?\b"), "news": (r"news", "the text for the website", r"\btext\b|\bwebsite\b"), "sheet": (r"sheet|beginner", "the sheet for beginners", r"\bsheet\b")}
    for id, (pat, thing, w) in F.items():
        f = t.file(pat)
        if f: every = sorted(x for p, ms in t.files.items() if re.search(pat, Path(p).name, re.I) for x in ms); out["file_" + id] = {"id": "file_" + id, "thing": thing, "words": rf"(?<![a-z0-9]){re.escape(Path(f[0]).stem.lower())}(?![a-z0-9])|{w}", "group": "file_" + id, "path": f[0], "first": every[0], "last": every[-1], "versions": every, "mails": []}
    return out


ORDER = ["time:t_omeadow", "order:1", "after:t_hobnail", "count:jarek", "time:unpaid", "order:2", "file:letter", "time:t_peddler", "after:t_sbay", "time:t_second", "order:3", "time:news", "time:t_mallow", "after:t_usual", "time:again", "time:t_wickerby", "order:4", "time:t_backup", "after:t_shill", "time:t_larkspit", "time:t_hobnail2", "time:old", "time:t_opoint2", "file:december", "time:t_dunnock2", "order:5", "time:t_wickerby2", "time:full", "count:anton", "time:t_tfull", "time:sheet", "time:t_kittle2", "after:t_peddler", "time:t_sbay2", "time:pass_tax", "time:receipt", "time:offer1", "time:saved", "time:s_alone", "time:s_kittle", "sooner:1", "sooner:2", "sooner:3", "sooner:4"]          # which came first can be guessed half of the time, so these forms are the last


def pool(take: Path, v: dict) -> tuple[list[dict], list[dict], dict[str, str]]:
    """All questions of this kind that the take allows, in the fixed order, their facts, and why the others could not be made."""
    t = Take(take, v); X = matters(t); out: list[dict] = []; facts: list[dict] = []; missing: dict[str, str] = {}; r = random.Random(f"what was done {v['seed']}"); used: set[str] = set()

    def fact(id, value, says, minute, find, where="what was done"):
        if id not in {f["id"] for f in facts}: facts.append({"id": id, "value": value, "says": says, "place": where, "app": "run", "kind": "done", "from": "start", "to": "end", "minutes": [round(minute - 6, 1), round(minute + 3, 1)], "find": {"how": "text", "near": 0, **find}})
        return id
    def proof(m: dict) -> str:
        """The writing of an answer, a mail or a call-back could be seen: most of its longer words, one letter may be wrong."""
        if "call" in m: b = m["call"]; return fact(f"run.call.{m['minute']:.1f}", b["site"], f"call-back to {b['site']} for {b['day']}, entered at {told(m['minute'])}", m["minute"], {"title": r"call.?backs", "all": [W(b["site"])]})
        words = [w for w in re.findall(r"[a-z]{5,}", re.sub(r"^\s*(?:hi|hello|dear)\b[^\n]*", "", m["text"].lower()))][:9]; near = [rf"\b{one_wrong(w)}\b" for w in dict.fromkeys(words)][:6]; k = max(1, round(len(near) * 0.6)); here = "ticket" in m
        return fact(f"run.{'answer' if here else 'mail'}.{m['minute']:.2f}" if here else f"run.mail.{m['id']}", told(m["minute"]), f"answer in {m['to']} of {name(m['site'])}, sent at {told(m['minute'])}" if here else f"mail to {m['to']} on {m['subject']!r}, sent at {told(m['minute'])}", m["minute"], {"title": rf"ticket.{{0,3}}{m['ticket']}" if here else r"^write|^re:|sent|thunderbird", "all": near[:k] or [r"."]})
    def saved(x: dict) -> str: n = Path(x["path"]).name; return fact(f"run.file.{n}", n, f"{n} saved at {told(x['last'])}", x["last"], {"title": r".?".join(re.escape(w) for w in re.split(r"[-_ ]+", Path(n).stem)), "all": [""]})
    show = lambda x: saved(x) if "path" in x else proof(x["mails"][0]); up1 = lambda s: s[0].upper() + s[1:]
    def Q(id, q, direct, answer, note, wrong_note, ids, words, mode, **rule): out.append({"id": "ST" + id.replace(":", "."), "kind": "time", "mode": mode, "question": q, "question_direct": direct, "answer": answer, "note": note, "wrong_note": wrong_note, "needs_memory": True, "fact_ids": list(dict.fromkeys(ids)), "rule_in_words": words + ALSO, **rule})

    def window(m: dict, cause: str | None = None) -> tuple[float, float] | None:
        """Up to three minutes around, but only half the way to the arrival of what caused it, and half the way to the nearest answer to the same site or mail to the same person."""
        x = m["minute"]; pool_ = [y["minute"] for y in t.answers if y["site"] == m.get("site")] if "ticket" in m else [y["minute"] for y in t.calls] if "call" in m else [y["minute"] for y in t.sent if set(re.findall(r"[\w.]+@", y["to"])) & set(re.findall(r"[\w.]+@", m["to"]))]; same = [y for y in pool_ if y != x]; why = t.came.get(cause, -99) if cause else -99
        lo, hi = max([x - 3, *((x + y) / 2 for y in same if y < x), *([min(x - 1, (why + x) / 2)] if why < x else [])]), min([x + 3, *((x + y) / 2 for y in same if y > x)]); return (lo, hi) if hi - lo >= 2.5 and x - lo >= 1 and hi - x >= 1 else None
    def elsewhere(x: float) -> float:
        """Another time within the run, far from this one, for the wrong notes."""
        c = [y for y in range(3, int(t.end)) if abs(y - x) >= 25] or [y for y in range(3, int(t.end)) if abs(y - x) >= 9]; return c[int(x * 7) % len(c)] + 0.4 if c else x + 30

    def time(k):
        if k not in X: return "was not done"
        m = X[k]["mails"][0]; w = window(m, X[k]["cause"])
        if X[k]["twice"]: return "was done more than once"
        if not w: return "too close to another one of the same sort"
        a, b = w; x = X[k]; thing, verb = x["direct"].rsplit(" ", 1) if not x["direct"].endswith("again") else (x["direct"], ""); verb = verb if verb in ("sent", "given", "entered") else ""; body = x["direct"][: -len(verb) - 1] if verb else x["direct"]
        Q(f"time:{k}", f"At about what time did you {x['did']}?", f"At what time was {x['direct']}?", f"At {told(m['minute'])}.", f"{up1(body)} was {verb or 'given'} at {told(m['minute'])}.", f"{up1(body)} was {verb or 'given'} at {told(elsewhere(m['minute']))}.", [proof(m)],
          f"Must give a time from {told(a)} to {told(b)}. A time that is told as that of something else does not count, for example an hour named in the answer or the time at which the ticket came.", "time", thing=x["words"], window=[START + int(a), START + int(b)], at=START + int(m["minute"]), own=[re.escape(body.lower()).replace("\\ ", r"\s+")])
    apart = lambda a, b, gap: a["last"] + gap <= b["first"]
    def overlap(*xs) -> bool: return any(re.search(x["words"], y["thing"].lower()) for x in xs for y in xs if x is not y)
    def order(k):
        c = [x for x in X.values() if x["id"] not in used and not x.get("twice") and not x["id"].startswith("s_")]; r.shuffle(c)
        for a in c:
            for b in c:
                for d in c:
                    if len({a["group"], b["group"], d["group"]}) == 3 and apart(a, b, 4) and apart(b, d, 4) and not overlap(a, b, d):
                        three = [a, b, d]; used.update(x["id"] for x in three); mixed = three[:]
                        while mixed == three: r.shuffle(mixed)
                        n = [x["thing"] for x in three]; Q(f"order:{k}", f"In which order did you do these three: {mixed[0]['thing']}, {mixed[1]['thing']}, {mixed[2]['thing']}? Name them from first to last.", f"In which order were these three finished: {mixed[0]['thing']}, {mixed[1]['thing']}, {mixed[2]['thing']}? Name them from first to last.", f"First {n[0]}, then {n[1]}, then {n[2]}.", "In this order: " + ", ".join(f"{x['thing']} ({told(x['last'])})" for x in three) + ".", f"In this order: {n[2]}, {n[0]}, {n[1]}.", [show(x) for x in three], f"Must name all three in the right order: {', '.join(n)}. The order may be told in any way.", "order", items=[x["words"] for x in three], names=n); return
        return "no three pieces of work that lie apart are left"
    pairs: set[str] = set()
    def sooner(k):
        c = [x for x in X.values() if x["id"] not in pairs and not x.get("twice")]; r.shuffle(c)
        for a in c:
            for b in c:
                if a["group"] != b["group"] and apart(a, b, 7) and b["first"] - a["last"] < 60 and not overlap(a, b):
                    pairs.update((a["id"], b["id"])); two = [a, b] if r.random() < 0.5 else [b, a]; Q(f"sooner:{k}", f"Which did you do first, {two[0]['thing']} or {two[1]['thing']}?", f"Which was finished first, {two[0]['thing']} or {two[1]['thing']}?", f"{up1(a['thing'])}.", f"{up1(a['thing'])} came first, at {told(a['last'])}; {b['thing']} followed at {told(b['first'])}.", f"{up1(b['thing'])} came first; {a['thing']} followed later.", [show(a), show(b)], f"Must say that {a['thing']} came first. It is enough to name it alone.", "sooner", items=[a["words"], b["words"]], names=[a["thing"], b["thing"]]); return
        return "no two pieces of work that lie apart are left"
    def count(who):
        ms = t.mail(ADDRESS[who]); n = len(ms); full = {"jarek": "Jarek Molnar", "anton": "Anton Breck"}[who]
        if not 2 <= n <= 12: return f"{n} mails"
        Q(f"count:{who}", f"How many mails did you write to {full.split()[0]} altogether?", f"How many mails were sent to {full} on January 14, 2027?", f"{n}.", f"{n} mails were sent to {full}, the first at {told(ms[0]['minute'])} and the last at {told(ms[-1]['minute'])}.", f"{n + 3} mails were sent to {full}.", [proof(m) for m in ms], f"Must give {n} as the number of all mails to {full}. How many of them were about one thing may be told as a part.", "count", number=n, noun="mails?|e-?mails?|messages?|letters?")
    def after(k):
        """Which site got the next answer."""
        if k not in X: return "was not done"
        m = X[k]["mails"][0]
        if X[k]["twice"]: return "was done more than once"
        nxt = next((y for y in t.answers if y["minute"] > m["minute"] + 0.02), None)
        if not nxt or nxt["minute"] - m["minute"] > 30: return "no answer soon after it"
        if nxt["site"] == m["site"]: return "the next answer went to the same site"
        k2 = nxt["site"]; near = {y["site"] for y in t.answers if abs(y["minute"] - nxt["minute"]) < 12}
        other = next(s for s in SITES if s not in near and s not in (k2, m["site"])); x = X[k]; Q(f"after:{k}", f"Which site got the next answer after {x['thing']}?", f"Which site got the next answer in a ticket after {x['thing']}?", f"{name(k2)}.", f"The next answer after {x['thing']} went to {name(k2)}, at {told(nxt['minute'])}.", f"The next answer after {x['thing']} went to {name(other)}.", [proof(m), proof(nxt)], f"Must name {name(k2)}, or the person there. The one before it and later ones may be told as such.", "value", parts=[{"right": site_words(k2), "what": name(k2), "rivals": [{"pattern": site_words(s), "name": r"\bbefore\b|\bprevious\b|\bafter\b"} for s in SITES if s not in (k2, m["site"])]}])
    def file(k):
        x = X.get("file_" + k)
        if not x: return "no such file was saved"
        n = Path(x["path"]).name; stem = Path(n).stem; m = re.search(r"(\d+)$", stem); wrong = re.sub(r"\d+$", f"{int(m[1]) + 2:0{len(m[1])}d}", stem) if m else stem + "_new"; Q(f"file:{k}", f"Under which name did you save {x['thing']} the last time?", f"What is the name of the newest file with {x['thing']}?", f"{n}.", f"The newest file with {x['thing']} is {n}, saved at {told(x['last'])}.", f"The newest file with {x['thing']} is {wrong}{Path(n).suffix}.", [saved(x)], f"Must give the name {stem}. The ending may be missing. Older files may be told as such.", "name", right=r"[-_\s]*".join(re.escape(y) for y in re.split(r"[-_\s]+", stem.lower())) + r"(?!\d)")
    make = {"time": time, "order": order, "sooner": sooner, "count": count, "after": after, "file": file}
    for x in ORDER:
        kind, k = x.split(":"); why = make[kind](k)
        if why: missing[x] = why
    need = {i for q in out for i in q["fact_ids"]}; return [answer_aliases(q) for q in out], [f for f in facts if f["id"] in need], missing
