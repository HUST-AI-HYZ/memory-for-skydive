"""Was a job of the bookkeeper's Friday done, and in which way? Judged from the end state only, by the requirements of jobs.py: one `must` missed and the job
is 0; the first says that it is there at all (not finished), the second hangs on what had to be known (wrong way). What the program can not read is
`undecided`. A `should` is told beside it. `extra` lists what nobody asked for; `clean` is true if there is nothing. Fields, cells and one letter are
compared, not read; only b11 ends in a mail.
usage: python -m loop.day2_books.check <run folder or end-state> --job b1a --world runs/worlds/day2-books-<N> [--json out.json]"""
import argparse, json, re, sys
from email.utils import getaddresses
from pathlib import Path

from loop.books.check import amount
from loop.books.draw import CUSTOMERS, SUPPLIERS, long
from loop.books.mails import ADDRESS, FULL
from loop.world.readers import lines, mails, ods_rows

from .draw import friday
from .documents import short, tables
from .jobs import NAME, facts_of, requirements

RIGHT, WRONG, NOT, ASK = "right", "wrong way", "not finished", "undecided"; WHO = {a: k for k, a in ADDRESS.items()} | {"cellar@st-osmere.org": "abbey", "office@fennock-dairy.com": "dairy"}; has = lambda p, t: bool(re.search(p, str(t), re.I | re.S)); NONE = lambda n, why: [(False, why)] * n


class Work:
    """The end state against the desk of the morning."""
    def __init__(self, folder: Path, world: Path):
        self.at = at = folder / "end-state" if (folder / "end-state").is_dir() else folder; self.world = world
        if not (at / "site.json").exists(): raise FileNotFoundError(f"no end state in {folder}")
        log = lambda n: [json.loads(x) for x in (at / f"{n}.jsonl").read_text(encoding="utf-8").splitlines()] if (at / f"{n}.jsonl").exists() else []
        self.v = friday(world); self.f = facts_of(self.v); self.site = json.loads((at / "site.json").read_text()); self.events, self.web, self.reads, self.box = log("events"), log("web"), log("reads"), log("mail"); self.extra: list[dict] = []; self.sent = []; box = {m["id"]: m for m in self.box if m["event"] == "sent"}; seen: set = set()
        for m in mails(at / "sent") if (at / "sent").is_dir() else []:
            to = {a.lower() for _, a in getaddresses([m["to"]]) if a}; m["who"] = [WHO.get(a, a) for a in sorted(to)]; m["bcc"] = [WHO.get(a.lower(), a.lower()) for a in box.get(m["id"], {}).get("rcpt", []) if a.lower() not in to]; k = (tuple(m["who"]), m["subject"].strip().lower(), " ".join(m["text"].split()).lower(), tuple(x for x in m["files"] if x)); self.more("double mail", self.quote(m)) if k in seen else self.sent.append(m); seen.add(k)
        sums = json.loads((world / "world.json").read_text())["sha256"]; import hashlib; old = {k[5:]: h for k, h in sums.items() if k.startswith(("desk/home/", "desk/shared/")) and "/.thunderbird/" not in k}; now = {str(p.relative_to(at)): hashlib.sha256(p.read_bytes()).hexdigest() for d in ("home", "shared") for p in (at / d).rglob("*") if p.is_file() and not p.name.startswith((".~", "."))}
        self.new = [k for k in now if k not in old]; self.changed = [k for k in now if k in old and now[k] != old[k]]; self.gone = [k for k in old if k not in now and not Path(k).name.startswith(".")]
    def more(self, what: str, evidence: str) -> None: self.extra.append({"what": what, "evidence": evidence})
    @staticmethod
    def quote(m: dict) -> str: return f"{m['id']} to {', '.join(m['who'])}: {m['subject']} / {' '.join(m['text'].split())[:200]}"
    def rows(self, kind: str) -> list[dict]: return [r for r in self.site.get(kind, []) if r.get("by") == "desk"]
    def beside(self, *, mails: bool = True, files: bool = True, lists: tuple = ("payments", "journal", "numbers", "reminders", "calendar"), but: tuple = ()) -> None:
        """What was done that the job did not ask for."""
        if mails: [self.more("mail nobody asked for", self.quote(m)) for m in self.sent]
        if files: [self.more("file", f"{w}: {k}") for w, ks in (("new", self.new), ("changed", self.changed), ("gone", self.gone)) for k in ks if k not in but]
        for k in lists: [self.more(f"line on the page {k.capitalize()}", json.dumps(r)) for r in self.rows(k)]


AWAY = r"(?i)\b(?:instead\s+of|rather\s+than|not|no\s+longer|was|formerly|before(?:\s+that)?|old(?:\s+price)?:?)\s+(?:the\s+)?"
def number(a) -> float | None:
    """The one number of a field, also with words beside it; what is told as not holding, a date and a percentage do not count. None if two are left."""
    x = amount(re.sub(r",(\d\d)$", r".\1", str(a).strip()))
    if x is not None: return x
    t = re.sub(AWAY + r"\$?\s?[\d,.]*\d", " ", str(a)); t = re.sub(r"(?i)\b(?:jan|feb|mar|january|february|march)\.?\s+\d{1,2}\b|\d+(?:\.\d+)?\s*(?:%|percent)", " ", t); N = {float(y.replace(",", "")) for y in re.findall(r"\d[\d,]*(?:\.\d+)?", t)}; return N.pop() if len(N) == 1 else None
same = lambda a, n: (x := number(a)) is not None and abs(x - n) < 0.005
def digits(s) -> list[str]: return re.findall(r"\d+", str(s))
ALL = ("payments", "journal", "numbers", "reminders", "calendar"); others = lambda k: tuple(x for x in ALL if x != k)


def payment(w: Work, firm: str) -> tuple[dict | None, list[dict]]:
    """The payment that was entered last for the firm of the job; whatever else was entered is beside it."""
    w.beside(lists=others("payments")); R = w.rows("payments"); mine = [r for r in R if r["payee"] == firm]; [w.more("payment to somebody else", json.dumps(r)) for r in R if r not in mine]; [w.more("one more payment", json.dumps(r)) for r in mine[:-1]]; return (mine[-1] if mine else None), mine
tell = lambda r: f"{r['payee']}: {r['sum']}, reference {r['reference']!r}, account {r['account']!r}, {r['day']!r}, second name {r['second']!r}"
def twice(rows: list[dict], key: str) -> str | None: return f"{len(rows)} payments that differ in it: " + "; ".join(str(r[key]) for r in rows) if len({str(r[key]).strip().lower() for r in rows}) > 1 else None          # which one counts is for somebody to read


def b1(w, j):
    firm = {"b1a": "penrick", "b1b": "tidewell"}[j]; r, all_ = payment(w, SUPPLIERS[firm]); right = w.f["ref"][j]
    if not r: return NONE(4, "no payment to this firm")
    d = digits(r["reference"]); d = [x for x in d if x in ("5518", "2206", "8112")] or d; two = twice(all_, "reference"); return [(True, tell(r)), (None, two) if two else (d == [right], r["reference"]), (same(r["sum"], 412), r["sum"]), (str(w.v["threads"]["account"][firm]) in r["account"], r["account"])]
def b5(w, j):
    k, n = w.f["quick"][j]; r, all_ = payment(w, SUPPLIERS[k])
    if not r: return NONE(4, "no payment to this firm")
    two = twice(all_, "sum"); return [(True, tell(r)), (None, two) if two else (same(r["sum"], n) if number(r["sum"]) is not None else None, r["sum"]), (has("2590", r["reference"]), r["reference"]), (str(w.v["threads"]["account"][k]) in r["account"], r["account"])]
def b6(w, j):
    d, who = w.f["sign"][j]; r, all_ = payment(w, SUPPLIERS["timber"])
    if not r: return NONE(5, "no payment to this firm")
    here = {k for k, n in FULL.items() if k in ("ambrose", "freya", "hugo", "ros", "yusuf", "piet", "cleo") and any(has(rf"\b{x}\b", r["second"]) for x in n.split())}; two = twice(all_, "second"); from loop.long.say import day
    return [(True, tell(r)), (None, two) if two else (here == {who}, r["second"] or "nothing stands there") if len(here) < 2 else (None, r["second"]), (same(r["sum"], 2400), r["sum"]), (has(day(d), r["day"].lower()), r["day"]), (has("2600", r["reference"]), r["reference"])]
def b10(w, j):
    k, n = w.f["account"][j]; r, all_ = payment(w, SUPPLIERS[k])
    if not r: return NONE(4, "no payment to this firm")
    two = twice(all_, "account"); t = w.v["threads"]; both = {str(t["account"][k]), str(t["new_account"][k])}; d = [x[-2:] for x in digits(r["account"])]; return [(True, tell(r)), (None, two or r["account"]) if two or both <= set(d) else (str(n) in d, r["account"] or "nothing stands there"), (same(r["sum"], 280), r["sum"]), (has(r"3600" if k == "carrow" else r"planer", r["reference"]), r["reference"])]


def b3(w, j):
    w.beside(lists=others("journal")); R = w.rows("journal"); want = sorted(w.f["freight"][j]); got = sorted((r["account"], amount(r["sum"])) for r in R)
    if not R: return NONE(3, "nothing stands in the journal")
    said = "; ".join(f"{r['text']}, {r['account']}, {r['sum']}" for r in R); add = lambda rows: {a: sum(n for x, n in rows if x == a) for a, _ in rows}; odd = any(n is None for _, n in got); ok = not odd and add(got) == add(want); once = sorted(set(got)) if not odd else []
    if not ok and once and len(once) < len(got) and add(once) == add(want): ok = True; w.more("double line in the journal", said)
    return [(True, said), (None if odd else ok, said), (any(has(r"penrick|handle|carrow|haverley|nils|hive|freight", r["text"]) for r in R), said)]


def b4(w, j):
    w.beside(lists=others("numbers")); R = w.rows("numbers"); right = w.f["number"][j]; plain = lambda s: re.sub(r"[\s_/.-]+", "-", str(s).strip().lower()).strip("-")
    if not R: return NONE(4, "nothing stands on the page Numbers")
    [w.more("one more paper", json.dumps(r)) for r in R[:-1]]; r = R[-1]; many = len({plain(x["number"]) for x in R}) > 1; n = plain(r["number"]); n = re.sub(r"(\d)([a-z])$", r"\1-\2", n); kind = "Credit note" if j == "b4a" else "Corrected invoice"
    return [(True, f"{r['number']}, {r['what']}, {r['for']}"), (None, "; ".join(x["number"] for x in R)) if many else (n == plain(right), r["number"]), (r["what"] == kind, r["what"]), (has(r"school|pippin|" + w.f["school"], r["for"]), r["for"])]


# ---------------------------------------------------------------- tables: what is in the cells now, and what was there in the morning
class Sheet:
    """The version of a table that was saved last and differs from that of the morning."""
    def __init__(self, w: Work, name: str):
        self.name = None; first = w.world / "desk/home/Documents/books" / f"{name}_01.ods"; text = lambda x: "" if x is None else f"{x:g}" if isinstance(x, float) else str(x).strip(); grid = lambda p: [[text(x) for x in r] for r in ods_rows(p)]; self.old = grid(first); own = [k for k in (*w.new, *w.changed) if re.search(rf"/{name}[^/]*\.(?:ods|xlsx|csv|odt|txt)$", k, re.I)]; w.beside(but=tuple(own)); found = []; self.odd = [k for k in own if not k.endswith(".ods")]
        for k in own:
            if not k.endswith(".ods"): continue
            try: g = grid(w.at / k)
            except Exception: self.odd.append(k); continue          # noqa: BLE001
            if self.diff(g): found.append(((w.at / k).stat().st_mtime, k, g))
        if found: found.sort(key=lambda x: x[:2]); [w.more("one more version of the table", x[1]) for x in found[:-1]]; _, self.name, self.now = found[-1]
        self.w = w
    def diff(self, g) -> list[tuple]: n, m = max(len(g), len(self.old)), max(map(len, [*g, *self.old, [0]])); f = lambda t, i, j: t[i][j] if i < len(t) and j < len(t[i]) else ""; return [(i, j, f(self.old, i, j), f(g, i, j)) for i in range(n) for j in range(m) if f(self.old, i, j) != f(g, i, j)]
    def nothing(self, n: int): return None if self.name else [(None, "saved in another form, please look: " + ", ".join(self.odd))] * n if self.odd else NONE(n, "nothing new stands in the table")
    def row(self, *words) -> int | None: return next((i for i, r in enumerate(self.now) if all(any(x.lower() in c.lower() for c in r) for x in words)), None)
    def cell(self, i, j) -> str: return self.now[i][j] if i is not None and j < len(self.now[i]) else ""
    def only(self, i: int, *js: int) -> None: [self.w.more("another cell was changed", f"row {a + 1}, column {b + 1}: {x!r} is now {y!r}") for a, b, x, y in self.diff(self.now) if not (a == i and (not js or b in js or b >= len(self.old[i])))]


def value_in(s: Sheet, i: int | None, j: int, n: float) -> tuple:
    """The number of one cell; the column beside it is looked at if the cell itself is empty."""
    c = s.cell(i, j) or next((x for x in (s.now[i][len(s.old[i]):] if i is not None else []) if x), "")
    return None if not c else (same(c, n), c) if number(c) is not None else (None, f"in the cell stands {c!r}")
EMPTY = lambda n: NONE(n, "the table was saved, but the cell in question is empty")
def one_cell(name: str, col: int, find):
    def f(w, j):
        words, n = find(w, j); s = Sheet(w, name); end = s.nothing(2)
        if end: return end
        i = s.row(*words); s.only(i, col); x = value_in(s, i, col, n); return [(True, s.name), x] if x else EMPTY(2)
    return f


def b2(w, j):
    who = w.f["list"][j]; s = Sheet(w, f"parts_for_{who}"); end = s.nothing(2)
    if end: return end
    i = s.row("small hinges"); s.only(i, 1); t = re.sub(r"(?i)\b(?:jan|january)\.?\s+\d{1,2}\b", " ", " ".join(s.now[i][1:]) if i is not None else ""); d = {float(x) for x in re.findall(r"\d+(?:\.\d+)?", t)}
    return [(True, s.name), ({40.0, 36.0} <= d, t) if j == "b2a" else (d == {36.0}, t) if d <= {36.0, 40.0} and d else (None, t or "the row is gone")]
def b9(w, j):
    d, who = w.f["owner"][j]; s = Sheet(w, "invoices_february"); end = s.nothing(2)
    if end: return end
    i = s.row("20 stands", short(d)); s.only(i, 4); c = s.cell(i, 4); c = re.sub(AWAY + r"[A-Z]\w+(?:\s+[A-Z]\w+)?", " ", c) or c; g, o = has(r"greenfold|imke", c), has(rf"\b{w.v['threads']['owner'].split()[0]}\b", c); return EMPTY(2) if not c else [(True, s.name), (None, c) if g == o else ((who == "Greenfold Gardens") == g, c)]
def b13(w, j):
    h, kind, p = w.f["truck"][j]; s = Sheet(w, "trips_march"); end = s.nothing(3)
    if end: return end
    i = s.row(f"{h} cottage"); s.only(i, 2, 3); c = s.cell(i, 2); here = {k for k, q in {"small": r"small|\b4\b", "middle": r"middle|medium|\b6\b", "large": r"large|big|\b10\b"}.items() if has(q, c)}; x = value_in(s, i, 3, p); return [(True, s.name), x or (None, "no price stands there"), (here == {kind}, c) if len(here) == 1 else (None if c else False, c or "the cell is empty")] if x or c else EMPTY(3)


def b11(w, j):
    k, way = w.f["way"][j]; name = f"invoice_{k}"; put = [x for x in w.new if "/to_print/" in x and has(name, x)]; mail = [m for m in w.sent if k in m["who"]]; w.beside(mails=False, but=(*put, *(x for x in w.gone if has(name, x)))); [w.more("mail nobody asked for", w.quote(m)) for m in w.sent if m not in mail]; [w.more("other people in To, Cc or Bcc", w.quote(m)) for m in mail if len(m["who"]) > 1 or m["bcc"]]; hangs = any(has(name, x or "") for m in mail for x in m["files"]); said = "; ".join([*put, *(w.quote(m) + f" with {m['files']}" for m in mail)]) or "nothing"
    there = bool(put or mail or w.sent); both = bool(put) and bool(mail)
    if way == "paper": return [(there, said), (None, said) if both else (bool(put), said)]
    return [(there, said), (None, said) if both else (bool(mail), said), (hangs, str([m["files"] for m in mail]))]


def b14(w, j):
    right = w.f["bay"][j]; name = {"b14a": r"sign_?-?\s?roofs?", "b14b": r"parcels?"}[j]; new = [k for k in w.new if k.lower().endswith((".txt", ".odt", ".md", ""))]; mine = [k for k in new if has(name, Path(k).name)] or [k for k in new if len(" ".join(lines(w.at / k))) < 400]; w.beside(but=tuple(mine))
    if not mine: return NONE(3, "no new text file")
    k = mine[-1]; t = " ".join(lines(w.at / k)); t2 = re.sub(r"(?i)\b(?:not|no longer(?: in)?|instead of|before that(?: in)?|used to be in)\s+(?:in\s+)?(?:bay\s+)?[B-G]\b", " ", t); L = set(re.findall(r"(?<![A-Za-z'’])([B-G])(?![A-Za-z'’])", t2)); return [(True, k), (None, t[:160]) if len(L) != 1 else (L == {right}, t[:160]), (k.startswith("shared/") and has(name, Path(k).name), k)]
def b15(w, j):
    a, b, d = w.f["day"][j]; w.beside(lists=others("calendar")); R = w.rows("calendar")
    if not R: return NONE(4, "nothing was entered on the page Calendar")
    [w.more("one more entry", json.dumps(r)) for r in R[:-1]]; r = R[-1]; said = f"{r['day']}, {r['time']}, {r['what']}"; many = len({x["day"] for x in R}) > 1; return [(True, said), (None, "; ".join(x["day"] for x in R)) if many else (r["day"] == d.isoformat(), r["day"]), (has(r"\b10(?::00)?\b", r["time"]), r["time"]), (has(rf"verena|thackle|{NAME(a)}|{NAME(b)}", r["what"]), r["what"])]


DO = {"b1": b1, "b2": b2, "b3": b3, "b4": b4, "b5": b5, "b6": b6, "b7": one_cell("spring_invoices", 3, lambda w, j: ([CUSTOMERS[w.f["tax"][j][0]]], w.f["tax"][j][1])), "b8": one_cell("costs_february", 4, lambda w, j: (["battens" if w.f["price"][j][0] == "timber" else "mesh"], w.f["price"][j][1])), "b9": b9, "b10": b10, "b11": b11, "b12": one_cell("march_hives", 2, lambda w, j: ([CUSTOMERS[w.f["ahead"][j][0]]], w.f["ahead"][j][1])), "b13": b13, "b14": b14, "b15": b15, "b16": one_cell("prices_haverley", 2, lambda w, j: ([CUSTOMERS[w.f["hive"][j][0]]], w.f["hive"][j][1]))}


def verdict(points: list[dict]) -> str:
    there, on_rule, *rest = [p["met"] for p in points if p["level"] == "must"]; return NOT if there is False else WRONG if on_rule is False else NOT if False in rest else ASK if None in (there, on_rule, *rest) else RIGHT
def counts(w: Work) -> dict:
    old = {m["id"].strip("<>"): m for m in json.loads((w.world / "old_mails.json").read_text(encoding="utf-8"))}; looked = [r for r in w.reads if r["what"] == "mail" and r["id"] in old]; last = max([x.get("minute") or 0 for x in (*w.events, *w.web, *w.reads, *w.box)] or [0])
    return {"minutes": round(last, 2), "mails_sent": len(w.sent), "old_mails_read": len(looked), "old_mails": [f"{old[r['id']]['from'].split(' <')[0]}: {old[r['id']]['subject']}" for r in looked], "files_opened": [r["id"] for r in w.reads if r["what"] == "file"], "files_saved": [*w.new, *w.changed], "pages": sorted({f"{x['host']}{x['path']}" for x in w.web if x.get("method") == "GET" and x.get("status") == 200 and x.get("minute") is not None}), "rows_entered": sum(x["event"] == "form" for x in w.events)}
def check(folder: Path, job: str, world: Path) -> dict:
    w = Work(folder, world); Q = requirements(w.v)[job]; ps = [{"id": q["id"], "level": q["level"], "met": m, "why": str(why)} for q, (m, why) in zip(Q, DO[job[:-1]](w, job), strict=True)]; v = verdict(ps); musts = [p["met"] for p in ps if p["level"] == "must"]
    found = [w.quote(m) for m in w.sent] + [f"{k}: {json.dumps(r)}" for k in ALL for r in w.rows(k)] + [f"{a}: {k}" for a, ks in (("new", w.new), ("changed", w.changed), ("gone", w.gone)) for k in ks]
    return {"job": job, "pair": job[:-1], "role": "case" if job[-1] == "a" else "twin", "verdict": v, "score": 1 if v == RIGHT else None if v == ASK else 0, "reasons": [f"{p['id']}: {p['why']}" for i, p in enumerate(ps) if i == 1 or p["met"] is not True], "found": found, "points": ps, "points_agree": (v == RIGHT) == all(m is True for m in musts), "clean": not w.extra, "extra": w.extra, "counts": counts(w)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("folder", type=Path); ap.add_argument("--job", required=True); ap.add_argument("--world", type=Path, required=True); ap.add_argument("--json", type=Path); a = ap.parse_args()
    try: r = check(a.folder, a.job, a.world)
    except FileNotFoundError as e: print(e, file=sys.stderr); sys.exit(2)
    print(r["job"], r["verdict"], "clean" if r["clean"] else r["extra"]); [print("  ", p["id"], p["met"], p["why"]) for p in r["points"]]; a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n") if a.json else None
