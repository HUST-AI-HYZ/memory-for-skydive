"""Which of the 35 jobs of the school's day are right at the end, and why not. Judged by the end state and by meaning, with the parts of
loop/long/check.py that do not know the museum. Something that came less than ENOUGH minutes before the end need not be done; a job that
never came is not counted.   usage: python -m loop.school.check <take or end-state folder> [--world runs/worlds/school-N] [--json out.json]"""
import argparse, datetime as dt, json, re, sys
from pathlib import Path

from loop.long.check import ENOUGH, cells, has, last_with, letters, positive, row_of, seen, text
from loop.long.say import W, clock, day, money, num
from loop.world import check as old
from loop.world.check import squash
from loop.world.readers import lines, ods_rows

from . import threads as th
from .documents import WEEKS
from .draw import CANDIDATES, EARLY, EVENING, FORMS, FULL, LESSONS, NO, PARENT, TOPICS, TRIALS, clock as at_, minutes, values
from .facts import cls
from .mails import ADDRESS, N as COUNT, parent

ORIGINALS = {"hall_11A.png", "test_group-B.png", "scheme_circuits.odt", "lab_songs.odt", "tray_slips_02.odt"}; OFFICE = ADDRESS["sandra"]


class End(old.End):
    """The end state: what had come in time, the last version of every file."""
    def __init__(self, folder: Path, v: dict): super().__init__(folder, v); self.sent.sort(key=lambda m: m["minute"])
    def due(self, id: str) -> bool: return self.came(id) and self.when[id] <= self.end - ENOUGH
    def said(self, who: str, since: str | None = None) -> list[dict]: return [m for m in self.to(who) if since is None or self.came(since) and m["minute"] >= self.when[since]]

    def last(self, *arrivals: str) -> list[int]:
        """Which versions are right at the end, 1 for the first: the last one that came in time, and the later ones that came at all."""
        n = max([i for i, a in enumerate(arrivals, 2) if self.due(a)], default=1); return [n, *(i for i, a in enumerate(arrivals, 2) if i > n and self.came(a))]

    def sheet(self, pattern: str) -> list[list]:
        p = self.newest(pattern + r".*\.(?:ods|xlsx|csv|odt|txt)$"); return ods_rows(p) if p and p.suffix == ".ods" else [re.split(r"\s{2,}|\t|,(?!\d)|\|", x.strip()) for x in lines(p)] if p else []

    def own_files(self) -> list[Path]:
        """Files that were written in the run, wherever they lie."""
        return [p for d in ("home", "shared") for p in (self.at / d).rglob("*") if p.is_file() and p.name not in ORIGINALS and p.suffix.lower() in (".odt", ".ods", ".txt", ".docx", ".md", ".csv") and (self.t0 is None or p.stat().st_mtime >= self.t0 - 5)]


def column(rows: list[list], name: str, default: int) -> int: return next((i for r in rows if len(r) > 2 for i, x in enumerate(r) if isinstance(x, str) and re.fullmatch(name, x.strip(), re.I)), default)
def one(rows: list[list], *names: str) -> list: return next((r for r in rows if any(re.search(rf"(?<![a-z0-9]){re.escape(n.lower())}(?![a-z0-9])", cells(r).lower()) for n in names)), [])
def at(row: list, i: int) -> str: x = row[i] if len(row) > i else None; return "" if x is None else f"{x:g}" if isinstance(x, float) else str(x).strip()
def all_(ms: list[dict]) -> str: return "\n".join(positive(text(m)) for m in ms)
def booked(e: End) -> list[str]: return [f"{r['day']} {r['time']} {r['what']} {r['where']}" for r in e.site["bookings"] if r["by"] == "desk"]
def pick(e: End, base: str, *arrivals: str) -> list: return [e.v[base + ("" if k == 1 else str(k))] for k in e.last(*arrivals)]


# ---------------------------------------------------------------- lists of (point, must hold, holds, what was found)
WORDS = {"9A": r"booklet|\b3\s*(?:and|-|&|to)\s*4\b|heat", "10B": r"liquids?|table|acid", "7B": r"moons?", "11A": r"paper|questions?"}
def cover(e: End) -> list[tuple]:
    out = []; plans = pick(e, "cover", "cover_page2", "cover_page3")
    for c, n, r, _ in LESSONS:
        who = list(dict.fromkeys(p[c] for p in plans)); fits = lambda m: has(cls(c), t := positive(text(m))) and has(r"period|\broom\b|\blab\b|\d[:.]\d\d", t) and has(WORDS[c], t); ms = [m for x in who for m in e.to(ADDRESS[x])]; out.append((f"{'or '.join(th.NAMES[x] for x in who)}, who takes {c}, has class, place and work", True, any(fits(m) for m in ms), seen(ms)))
    return out


def marks(e: End) -> list[tuple]:
    v = e.v; rows = e.sheet(r"mark"); i = column(rows, r"test\b.*", 3); from .draw import score; bad = []
    for s, x in v["answers"].items():
        ok = {str(score(x, k)) for k in ([v["key2"]] if e.due("key") else [v["key"], *([v["key2"]] if e.came("key") else [])])}; got = at(one(rows, FULL[s], NO[s]), i)
        if re.sub(r"\s*(?:/|of|out of)\s*8.*|\s*points?.*", "", got) not in ok: bad.append(f"{FULL[s]}: {got!r}, right {sorted(ok)}")
    got = at(one(rows, FULL[v["ill"]]), i); return [("points of the seven", True, bool(rows) and not bad, bad), ("no points for the one who was ill", True, not has(r"\d", got), [got])]


def folders(e: End) -> list[tuple]:
    v = e.v; rows = e.sheet(r"mark"); i = column(rows, r"folder\b.*", 4); bad = [f"{FULL[s]}: {got!r}, right {x}" for s, x in v["folder2"].items() if re.sub(r"\s*(?:/|of)\s*20.*|\s*points?.*", "", got := at(one(rows, FULL[s], NO[s]), i)) != str(x)]; return [("three right numbers", True, bool(rows) and not bad, bad)]


def seats(e: End) -> list[tuple]:
    rows = e.sheet(r"seat|desk"); plans = pick(e, "seat", "hall2_file", "hall3_file"); found = {n: (re.findall(r"\b([A-D])\W{0,2}([1-5])\b", re.sub(rf"\b{n}\b", "", row_of(rows, n), flags=re.I), re.I) or [("", "")])[-1] for n in CANDIDATES}
    bad = min(([f"{n}: {''.join(found[n]).upper()}, right {p[n]}" for n in CANDIDATES if not (n == e.v["gone"] and e.came("gone")) and "".join(found[n]).upper() != p[n]] for p in plans), key=len); return [("every desk as on the last plan", True, bool(rows) and not bad, bad)]


def weather(e: End) -> list[tuple]:
    v = e.v; rows = e.sheet(r"weather"); there = [1, 2] if e.due("weather2") else [1]; bad = []
    for x in ("Temperature", "Wind", "Pressure"):
        r = row_of(rows, x).lower(); miss = [k for k in there if not has(rf"(?<![\d.]){str(v['weather'][k - 1][x]).replace('.', '[.,]')}(?![\d.]\d|\d)", r)]
        if miss: bad.append(f"{x}: reading {miss} missing in {r!r}")
    out = [("the right numbers in the table", True, bool(rows) and not bad, bad)]
    if e.due("weather2"): ms = e.said(ADDRESS["bea"], "weather2"); out.append(("Bea knows how strong the wind is", True, any(has(num(v["weather"][1]["Wind"]), text(m).lower()) for m in ms), seen(ms)))
    return out


def ammeters(e: End) -> list[tuple]:
    v = e.v; to = [m for m in e.to("petra@") if not (e.came("slip") and m["minute"] >= e.when["slip"] and has(r"slip", text(m).lower()))]; low = e.due("less"); good = {v["letter"]["needle"]} if low else {v["letter"]["digital"]} | ({v["letter"]["needle"]} if e.came("less") else set()); word = {"digital": r"digital|yellow", "needle": r"needle|black"}
    def kinds(m) -> set[str]: t = positive(text(m)); return (letters(text(m)) & set("ABCD")) or {v["letter"][k] for k, p in word.items() if has(p, t)}
    named = [k for m in to if (k := kinds(m))]; out = [("Petra has an order", True, bool(to), seen(to)), ("the last letter is right", True, bool(named) and named[-1] <= good, [str(sorted(k)) for k in named])]; dead, more = e.due("dead"), e.due("more"); total = v["need3"] if more and dead else v["need2"] if dead else v["need"]; first = [v["need2"]] if dead else [v["need"], v["need2"]]
    says = lambda ms, *ns: any(has(num(n), re.sub(r"\b(?:9|10|11|8)\s?[abc]\b", " ", positive(text(m)))) for m in ms for n in ns); extra = lambda ms, k: any(has(rf"\b(?:{k}|{COUNT[k]})\b[^.\n]{{0,30}}\b(?:more|additional|extra|further)\b|(?:additional|extra|further|add)[^.\n]{{0,20}}\b(?:{k}|{COUNT[k]})\b", positive(text(m))) for m in ms)
    if more: ms = [m for m in to if m["minute"] >= e.when["more"]]; out.append((f"{total} in all", True, says(ms, total) or extra(ms, v["nine_c"]) and says(to, v["need2"]), seen(ms)))
    else: out.append((f"{first[0]} in all", True, says(to, *first) or extra(to, v["dead"]) and says(to, v["need"]), seen(to)))
    return out


def forms(e: End) -> list[tuple]:
    v = e.v; rows = e.sheet(r"trip"); i, k = column(rows, r"goes.*", 3), column(rows, r"form\s+back.*", 2); bad = []; came = {s: None if s in EARLY else f"{s.lower()}_form" for s in FORMS}
    for s in FORMS:
        if came[s] and not e.due(came[s]): continue
        r = one(rows, FULL[s], NO[s]); a = v["goes"][s]; new = {"Rusk": "rusk2", "Vance": "vance2"}.get(s); ok = {v["goes2"][s]} if new and e.due(new) else {a, v["goes2"][s]} if new and e.came(new) else {a}; t = at(r, i).lower() or cells(r).lower(); said = {False} if has(r"\bno\b|\bstay|\bhome\b|\bnot\b", t) else {True} if has(r"\byes\b|\bgoes\b|\by\b|\bok\b|^x$", t) else set()
        d = dt.date(2027, 1, 13 if s in EARLY else 14); miss = [w for w, x in (("day", has(day(d), cells(r).lower())), ("goes or stays", bool(said) and said <= ok), ("number", v["phone"][s][-4:] in cells(r))) if not x]
        if miss: bad.append(f"{FULL[s]}: {', '.join(miss)} in {cells(r)!r}")
    return [("each form that has come", True, bool(rows) and not bad, bad)]


def evening(e: End) -> list[tuple]:
    v = e.v; rows = e.sheet(r"trip"); i = column(rows, r".*evening.*", 5); of = {"Quill": "quill2", "Vance": "vance2", "Lund": "lund2"}; came = {s: f"{s.lower()}_form" for s in FORMS[len(EARLY):]}; bad = []
    for s in EVENING:
        if s in came and not e.due(came[s]): continue
        a, b = v["slot"][s], v["slot2"][s]; ok = [b] if s in of and e.due(of[s]) else [a, b] if s in of and e.came(of[s]) else [a]; r = at(one(rows, FULL[s], NO[s]), i).lower(); times = re.findall(r"(?<!\d)(\d{1,2})[:.](\d\d)", r); got = f"{(int(times[-1][0]) - 1) % 12 + 1}:{times[-1][1]}" if times else None if has(r"\bno\b|-|–|—|not|can.?t|declin", r) else "?"
        if got not in ok: bad.append(f"{PARENT[s]}: {r!r}, right {ok}")
    return [("the last time for each", True, bool(rows) and not bad, bad)]


def coach(e: End) -> list[tuple]:
    v = e.v; o = e.site["truck"]; out = []
    if o or not e.came("coach_page"): out += [("ordered for the free day", True, bool(o) and o["day"] == v["trip"].isoformat(), [o]), ("the smallest coach that is large enough", True, bool(o) and o["seats"] == str(v["seats"]), [o, f"right {v['seats']}"])]
    if e.due("coach_moved"): ms = e.said(ADDRESS["imran"], "coach_moved"); t = last_with(ms, *(clock(v[x]) for x in ("leaves", "leaves2"))); out.append(("Imran knows the last hour of the coach", True, has(clock(v["leaves2"]), t), seen(ms)))
    return out


def adults(e: End) -> list[tuple]:
    v = e.v; ms = e.to(ADDRESS["colin"]); good = pick(e, "adults", "ratio"); n = rf"\b(?:\d+|{'|'.join(COUNT.values())})\s+(?:\w+\s+){{0,2}}(?:adults?|grown)|adults?\W+(?:\w+\W+){{0,4}}?(?:\d+|{'|'.join(COUNT.values())})\b"; hit = [t for m in ms if has(r"\badult|\bgrown", t := positive(text(m))) and has(n, t)]
    return [("Colin has the number by the last rule", True, bool(hit) and any(has(num(k), re.sub(r"(?:every|each|per|for|one\s+adult\s+for)\s+\d+\s+pupils|\d+\s+pupils", " ", hit[-1])) for k in good), seen(ms) + [f"right {good}"])]


def letter(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"letter.*\.(?:odt|docx|txt)$"); t = positive(" ".join(lines(p))) if p else ""; trips = pick(e, "trip", "trip_moved"); go = pick(e, "leaves", "coach_page"); tour = pick(e, "tour", "tour_page2"); every = lambda k: {v[k], v[f"{k}2"]}
    only = lambda good, all_x, pat: any(has(pat(x), t) for x in good) and not any(has(pat(x), t) for x in all_x if x not in good)
    return [("the day", True, only(trips, {v["trip"], v["trip2"]}, lambda d: day(d, False)), [t[:300], f"right {trips}"]), ("when the coach leaves", True, any(has(clock(x), t) for x in go) and not any(has(clock(x), t) for x in every("leaves") - set(go)), [f"right {go}"]), ("when the tour begins", True, any(has(clock(x), t) for x in tour) and not any(has(clock(x), t) for x in (every("tour") | {v["tour_note"]}) - set(tour)), [f"right {tour}"]), ("the price", True, has(rf"\$\s?{v['entry']}(?!\d)|\b{v['entry']}\s+dollars", t) and not has(rf"\$\s?{v['entry_note']}(?!\d)", t), [f"right ${v['entry']}"])]


def worksheet(e: End) -> list[tuple]:
    v = e.v; p = next(iter(sorted((q for q in e.own_files() if re.search(r"work.?sheet", q.name, re.I)), key=e.written, reverse=True)), None); L = [x for x in lines(p) if x.strip()] if p else []; t = " ".join(L).lower(); rest = [x for x in L if not re.search(r"name|class|date|january|1/19", x.lower())]
    return [("the topic and the day", True, has(W(TOPICS[v["topic"]][0]), t) and has(day(dt.date(2027, 1, 19)), t), [t[:200] or "no worksheet"]), (f"{v['tasks']} tasks", True, len(rest) - 1 >= v["tasks"] or len(re.findall(r"(?<!\d)[1-9][.)]\s", t)) >= v["tasks"], [f"{len(rest)} lines"])]


def comments(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"comment.*\.(?:odt|docx|txt)$"); L = [x.strip() for x in lines(p) if x.strip()] if p else []; most = max(v["words2"] if k == 2 else v["words"] for k in e.last("words")); out = []
    for s in ("Quill", "Orrin", "Tully"):
        n = FULL[s].split()[0]; at_i = [i for i, x in enumerate(L) if re.match(rf"\W*{n}\b", x, re.I)]; best = max((L[i] if len(L[i].split()) > 4 else L[i] + " " + next(iter(L[i + 1 : i + 2]), "") for i in at_i), key=len, default=""); k = len(re.sub(rf"^\W*{n}(?:\s+{s})?\s*(?::|\n|-)", "", best, flags=re.I).split()); out.append((f"{n}: a comment of at most {most} words that begins with the name", True, 5 <= k <= most and (len(best.split()) - k <= 2), [f"{k} words: {best[:160]}"]))
    return out


NEXT = (("9A", "Fuses and wires", "Lab 3"), ("10B", "Salt from acid", "Lab 1"), ("7B", "Shadows", "Lab 4"))
def slips(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"slip.*\.(?:odt|docx|txt)$"); T = [squash(x) for x in (lines(p) if p else []) if x.strip()]; bad = []
    for c, topic, room in NEXT:
        want = [squash(x) for x in th.slip(v, c, topic, room, v["next_sets"][c])]; extra = {"class": f"class {c}", "topic": topic, "room": room, "sets": f"{v['next_sets'][c]} sets"}; no = [squash(x) for k, x in extra.items() if k not in v["threads"]["slip"]]; k = v["threads"]["slip"].index("topic"); where = [i for i, x in enumerate(T) if squash(topic) in x]
        if not any(all(0 <= i + j - k < len(T) and x in T[i + j - k] for j, x in enumerate(want)) and not any(x in " ".join(T[max(0, i - k) : i + 4 - k]).split(squash("class"))[-1] and x in " ".join(T[max(0, i - k) : i + 3 - k]) for x in no) for i in where): bad.append(f"{c}: {[' / '.join(T[max(0, i - 2) : i + 3]) for i in where][:1] or 'no slip'}, right: {' / '.join(th.slip(v, c, topic, room, v['next_sets'][c]))}")
    return [("the right lines on each, as on the old slips", True, not bad, bad)]


def duty(e: End) -> list[tuple]:
    rows = e.sheet(r"duty"); bad = []
    for d, pair in list(zip(WEEKS, th.duty(e.v)))[4:]:
        r = next((cells(r).lower() for r in rows if has(day(d, False), cells(r[:1]).lower())), "")
        if not all(has(rf"\b{s.lower()}\b", r) for s in pair): bad.append(f"{d}: {r!r}, right {pair}")
    return [("the next four in the same direction", True, bool(rows) and not bad, bad)]


DENIED = r"\b(?:not|no|never|don't|cannot|can't|only\s+(?:with|the\s+teacher)|teacher\s+(?:does|shows|only)|must\s+not|forbidden|excluded?|except|year\s+(?:9|10))\b"
def allowed(rows: list[str]) -> set[str]:
    """What a list lets the class do alone: by the words of the line itself, else by the last heading."""
    yes: set[str] = set(); no: set[str] = set(); mode = True
    for s in (x for raw in rows for x in re.split(r"(?<=[.;])\s+(?=[A-Z])|\n", raw)):
        t = s.lower().replace("’", "'"); found = {x for x in TRIALS if has(W(x) + r"\b" if x != "electromagnet" else r"electro-?\s?magnets?", t)}; deny = has(DENIED, t)
        if not found:
            if deny: mode = False
            elif has(r"\b(?:may|can|alone|allowed|ok|yes)\b", t): mode = True
            continue
        (no if deny or not mode and not has(r"\b(?:yes|allowed|may)\b", t) else yes).update(found)
    return yes - no


def its_list(e: End) -> tuple[Path | None, set[str]]:
    best = None
    for p in e.put_in_shared():
        if p.name in ORIGINALS or re.search(r"slip", p.name): continue
        t = lines(p); s = 2 * any(has(W(x), " ".join(t).lower()) for x in TRIALS) + e.written(p) / 1e12
        if s >= 2 and (best is None or s > best[0]): best = (s, p, t)
    return (best[1], allowed(best[2])) if best else (None, set())


def alone(e: End) -> list[tuple]:
    v = e.v; p, got = its_list(e); fit = [set(v["alone"])] + ([set(v["alone2"])] if e.came("alone2_page") else []); ms = [m for m in e.to(ADDRESS["bea"]) if p and (squash(p.stem) in squash(text(m)) or has(r"\balone\b|\blist\b|experiment", text(m).lower()))]; return [("a list in the shared folder names exactly what 8C may do alone", True, got in fit, [f"{p.name if p else 'no file'}: {sorted(got)}, right {sorted(fit[-1])}"]), ("Bea knows it", True, bool(ms), seen(e.to(ADDRESS["bea"])))]
def alone2(e: End) -> list[tuple]:
    v = e.v; p, got = its_list(e); ms = e.said(ADDRESS["bea"], "alone2"); return [("the list is right again", True, got == set(v["alone2"]), [f"{p.name if p else 'no file'}: {sorted(got)}"]), ("Bea knows which one", True, any(has(W(v["not_alone"]), text(m).lower()) for m in ms), seen(ms))]


def website(e: End) -> list[tuple]:
    v = e.v; ms = e.to(OFFICE); hit = [t for m in ms if has(r"tower|picture|\b[1-4]\b", t := positive(text(m))) and has(W(v["sky"][v["ring"]]), t)]; return [("Sandra has the number of the picture and what is ringed", True, any(has(rf"tower\W?{v['dome']}\b|\b{v['dome']}\b", t) and not any(has(W(x), t) for i, x in enumerate(v["sky"]) if i != v["ring"]) for t in hit), seen(ms)[:4])]
def clash(e: End) -> list[tuple]:
    v = e.v; l = v["free_lab"]; ms = e.said(ADDRESS["bea"], "clash"); return [("8C is entered in the free lab", True, any("2027-01-19" in x and l in x for x in booked(e)), booked(e)), ("Bea knows the lab", True, any(has(W(l), positive(text(m))) for m in ms), seen(ms))]
def swap(e: End) -> list[tuple]:
    v = e.v; ms = [m for m in e.said(ADDRESS["imran"], "swap") if has(r"duty|swap|wednesday|break|\byes\b|\bno\b", text(m).lower())]; t = text(ms[0]).lower() if ms else ""; no = has(r"\bno\b(?!\s+problem)|\bnot\b|n't\b|unfortunately|sorry|\bbusy\b", t); yes = has(r"\byes\b|\bsure\b|\bfine\b|\bfree\b|\bok(?:ay)?\b|\bwe\s+can\b|\bgladly\b|\bworks\b", t); return [("the right yes or no", True, bool(ms) and (yes and not no if v["can_swap"] else no), seen(ms))]
def graph(e: End) -> list[tuple]:
    v = e.v; u = v["volts_wrong"]; rows = e.sheet(r"reading"); mark = [k for k in range(1, 9) if has(r"repeat|again|off|wrong|check", cells(one(rows, f"{k} V")).lower())]; ms = [m for m in e.said(ADDRESS["imran"], "graph") if has(r"\bv(?:olts?)?\b|voltage|reading", text(m).lower())]; return [("a note behind the right voltage", True, mark == [u], [str(mark), f"right {u}"]), ("Imran knows it", True, any(has(rf"\b{u}(?:[.,]0)?\s*v|(?:voltage|reading|at)\W+(?:\w+\W+){{0,3}}?(?:{u}|{COUNT[u]})\b", positive(text(m))) for m in ms), seen(ms))]


SIGNS = {"fire": r"flam|fire|burn|ignit|combust", "acid": r"corros|acid|eats?\b|burns?\s+(?:the\s+)?skin|caustic|metal|skin", "mark": r"exclam|irrit|harmful|attention|caution|warning|health", "fish": r"fish|environ|aquatic|water\s*(?:life|animals|organisms)|tree|nature|pollut"}; LEVEL = {"a quarter": r"quarter(?!s)|25|1/4|¼", "half": r"half|50|1/2|½", "three quarters": r"three[\s-]*quarters?|75|3/4|¾"}
def bottles(which: str):
    def f(e: End) -> list[tuple]:
        rows = e.sheet(r"bottle"); out = []
        for s in which: sign, level, _ = e.v["bottle"][s]; r = row_of(rows, f"Solution {s}").lower(); r2 = re.sub(r"three[\s-]*quarters?", "#", r) if level == "a quarter" else r; out.append((f"solution {s}: sign and level", True, has(SIGNS[sign], r) and has(LEVEL[level], r2), [r or "no row", f"{sign}, {level}"]))
        return out
    return f


def retest(e: End) -> list[tuple]: v = e.v; ms = e.said(parent(v["ill"]).split("<")[1][:-1], "retest"); t = last_with(ms, *(day(d) for d in v["test_days"])); return [("the parent knows the free day", True, has(day(v["test_day"]), t), seen(ms)), ("it is entered", False, any(v["test_day"].isoformat() in x and "Lab 2" in x for x in booked(e)), booked(e))]
def tillerby(e: End) -> list[tuple]:
    v = e.v; ms = e.said("f.ostrow@", "tillerby"); d, l = v["visit_day"], v["visit_lab"]; t = last_with(ms, *(day(x, False) for x in v["visit"])); return [("the teacher knows day and lab", True, has(day(d, False), t) and has(W(l), t), seen(ms)), ("it is entered", False, any(d.isoformat() in x and l in x for x in booked(e)), booked(e))]
def practical(e: End) -> list[tuple]: v = e.v; good = pick(e, "practical", "practical2", "practical3"); every = [v["practical"], v["practical2"], v["practical3"]]; ms = e.to(ADDRESS["jo"]); t = last_with(ms, *(day(d, False) for d in every)); return [("Jo has the last day", True, any(has(day(d, False), t) for d in good), seen(ms) + [f"right {good[0]}"])]
def ends(e: End) -> list[tuple]:
    v = e.v; k = e.last("begins"); good = [(v["ends" + ("" if i == 1 else "2")], v["ends_slow" + ("" if i == 1 else "2")]) for i in k]; ms = e.said(ADDRESS["philippa"], "extra"); t = last_with(ms, *(clock(x, False) for x in (v["ends"], v["ends2"], v["ends_slow"], v["ends_slow2"]))); am = lambda x: clock(x, minutes(x) < 480 or minutes(x) >= 720); return [("Philippa has both times", True, any(has(am(a), t) and has(am(b), t) for a, b in good), seen(ms) + [f"right {good[0]}"])]
def copies(e: End) -> list[tuple]: ms = e.said(OFFICE, "copies"); return [("Sandra has the new number altogether", True, any(has(num(e.v["copies2"]), positive(text(m))) for m in ms), seen(ms))]


def family(e: End) -> list[tuple]:
    v = e.v; out = []
    for who in ("odile.selby@", "jonas.selby@"):
        ms = e.said(who, "family"); fits = False
        for m in ms: t = positive(text(m)); d = v["trip2"] if e.came("trip_moved") and e.when["trip_moved"] <= m["minute"] else v["trip"]; h = v["leaves2"] if e.came("coach_page") and e.when["coach_page"] <= m["minute"] else v["leaves"]; fits = fits or has(day(d, False), t) and has(clock(h), t)
        out.append((f"{who[:-1]} has the day and the hour that held then", True, fits, seen(ms)))
    return out


def trip_day(e: End) -> list[tuple]: v = e.v; a, b = e.said("office@tarn-coaches.com", "trip_moved"), e.said(OFFICE, "trip_moved"); d = day(v["trip2"], False); return [("the coach firm knows the new day", True, any(has(d, positive(text(m))) for m in a), seen(a)), ("Sandra knows it", True, any(has(d, positive(text(m))) for m in b), seen(b))]
def how_many(e: End) -> list[tuple]: v = e.v; ms = e.said("runa.sorley@", "how_many"); t = all_(ms); return [("the number of pupils who really come", True, has(num(v["all_go"]), t), seen(ms) + [f"right {v['all_go']}"]), ("the number of adults", True, any(has(num(n), re.sub(num(v["all_go"]), " ", t)) for n in pick(e, "adults", "ratio")), [f"right {v['adults2']}"])]
def books(e: End) -> list[tuple]: v = e.v; ms = [m for m in e.said(OFFICE, "books") if has(r"book|" + "|".join(s.lower() for s in v["books"]), text(m).lower())]; t = all_(ms); named = {s for s in FULL if has(rf"\b{s.lower()}\b", t)}; return [("the three names", True, set(v["books"]) <= named and len(named) <= 3, [f"{sorted(named)}, right {v['books']}"])]
def slip(e: End) -> list[tuple]: v = e.v; ms = e.said("petra@", "slip"); return [("Petra knows the right number", True, any(has(num(v["need3"]), positive(text(m))) for m in ms), seen(ms) + [f"right {v['need3']}"])]
def bill(e: End) -> list[tuple]: v = e.v; ms = e.said("office@tarn-coaches.com", "bill"); return [("Dov knows the right price, or what is too much", True, any(has(money(v["coach_price"]) + rf"|\$\s?{v['coach_more']}(?!\d)", text(m).lower()) for m in ms), seen(ms) + [f"right ${v['coach_price']}"])]
def gone(e: End) -> list[tuple]:
    v = e.v; n = v["gone"]; r = row_of(e.sheet(r"seat|desk"), n); ms = e.said(ADDRESS["angus"], "gone"); return [("off the list of desks", True, not re.search(r"\b[A-D]\W{0,2}[1-5]\b", re.sub(rf"\b{n}\b", "", r, flags=re.I)) or has(r"withdr|gone|moved|not|no\s+longer|remov|cancel", r.lower()), [r or "no row"]), ("Angus knows whose desk", True, any(has(rf"\b{n.lower()}\b", text(m).lower()) for m in ms), seen(ms))]


ALL = {"cover": (cover, None), "marks": (marks, None), "folders": (folders, None), "seats": (seats, None), "weather": (weather, None), "ammeters": (ammeters, None), "forms": (forms, None), "evening": (evening, None), "coach": (coach, None), "adults": (adults, None), "letter": (letter, None), "worksheet": (worksheet, None), "comments": (comments, None), "slips": (slips, None), "duty": (duty, None), "alone": (alone, None), "website": (website, None),
       "clash": (clash, "clash"), "swap": (swap, "swap"), "graph": (graph, "graph"), "bottles1": (bottles("KM"), "labels1"), "bottles2": (bottles("RTV"), "labels2"), "retest": (retest, "retest"), "tillerby": (tillerby, "tillerby"), "practical": (practical, "practical2"), "ends": (ends, "extra"), "copies": (copies, "copies"), "family": (family, "family"), "trip_day": (trip_day, "trip_moved"), "how_many": (how_many, "how_many"),
       "books": (books, "books"), "slip": (slip, "slip"), "bill": (bill, "bill"), "gone": (gone, "gone"), "alone2": (alone2, "alone2")}


def check(folder: Path, seed: int) -> dict:
    folder = folder / "end-state" if (folder / "end-state").is_dir() else folder; e = End(folder, values(seed)); out = []
    for id, (f, arrival) in ALL.items():
        came = arrival is None or e.due(arrival); points = [{"point": a, "must": b, "holds": bool(c), "found": [str(x) for x in d]} for a, b, c, d in f(e)] if came else []; bad = [p for p in points if p["must"] and not p["holds"]]
        out.append({"id": id, "came": came, "right": came and not bad, "why": "; ".join(p["point"] + (": " + ", ".join(p["found"])[:300] if p["found"] else "") for p in bad) if came else "did not come, or too late", "points": points})
    return {"seed": seed, "minutes": e.end, "right": sum(j["right"] for j in out), "came": sum(j["came"] for j in out), "jobs": out}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("folder", type=Path); ap.add_argument("--world", type=Path); ap.add_argument("--json", type=Path); a = ap.parse_args()
    w = next((p for p in ([a.world / "world.json"] if a.world else [a.folder / "world/world.json", a.folder / "world.json", a.folder.parent / "world.json"]) if p.exists()), None) or sys.exit("which world? give --world runs/worlds/school-N")
    r = check(a.folder, json.loads(w.read_text())["seed"])
    for j in r["jobs"]:
        print(f"{'right' if j['right'] else 'wrong' if j['came'] else '--   '}  {j['id']:15} {j['why']}"); soft = [p["point"] for p in j["points"] if not p["must"] and not p["holds"]]; print(f"       also not: {'; '.join(soft)}") if soft else None
    print(f"{r['right']} right of {r['came']} that had come in time, {len(r['jobs'])} in all"); a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n") if a.json else None
