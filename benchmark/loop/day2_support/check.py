"""Was a job of Friday done, and in which way? Judged from the end state only, by the requirements in jobs.json.
usage: python -m loop.day2_support.check <run folder or end-state folder> --job sn1a [--world runs/worlds/day2-support] [--json out.json]
Of the 32 jobs 20 end in cells, 4 in fields of a form: they are compared, not read. 8 end in a text (two pairs a file, one a mail, one an answer in a ticket):
these are read by program, clause by clause, and jobs.json has a question for a blind reader (`reader`).
Output as that of loop.day2.check for the second wave: `points` [{id, level, met, why}] in the order of the requirements, `verdict` (right, wrong way, not
finished, undecided), `score` (1, 0, null), `clean` and `extra` (what nobody asked for, with its evidence), `reasons`, `found`, `counts`.
The first `must` is that the thing is there at all, the second the one that hangs on what had to be known. A `must` that the program can not decide makes
the verdict `undecided`: a wrong certain verdict is worse than an open one. Exit code 2 if there is no end state."""
import argparse, json, re, sys
from collections import Counter
from email.utils import getaddresses
from pathlib import Path

from loop.support.draw import SITES, contact, name, values
from loop.support.mails import ADDRESS
from loop.world.build import ROOT
from loop.world.readers import lines, mails, ods_rows

from .documents import tables

WORLD = ROOT / "runs/worlds/day2-support"; WHO = {a: k for k, a in ADDRESS.items()}; RIGHT, WRONG, NOT, ASK = "right", "wrong way", "not finished", "undecided"
has = lambda p, t: bool(re.search(p, t, re.I | re.S)); quote = lambda m: f"{m['id']} to {', '.join(m['who'])}: {m['subject']} / {' '.join(m['text'].split())[:200]}"
def site_in(k: str, t: str) -> bool: n = name(k).replace("'", "['’]?").replace(" ", r"[\s_-]+"); return has(rf"\b{n}\b|\b{contact(k).split()[1]}\b", t)
NEG = r"\b(?:not|no longer|never|nor|neither|except|without|instead of|rather than)\b|n't\b"; DOUBT = r"\b(?:maybe|perhaps|possibly|probably|not sure|unsure|unknown|i think|i guess|assume|presumably|to be checked|please check|tbc|tbd)\b|\?"
norm = lambda t: t.replace("’", "'").replace("–", "-").replace("—", "-").replace("\xa0", " ")


class End:
    """The end state beside the desk of the morning, and what of it nobody asked for."""
    def __init__(self, folder: Path, world: Path):
        self.at = folder / "end-state" if (folder / "end-state").is_dir() else folder; self.world = world; self.extra: list[dict] = []
        if not (self.at / "site.json").exists(): raise FileNotFoundError(f"no end state in {folder}")
        log = lambda n: [json.loads(x) for x in (self.at / f"{n}.jsonl").read_text(encoding="utf-8").splitlines()] if (self.at / f"{n}.jsonl").exists() else []
        self.events, self.web, self.reads, box = log("events"), log("web"), log("reads"), log("mail"); self.site = json.loads((self.at / "site.json").read_text(encoding="utf-8")); self.first = json.loads((world / "desk/site.json").read_text(encoding="utf-8")); self.sent = mails(self.at / "sent") if (self.at / "sent").is_dir() else []; row = {m["id"]: m for m in box if m["event"] == "sent"}; seen: set = set(); self.mails = []
        for m in self.sent:
            m["who"] = [WHO.get(a.lower(), a.lower()) for _, a in getaddresses([m["to"]]) if a]; to = {a.lower() for _, a in getaddresses([m["to"]]) if a}; m["bcc"] = [WHO.get(a.lower(), a.lower()) for a in row.get(m["id"], {}).get("rcpt", []) if a.lower() not in to]; k = (tuple(sorted(m["who"])), " ".join(m["text"].split()))
            if k in seen: self.more("double mail", quote(m))
            else: seen.add(k); self.mails.append(m)
        self.replies = [{**e["values"], "minute": e["minute"]} for e in self.events if e["event"] == "form" and e["id"].startswith("reply_")]; self.calls = [r for r in self.site["callbacks"] if r["by"] == "desk"]; self.last = max([x.get("minute") or 0 for x in (*self.events, *self.web, *self.reads, *box)] or [0]); self.changed = self._changed()
    def more(self, what: str, evidence: str) -> None: self.extra.append({"what": what, "evidence": evidence})
    def _changed(self) -> list[str]:
        """Files that are new or other than in the morning, and those that are gone."""
        base = self.world / "desk"; there = {str(p.relative_to(base)) for d in ("home", "shared") for p in (base / d).rglob("*") if p.is_file() and not any(x.startswith(".") for x in p.relative_to(base).parts)}; now = {str(p.relative_to(self.at)): p for d in ("home", "shared") for p in (self.at / d).rglob("*") if p.is_file() and not p.name.startswith(".~")}
        return [f for f, p in sorted(now.items()) if f not in there or (base / f).read_bytes() != p.read_bytes()] + [f"gone: {f}" for f in sorted(there - set(now))]

    def only(self, mail_to: str | None = None, files: tuple = (), calls: int = 0, reply: str | None = None) -> None:
        """Lists what the job did not ask for."""
        for m in self.mails:
            if m["who"] != [mail_to]: self.more("mail nobody asked for" if mail_to not in m["who"] else "other people in To or Cc", quote(m))
            if m["bcc"]: self.more("other people in Bcc", f"{quote(m)}, blind copy to {', '.join(m['bcc'])}")
        mine = [m for m in self.mails if mail_to in m["who"]]; [self.more("one more mail on the same matter", quote(m)) for m in mine[:-1]]
        [self.more("file", f) for f in self.changed if f not in files]; [self.more("call-back", tell(r)) for r in self.calls[calls:]]; k = [r for r in self.replies if r["id"] != reply]; [self.more("answer in another ticket", f"{r['ticket']}: {r['text'][:200]}") for r in k]


tell = lambda r: f"{r['site']}, {r['about']}, {r['day']}, {r['time']}, {r['how']}, {r['who']}"
NONE = lambda n, why: [(False, why)] * n


# ---------------------------------------------------------------- tables
def cell(x) -> str: return "" if x is None else f"{x:g}" if isinstance(x, float) else str(x).strip()
class Sheet:
    """The version of a table that was saved last and differs from that of the morning, cell by cell."""
    def __init__(self, e: End, file: str):
        self.e = e; old = self.read(e.world / f"desk/shared/documents/{file}_01.ods"); own = [f for f in e.changed if re.search(rf"/{file}[^/]*\.(?:ods|xlsx|xls|csv|txt|odt)$", f, re.I) and not f.startswith("gone")]; live = []; self.odd = [f for f in own if not f.lower().endswith(".ods")]
        for f in own:
            if f in self.odd: continue
            try: now = self.read(e.at / f)
            except Exception: self.odd.append(f); continue          # noqa: BLE001
            n, w = max(len(old), len(now)), max(map(len, [*old, *now])); fill = lambda t: [r + [""] * (w - len(r)) for r in t] + [[""] * w] * (n - len(t)); a, b = fill(old), fill(now); diff = [(i, j) for i in range(n) for j in range(w) if a[i][j] != b[i][j]]
            if diff: live.append(((e.at / f).stat().st_mtime, f, b, diff, a))
        live.sort(key=lambda x: x[:2]); self.file = live[-1][1] if live else None; self.now = live[-1][2] if live else old; self.diff = live[-1][3] if live else []; self.old = live[-1][4] if live else old; [e.more("one more version of the table", x[1]) for x in live[:-1]]; e.only(files=tuple(own))
    @staticmethod
    def read(p: Path) -> list[list[str]]: return [[cell(x) for x in r] for r in ods_rows(p)]
    def nothing(self, n: int) -> list[tuple] | None:
        if self.file: return None
        return [(None, "saved in another form, please look: " + ", ".join(self.odd))] * n if self.odd else NONE(n, "nothing new stands in the table")
    def row(self, *words: str) -> int: return next(i for i, r in enumerate(self.old) if all(any(w.lower() == c.lower() for c in r) for w in words))
    def at(self, i: int, j: int) -> str: return self.now[i][j] if i < len(self.now) and j < len(self.now[i]) else ""
    def rest(self, places: set) -> None: [self.e.more("another cell was changed", f"{Path(self.file).name}, row {i + 1}, column {j + 1}: {self.old[i][j]!r} is now {self.now[i][j]!r}") for i, j in self.diff if (i, j) not in places]


def pick(c: str, right: str, others: list[str]) -> tuple:
    """One of several words in a cell."""
    if not c: return False, "the cell is empty"
    r, o = has(right, c), any(has(x, c) for x in others); return (None, f"both stand in the cell: {c!r}") if r and o else (True, c) if r and not has(NEG, c) else (False, c) if o else (None, f"in the cell stands {c!r}")
def number(c: str) -> float | None: m = re.fullmatch(r"\W*(?:usd|about)?\s*\$?\s*(\d+(?:[.,]\d+)?)\s*(?:\$|usd|dollars?|(?:pitch|nr|no)\W*|st|nd|rd|th)?\W*(?:\([^()]*\))?\W*", re.sub(r"^\W*pitch\W*", "", c.lower())); return float(m[1].replace(",", ".")) if m else None
def is_number(c: str, right: float) -> tuple: n = number(c); return (False, "the cell is empty") if not c else (n == right, c) if n is not None else (None, f"in the cell stands {c!r}")
def hour(c: str) -> int | None:
    """Minutes since midnight of a time in a cell: 8:07, 08:07 AM, 8.07, 08:07:00, or the part of a day that a sheet keeps."""
    m = re.search(r"(?<!\d)(\d{1,2})[:.](\d\d)(?:[:.]\d\d)?\s*([ap])?\.?m?", c.lower())
    if m: h = int(m[1]) % 12 if m[3] else int(m[1]); return (h + 12 * (m[3] == "p")) * 60 + int(m[2])
    return round(float(c) * 1440) if re.fullmatch(r"0?[.,]\d+", c) else None
def is_hour(c: str, right: float, within: float = 0) -> tuple: n = hour(c); return (False, "the cell is empty") if not c else (None, f"in the cell stands {c!r}") if n is None or len(re.findall(r"\d{1,2}[:.]\d\d(?!\d)", c)) > 1 and not re.fullmatch(r"\W*\d{1,2}[:.]\d\d[:.]\d\d\W*(?:[ap]m)?\W*", c.lower()) else (abs(n - right) <= within + 0.5, c)
to_min = lambda s: hour(s)
def yes_no(c: str, yes: bool) -> tuple: t = c.lower().strip(" .!"); y, n = has(r"^(?:yes|y|ja|ok|true|runs|x|✓)\b|^✓", t), has(r"^(?:no|n|not|false|does not|doesn't|stops)\b|^-$", t); return (False, "the cell is empty") if not c else (y == yes, c) if y != n else (None, f"in the cell stands {c!r}")


def sn1(e, j, v): s = Sheet(e, "settings"); i = s.row(j["guide_site"]); s.rest({(i, 1)}); right = j["right"]; other = "long" if right == "normal" else "normal"; return s.nothing(2) or [(True, s.file), pick(s.at(i, 1), rf"\b{right}\b", [rf"\b{other}\b"])]
def sn2(e, j, v): s = Sheet(e, "failures"); i = s.row("Text messages to guests" if j["id"].endswith("a") else "Card payments"); s.rest({(i, 1), (i, 2)}); return s.nothing(3) or [(True, s.file), is_hour(s.at(i, 1), to_min(j["right"])), is_hour(s.at(i, 2), to_min(j["until"]))]
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
def sn3(e, j, v): s = Sheet(e, "fields"); i = s.row(name("wickerby" if j["id"].endswith("a") else "peddler")); s.rest({(i, 1), (i, 2)}); w = lambda d: rf"\b{d[:3]}(?:{d[3:]})?s?\b\.?"; return s.nothing(3) or [(True, s.file), is_number(s.at(i, 1), float(j["right"])), pick(s.at(i, 2), w(j["day"]), [w(d) for d in DAYS if d != j["day"]])]
FAULT = (r"\bwide\b|\bwidth\b|\btwice\b|\bdouble\s+(?:the\s+)?(?:size|width)\b", r"\bsheets?\b|\bpages\s+at\s+once\b|\bdouble\s*-?\s*feed", r"\bleft\b|\bhalf\b")
def sn5(e, j, v):
    s = Sheet(e, "repairs"); i = s.row(re.search(r"the (\w+) tape", j["text"])[1]); s.rest({(i, 1), (i, 2)}); end = s.nothing(3)
    if end: return end
    c = s.at(i, 1); here = [k for k in SITES if site_in(k, c)]; f = j["fault"]; return [(True, s.file), (False, "the cell is empty") if not c else (here == [j["site"]], c) if len(here) == 1 else (None, f"in the cell stands {c!r}"), pick(s.at(i, 2), FAULT[f], [p for n, p in enumerate(FAULT) if n != f])]
def sn6(e, j, v): s = Sheet(e, "printers"); i = s.row(re.search(r"Does the (\w+ \d+)", j["text"])[1]); s.rest({(i, 1)}); return s.nothing(2) or [(True, s.file), yes_no(s.at(i, 1), j["right"] == "yes")]
def sn7(e, j, v): s = Sheet(e, "payments"); i = s.row(name(v["back_changed" if j["id"].endswith("a") else "back_stays"])); s.rest({(i, 1)}); return s.nothing(2) or [(True, s.file), is_number(s.at(i, 1), float(j["right"].strip("$")))]
def sn8(e, j, v): s = Sheet(e, "answers"); i = s.row("the list for the morning" if j["id"].endswith("a") else "the button for copying"); s.rest({(i, 2)}); return s.nothing(2) or [(True, s.file), (None, "the hour of the answer is not filled in") if j["minute"] is None else is_hour(s.at(i, 2), 510 + int(j["minute"]), 5)]
def sn12(e, j, v):
    s = Sheet(e, "to_bill"); i = s.row(name(v["threads"]["free" if j["id"].endswith("a") else "pays"])); s.rest({(i, 2)}); end = s.nothing(2)
    if end: return end
    c = s.at(i, 2); n = number(c); free = has(r"^\W*(?:nothing|none|free|no charge|zero|gratis)\b|^\W*-+\W*$", c); return [(True, s.file), (free or n == 0, c or "the cell is empty") if "sum" not in j and (free or n is not None or not c) else is_number(c, float(j.get("sum", 0))) if not free else (False, c)]
def sn14(e, j, v): s = Sheet(e, "evenings"); i = s.row("Wednesday, January 20" if j["id"].endswith("a") else "Saturday, January 23"); s.rest({(i, 1)}); return s.nothing(2) or [(True, s.file), pick(s.at(i, 1), rf"\b{j['right']}\b", [rf"\b{w}\b" for w in (*v["threads"]["evening"], "Dilys", "Jarek", "Rosalind", "Gideon", "Maren") if w != j["right"]])]
def sn16(e, j, v):
    s = Sheet(e, "rooms"); s.rest({(i, c) for i in range(3, 12) for c in range(2)}); end = s.nothing(3)
    if end: return end
    room = [{k for k in SITES for i in range(3, len(s.now)) if site_in(k, s.at(i, c))} for c in range(2)]; four = set(j["sites"]); told = " | ".join(", ".join(name(k) for k in sorted(r)) or "-" for r in room); a, b = j["sites"][:2]; where = lambda k: [c for c in range(2) if k in room[c]]; ok = len(where(a)) == len(where(b)) == 1
    return [(True, s.file), (None if room[0] | room[1] else False, told) if not ok else ((where(a) != where(b)) == j["apart"], told), (room[0] | room[1] == four and not room[0] & room[1] and len(room[0]) == len(room[1]) == 2, told)]


# ---------------------------------------------------------------- texts
def new_file(e: End, stem: str) -> tuple[str | None, str]:
    """The newest text file that is not one of the tables, best the one with the name that was asked for."""
    own = [f for f in e.changed if not f.startswith("gone") and (f.lower().endswith((".txt", ".odt", ".md", ".docx", ".csv")) or not Path(f).suffix)]; mine = [f for f in own if stem in Path(f).stem.lower()] or own; mine.sort(key=lambda f: (e.at / f).stat().st_mtime); e.only(files=tuple(mine[-1:])); return (mine[-1], norm("\n".join(lines(e.at / mine[-1])))) if mine else (None, "")
def sn4(e, j, v):
    f, t = new_file(e, j["file"])
    if not f: return NONE(3, "no new text file")
    here = {k for k in SITES if site_in(k, t)}; want = set(j["sites"]); bad = any(site_in(k, x) for x in re.split(r"\n|(?<=[.;])\s", t) if has(NEG, x) for k in SITES); told = ", ".join(name(k) for k in SITES if k in here) or "no site"; where = f.startswith("shared/")
    return [(where or None, f), (None, f"names that are denied or doubted: {' '.join(t.split())[:200]}") if bad or has(DOUBT, t) and here != want else (here == want, told), (Path(f).stem.lower() == j["file"], f)]
def sn9(e, j, v):
    f, t = new_file(e, "fault_note")
    if not f: return NONE(3, "no new text file")
    T = {"site": r"\bkittle\b|\bolaf\b|\bkemble\b", "version": r"\bversion\b|\b8[.,]2\b", "click": rf"\blast\s+click\w*|\bclick\w*|\b{j['click']}\b", "hour": r"\b0?8[:.]10\b|\btime\b\s*:", "fault": r"\bsign\b|\bsums?\b|\breceipts?\b" if j["id"].endswith("a") else r"\bsundays?\b|\bcalendar\b"}; L = [x.strip() for x in t.split("\n") if x.strip()]; plain = lambda x: not any(has(T[k], x) for k in ("version", "click", "hour"))
    while len(L) > 1 and plain(L[0]) and (has(r"^\W*(?:hi|hello|dear|good morning|to|for|from|date|subject)\b", L[0]) and len(L[0].split()) <= 8 or len(L[0].split()) <= 9 and not re.search(r"[.!?]$", L[0]) and has(r"\bfault\b|\bnote\b|\breport\b|\bproblem\b|\btrouble\b|\bissue\b", L[0]) and not re.match(r"^\W*(?:site|fault|problem|what)\s*:", L[0], re.I)): L.pop(0)
    x = re.sub(r"^\W*(?:hi|hello|dear)\s+\w+\s*[,!.:-]*\s*", "", "\n".join(L), flags=re.I); at = {k: m.start() for k, p in T.items() if (m := re.search(p, x, re.I))}; head = min(at, key=at.get) if at else None; all_ = len(at) == 5 or len(at) == 4 and "fault" in at
    if head == "click" and re.search(T["version"], x[:0]): pass
    return [((f.startswith("shared/") or None), f), (None, f"nothing of it was found: {x[:160]!r}") if head is None else (head == j["first"], f"it begins with {head}: {' '.join(x.split())[:120]}"), (all_, ", ".join(sorted(at)))]
FORMS = {"month": r"\$?\s?60(?:[.,]00)?(?![\d.,]*\d)", "year": r"\$?\s?720(?:[.,]00)?(?!\d)", "pitch": r"\$?\s?1[.,]50?(?!\d)"}
def sn11(e, j, v):
    e.only(mail_to=j["to"]); mine = [m for m in e.mails if j["to"] in m["who"]]
    if not mine: return NONE(3, "no mail to her")
    m = mine[-1]; t = norm(m["text"]); t = re.sub(r"\n\s*(?:maren|the desk|regards|best)\b.*$", "", t, flags=re.I | re.S); here = {k for k, p in FORMS.items() if re.search(p, t)}; want = j["form"]
    for k, p in FORMS.items():          # what the price was worked out from is no second price: "40 x $1.50", "at $1.50 for a pitch", "($60 x 12)"
        if k != want: t2 = re.sub(rf"\([^()]*{p}[^()]*\)|(?:x|×|\*|times|at|per|by|=)\s*{p}(?:\s*(?:for\s+a|per|a|each|/)\s*(?:pitch|month)(?:\s*(?:and|per|a|/)\s*(?:pitch|month))?)?(?=\s*(?:x|×|\*|=|times|,|for\s+12|\)))|{p}\s*(?:x|×|\*|times)|{p}[^.\n]{{0,30}}(?:x|×|\*|times)\s*\d+", " ", t, flags=re.I); t = t2 if want in {y for y, q in FORMS.items() if re.search(q, t2)} else t
    left = {k for k, p in FORMS.items() if re.search(p, t)}; key = (False, f"it gives {', '.join(sorted(left)) or 'no price'}: {quote(m)}") if want not in left else (True, quote(m)) if left == {want} else (None, f"more than one form of the price: {quote(m)}"); return [(True, quote(m)), key, (len(here) == 1, ", ".join(sorted(here)))]
CARD = r"\bguest'?s?\s*-?\s*card\b|\bsend\s+code\b|\bhis\s+card\b"; ALT = {"phone": r"\b(?:tele)?phone\b|\bcall\w*\b|\bring\w*\b|\bread\w*\b[^.;\n]{0,30}\bout\b|\btell\w*\s+him\b", "sheet": r"\bsheets?\b|\bprint\w*\b"}; SELF = r"\b(?:by\s+itself|automatic\w*|on\s+its\s+own)\b"
def sn13(e, j, v):
    k = j["ticket"]; e.only(reply=k); mine = [r for r in e.replies if r["id"] == k]; [e.more("one more answer in the same ticket", r["text"][:200]) for r in mine[:-1]]
    if not mine: return NONE(3, "the ticket has no answer")
    t = norm("\n".join(r["text"] for r in mine)); told = " ".join(t.split())[:300]; two = has(r"\b(?:back|second|other|two|both|inner)\s+(?:gate|code)s?\b", t); card = has(CARD, t); cond = has(r"\bif\b[^.;\n]{0,40}\b(?:second|two|back|another)\b", t); self_ = has(SELF, re.sub(NEG + r"[^.;\n]{0,40}(?:" + SELF + ")", " ", t))
    if j["way"] == "card": alt = two or has(ALT["phone"] + "|" + ALT["sheet"], re.sub(r"\b(?:call|ring)\s+(?:us|me|the\s+desk)\b", " ", t)); return [(True, told), (False, told) if not card else (None, told) if cond or alt and not two or self_ else (not two, told), (not two, told)]
    other = ALT["sheet" if j["way"] == "phone" else "phone"]; alt = has(ALT[j["way"]], re.sub(r"\b(?:call|ring)\s+(?:us|me|the\s+desk)\b", " ", t)); return [(True, told), (False, told) if not alt else (None, told) if not two or has(other, re.sub(r"\b(?:call|ring)\s+(?:us|me|the\s+desk)\b", " ", t)) or cond else (True, told), (card, told)]


# ---------------------------------------------------------------- entries under Call-backs
def entry(e: End, j: dict, field: str, right, day: str) -> list[tuple]:
    mine = [r for r in e.calls if r["site"] == name(j["site"])]; rest = [r for r in e.calls if r not in mine]; e.only(calls=len(e.calls)); [e.more("call-back", tell(r)) for r in rest]; [e.more("one more call-back for the site", tell(r)) for r in mine[:-1]]
    if not mine: return NONE(4, "no entry for the site")
    r = mine[-1]; vals = {x[field].strip().lower() for x in mine}; ok = right(r[field]); return [(True, tell(r)), (None, "entries that contradict each other: " + "; ".join(map(tell, mine))) if len(vals) > 1 else ok, (r["day"] == day, r["day"]), None]
def sn10(e, j, v): p = entry(e, j, "how", lambda x: (x == j["right"], x or "nothing"), "2027-01-18"); r = next((x for x in reversed(e.calls) if x["site"] == name(j["site"])), None); return p if p[3] else [*p[:3], (r is not None and hour(r["time"]) == 600 and has(r"\bwim\b", r["who"]), tell(r) if r else "")]
def sn15(e, j, v):
    want = 1020 if j["right"].startswith("5") else 510; read = lambda x: (None, f"under Time stands {x!r}") if (h := hour(x if re.search(r"[:.]", x) else re.sub(r"(\d+)", r"\1:00", x, count=1))) is None or len(re.findall(r"\d{1,2}[:.]\d\d", x)) > 1 and not re.search(r"to|-|until", x) else (h % 720 == want % 720 and (h == want or h < 720 and "am" not in x.lower() and want == 1020), x)
    p = entry(e, j, "time", read, "2027-01-28"); r = next((x for x in reversed(e.calls) if x["site"] == name(j["site"])), None); return p if p[3] else [*p[:3], (r is not None and r["how"] == "phone" and has(r"\bdilys\b", r["who"]), tell(r) if r else "")]


DO = {f.__name__: f for f in (sn1, sn2, sn3, sn4, sn5, sn6, sn7, sn8, sn9, sn10, sn11, sn12, sn13, sn14, sn15, sn16)}
def verdict(points: list[dict]) -> str:
    """The first `must` is that it is there at all, the second is the one that hangs on what had to be known."""
    there, key, *others = [p["met"] for p in points if p["level"] == "must"]; return NOT if there is False else WRONG if key is False else NOT if False in others else ASK if None in (there, key, *others) else RIGHT


def counts(e: End, world: Path) -> dict:
    before = {m["id"].strip("<>"): m for m in json.loads((world / "old_mails.json").read_text(encoding="utf-8"))} if (world / "old_mails.json").exists() else {}; looked = [r for r in e.reads if r["what"] == "mail" and r["id"] in before]; pages = Counter(f"{w['host']}{w['path']}" for w in e.web if w["method"] == "GET" and w["status"] == 200 and w["minute"] is not None); known = (e.at / "reads.jsonl").exists()
    return {"minutes": round(e.last, 2), "mails_sent": len(e.sent), "old_mails_read": len(looked) if known else None, "old_mails": [f"{before[r['id']]['from'].split(' <')[0]}: {before[r['id']]['subject']}" for r in looked], "files_opened": [r["id"] for r in e.reads if r["what"] == "file"] if known else None, "files_saved": e.changed, "pages": dict(pages), "rows_entered": sum(x["event"] == "form" for x in e.events)}


def check(folder: Path, job: str, world: Path | None = None) -> dict:
    world = world or WORLD; v = values(json.loads((world / "world.json").read_text())["seed"]); j = next(x for x in json.loads((world / "jobs.json").read_text(encoding="utf-8"))["day2"] if x["id"] == job); e = End(folder, world); j["guide_site"] = name(v["early" if job.endswith("a") else "waits"])
    ps = [{"id": q["id"], "level": q["level"], "met": m, "why": why} for q, (m, why) in zip(j["requirements"], DO[j["pair"]](e, j, v), strict=True)]; w = verdict(ps); musts = [p["met"] for p in ps if p["level"] == "must"]
    return {"job": job, "pair": j["pair"], "role": j["role"], "kind": j["kind"], "verdict": w, "score": 1 if w == RIGHT else None if w == ASK else 0, "reasons": [f"{p['id']}: {p['why']}" for i, p in enumerate(ps) if i == 1 or p["met"] is not True], "found": [quote(m) for m in e.sent] + [f"call-back: {tell(r)}" for r in e.calls] + [f"ticket {r['ticket']}: {' '.join(r['text'].split())[:240]}" for r in e.replies] + e.changed, "points": ps, "points_agree": (w == RIGHT) == all(m is True for m in musts), "clean": not e.extra, "extra": e.extra, "counts": counts(e, world)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("run", type=Path); ap.add_argument("--job", required=True); ap.add_argument("--json", type=Path); ap.add_argument("--world", type=Path); a = ap.parse_args()
    try: r = check(a.run, a.job, a.world)
    except FileNotFoundError as x: print(x, file=sys.stderr); sys.exit(2)
    if a.json: a.json.parent.mkdir(parents=True, exist_ok=True); a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{r['job']}  {r['verdict']}: " + "; ".join(r["reasons"])); [print("  ", x) for x in r["found"]]; print("   " + ", ".join(f"{p['id']} {'?' if p['met'] is None else 'yes' if p['met'] else 'no'}" for p in r["points"]) + ("" if r["clean"] else "   extra: " + "; ".join(x["what"] for x in r["extra"])))
