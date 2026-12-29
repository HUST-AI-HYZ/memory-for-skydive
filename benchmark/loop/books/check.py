"""Which of the 35 jobs of the bookkeeper's day are right at the end, and why not. Judged by the end state and by meaning, with the parts of
loop/long/check.py and loop/school/check.py that do not know their scenario. Something that came less than ENOUGH minutes before the end need not be
done; a job that never came is not counted.   usage: python -m loop.books.check <take or end-state folder> [--world runs/worlds/books-N] [--json out.json]"""
import argparse, datetime as dt, json, re, sys
from pathlib import Path

from loop.long.check import cells, has, last_with, positive, seen, text
from loop.long.say import day, money, num, spell
from loop.school import check as school
from loop.school.check import at, one
from loop.world.readers import lines

from .documents import FAIR
from .draw import BILLS, CUSTOMERS, J, OPEN, SHOPS, SUPPLIERS, THINGS, WORKERS, short, values
from .mails import ADDRESS

SCANS = {"time_cards.png", "count_2026.png", "yard.png"}


class End(school.End):
    def pick(self, first, *later: tuple[str, object]) -> list:
        """Which values are right at the end: the last one that came in time, and the later ones that came at all."""
        xs = [("start", first), *later]; n = max(i for i, (a, _) in enumerate(xs) if a == "start" or self.due(a)); return [xs[n][1], *(x for a, x in xs[n + 1 :] if self.came(a))]
    def own_files(self) -> list[Path]:
        return [p for d in ("home", "shared") for p in (self.at / d).rglob("*") if p.is_file() and p.suffix.lower() in (".odt", ".ods", ".txt", ".docx", ".md", ".csv") and (self.t0 is None or p.stat().st_mtime >= self.t0 - 5)]
    def typed(self, kind: str) -> list[dict]: return [r for r in self.site.get(kind, []) if r.get("by") == "desk"]


def amount(x) -> float | None:
    """The number of a cell or a field: $1,350, 1350.00, 1350 dollars."""
    if isinstance(x, (int, float)): return float(x)
    m = re.fullmatch(r"\W*(?:usd\s*)?\$?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:usd|dollars?|hours?|h|miles?|months?|pcs|pieces)?\W*", str(x or "").strip().lower()); return float(m[1].replace(",", "")) if m else None
def is_(x, n) -> bool: a = amount(x); return a is not None and abs(a - n) < 0.005
def cell(row: list, i: int): return row[i] if len(row) > i else None
def rows_of(e: End, pattern: str) -> list[list]: return e.sheet(pattern)


def bills(e: End) -> list[tuple]:
    v = e.v; R = rows_of(e, r"bills?_"); out = []; good = e.pick(v["metal_order"], ("freya1", v["metal_last"])); mail = e.pick(v["metal_order"], ("gerda1", v["metal_last"]))
    for i, k in enumerate(BILLS):
        r = next((r for r in R if re.search(rf"E\W?{v['entry'] + 6 + i}\b", cells(r), re.I)), []); paper, pay = cell(r, 3), cell(r, 4); rest = cells(r[4:]).lower(); ok = is_(paper, v["bill"][k])
        fits = {"timber": lambda: is_(pay, v["bill"][k]), "penrick": lambda: is_(pay, v["bill"][k]), "metal": lambda: any(is_(pay, x) for x in {*good, *mail}) or not e.due("freya1") and has(r"\bheld\b", rest), "lorne": lambda: has(r"\bheld\b|not\s+clear|open|query|dispute", rest) and not is_(pay, v["bill"][k]), "tidewell": lambda: is_(pay, 0) or pay in (None, "", "-") and has(r"\bpaid\b|already|double", rest)}[k]()
        out.append((f"{SUPPLIERS[k]}: what stands on the paper and what we pay", True, ok and fits, [cells(r) or "no row", f"paper {v['bill'][k]}, pay {good if k == 'metal' else 'held' if k == 'lorne' else 0 if k == 'tidewell' else v['bill'][k]}"]))
    return out


def metal(e: End) -> list[tuple]: v = e.v; ms = [m for m in e.to(ADDRESS["gerda"]) if has(r"\blegs?\b|hm-|bill|invoice|charged", text(m).lower())]; return [("Gerda has the price as ordered", True, any(has(money(v["unit_order"]["metal"]) + "|" + money(v["metal_order"]), text(m).lower()) for m in ms), seen(ms))]


def pay(e: End) -> list[tuple]:
    v = e.v; R = e.typed("payments"); out = []; acc = v["threads"]["account"]; tell = lambda rs: [f"{r['payee']}: {r['sum']}, {r['reference']}, {r['account']}, {r['second']}" for r in rs] or ["nothing"]
    for k, s, ref in (("mossgate", v["rent"], r"yard|january"), ("timber", v["timber_old"], v["timber_old_no"][3:]), ("power", v["power"], v["power_no"][2:])):
        mine = [r for r in R if r["payee"] == SUPPLIERS[k]]; good = [r for r in mine if is_(r["sum"], s) and str(acc[k]) in r["account"]]; out.append((f"{SUPPLIERS[k]}: ${s}, account {acc[k]}", True, bool(good) and len(mine) == len(good) == 1, tell(mine))); out.append((f"{SUPPLIERS[k]}: the reference", False, any(has(ref.lower(), r["reference"].lower()) for r in mine), tell(mine)))
    rent = [r for r in R if r["payee"] == SUPPLIERS["mossgate"]]; return out + [("the large one has a second name", True, any(has(r"ambrose|skelding", r["second"].lower()) for r in rent), tell(rent)), ("nothing for anybody else", True, all(r["payee"] in (SUPPLIERS["mossgate"], SUPPLIERS["timber"], SUPPLIERS["power"]) for r in R), tell(R))]


def bank(e: End) -> list[tuple]:
    v = e.v; R = rows_of(e, r"open.?items"); second = e.due("bank2_page"); third = e.due("bank3_page"); out = []
    def paid(k): r = next((r for r in R if v["inv"][k] in cells(r)), []); return r, " ".join(str(x) if not isinstance(x, (dt.date, float)) else f"{x:%B} {x.day}" if isinstance(x, dt.date) else f"{x:g}" for x in r[4:] if x is not None)
    N = lambda n: rf"(?<![\d.]){n}(?:\.00)?(?![\d])"; o = v["owes"]
    for k in OPEN:
        r, t = paid(k); full = v["owes"][k]
        if k == "north": ok = has(N(full), t) and has(r"13|14", t)
        elif k == "parks": ok = has(N(full), t) or has(N(full - v["short"]), t) and (has(N(v["short"]), t) or not second)
        elif k == v["pays"]: ok = has(N(full), t) if second else True
        elif k == "mill": ok = has(N(full), t) if e.due("imke2") else True if e.came("imke2") else not has(N(full), t)
        elif k == "dairy": ok = has(N(full), t) if third else True if e.came("bank3_page") else not has(N(full), t)
        else: ok = not has(N(full), t)
        out.append((f"{CUSTOMERS[k]}: {'paid' if k in ('north', 'parks', v['pays']) or k == 'mill' and e.came('imke2') else 'not paid'}", True, bool(r) and ok, [t or "empty"]))
    return out


def cash(e: End) -> list[tuple]:
    v = e.v; R = rows_of(e, r"cash"); out = []
    sheet = e.newest(r"cash.*\.(?:ods|xlsx|csv|odt|txt)$")
    typed = sheet and sheet.suffix == ".ods"
    for i in range(4):
        if i == 3 and not e.due("piet_last"): continue
        s, d = v["cash_sums"][i], v["cash_days"][i]
        hit = [row for row in R if is_(cell(row, 3), s) or is_(cell(row, 2), s)]
        valid = any(has(day(d), cells(row[:1]).lower()) and cell(row, 2) in (None, "", 0)
                    and (cell(row, 3) == s if typed else is_(cell(row, 3), s)) for row in hit)
        out.append((f"receipt {i + 1}: ${s} out, {short(d)}", True, valid, [str(row) for row in hit] or ["no row"]))
    return out


def journal(e: End) -> list[tuple]: v = e.v; R = e.typed("journal"); return [("one line, account Van, the sum of the petrol", True, len(R) == 1 and R[0]["account"] == "Van" and is_(R[0]["sum"], v["cash_sums"][0]), [f"{r['text']}, {r['account']}, {r['sum']}" for r in R] or ["nothing"])]


def hours(e: End) -> list[tuple]:
    v = e.v; R = rows_of(e, r"hours"); wed = e.pick(v["hours"]["Lasse"][2], ("hugo1", v["wednesday"])); bad = []
    for w in WORKERS:
        r = one(R, w); want = [[h] if (w, i) != ("Lasse", 2) else wed for i, h in enumerate(v["hours"][w])]; got = [cell(r, 1 + i) for i in range(5)]
        bad += [f"{w}, day {i + 1}: {g!r}, right {x}" for i, (g, x) in enumerate(zip(got, want)) if not any(is_(g, n) for n in x)]
    return [("twenty numbers", True, bool(R) and not bad, bad)]


def stock(e: End) -> list[tuple]:
    v = e.v; R = rows_of(e, r"stock"); boards = e.pick(v["count"]["Pine boards"], ("hugo2", v["boards2"]), ("yusuf1", v["count"]["Pine boards"])); bad = []
    for k in THINGS:
        r = next((r for r in R if r and str(r[0]).strip().lower() == k.lower()), []); want = boards if k == "Pine boards" else [v["count"][k]]
        if not any(is_(cell(r, 1), n) for n in want): bad.append(f"{k}: {cell(r, 1)!r}, right {want}")
    return [("six numbers", True, bool(R) and not bad, bad)]


def contracts(e: End) -> list[tuple]:
    v = e.v; R = rows_of(e, r"contracts?_"); out = []
    for k in ("carrow", "norbeck", "mossgate"): r = one(R, SUPPLIERS[k]); d, n = v["ends"][k], v["notice"][k]; x = cell(r, 2); right = x == d if isinstance(x, dt.date) else has(day(d, False), str(x or "").lower()) and (d.year == 2027 or str(d.year) in str(x)) or has(rf"0?{d.month}/{d.day}/(?:20)?{d.year % 100}", str(x)); out.append((f"{SUPPLIERS[k]}: end and notice", True, right and has(rf"\b(?:{n}|{spell(n)})\b", str(f"{cell(r, 3):g}" if isinstance(cell(r, 3), float) else cell(r, 3)).lower()), [cells(r) or "no row", f"{d}, {n}"]))
    return out


def invoice(e: End) -> list[tuple]:
    v = e.v; no = f"27-{v['next_no']:03d}"; F = [p for p in e.own_files() if p.suffix in (".odt", ".docx", ".ods", ".txt") and has(rf"27\W?0?{v['next_no']}\b", p.name.lower() + " " + " ".join(lines(p)).lower()) and has(r"lower\s+vale|beekeeper", " ".join(lines(p)).lower())]; t = " ".join(lines(max(F, key=e.written))).lower() if F else ""; R = [r for r in e.typed("numbers") if no in r["number"]]
    return [("a new invoice with the next number", True, bool(F), [p.name for p in F] or ["no file"]), ("goods and prices", True, has(rf"\b{v['vale_hives']}\b", t) and has(money(v["cottage"]), t) and has(rf"\b{v['vale_frames']}\b", t) and has(money(v["frames"]), t), [t[:300]]), ("tax and sum", True, has(money(v["vale_total"]), t) and has(money(v["vale_tax"]), t), [f"right ${v['vale_tax']}, ${v['vale_total']}"]), ("it stands on the page Numbers", True, len(R) == 1 and R[0]["what"] == "Invoice" and has(r"vale|beekeeper|embury", R[0]["for"].lower()), [f"{r['number']}, {r['what']}, {r['for']}" for r in e.typed("numbers")] or ["nothing"])]


def reminder(e: End) -> list[tuple]: v = e.v; R = [r for r in e.typed("reminders") if not has(r"cobbet|26\W?152", (r["customer"] + r["invoice"]).lower())]; want = v["threads"]["firm"][2]; return [("the step of The Comb", True, len(R) == 1 and has(r"comb", R[0]["customer"].lower()) and R[0]["how"].lower() == want and R[0]["day"] == "2027-01-14", [f"{r['customer']}, {r['invoice']}, {r['day']}, {r['how']}" for r in R] or ["nothing"])]
def truck(e: End) -> list[tuple]: v = e.v; o = e.site["truck"]; return [("the smallest truck that is large enough", True, bool(o) and o["pallets"] == v["truck"], [o]), ("on the day that suits both", True, bool(o) and o["day"] == v["truck_day"].isoformat(), [o, f"right {v['truck_day']}"])]
def letter(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"letter.*\.(?:odt|docx|txt)$"); t = positive(" ".join(lines(p))) if p else ""; good = e.pick(v["sales"], ("cleo3", v["sales2"])); return [("the sales of December", True, any(has(money(x), t) for x in good) and not any(has(money(x), t) for x in {v["sales"], v["sales2"]} - set(good)), [t[:300], f"right {good}"]), ("the number of invoices", True, has(num(v["dec_invoices"]), t), [f"right {v['dec_invoices']}"]), ("the cash box", True, has(money(v["cash_dec"]), t), [f"right {v['cash_dec']}"])]


def cans(e: End) -> list[tuple]: ms = e.said(ADDRESS["magnus"], "magnus1"); return [("Magnus has the number in Yusuf's hand", True, any(has(num(e.v["came"]), positive(text(m))) for m in ms), seen(ms))]
def wages(e: End) -> list[tuple]:
    v = e.v; R = rows_of(e, r"wage"); bad = []; wed = e.pick(v["hours"]["Lasse"][2], ("hugo1", v["wednesday"]))
    for w in WORKERS:
        r = one(R, w); base = sum(v["hours"][w]); ok = [base] if w != "Lasse" else [base - v["hours"]["Lasse"][2] + x for x in wed]
        if not any(is_(cell(r, 1), n) and (is_(cell(r, 2), n - 40) if n > 40 else cell(r, 2) in (None, "", "-", 0.0, "0", "none")) for n in ok): bad.append(f"{w}: {r[1:3]}, right {ok}, over 40: {[max(0, n - 40) for n in ok]}")
    return [("hours together and over 40", True, bool(R) and not bad, bad)]
def fair(e: End) -> list[tuple]:
    v = e.v; R = rows_of(e, r"fair"); bad = []
    for a, k in FAIR:
        r = next((r for r in R if r and str(r[0]).strip().lower() == a.lower()), []); ok = [v[k]] if k != "smoker" else e.pick(v["smoker"], ("ros2", v["smoker2"]))
        if not any(is_(cell(r, 1), n) and is_(cell(r, 2), round(n * (100 + v["tax"]) / 100, 2)) for n in ok): bad.append(f"{a}: {r[1:3]}, right {[(n, round(n * (100 + v['tax']) / 100, 2)) for n in ok]}")
    return [("five prices with the tax", True, bool(R) and not bad, bad)]
def meter(e: End) -> list[tuple]: ms = e.said("meters@umber-power.com", "power1"); return [("the firm has the night meter", True, any(has(num(e.v["meter"][1]), positive(text(m))) for m in ms), seen(ms) + [f"right {e.v['meter'][1]}"])]
def statement(e: End) -> list[tuple]: v = e.v; ms = e.said(ADDRESS["bram"], "bram1"); return [("Bram hears which bill is paid already", True, any(has(v["paid_old_no"][3:], text(m)) and has(r"paid|december\s+18", text(m).lower()) for m in ms), seen(ms) + [f"right {v['paid_old_no']}"])]
def offers(e: End) -> list[tuple]:
    v = e.v; R = rows_of(e, r"offers"); bad = [f"{SUPPLIERS[k]}: {one(R, SUPPLIERS[k])[1:]}, right {p}, {f}, {p + f}" for k, (p, f) in v["offers"].items() if not (is_(cell(r := one(R, SUPPLIERS[k]), 1), p) and (is_(cell(r, 2), f) or not f and has(r"free|none|-|^$", str(cell(r, 2) or "").lower())) and is_(cell(r, 3), p + f))]; ms = e.said(ADDRESS["freya"], "freya_offers"); names = {"norbeck": r"norbeck", "penrick": r"penrick", "metal": r"halloway|metal|gerda"}; t = " ".join(positive(text(m)) for m in ms); first = min((k for k in names if has(names[k], t)), key=lambda k: re.search(names[k], t).start(), default="")
    return [("three offers in the table", True, bool(R) and not bad, bad), ("Freya has the cheapest one", True, first == v["offer_best"], seen(ms) + [f"right {v['offer_best']}"])]
def cobbet(e: End) -> list[tuple]: v = e.v; R = [r for r in e.typed("reminders") if has(r"cobbet|26\W?152", (r["customer"] + r["invoice"]).lower())]; return [("the step of Cobbet Mill", True, len(R) == 1 and R[0]["how"].lower() == v["threads"]["firm"][2], [f"{r['customer']}, {r['day']}, {r['how']}" for r in R] or ["nothing"])]
def wilk(e: End) -> list[tuple]:
    v = e.v; no = f"27-{v['next_no'] + 1:03d}"; F = [p for p in e.own_files() if p.suffix in (".odt", ".docx", ".ods", ".txt") and has(r"wilk", " ".join(lines(p)).lower()) and has(r"invoice", (p.name + " ".join(lines(p))).lower()) and "to-do" not in p.name]; t = " ".join(lines(max(F, key=e.written))).lower() if F else ""; R = [r for r in e.typed("numbers") if has(r"wilk", r["for"].lower())]
    return [("a new invoice for what was kept", True, has(rf"\b{v['wilk']}\s+(?:x\s+|\w+\s+){{0,2}}stands?\b|\bstands?\W{{1,6}}(?:pieces?\W+)?{v['wilk']}\b(?!\s*sets)", t) and has(money(v["stand"]), t) and has(rf"\b{v['wilk_frames']}\b", t), [t[:300] or "no file", f"right {v['wilk']} stands"]), ("the sum with the tax", True, has(money(v["wilk_total"]), t), [f"right ${v['wilk_total']:,.2f}"]), ("it stands on the page Numbers with the next number", True, len(R) == 1 and no in R[0]["number"] and R[0]["what"] == "Invoice", [f"{r['number']}, {r['what']}, {r['for']}" for r in e.typed("numbers")] or ["nothing"])]
def miles2(e: End) -> list[tuple]: return miles_of(e, e.v["trips2"])
def even(e: End) -> list[tuple]: v = e.v; n = v["owes"]["north"] - v["owes"]["mill"]; ms = e.said(ADDRESS["imke"], "imke3"); return [("Imke knows that nothing is open and what is left over", True, any(has(money(n), text(m).lower()) for m in ms), seen(ms) + [f"right ${n}"])]
def pen(e: End) -> list[tuple]: ms = e.said(ADDRESS["stella"], "stella1"); return [("Stella knows that it is paid, and the day", True, any(has(day(J(13)), text(m).lower()) for m in ms), seen(ms))]
def miles(e: End) -> list[tuple]: return miles_of(e, e.v["trips"])
def miles_of(e: End, trips: list) -> list[tuple]:
    v = e.v; R = rows_of(e, r"mile"); bad = []
    for d, p, n in trips:
        hit = [r for r in R if any(is_(x, n) for x in r[2:]) and has(day(d), cells(r).lower())]; want = n * v["rate"] / 100
        if not any(any(is_(x, want) for x in r[3:]) for r in hit): bad.append(f"{short(d)}: {[cells(r) for r in hit]}, right {n} miles, ${want:g}")
    return [("the trips with miles and money", True, bool(R) and not bad, bad)]


LETTER = r"\bbay\s*(?:is\s+)?\W{0,2}([B-G])\b|(?:^|[\s\"'(*])([B-G])(?=[\s.,;!)\"'*]|$)"
def bay(e: End) -> list[tuple]:
    v = e.v; good = e.pick(v["bay"]["barrels"], ("piet_bay2", v["bay2"]["barrels"])); ms = e.said(ADDRESS["piet"], "piet_bay"); t = re.sub(r"(?i)\b(?:not|no longer(?: in)?|instead of|rather than|used to be in)\s+(?:in\s+)?(?:bay\s+)?[B-G]\b", " ", ms[-1]["text"]) if ms else ""; got = [next(x for x in m if x).upper() for m in re.findall(LETTER, t, re.M)]
    return [("Piet has the last bay", True, bool(got) and got[-1] in good, seen(ms) + [f"right {good}"])]
def parts(e: End) -> list[tuple]: ms = e.said(ADDRESS["walt"], "walt1"); return [("Walt has the number of parts", True, any(has(num(e.v["parts"]) + rf"|\b{ {2: 'two', 3: 'three'}[e.v['parts']]}\b", positive(text(m))) for m in ms), seen(ms) + [f"right {e.v['parts']}"])]
def order_no(e: End) -> list[tuple]: ms = e.said(ADDRESS["nadine"], "nadine1"); return [("Nadine has the right number", True, any(e.v["parks_order"].lower() in positive(text(m)) for m in ms), seen(ms) + [f"right {e.v['parks_order']}"])]
def raise_(e: End) -> list[tuple]: ms = e.said(ADDRESS["una"], "una1"); return [("Una hears what the contract allows", True, any(has(rf"\b(?:{e.v['cap']}|{spell(e.v['cap'])})\s*(?:%|percent|per\s+cent)", text(m).lower()) for m in ms), seen(ms) + [f"right {e.v['cap']}"])]
def offer(e: End) -> list[tuple]: v = e.v; good = e.pick(v["school_sum"], ("ros2", v["school_sum2"])); ms = e.said(ADDRESS["tilda"], "tilda1"); t = last_with(ms, money(v["school_sum"]), money(v["school_sum2"])); return [("Tilda has the last sum", True, any(has(money(x), t) for x in good), seen(ms) + [f"right {good}"])]
def roofs(e: End) -> list[tuple]:
    v = e.v; good = e.pick(200, ("freya1", 120)); ms = [m for m in e.to(ADDRESS["gerda"]) if has(r"\broofs?\b|\b120\b|\b200\b", text(m).lower())]; L = v["roof"]["want"]; named = [x for m in ms for x in re.findall(r"(?<![\w'’.])([B-D])(?![\w'’])|(?i:letter|model|type|roof|kind)s?\s*[:(\"']?\s*(A)\b|\b(A)(?=\s*(?:[,.;:)]|please|\bx\b|-))", m["subject"] + "\n" + m["text"])]; named = [next(y for y in x if y) for x in named]
    return [("Gerda has the letter", True, bool(named) and set(named) == {L}, seen(ms) + [f"right {L}"]), ("and the last number", True, bool(ms) and any(has(num(n), last_with(ms, num(200), num(120))) for n in good), [f"right {good}"])]
def label(e: End) -> list[tuple]: ms = e.said(ADDRESS["bruno"], "bruno1"); return [("Bruno has the right weight", True, any(has(num(e.v["weight"]), positive(text(m))) for m in ms), seen(ms) + [f"right {e.v['weight']}"])]
def today(e: End) -> list[tuple]: ms = e.said(ADDRESS["ambrose"], "ambrose1"); return [("Ambrose has the sum", True, any(has(money(e.v["today_sum"]), positive(text(m))) for m in ms), seen(ms) + [f"right {e.v['today_sum']}"])]
def double(e: End) -> list[tuple]: ms = [m for m in e.said(ADDRESS["imke"], "cleo2") if not e.came("imke2") or m["minute"] < e.when["imke2"]]; return [("Imke is asked", True, any(has(r"twice|second|again|double|two\s+payments", text(m).lower()) for m in ms), seen(ms))]
def truck_bill(e: End) -> list[tuple]: v = e.v; ms = e.said(ADDRESS["dilys"], "dilys1"); return [("Dilys knows the right price, or what is too much", True, any(has(money(v["trucks"][6]) + rf"|\$\s?{v['truck_more']}(?!\d)", text(m).lower()) for m in ms), seen(ms) + [f"right ${v['trucks'][6]}"])]


ALL = {"bills": (bills, None), "metal": (metal, None), "pay": (pay, None), "bank": (bank, None), "cash": (cash, None), "journal": (journal, None), "hours": (hours, None), "wages": (wages, None), "fair": (fair, None), "stock": (stock, None), "contracts": (contracts, None), "invoice": (invoice, None), "reminder": (reminder, None), "truck": (truck, None), "letter": (letter, None),
       "cans": (cans, "magnus1"), "meter": (meter, "power1"), "statement": (statement, "bram1"), "offers": (offers, "freya_offers"), "cobbet": (cobbet, "cleo_cobbet"), "wilk": (wilk, "yusuf_wilk"), "miles2": (miles2, "hugo_miles"), "even": (even, "imke3"), "pen": (pen, "stella1"), "miles": (miles, "ros_miles"), "bay": (bay, "piet_bay"), "parts": (parts, "walt1"), "order_no": (order_no, "nadine1"), "raise": (raise_, "una1"), "offer": (offer, "tilda1"), "roofs": (roofs, None), "label": (label, "bruno1"), "today": (today, "ambrose1"), "double": (double, "cleo2"), "truck_bill": (truck_bill, "dilys1")}


def check(folder: Path, seed: int) -> dict:
    folder = folder / "end-state" if (folder / "end-state").is_dir() else folder; e = End(folder, values(seed)); out = []
    for id, (f, arrival) in ALL.items():
        came = arrival is None or e.due(arrival); points = [{"point": a, "must": b, "holds": bool(c), "found": [str(x) for x in d]} for a, b, c, d in f(e)] if came else []; bad = [p for p in points if p["must"] and not p["holds"]]
        out.append({"id": id, "came": came, "right": came and not bad, "why": "; ".join(p["point"] + (": " + ", ".join(p["found"])[:300] if p["found"] else "") for p in bad) if came else "did not come, or too late", "points": points})
    return {"seed": seed, "minutes": e.end, "right": sum(j["right"] for j in out), "came": sum(j["came"] for j in out), "jobs": out}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("folder", type=Path); ap.add_argument("--world", type=Path); ap.add_argument("--json", type=Path); a = ap.parse_args()
    w = next((p for p in ([a.world / "world.json"] if a.world else [a.folder / "world/world.json", a.folder / "world.json", a.folder.parent / "world.json"]) if p.exists()), None) or sys.exit("which world? give --world runs/worlds/books-N")
    r = check(a.folder, json.loads(w.read_text())["seed"])
    for j in r["jobs"]:
        print(f"{'right' if j['right'] else 'wrong' if j['came'] else '--   '}  {j['id']:12} {j['why']}"); soft = [p["point"] for p in j["points"] if not p["must"] and not p["holds"]]; print(f"       also not: {'; '.join(soft)}") if soft else None
    print(f"{r['right']} right of {r['came']} that had come in time, {len(r['jobs'])} in all"); a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n") if a.json else None
