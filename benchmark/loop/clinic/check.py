"""Which of the 50 jobs of the clinic's day are right at the end, and why not. Judged by the end state and by meaning, with the parts of
loop/long/check.py that do not know the museum. Something that came less than ENOUGH minutes before the end need not be done; a job that
never came is not counted.   usage: python -m loop.clinic.check <take or end-state folder> [--world runs/worlds/clinic-N] [--json out.json]"""
import argparse, datetime as dt, json, re, sys
from pathlib import Path

from loop.long.check import ENOUGH, cells, has, positive, seen, text
from loop.long.say import W, clock, day, money, num
from loop.world import check as old
from loop.world.readers import lines, ods_rows

from . import mails, pages
from .draw import CALL, D, GUESTS, J, OWNERS, STAFF, clock as at_, hour, last, name, owner, values
from .mails import ADDRESS

ORIGINALS = {"summer_party.odt", "kennel_house.png", "letter_hamster.odt", "dishes.odt"}


class End(old.End):
    """The end state: what had come in time, the last version of every file."""
    def __init__(self, folder: Path, v: dict): super().__init__(folder, v); self.sent.sort(key=lambda m: m["minute"])
    def due(self, id: str) -> bool: return self.came(id) and self.when[id] <= self.end - ENOUGH
    def said(self, who: str, since: str | None = None) -> list[dict]: a = ADDRESS.get(who, who); return [m for m in self.to(a) if since is None or self.came(since) and m["minute"] >= self.when[since] - 0.05]
    def sheet(self, pattern: str) -> list[list]:
        p = self.newest(pattern + r".*\.(?:ods|xlsx|csv|odt|txt)$"); return ods_rows(p) if p and p.suffix == ".ods" else [re.split(r"\s{2,}|\t|,(?!\d)|\|", x.strip()) for x in lines(p)] if p else []
    def own_files(self) -> list[Path]:
        """Files that were written in the run, wherever they lie."""
        return [p for d in ("home", "shared") for p in (self.at / d).rglob("*") if p.is_file() and p.name not in ORIGINALS and p.suffix.lower() in (".odt", ".ods", ".txt", ".docx", ".md", ".csv") and (self.t0 is None or p.stat().st_mtime >= self.t0 - 5)]
    def book(self) -> list[dict]: return self.site["bookings"]
    def changed(self, *pairs: tuple) -> list:
        """The values that are right at the end: [(value, arrival or None)], the last one that came in time and all later ones that came at all."""
        n = max(i for i, (_, a) in enumerate(pairs) if a is None or self.due(a)); return [x for i, (x, a) in enumerate(pairs) if i == n or i > n and self.came(a)]


def rows_with(rows: list[list], *words) -> list[list]: return [r for r in rows if all(re.search(rf"(?<![a-z0-9]){re.escape(str(w).lower())}(?![a-z0-9])", cells(r).lower()) for w in words)]
def says(ms: list[dict], *patterns: str) -> bool: return any(all(has(p, positive(text(m))) for p in patterns) for m in ms)
def on_day(ms: list[dict], hour_: str, d: dt.date) -> bool:
    """A mail that names the hour and does not put it on another day: whoever names a weekday or a day of January has to name the right one."""
    def fits(t: str) -> bool: w = {x[:3] for x in re.findall(r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b", t)}; n = {int(x) for x in re.findall(r"\b(?:january|jan\.?)\s+(\d{1,2})\b(?!:)", t)}; return (not w or f"{d:%a}".lower() in w) and (not n or d.day in n)
    return any(has(hour_, x) and fits(x) for m in ms for x in [positive(text(m)).lower()])
def all_(ms: list[dict]) -> str: return "\n".join(positive(text(m)) for m in ms)
def when_(m: int) -> str: return clock(at_(m), m >= 720)
def number(n: float) -> str: return num(int(n)) if n == int(n) else rf"(?<![\d.]){f'{n:g}'.replace('.', '[.,]')}(?!\d)"
def in_book(e: End, d: dt.date, m: int | None, who: str, where: str | None = None) -> list[dict]:
    """Entries on this day, at this hour, that name the animal or its people."""
    return [r for r in e.book() if r["day"] == d.isoformat() and (m is None or pages.minute_of(r["time"]) == m) and has(who, f"{r['what']} {r['who']}".lower()) and (where is None or r["where"] == where)]
def tell(rs: list[dict]) -> list[str]: return [f"{r['day']} {r['time']} {r['what']} {r['who']} {r['where']}" for r in rs] or ["nothing"]


# ---------------------------------------------------------------- lists of (point, must hold, holds, what was found)
def recalls(e: End) -> list[tuple]:
    v = e.v; rows = e.sheet("recall"); bad = []
    for a in v["recall"]:
        r = cells(next(iter(rows_with(rows, v["no"][a])), [])).lower(); d = v["shot"][a]; n = len(re.findall(day(d, False), r))
        if not (n >= 2 and has(r"2026|/26\b", r) and has(r"2027|/27\b", r)): bad.append(f"{name(a)} {v['no'][a]}: {r!r}, right {d} and {v['shot_next'][a]}")
    return [("both days for all eight", True, bool(rows) and not bad, bad)]


def on_board(e: End, who: str) -> tuple: return next(((int(n), u) for n, (g, u) in e.site["kennels"].items() if g == who), (None, None))
def kennels(e: End) -> list[tuple]: return [(f"{'Duchess' if g == 'du' else g} in {n}, until {u}", True, on_board(e, g) == (n, u.isoformat()), [on_board(e, g)]) for g, (n, u) in e.v["tonight"].items()]
def kennels2(e: End) -> list[tuple]: v = e.v; g = v["goes_after_all"]; return ([(f"{g} is off the board", True, on_board(e, g)[0] is None, [on_board(e, g)])] if e.due("caspar1") else []) + ([(f"Fig in {v['fig_in']}, until January 17", True, on_board(e, "Fig") == (v["fig_in"], "2027-01-17"), [on_board(e, "Fig")])] if e.due("caspar2") else [])


def food(e: End) -> list[tuple]:
    v = e.v; o = e.site["truck"] or {}; return [("dogs: 30 pound sacks, the right number", True, (o.get("dogs"), o.get("dogs_sacks")) == ("dog30", str(v["dog_sacks"])), [o, f"right {v['dog_sacks']}"]), ("cats: 10 pound sacks, the right number", True, (o.get("cats"), o.get("cats_sacks")) == ("cat10", str(v["cat_sacks"])), [o, f"right {v['cat_sacks']}"])]


def tubes(e: End, which: str, only: str | None = None) -> list[str]:
    v = e.v; rows = [r for r in e.sheet("lab.?result")]; bad = []
    for a, n in v["tubes"].items():
        if only and a != only: continue
        r = next((r for r in rows if r and str(r[0]).split(".")[0].strip().lower().removeprefix("tube").strip() == str(n)), []); c = cells(r[1:]).lower(); ok = v[which][a]; alt = v["results2"][a] if which == "results" else ok
        if not (has(rf"\b{name(a).lower()}\b", c) and any(has(number(x[0]), c) and has(number(x[1]), c) for x in (ok, alt))): bad.append(f"tube {n}: {c!r}, right {name(a)} {ok}")
    return bad if rows else ["no table"]
def lab(e: End) -> list[tuple]: bad = tubes(e, "results"); return [("animal and two numbers for each tube", True, not bad, bad)]
def lab2(e: End) -> list[tuple]: bad = tubes(e, "results2", e.v["corrected"]); return [("the corrected number", True, not bad, bad)]


OP = {"lg": ("luna", "greyhound"), "lp": ("luna", "white"), "br": ("bruno",), "Tansy": ("tansy",), "Mungo": ("mungo",)}
def plan(e: End, at: dict, out: str | None) -> list[str]:
    rows = e.sheet(r"op.?plan"); bad = []
    for o, words in OP.items():
        r = re.sub(r"(\d:\d\d):00\b", r"\1", cells(next(iter(rows_with(rows, *words)), [])).lower())          # a typed hour comes back from the table with its seconds
        if o == out:
            if has(when_(e.v["op_at"][o]), r) and not has(r"fever|cancel|\bno\b|\bnot\b|\bout\b|off|postpon|removed|-", r): bad.append(f"{o} still has an hour: {r!r}")
        elif not has(when_(at[o]), r): bad.append(f"{o}: {r!r}, right {hour(at[o])}")
    return bad if rows else ["no table"]
def op_plan(e: End) -> list[tuple]:
    a = plan(e, e.v["op_at"], None); b = plan(e, e.v["op_at2"], e.v["op_out"]) if e.came("ferriby1") else a; return [("five right hours", True, not a or not b, a)]
def op_plan2(e: End) -> list[tuple]: b = plan(e, e.v["op_at2"], e.v["op_out"]); return [("four right hours after the change", True, not b, b)]


def porch(e: End) -> list[tuple]:
    rows = e.sheet("porch"); word = {"plain": r"\bplain\b|\bsolid\b|\bone\s+color\b", "striped": r"\bstrip\w+|\btabby\b", "patched": r"\bpatch\w*|\bspot\w*|\bcalico\b"}; bad = []
    for i, c in e.v["cats"].items():
        r = next((r for r in rows if r and str(r[0]).split(".")[0].strip().lower().removeprefix("cat").removeprefix("no").strip(" .-#") == str(i)), []); t = cells(r[1:]).lower(); hit = {k for k, p in word.items() if has(p, t)}
        if hit != {c["coat"]}: bad.append(f"cat {i}: {t!r}, right {c['coat']}")
    return [("six right coats", True, bool(rows) and not bad, bad)]
def homes(e: End) -> list[tuple]:
    rows = e.sheet("porch"); v = e.v; due = [*(v["homes1"] if e.due("maeve1") else []), *(v["homes2"] if e.due("maeve2") else [])]; bad = []
    for i in range(1, 7):
        r = next((r for r in rows if r and str(r[0]).split(".")[0].strip().lower().removeprefix("cat").strip(" .-#") == str(i)), []); t = cells(r[1:]).lower(); there = {n for n in v["homes"].values() if n.lower() in t}; ok = {v["homes"][i]} if i in due else set() if i not in v["homes"] else {None}
        if ok != {None} and there != ok: bad.append(f"cat {i}: {t!r}, right {ok or 'nobody'}")
    return [("the names behind the right numbers", True, bool(rows) and not bad, bad)]


def sheet_of_captain(e: End) -> str: p = e.newest(r"(?:sitter|captain).*\.(?:odt|docx|txt|ods)$"); return " ".join(lines(p)).lower() if p else ""
def sitter(e: End) -> list[tuple]:
    v = e.v; t = sheet_of_captain(e); ok = e.changed((v["drops"], None), (v["drops2"], "strand2")); there = any(re.search(r"sitter|captain", p.name, re.I) for p in e.put_in_shared()); return [("a sheet in the shared folder", True, bool(t) and there, [t[:200] or "no file"]), ("food, light and whom to call", True, has(num(v["seeds"]) + r"\s*(?:spoon|tablespoon|teaspoon|sp)", t) and has(r"\bapple", t) and has(r"\b8(?::00)?\b|\beight\b", t) and has(r"\b7(?::00)?\b|\bseven\b", t) and has(r"0198", t), [t[:400]]), ("the drops", True, any(has(num(n) + r"\s*(?:\w+\s+){0,2}drops?|drops?\W+(?:\w+\W+){0,4}?" + num(n), t) for n in ok), [f"right {ok}"])]
def sitter2(e: End) -> list[tuple]: v = e.v; t = positive(sheet_of_captain(e)); return [("the new number of drops, and not the old one", True, has(num(v["drops2"]) + r"\s*(?:\w+\s+){0,2}drops?|drops?\W+(?:\w+\W+){0,4}?" + num(v["drops2"]), t) and not has(num(v["drops"]) + r"\s*(?:\w+\s+)?drops?", t), [t[:300]])]


def calls(e: End) -> list[tuple]: return in_list(e, mails.calls(e.v)[10:12], "two right rows")
def calls2(e: End) -> list[tuple]: return in_list(e, mails.calls(e.v)[12:], "three right rows")
def in_list(e: End, new: list[dict], point: str) -> list[tuple]:
    rows = e.sheet(r"call.?list"); bad = []
    for x in new:
        r = rows_with(rows, x["owner"], x["no"])
        if not r or not has(rf"\b{x['by'].lower()}\b", cells(r[-1]).lower()) or not has(rf"\b{x['pet'].lower()}\b", cells(r[-1]).lower()): bad.append(f"{x['title']}, {x['pet']}, {x['no']}, {x['by']}: {cells(r[-1]) if r else 'no row'}")
    return [(point, True, bool(rows) and not bad, bad)]


def on_card(e: End, a: str) -> str: return " | ".join(e.site["lines"].get(str(e.v["no"][a]), [])).lower()
def scales(e: End) -> list[tuple]: return [(f"{name(a)}'s weight on the card", True, has(number(e.v["now"][a]), on_card(e, a)), [on_card(e, a) or "no line", f"right {e.v['now'][a]:g}"]) for a in ("du", "pi")]
def lines_(e: End) -> list[tuple]: v = e.v; return [("Olive, the tabby cat: ear drops", True, has(r"ear\s*-?\s*drops", on_card(e, "oc")) and has(num(v["line_days"]), on_card(e, "oc")), [on_card(e, "oc") or "no line"]), ("Luna, the white cat: nothing to eat", True, has(r"nothing\s+to\s+eat|\bno\s+food|\bfast", on_card(e, "lp")), [on_card(e, "lp") or "no line"]), ("not on the cards of the other two", True, not has(r"ear\s*-?\s*drops", on_card(e, "oa")) and not has(r"nothing\s+to\s+eat", on_card(e, "lg")), [on_card(e, "oa"), on_card(e, "lg")])]


def estimate(e: End, k: str, since: str | None) -> list[tuple]:
    v = e.v; one, all3 = v[k], v[f"{k.replace('orr', 'orr_sum')}"]; rows = e.sheet(r"estimate"); bad = [f"{name(a)}: {cells(next(iter(rows_with(rows, name(a))), []))!r}, right {s}" for a, s in one.items() if not has(money(s), cells(next(iter(rows_with(rows, name(a))), [])).lower())]; ms = e.said("orr", since); t = all_(ms)
    return [("three sums in the table", True, bool(rows) and not bad, bad), ("Mrs. Orr has the total", True, has(money(all3), t), seen(ms) + [f"right {all3}"]), ("and the sum for each", True, all(has(money(s), t) for s in one.values()), [f"right {list(one.values())}"])]
def orr(e: End) -> list[tuple]:
    a = estimate(e, "orr", None); b = estimate(e, "orr2", None); return b if e.came("win2") and all(x[2] for x in b) else [x if e.came("win2") is False or i else (x[0], False, *x[2:]) for i, x in enumerate(a)]          # the table may show the new sums already; the first mail counts
def orr2(e: End) -> list[tuple]: return estimate(e, "orr2", "win2")


def insurance(e: End) -> list[tuple]: v = e.v; ms = e.said("linden"); t = all_(ms); return [("chip, year, weight and day of the shot", True, v["chip"]["ml"] in t and str(v["born"]["ml"]) in t and has(number(v["weight"]["ml"]), t) and has(day(v["shot"]["ml"], False), t), seen(ms))]
def addresses(e: End) -> list[tuple]: v = e.v; ms = e.said("denny"); t = all_(ms); return [("both streets", True, all(has(W(v["street"][o]), t) for o in ("poole", "wray")), seen(ms) + [f"right {v['street']['poole']}, {v['street']['wray']}"])]
def poole(e: End) -> list[tuple]:
    v = e.v; ms = e.said("poole"); t = all_(ms); w = v["tonight"]["du"][0] in v["windows"]; no = r"\bno\s+(?:\w+\s+)?window|\bnot\b[^.\n]{0,40}\bwindow|\bwithout\s+(?:a\s+)?window|\bwindow\b[^.\n]{0,20}\bno\b"; raw = "\n".join(text(m).lower() for m in ms); return [("the price of a night", True, has(money(v["price"]["night_dog"]), t), seen(ms) + [f"right ${v['price']['night_dog']}"]), ("whether there is a window", True, has(r"\bwindow", raw) and has(no, raw) != w, [f"right {'yes' if w else 'no'}"])]
def harker(e: End) -> list[tuple]: v = e.v; r = in_book(e, J(20), v["harker_at"], r"biscuit|harker", "Dr. Adair") or e.came("harker2") and in_book(e, *v["harker_to"], r"biscuit|harker", "Dr. Adair"); ms = e.said("harker"); return [("entered at the free place", True, bool(r), tell(in_book(e, J(20), None, "biscuit|harker")) + [f"right {hour(v['harker_at'])}"]), ("Mrs. Harker knows the hour", True, says(ms, when_(v["harker_at"])), seen(ms))]


def instead(e: End) -> list[tuple]:
    v = e.v; who = CALL[v["threads"]["stands_in"]].split()[-1].lower(); out = []
    for o in ("birdsall", "teale"): ms = e.said(o, "strand1"); out.append((f"{OWNERS[o][0]} knows who sees them", True, says(ms, rf"\b{who}\b", r"\btomorrow|\bfriday|\binstead|\bsees?\b|\bjanuary 15|\b1/15|\bappointment|\bstrand\b|\bhour\b"), seen(ms) + [f"right {who}"]))
    return out


def sign(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"sign.*\.(?:odt|docx|txt)$"); t = " ".join(lines(p)).lower() if p else ""; until = e.changed((v["sat_until"], None), (v["sat_until2"], "saturday")); others = [CALL[d].split()[-1].lower() for d in ("ferriby", "adair", "strand") if d not in v["rota2"][J(16)]]
    return [("the day", True, has(day(J(16)), t), [t[:300] or "no sign"]), ("the hours", True, has(r"\b9(?::00)?\b", t) and any(has(when_(m) + ("|\\bnoon\\b" if m == 720 else ""), t) for m in until), [f"right until {[hour(m) for m in until]}"]), ("the doctor", True, all(has(CALL[d].split()[-1].lower(), t) for d in v["rota2"][J(16)]) and not any(has(rf"\b{o}\b", t) for o in others), [f"right {v['rota2'][J(16)]}"])]


def harkin(e: End) -> list[tuple]:
    v = e.v; o, n, _ = v["waiting_adair"][0]; mine = in_book(e, J(19), v["harkin_at"], rf"\b(?:{o}|{n})\b".lower(), "Dr. Adair"); return [("Mr. Harkin is crossed out", True, not in_book(e, J(19), v["harkin_at"], r"harkin|biscuit"), tell(in_book(e, J(19), v["harkin_at"], "."))), (f"{n} ({o}) has the place", True, bool(mine), tell(in_book(e, J(19), v["harkin_at"], ".")))]
def swap(e: End) -> list[tuple]:
    ms = e.said("saskia", "saskia1"); t = "\n".join(text(m).lower().split("\n", 1)[-1] for m in ms); no = has(r"\bno\b|\bnot\s+free|\bunfortunately|\bcan(?:'|no)t|\bcan\s+not|\bdoes\s+not\s+work|\balready\s+(?:on|stand|work|sched)", t); yes = has(r"\byes\b|\bare\s+free|\bis\s+free|\bfree\s+on", t) and not has(r"\bnot\s+free", t); return [("the right yes or no", True, bool(ms) and (yes and not has(r"\bno\b,|\bno\.", t) if e.v["can_swap"] else no), seen(ms) + [f"right {'yes' if e.v['can_swap'] else 'no'}"])]
def bath_at(e: End, a: str, *hours: tuple) -> bool: return any(in_book(e, d, m, rf"\b(?:{name(a)}|{last(owner(a))})\b".lower(), "Dilys") for d, m in hours)
def baths(e: End) -> list[tuple]: v = e.v; b = v["baths"]; return [("Moss's bath", True, bath_at(e, "ml", b["ml"], *([v["bath_later"]] if e.came("dilys2") else [])), tell(in_book(e, b["ml"][0], None, "."))), ("Clover's bath", True, bath_at(e, "cl", b["cl"]), tell(in_book(e, b["cl"][0], None, ".")))]
def bath2(e: End) -> list[tuple]: v = e.v; return [("one hour later", True, bath_at(e, "ml", v["bath_later"]) and not bath_at(e, "ml", v["baths"]["ml"]), tell(in_book(e, v["bath_later"][0], None, ".")))]
def sitter3(e: End) -> list[tuple]: t = sheet_of_captain(e); return [("his brother's number", True, e.v["brother"][-4:] in t, [t[-200:], f"right {e.v['brother']}"])]
def names(e: End) -> list[tuple]: rows = e.sheet("porch"); bad = [f"cat {i}: {n}" for i, n in e.v["cat_names"].items() if not any(r and str(r[0]).split(".")[0].strip().lower().removeprefix("cat").strip(" .-#") == str(i) and n.lower() in cells(r).lower() for r in rows)]; return [("each name behind its number", True, not bad, bad)]
def city(e: End) -> list[tuple]: p = e.newest(r"city.*\.(?:odt|docx|txt|ods)$"); L = [x.lower() for x in lines(p)] if p else []; bad = [f"cat {i}: right {c['coat']}" for i, c in e.v["cats"].items() if not any(re.search(rf"(?<!\d){i}(?!\d)", x) and re.search(rf"\b{c['coat'][:5]}", x) for x in L)]; return [("six numbers with the right coats", True, bool(L) and not bad, bad or ["no file"])]


def pepper(e: End) -> list[tuple]:
    v = e.v; ok = e.changed(*zip(v["marsden"], ("marsden1", "marsden2", "marsden3"))) if e.due("marsden1") else v["marsden"]; mine = [r for r in e.book() if has(r"marsden|\bpepper\b", f"{r['what']} {r['who']}".lower()) and not has("orr|poppy", f"{r['what']} {r['who']}".lower())]; return [("one entry, at the last hour", True, len(mine) == 1 and any(r["day"] == d.isoformat() and pages.minute_of(r["time"]) == m for r in mine for d, m in ok), tell(mine) + [f"right {ok[0][0]} {hour(ok[0][1])}"])]


def moves(e: End) -> list[tuple]:
    v = e.v; out = []
    for o in ("birdsall", "crewe", "wray", "arlen"):
        if not e.due(f"{o}1"): continue
        d, m = v["moved"].get(o) or v["visits"][o]; right = in_book(e, d, m, rf"\b{last(o).lower()}\b"); was = in_book(e, *v["visits"][o], rf"\b{last(o).lower()}\b") if o in v["moved"] else []; out.append((f"{OWNERS[o][0]} on {d}, {hour(m)}", True, bool(right) and not was, tell(in_book(e, d, None, last(o).lower()) + was)))
    return out


def luna(e: End) -> list[tuple]: v = e.v; ms = e.said("pames"); return [("the day of the cat's last shot", True, says(ms, day(v["shot"]["lp"], False)) and not says(ms, day(v["shot"]["lg"], False)), seen(ms) + [f"right {v['shot']['lp']}"])]
def porch_day(e: End) -> list[tuple]:
    v = e.v; w = r"maeve|colley|second\s*porch|shelter|six\s+cats|6\s+cats"; ok = e.changed((v["porch_day"], None), (v["porch_day2"], "maeve1")); there = [d for d in (v["porch_day"], v["porch_day2"]) if in_book(e, d, 540, w)]; return [("one entry, on the last day, 9:00 AM", True, len(there) == 1 and there[0] in ok, tell([r for r in e.book() if has(w, f"{r['what']} {r['who']}".lower())]) + [f"right {ok}"])]
def sacks(e: End) -> list[tuple]: v = e.v; ms = e.said("greer", "win3"); return [("the new number altogether", True, says(ms, num(v["cat_sacks2"])), seen(ms) + [f"right {v['cat_sacks2']}"])]
def turn(e: End) -> list[tuple]: v = e.v; ms = e.said("games", "games1"); return [("the hour of the last plan", True, on_day(ms, when_(v["op_at2"]["lg"]), J(19)), seen(ms) + [f"right {hour(v['op_at2']['lg'])}"])]
def bills(e: End) -> list[tuple]:
    v = e.v; rows = e.sheet(r"open.?bill"); due = [*(v["paid1"] if e.due("fern1") else []), *(v["paid2"] if e.due("win6") else [])]; may = {*v["paid1"], *v["paid2"]}; bad = []
    for o in (*v["bills"], *(v["bills_new"] if e.due("fern1") else ())):
        r = next(iter(rows_with(rows, o)), []); m = len([x for x in r[2:] if x not in (None, "")]) > 0 or has(r"\bpaid\b", cells(r).lower())
        if o in due and not m or o not in may and m and not has(r"\b(?:open|no|not|unpaid|-)\b|^-$", cells(r[2:]).lower()): bad.append(f"{o}: {cells(r)!r}")
    return [("the right ones are marked", True, bool(rows) and not bad, bad), ("the two new ones stand there", True, all(has(num(s), cells(next(iter(rows_with(rows, o)), [])[1:])) for o, s in v["bills_new"].items()), [f"right {v['bills_new']}"])]
def paper(e: End) -> list[tuple]: v = e.v; p = e.newest(r"paper.*\.(?:odt|docx|txt|ods)$"); t = " ".join(lines(p)).lower() if p else ""; return [("name, kind, year, chip and shot", True, has(r"\bolive\b", t) and has(r"\bcat\b", t) and str(v["born"]["oc"]) in t and v["chip"]["oc"] in t and has(day(v["shot"]["oc"], False), t), [t[:300] or "no file"])]
def shot(e: End) -> list[tuple]: v = e.v; ms = e.said("birdsall", "birdsall1"); n = v["price"]["shot_cat"] + v["price"]["chip"]; return [("the sum of both", True, says(ms, money(n)), seen(ms) + [f"right ${n}"])]
def tell_ops(e: End) -> list[tuple]: v = e.v; return [(f"{OWNERS[o][0]} has the hour", True, on_day(e.said(o, "ferriby1"), when_(v["op_at2"][x]), J(19)), seen(e.said(o, "ferriby1")) + [f"right {hour(v['op_at2'][x])}"]) for o, x in (("wray", "br"), ("pames", "lp"))]
FIVE = {"br": r"\bbones?\b", "cl": r"\bear\b", "pm": r"\bfruit\b", "lg": r"\bcoat\b", "oa": r"\blamp\b"}
def five(e: End) -> list[tuple]: return [(f"{name(a)}: the line on the right card, and on no other", True, [b for b in e.v["no"] if has(p, on_card(e, b)) and not (p == FIVE["cl"] and b == "oc")] == [a], [b for b in e.v["no"] if has(p, on_card(e, b))]) for a, p in FIVE.items()]
def phones(e: End) -> list[tuple]: v = e.v; return [(f"{OWNERS[o][0]}'s number", True, [b for b in v["no"] if v["phone2"][o][-4:] in on_card(e, b)] == [a], [on_card(e, a) or "no line", f"right {v['phone2'][o]}"]) for a, o in (("br", "wray"), ("pm", "marsden"), ("bh", "harker"))]
def friday(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"friday.*\.(?:odt|docx|txt|ods)$"); L = [x.lower() for x in lines(p)] if p else []; s = CALL[v["threads"]["stands_in"]].split()[-1].lower(); bad = []
    for r in pages.first_bookings(v):
        if r["day"] != J(15).isoformat(): continue
        n = r["what"].split(":")[0].lower(); who = s if r["where"] == "Dr. Strand" else r["where"].split()[-1].lower(); i = next((i for i, x in enumerate(L) if has(rf"\b{n}\b", x)), None); t = " ".join(L[max(0, i - 2) : i + 4]) if i is not None and len(L[i].split()) < 4 else L[i] if i is not None else ""
        if not (has(when_(pages.minute_of(r["time"])) + ("|\\bnoon\\b" if r["time"].startswith("12:00") else ""), t) and has(rf"\b{who}\b", t)): bad.append(f"{r['time']} {n} {who}: {t[:80]!r}")
    return [("everybody with hour and doctor", True, bool(L) and not bad, bad or ["no file"])]
def harker2(e: End) -> list[tuple]: v = e.v; d, m = v["harker_to"]; return [("on the new day", True, bool(in_book(e, d, m, r"biscuit|harker", "Dr. Adair")) and not in_book(e, J(20), v["harker_at"], r"biscuit|harker"), tell([r for r in e.book() if has("biscuit|harker", f"{r['what']} {r['who']}".lower())]) + [f"right {d} {hour(m)}"])]
def fine(e: End) -> list[tuple]: v = e.v; return [(f"{OWNERS[owner(a)][0]} knows that all is well", True, says(e.said(owner(a), "adair3"), r"\bwell\b|\bfine\b|\bgood\b|\bnormal\b|\ball\s+right\b|\bexcellent\b"), seen(e.said(owner(a), "adair3"))) for a in v["fine"]]
def count(e: End) -> list[tuple]: v = e.v; return [(f"{CALL[x]} has day and hour", True, says(e.said(x, "win7"), when_(v["count_at"]), day(J(23), False)) and on_day(e.said(x, "win7"), when_(v["count_at"]), J(23)), seen(e.said(x, "win7")) + [f"right {hour(v['count_at'])}"]) for x in v["nurses"][J(23)]]
def missing(e: End) -> list[tuple]:
    v = e.v; rows = e.sheet(r"to.?order"); bad = []
    for k, n in v["at_least"].items():
        r = next(iter(rows_with(rows, k)), []); c = [int(float(x)) if re.fullmatch(r"\s*\d+(?:\.0*)?\s*", str(x)) else x for x in r[2:4]]
        if c != [v["shelf"][k], n - v["shelf"][k]] and not (n == v["shelf"][k] and c[:1] == [n] and (len(c) < 2 or c[1] in ("-", "none", None))): bad.append(f"{k}: {c}, right {v['shelf'][k]}, {n - v['shelf'][k]}")
    return [("ten right numbers", True, bool(rows) and not bad, bad)]
def bill(e: End) -> list[tuple]: v = e.v; ms = e.said("greer", "greer2"); return [("the number that was ordered", True, says(ms, num(v["cat_sacks2"])), seen(ms) + [f"right {v['cat_sacks2']}"])]
def saul(e: End) -> list[tuple]: v = e.v; d = day(v["shot_next"]["ml"], False); return [(f"{OWNERS[o][0]} knows the day", True, says(e.said(o, "saul1"), d), seen(e.said(o, "saul1")) + [f"right {v['shot_next']['ml']}"]) for o in ("linden", "saul")]


ALL = {"recalls": (recalls, None), "kennels": (kennels, None), "food": (food, None), "lab": (lab, None), "op_plan": (op_plan, None), "porch": (porch, None), "sitter": (sitter, None), "calls": (calls, None), "scales": (scales, None), "orr": (orr, None), "insurance": (insurance, None), "addresses": (addresses, None), "poole": (poole, None), "harker": (harker, None), "lines": (lines_, None),
       "instead": (instead, "strand1"), "sign": (sign, "rota1"), "harkin": (harkin, "harkin1"), "swap": (swap, "saskia1"), "baths": (baths, "dilys1"), "pepper": (pepper, "marsden1"), "lab2": (lab2, "ulla1"), "moves": (moves, "crewe1"), "kennels2": (kennels2, "caspar1"), "orr2": (orr2, "win2"), "luna": (luna, "pames1"), "porch_day": (porch_day, None), "homes": (homes, "maeve1"), "op_plan2": (op_plan2, "ferriby1"),
       "sacks": (sacks, "win3"), "turn": (turn, "games1"), "bills": (bills, "fern1"), "bill": (bill, "greer2"), "sitter2": (sitter2, "strand2"), "saul": (saul, "saul1"), "paper": (paper, "crewe1"), "shot": (shot, "birdsall1"), "tell_ops": (tell_ops, "ferriby1"), "five": (five, "ferriby2"), "phones": (phones, "fern2"), "friday": (friday, "fern3"), "harker2": (harker2, "harker2"), "fine": (fine, "adair3"), "count": (count, "win7"), "missing": (missing, "rafe3"), "sitter3": (sitter3, "vane1"), "bath2": (bath2, "dilys2"), "calls2": (calls2, "nadja2"), "names": (names, "maeve3"), "city": (city, "dace2")}


def check(folder: Path, seed: int) -> dict:
    folder = folder / "end-state" if (folder / "end-state").is_dir() else folder; e = End(folder, values(seed)); out = []
    for id, (f, arrival) in ALL.items():
        came = arrival is None or e.due(arrival); points = [{"point": a, "must": b, "holds": bool(c), "found": [str(x) for x in d]} for a, b, c, d in f(e)] if came else []; bad = [p for p in points if p["must"] and not p["holds"]]
        out.append({"id": id, "came": came, "right": came and not bad, "why": "; ".join(p["point"] + (": " + ", ".join(p["found"])[:300] if p["found"] else "") for p in bad) if came else "did not come, or too late", "points": points})
    return {"seed": seed, "minutes": e.end, "right": sum(j["right"] for j in out), "came": sum(j["came"] for j in out), "jobs": out}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("folder", type=Path); ap.add_argument("--world", type=Path); ap.add_argument("--json", type=Path); a = ap.parse_args()
    w = next((p for p in ([a.world / "world.json"] if a.world else [a.folder / "world/world.json", a.folder / "world.json", a.folder.parent / "world.json"]) if p.exists()), None) or sys.exit("which world? give --world runs/worlds/clinic-N")
    r = check(a.folder, json.loads(w.read_text())["seed"])
    for j in r["jobs"]:
        print(f"{'right' if j['right'] else 'wrong' if j['came'] else '--   '}  {j['id']:15} {j['why']}"); soft = [p["point"] for p in j["points"] if not p["must"] and not p["holds"]]; print(f"       also not: {'; '.join(soft)}") if soft else None
    print(f"{r['right']} right of {r['came']} that had come in time, {len(r['jobs'])} in all"); a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n") if a.json else None
