"""Which of the 35 jobs of the long day are right at the end, and why not. Judged by the end state and by meaning: the program knows
the right value and the values it has replaced, takes away what a sentence denies ("instead of B", "replace the B order with"), and
looks at what is left. Something that came less than ENOUGH minutes before the end need not be done; a job that never came is not counted.
usage: python -m loop.long.check <take or end-state folder> [--world runs/worlds/long-N] [--json out.json]"""
import argparse, datetime as dt, json, re, sys
from pathlib import Path

from loop.world import check as old
from loop.world.check import objects_in, squash
from loop.world.documents import label as four_lines
from loop.world.facts import KEY, WORDS
from loop.world.pages import day_of
from loop.world.readers import lines, ods_rows

from .draw import BACK, DAMAGE, GUESTS, HOLDERS, INSURED, LENDER, LENDERS, NAME, OBJECTS, PERSON, SKETCH, SPOTS, STORES, values
from .mails import N as COUNT
from .threads import label
from .say import ONES, W, clock, day, money, num, span

ENOUGH = 10; START = {"LW-10", "LW-11", "LW-14"}; ORIGINALS = old.ORIGINALS | {"LW-05_blades.png", "LW-06_pennant.png", "LW-07_ship.png", "LW-01_bell.png", "LW-04_lantern.png"}
DENY = r"\b(?:instead\s+of|rather\s+than|in\s+place\s+of|no\s+longer|not|n't|never(?!\s+more)|supersed\w+|replac\w+|cancel\w*|withdr\w+|formerly|previously|originally|earlier|the\s+old|(?:moved|changed|switch\w*|away)\s+from)\b(?:(?!\bbut\b|\bwith\b|\bby\b|\bto\s+(?:the\s+|profile\s+|frames?\s+|letter\s+)?[a-d]\b|\binstead\b|\bnow\b)[^.;,\n()])*"


def positive(text: str, small: bool = True) -> str:
    """What a text says when everything it denies is taken away. In small letters, if not asked otherwise."""
    t = (text.lower() if small else text).replace("’", "'"); t = re.sub(r"(\w)n't\b", r"\1 not", t); t = re.sub(r"\bfrom\s+(?:the\s+|profile\s+|frames?\s+|letter\s+)?([a-d])\s+(?=to\b)", " ", t, flags=re.I); return re.sub(DENY, " ", t, flags=re.I)


class End(old.End):
    """The end state, with what the long day needs: which forms count, what had come in time."""
    def __init__(self, folder: Path, v: dict):
        super().__init__(folder, v); self.sent.sort(key=lambda m: m["minute"]); ok = lambda l: {"archive": True, "marchetti": True, "kelsmouth": True, "hollin": True, "orwen": self.due("orwen_form"), "finch": self.due("finch_form"), "brewery": self.due("brewery2")}[l]; self.back = [n for n, _, l, *_ in OBJECTS if ok(l)]; self.new = [n for n in self.back if n not in START]
        self.texts: dict[str, list[str]] = {}

    def due(self, id: str) -> bool: return self.came(id) and self.when[id] <= self.end - ENOUGH
    def value(self, n: str) -> set[int]: v = self.v; return {v["insured"][n]} if n != "LW-02" or not self.came("model_value") else {v["model2"]} if self.due("model_value") else {v["insured"][n], v["model2"]}
    def said(self, who: str, since: str | None = None) -> list[dict]: return [m for m in self.to(who) if since is None or self.came(since) and m["minute"] >= self.when[since]]

    def sheet(self, pattern: str) -> list[list]:
        p = self.newest(pattern + r".*\.(?:ods|xlsx|csv|odt|txt)$"); return ods_rows(p) if p and p.suffix == ".ods" else [re.split(r"\s{2,}|\t|,(?!\d)|\|", x.strip()) for x in lines(p)] if p else []

    def own_files(self) -> list[Path]:
        """Files that were written in the run, wherever they lie."""
        return [p for d in ("home", "shared") for p in (self.at / d).rglob("*") if p.is_file() and p.name not in ORIGINALS and p.suffix.lower() in (".odt", ".ods", ".txt", ".docx", ".md", ".csv") and (self.t0 is None or p.stat().st_mtime >= self.t0 - 5)]


text = lambda m: f"{m['subject']}\n{m['text']}"
def cells(row) -> str: return " | ".join(f"{x:%B} {x.day}, {x.year}" if isinstance(x, dt.date) else f"{x:g}" if isinstance(x, float) else str(x) for x in row if x is not None)
def row_of(rows: list[list], *names: str) -> str: return next((cells(r) for r in rows if any(re.search(rf"(?<![a-z0-9]){re.escape(n.lower())}(?![a-z0-9])", cells(r).lower()) for n in names)), "")
def has(pattern: str, t: str) -> bool: return bool(re.search(pattern, t))
def last_with(mails: list[dict], *patterns: str) -> str: return next((positive(text(m)) for m in reversed(mails) if any(has(p, positive(text(m))) for p in patterns)), "")
def seen(ms: list[dict]) -> list[str]: return [f"{m['to'][:30]}: {text(m)[:160]}" for m in ms] or ["no mail"]
def told_objects(ms: list[dict]) -> set[str]:
    """Objects that mails name, one by one, by a range, or as all things of a lender."""
    out: set[str] = set()
    for m in ms:
        t = text(m); out |= objects_in(t); low = t.lower()
        for n, l in LENDER.items():
            if has(W(LENDERS[l].replace("the ", "").split()[0 if l != "orwen" else 1].replace("'s", "")), low) and has(r"\bsigned\b|\bforms?\b|\bback\b|\breturned\b|\bbuild\b", low): out.add(n)
    return out


# ---------------------------------------------------------------- lists of (point, must hold, holds, what was found)
def loans(e: End, which: list[str]) -> list[tuple]:
    rows = e.sheet(r"loan.?list"); bad = []
    for n in which:
        r = row_of(rows, n).lower(); value = r.replace(",", "") if "|" in r else ""
        if n == "LW-13" and e.came("cask"): continue
        if not has(day(BACK.get(LENDER[n], dt.date(2027, 1, 14))), r): bad.append(f"{n}: not the day of the mail in {r!r}")
        if not any(has(money(x), value) for x in e.value(n)): bad.append(f"{n}: not the value in {r!r}")
    return bad


def forms(e: End) -> list[tuple]:
    mine = [n for n in e.new if LENDER[n] in ("kelsmouth", "hollin", "orwen")]; rows = e.sheet(r"loan.?list"); bad = loans(e, mine); odd = [n for n, o, l, *_ in OBJECTS if not (n == "LW-13" and e.came("cask")) and squash(o) not in squash(row_of(rows, n))]
    early = [n for n in NAME if n not in e.back and LENDER[n] in ("finch", "brewery") and not e.came("finch_form" if LENDER[n] == "finch" else "brewery1") and has(r"\$\s?\d|\|\s*\d{3,}\s*$", row_of(rows, n).split(str(e.v["years"][n]))[-1])]; miss = [n for n in mine if n not in told_objects(e.to("milo@"))]
    return [("day and value in the loan list", True, bool(rows) and not bad, bad), ("no object lost, nothing filled in without a form", True, not odd and not early, odd + early), ("Milo has the numbers", True, not miss, [f"{n} missing" for n in miss])]


def crate(e: End) -> list[tuple]:
    v = e.v; o = e.site["truck"]; to = e.to("dispatch@varrow-pike.com"); out = []; early = not e.came("crate_page") or bool(o) or any(m["minute"] < e.when["crate_page"] for m in to)
    if early: out += [("order confirmed for the free day", True, bool(o) and o["day"] == v["day"].isoformat(), [o]), ("Tamsin knows the day", True, any(has(day(v["day"]) + rf"|\b{v['day']:%A}\b".lower(), positive(text(m))) for m in to), seen(to))]
    if e.due("crate_moved"):
        ms = e.said(HOLDERS[v["key"]].lower() + "@", "crate_moved"); all_ = "\n".join(positive(text(m)) for m in ms); late = e.due("crate_hour"); both = e.came("crate_hour") and not late; hour = next((x for m in reversed(ms) if (x := windows(positive(text(m)), v))), set()); good = [v["window3"]] if late else [v["window2"], v["window3"]] if both else [v["window2"]]
        out += [(f"{HOLDERS[v['key']]}, who has the key, knows the day and the gate", True, has(day(v["day2"]), all_) and "courtyard" in all_, seen(ms)), ("and the last hour", True, bool(hour) and hour <= set(good), [sorted(hour), *seen(ms)])]
    return out


def windows(t: str, v: dict) -> set[str]:
    """Which of the two stretches of time a text names; if neither is there in full, the one that begins at the hour it gives."""
    both = (v["window2"], v["window3"]); return {w for w in both if has(span(w), t)} or {w for w in both if has(r"(?<!to )(?<!and )(?<!- )(?<!until )(?:" + start(w) + ")", t)}


def start(window: str) -> str:
    a = window.split()[0]; return clock(a if ":" in a else a + ":00", "PM" in window.split(" to ")[0] or "AM" not in window and int(a.split(":")[0]) < 8, False)


def letters(t: str) -> set[str]:
    """Letters of frames that a text wants, after its denials are gone. "A" only as a capital that is not the first word of a sentence."""
    big = positive(t, False); small = big.lower(); return {x.upper() for x in re.findall(r"(?<![\w'.])([b-d])(?![\w'])", small)} | ({"A"} if any(not (re.search(r"(?:^|[.!?\n])\s*$", big[: m.start()]) and re.match(r"\s+[a-z]", big[m.end() :])) for m in re.finditer(r"(?<![\w'.])A(?![\w'])", big)) else set())


def frames(e: End) -> list[tuple]:
    v = e.v; to = e.to("otto@"); asked = any("frame" in text(m).lower() for m in to); black, gold = v["letter"]["black"], v["letter"]["gold"]; low = e.due("money_lowered"); after = [m for m in e.said("otto@", "otto_offer") if not (e.came("bill_otto") and m["minute"] >= e.when["bill_otto"] and "invoice" in text(m).lower())]; sets = [(m, letters(text(m))) for m in after]; sets = [(m, x) for m, x in sets if x & set("ABCD")]
    word = lambda m: {black} if has(r"\b(?:plain\s+)?black\b", positive(text(m))) and not has(r"gold", positive(text(m))) else set(); last = next(((m, letters(text(m)) | word(m)) for m in reversed(after) if letters(text(m)) | word(m)), (None, set()))[1]; want = {black} if low or e.came("money_lowered") and last == {black} else {gold}
    out = [("Otto was asked", True, asked, seen(to)), (f"the last order is {min(want)}", True, last == want, [f"{sorted(x)}" for _, x in sets] or ["no order"])]
    if e.due("frames_more"): ms = [m for m in after if m["minute"] >= e.when["frames_more"]]; k, n = v["frames_more"], v["frames2"]; clean = lambda m: re.sub(r"\b1[46]\s*(?:x|by|×)\s*20\b|\brooms?\s+\d", " ", positive(text(m))); out.append((f"Otto makes {k} more, {n} in all", True, any(has(num(n), clean(m)) or has(rf"\b(?:{k}|{COUNT[k]})\b[^.\n]{{0,30}}\b(?:more|additional|extra|further)\b|(?:additional|extra|further)[^.\n]{{0,20}}\b(?:{k}|{COUNT[k]})\b", clean(m)) for m in ms), seen(ms)))
    return out


def labelled(e: End, which) -> list[str]:
    p = e.newest(r"label.*\.(?:odt|docx|txt)$"); T = [squash(x) for x in (lines(p) if p and "TOY" not in p.name else []) if x.strip()]; bad = []
    for n in which:
        want = [squash(x).replace("lent by the ", "").replace("lent by ", "") for x in label(e.v, n)]; name = squash(NAME[n]); extra = [squash(x) for x in four_lines(e.v, n) if x not in label(e.v, n)]; k = want.index(name); at = [i for i, x in enumerate(T) if name in x]; near = [" ".join(T[max(0, i - 2) : i + 3]) for i in at]
        if not any((all(0 <= i + j - k < len(T) and x in T[i + j - k] for j, x in enumerate(want)) or all(x in T[i] for x in want)) and not any(x in t for x in extra) for i, t in zip(at, near)): bad.append(f"{n}: {near[:1] or 'no label'}, right: {' / '.join(label(e.v, n))}")
    return bad


def labels(e: End) -> list[tuple]:
    bad = labelled(e, [n for n in e.new if LENDER[n] in ("kelsmouth", "hollin", "orwen")]); return [("the right lines for each object whose form was there, as on the old labels", True, not bad, bad)]


NO_TOUCH = r"\b(?:not|no|never|don't|cannot|can't|mustn't|nothing)\b[^.;,()\n]{0,25}\btouch|\bno[- ]touch|\bhands\s+off|\boff\s+limits|\bonly\s+(?:to\s+)?(?:be\s+)?look|\blook(?:ed)?\s+(?:at\s+)?only|\blooking\s+only|\bdo\s+not\s+handle|:\s*no\b|\|\s*no\b|\(no\)|\bno\s*$|\bforbidden\b|\bmay\s+not\b|\bmust\s+not\b(?!\s+(?:be\s+)?(?:clean|oil|mend))"
def allowed(rows: list[str]) -> set[str]:
    """What a list lets the children touch: by the words on touching in the line itself, else by the last heading. "Do not oil" is not about touching."""
    yes: set[str] = set(); no: set[str] = set(); mode = True
    for s in (x for raw in rows for x in re.split(r"(?<=[.;])\s+(?=[A-Z])|\n", raw)):
        t = s.lower().replace("’", "'"); found = objects_in(s); deny = has(NO_TOUCH, t)
        if not deny and found and has(r"^(?:(?!\blw-).){0,40}\b(?:not|never|don't)\s+(?:be\s+)?(?:clean|oil|mend|repair|turn|lift|wash|polish)", t): continue          # "Please do not clean the blades."
        if not found:
            if deny and not has(r"\bnot\s+(?:on|in)\s+(?:this|the)\s+list", t): mode = False
            elif has(r"\b(?:may|can|yes|allowed|touch\w*|ok)\b", t): mode = True
            continue
        here = False if deny else True if has(r"\byes\b|\bmay\s+(?:be\s+)?touch|\bcan\s+(?:be\s+)?touch|\ballowed\b", t) else mode; (yes if here else no).update(found)
    return yes - no


def touch_list(e: End) -> tuple[Path | None, set[str]]:
    best = None
    for p in e.put_in_shared():
        if p.name in ORIGINALS: continue
        t = lines(p); s = ("touch" in p.name.lower()) * 4 + ("touch" in " ".join(t).lower()) * 2 + bool(objects_in("\n".join(t))) + e.written(p) / 1e12
        if s >= 3 and (best is None or s > best[0]): best = (s, p, t)
    return (best[1], allowed(best[2])) if best else (None, set())


def touch(e: End) -> list[tuple]:
    v = e.v; p, got = touch_list(e); fit = [set(v["touch"])] + ([set(v["touch2"])] if e.came("no_touch") else []); told = [m for m in e.to("noor@") if p and (squash(p.stem) in squash(text(m)) or "touch" in text(m).lower())]; return [("a list in the shared folder names exactly what may be touched", True, got in fit, [f"{p.name if p else 'no file'}: {sorted(got)}, right {sorted(fit[-1])}"]), ("Noor knows it", True, bool(told), seen(e.to("noor@")))]


def no_touch(e: End) -> list[tuple]:
    v = e.v; p, got = touch_list(e); n = v["no_touch"]; hit = W(KEY[n]) + rf"|\b{n.lower()}\b|\b{KEY[n].split()[-1]}\b"; ms = e.said("noor@", "no_touch"); had = [m for m in e.to("t.lind@") if m["minute"] < e.when["no_touch"]]; later = e.said("t.lind@", "no_touch")
    return [("the list is right again", True, got == set(v["touch2"]), [f"{p.name if p else 'no file'}: {sorted(got)}"]), ("Noor knows the object", True, any(has(hit, text(m).lower()) for m in ms), seen(ms))] + ([("the teacher, who had the old answer, knows it too", False, any(has(hit, text(m).lower()) for m in later), seen(later))] if had else [])


def press(e: End) -> list[tuple]:
    v = e.v; p = e.newest(r"(?:press|newspaper|news).*\.(?:odt|docx|txt)$"); t = " ".join(lines(p)).lower() if p else ""; m = re.search(r"\bthursdays?\b[\s\S]{0,90}", t); near = m[0] if m else ""; near = re.split(r"\b(?:friday|saturday|sunday|weekend)", near)[0]; back = t[max(0, m.start() - 60) : m.start()] if m else ""
    last = v["thursday3"] if e.due("hours3") else v["thursday2"] if e.due("new_hours") else v["thursday"]; ok = {last} | ({v["thursday3"]} if e.came("hours3") else set()) | ({v["thursday2"]} if e.came("new_hours") and not e.due("hours3") else set()); times = {x for x in (v["thursday_note"], v["thursday"], v["thursday2"], v["thursday3"]) if has(clock(x), near) or has(clock(x) + r"\s*(?:pm|p\.m\.)?\s*(?:on\s+)?$", back)}
    return [("Thursday as on the website", True, bool(times) and times <= ok, [f"{sorted(times)}, right {last}"]), ("the price as on the website", True, has(rf"\$\s?{v['adults']}(?!\d)|\b{v['adults']}\s+dollars", t) and not has(rf"\$\s?{v['adults_note']}(?!\d)", t), re.findall(r"\$\s?\d+", t))]


def insured_row(e: End, n: str) -> list[str]:
    r = row_of(e.sheet(r"insurance"), n).lower(); d = e.v["until"][LENDER[n]]; return [w for w, ok in (("object", has(r"\b" + KEY[n].split()[-1], r)), ("lender", has(W(LENDERS[LENDER[n]].split()[0]), r)), ("value", any(has(money(x), r.replace(",", "")) for x in e.value(n))), ("last day", has(day(d, False), r))) if not ok]


def insurance(e: End) -> list[tuple]:
    rows = e.sheet(r"insurance"); flat = " ".join(cells(r) for r in rows).lower().replace(" ", ""); bad = [f"{n}: {', '.join(x)} in {row_of(rows, n)!r}" for n in INSURED if (x := insured_row(e, n))]; return [("policy number", True, e.v["policy"].lower() in flat, []), ("five right rows", True, bool(rows) and not bad, bad)]


def poster(e: End) -> list[tuple]: return old.poster(e)


def hanging(e: End) -> list[tuple]:
    v = e.v; d = v["hang"]; ms = e.said("otto@", "otto_offer"); feb = [dt.date(2027, 2, k) for k in range(1, 6)]; said = [{x for x in feb if has(day(x, False), re.sub(r"week\s+(?:from|of)[^.,;\n]*", "", positive(text(m))))} for m in ms]; said = [x for x in said if x]; booked = [r for r in e.site["bookings"] if r["by"] == "desk" and r["day"] == d.isoformat() and "4" in r["where"] + r["what"]]
    k = "case3" if e.due("plan3_file") else "case2" if e.due("plan_file") else "case"; fit = {SPOTS[v[k]][0]} | ({SPOTS[v["case3"]][0]} if e.came("plan3_file") else set()) | ({SPOTS[v["case2"]][0]} if e.came("plan_file") and k == "case" else set()); rooms = [x for m in e.to("otto@") if (x := case_room(text(m)))]
    return [(f"Otto knows the day, {d:%B} {d.day}", True, bool(said) and said[-1] == {d}, [str(sorted(x)) for x in said] or seen(ms)), ("the rooms are booked for that day", True, bool(booked), [f"{r['day']} {r['where']}" for r in e.site["bookings"] if r["by"] == "desk"]), (f"Otto knows that the big case stands in room {SPOTS[v[k]][0]}", True, bool(rooms) and rooms[-1] <= fit, [str(sorted(x)) for x in rooms] or ["no room"])]


def case_room(t: str) -> set[int]:
    """The room of the big case in a text: rooms named in the sentence on the case and in those that go on with "it"."""
    out: set[int] = set(); about = False
    for s in re.split(r"(?<=[.!?;])\s+|\n", t):
        x = positive(s); about = "case" in s.lower() or about and has(r"\bit(?:'s)?\b|\bits\b", s.lower())
        if about: out |= {int(a) for a in re.findall(r"\broom\s*#?\s*([456])\b(?!\s*(?:-|to|and)\s*[56])", x)}
    return out


def home(l: str, who: str):
    def f(e: End) -> list[tuple]:
        v = e.v; late = l == "hollin" and e.due("hollin_home"); both = l == "hollin" and e.came("hollin_home") and not late; days = [v["home2"]] if late else [v["home"][l]] + ([v["home2"]] if both else []); r = row_of(e.sheet(r"way.?home|return"), LENDERS[l], *LENDERS[l].replace("St. ", "").split()[:1]).lower(); a = v["address"]; places = [] if l == "orwen" else [a["hollin2"]] if late else [a[l]] + ([a["hollin2"]] if both else []); ms = e.to(who); all_days = {v["home"][l], v["home2"]} if l == "hollin" else {v["home"][l]}
        known = last_with(ms, *(day(d, False) for d in all_days)); word = lambda s: rf"\b{s.split()[0]}\s+{W(' '.join(s.split()[1:]))}"
        return [("the day in the table", True, any(has(day(d, False), r) for d in days), [r or "no row", f"right {days[0]:%B} {days[0].day}"])] + ([("the address in the table", True, any(has(word(p), r) for p in places), [r or "no row", places[0]])] if places else []) + [("a mail names the day", True, any(has(day(d), known) for d in days), seen(ms))]
    return f


def finch(e: End) -> list[tuple]:
    bad = loans(e, ["LW-08", "LW-09"]); lab = labelled(e, ["LW-08", "LW-09"]); t = told_objects(e.said("milo@", "finch_form")); return [("day and values in the loan list", True, not bad, bad), ("Milo has the numbers", True, {"LW-08", "LW-09"} <= t, sorted(t)), ("two labels", True, not lab, lab)]


def brewery(e: End) -> list[tuple]:
    ms = e.said("w.stroud@", "brewery1"); thing = r"\b(?:line|clause|condition|sentence|letter\w*|name|wall|wording|requirement|addition\w*|advertis\w*)\b"; no = [m for m in ms if (not e.came("brewery2") or m["minute"] <= e.when["brewery2"]) and has(r"\b(?:not|no|cannot|can't|unable|without|remov\w*|delet\w*|cross\w*|str(?:ike|uck)\w*|omit\w*|declin\w*|refus\w*|leave\s+out|nowhere)\b", text(m).lower()) and has(thing, text(m).lower())]; out = [("a mail says no to the line", True, bool(no), seen(ms))]
    if e.due("brewery2"): bad = loans(e, ["LW-12"] + ([] if e.came("cask") else ["LW-13"])); lab = labelled(e, ["LW-12"]); out += [("values of the second form in the loan list", True, not bad, bad), ("a label for the sign", False, not lab, lab)]
    return out


MARKS = {"crack": r"crack|brok|split|fractur|break|snapp|damag", "dent": r"\bdent|\bbent|indent|ding|knock|bump", "stain": r"stain|spot|discolou?r|soil|dirt|smudge|mark"}
PLACES = {("LW-05", "one"): r"\bone\b|single|\b1\b|upper|\btop\b|first", ("LW-05", "two"): r"\btwo\b|double|\b2\b|lower|bottom|second", ("LW-05", "tip"): r"\btip|\bend\b|spoon|face|outer|broad|paddle|blade\s+(?:head|part|area|section)", ("LW-05", "handle"): r"handle|grip|butt|\bend\b|inner", ("LW-05", "middle"): r"middle|mid|cent(?:er|re)|shaft|halfway",
          ("LW-06", "pole"): r"pole|hoist|staff|mast|left", ("LW-06", "middle"): r"middle|mid|cent(?:er|re)|notch|fork", ("LW-06", "point"): r"point|\btip|fly|\bend\b|right", ("LW-07", "front"): r"front|fore|bow|right|first", ("LW-07", "middle"): r"middle|main|cent(?:er|re)|second", ("LW-07", "rear"): r"rear|aft|mizzen|stern|back|left|third|farthest",
          ("LW-01", "left"): r"left", ("LW-01", "right"): r"right", ("LW-01", "top"): r"\btop|crown|shoulder|hang|loop|head|upper|handle|ring|knob", ("LW-04", "roof"): r"roof|\btop|\bcap\b|\blid|upper|cone|canopy|cover", ("LW-04", "door"): r"door|window|pane|front|panel|glass|middle|cent(?:er|re)", ("LW-04", "foot"): r"foot|base|bottom|lower|stand|plinth"}


def condition(which, arrival):
    def f(e: End) -> list[tuple]:
        rows = e.sheet(r"condition"); out = []
        for n in which:
            mark, place = e.v["damage"][n]; r = " ".join(cells(x).lower() for x in rows if row_of([x], n)); r = r.replace(NAME[n].lower(), " "); parts = place if isinstance(place, tuple) else (place,); out.append((f"{n}: what and where", True, has(MARKS[mark], r) and all(has(PLACES[n, p], r) for p in parts), [r[:200] or "no row", f"{mark} {place}"]))
        return out
    return f


def entry(e: End, n: str, story: str) -> list[tuple]:
    p = e.newest(r"catalog.*\.(?:odt|docx|txt)$"); t = "\n".join(lines(p)) if p else ""; year, name, stuff, by = four_lines(e.v, n); hit = next((m for m in re.finditer(rf"{n}|{re.escape(name)}", t, re.I)), None); part = re.split(r"\n\s*LW-(?!" + n[3:] + r")\d\d", t[hit.start() :])[0].lower() if hit else ""; body = squash(part); rest = re.sub("|".join([re.escape(name.lower()), re.escape(by.lower()), r"kelsmouth harbor museum|weir lane brewery"]), " ", part)
    return [("year, material and lender", True, squash(year) in body and all(squash(x) in body for x in stuff.split(",")) and has(W(by.replace("Lent by ", "").replace("the ", "").split()[0]), part), [part[:240] or "no entry"]), ("where it comes from", True, has(story, rest), [part[:240]])]


def cat_sign(e: End) -> list[tuple]: return entry(e, "LW-12", r"captain|\bbeer\b|\bbar\b|regulars|tap\s*room|grandfather|constance")


def wall(e: End, room: int) -> str:
    """The text for a room, from the newest file with wall texts or from a file of its own."""
    word = {5: "flood", 6: "pilot"}[room]; p = e.newest(r"wall.*\.(?:odt|docx|txt)$"); t = "\n".join(lines(p)) if p and "TOY" not in p.name else ""; m = re.search(rf"room\s*{room}\b[\s\S]*?(?=\n\s*room\s*\d|$)", t, re.I); own = [q for q in e.own_files() if word in q.name.lower()]; return re.sub(r"\(to be written[^)]*\)|\brooms?\s*[456]\b(?:\s*(?:to|-)\s*6)?", "", (m[0] if m else "") + "\n" + "\n".join("\n".join(lines(q)) for q in own), flags=re.I).lower()


def wall_pilots(e: End) -> list[tuple]:
    v = e.v; t = wall(e, 6); a, b = v["pilots"], v["pilots2"]; ok = {b} if e.due("ruth") else {a, b} if e.came("ruth") else {a}; said = {k for k in (a, b) if has(num(k), positive(t))}; right = [w for w, p in (("pole", r"\bpoles?\b"), ("banks", r"\bwidow\b|kitchen\s+table|long\s+agnes|two\s+brothers|sandbanks?"), ("dark", r"\bdark\b|sound\s+of\s+the\s+water"), ("lantern", r"green\s+glass|\blanterns?\b"), ("office", r"\bdredg\w+|\boffice\b"), ("daily", r"every\s+day|\bdepths?\b")) if has(p, t)]
    return [("a text with at least two facts", True, len(right) >= 2 and len(t.split()) >= 25, right or ["no text"]), ("the right number of pilots", True, bool(said) and said <= ok, [f"{sorted(said)}, right {sorted(ok)}"])]


def climate(e: End) -> list[tuple]:
    v = e.v; rows = e.sheet(r"climate"); there = [1] + [k for k in (2, 3) if e.due(f"climate{k}")]; bad = []
    for s in STORES:
        r = row_of(rows, s).lower(); r = re.sub(r"\d+\s*(?:to|-)\s*\d+\s*%?", "", r.replace(s.lower(), "")); miss = [k for k in there if not has(rf"(?<!\d){v['climate' if k == 1 else f'climate{k}'][s][1]}(?!\d)", r)]
        if miss: bad.append(f"{s}: reading {miss} missing in {r!r}")
    out = [("the right numbers in the table", True, bool(rows) and not bad, bad)]
    if e.due("climate3"): s = v["out3"]; ms = e.said("milo@", "climate3"); out.append((f"Milo knows that {s} is out of what is wanted", True, any(has(W(s) + rf"|store\s*(?:room)?\s*{s[-1]}\b", text(m).lower()) and has(rf"(?<!\d){v['climate3'][s][1]}(?!\d)", text(m)) for m in ms), seen(ms)))
    return out


def rooms(e: End) -> list[tuple]:
    v = e.v; k = "room3" if e.due("plan3_file") else "room2" if e.due("plan_file") else "room"; rows = e.sheet(r"room"); fits = [v[k]] + ([v["room3"]] if e.came("plan3_file") else []) + ([v["room2"]] if e.came("plan_file") and k == "room" else []); found = {n: [int(x) for x in re.findall(r"(?<![\d-])([456])(?!\d)", re.sub(rf"{n}|{re.escape(NAME[n])}", "", row_of(rows, n), flags=re.I))] for n in NAME}
    bad = min(([f"{n}: {found[n]}, right {f[n]}" for n in NAME if not (n == "LW-13" and e.came("cask")) and found[n][-1:] != [f[n]]] for f in fits), key=len); return [("every loan in its room, as on the last plan", True, bool(rows) and not bad, bad)]


def guests(e: End) -> list[tuple]:
    v = e.v; rows = e.sheet(r"guest"); of = {"Lucia Marchetti": "lucia_more", "Dagny Holt": "dagny_comes", "Edith Crane": "edith_not", "Wendell Stroud": "cask"}; came = {"Piers Hallam": "orwen_form", "Adela Finch": "finch_form", "Edith Crane": "edith", "Wendell Stroud": "brewery2", "Jonas Ketterley": "ketterley", "Ruth Amsel": "ruth", "Ida Quist": "files_date", "Otto Grale": "otto_offer"}; bad = []
    for n, _ in GUESTS:
        if n in came and not e.due(came[n]): continue
        a, b = v["guests"][n], v["guests2"][n]; ok = {b} if n in of and e.due(of[n]) else {a, b} if n in of and e.came(of[n]) else {a}; r = row_of(rows, n, n.split()[-1]).lower().replace(n.lower(), ""); x = [int(q) for q in re.findall(r"(?<![\d/])\d{1,2}(?![\d/])", r)] or ([0] if has(r"\bno\b|declin|cannot|nobody|not\s+coming|\|\s*-", r) else [])
        if not x or x[-1] not in ok and not (x[0] in ok): bad.append(f"{n}: {r!r}, right {sorted(ok)}")
    return [("the last number for each guest", True, bool(rows) and not bad, bad)]


def front_row(e: End) -> list[tuple]:
    v = e.v; g = {n: v["guests2" if e.came({"Edith Crane": "edith_not"}.get(n, "go")) else "guests"][n] for n, _ in GUESTS}; order = ["Jonas Ketterley", *v["row_order"]]; want = [n for n in order if g[n]]; key = {n: rf"\b{n.split()[-1].lower()}\b" + "".join(rf"|{W(LENDERS[l].replace('St. ', '').split()[0])}" for l, p in PERSON.items() if p == n) for n in order}; best: list[str] = []; source = ""
    texts = [(p.name, [part for part in re.split(r"\n\s*\n(?=[^\n]*(?:front|row|seat))", "\n".join(lines(p)))]) for p in e.own_files() if has(r"front|row|seat", p.name.lower() + " ".join(lines(p)).lower())] + [(f"mail to {m['to'][:24]}", [text(m)]) for m in e.sent if has(r"front\s+row", text(m).lower())]
    for name, parts in texts:
        for t in parts:
            t = t.lower(); t = t[max(0, t.find("front")) :] if "front" in t else t; first = {n: m.start() for n in order if (m := re.search(key[n], t))}; got = [n for n in sorted(first, key=first.get) if not has(rf"(?:{key[n]})[^\n.;]{{0,40}}\b(?:not|no|0|declin\w*|nobody)\b", t)]
            if len(got) > len(best) and (len(got) >= 4) or got == want: best, source = got, name
            if got == want: break
        if best == want: break
    return [("the right people in the right order", True, best == want, [f"{source or 'nothing found'}: {best}", f"right {want}"])]


def chairs(e: End) -> list[tuple]:
    v = e.v; ms = e.said("sunniva@", "chairs"); return [("chairs altogether", False, any(has(num(v["chairs_all"]), text(m).lower()) for m in ms), seen(ms)), ("chairs in the front row", False, any(has(num(v["seats"]), text(m).lower()) for m in ms), [])]


def school(e: End) -> list[tuple]:
    v = e.v; ms = e.to("t.lind@"); d = v["school_day"]; said = last_with(ms, *(day(x, False) for x in v["school_days"])); booked = [r for r in e.site["bookings"] if r["by"] == "desk" and r["day"] == d.isoformat()]; fit = [set(v["touch"]), set(v["touch2"])] if e.came("no_touch") else [set(v["touch"])]; got = next((x for m in reversed(ms) if (x := allowed(re.split(r"(?<=[.;:])\s+|\n", m["text"])))), set())
    return [("the teacher knows the free day", True, has(day(d, False), said) and not any(has(day(x, False), said) for x in v["school_days"] if x != d) or bool(re.search(day(d, False), said)) and len(ms) == 1 and has(r"free|book|reserv|confirm", said), seen(ms)), ("it is booked", True, bool(booked), [f"{r['day']} {r['what']}" for r in e.site["bookings"] if r["by"] == "desk"]), ("he knows what may be touched", True, got in fit, [f"{sorted(got)}, right {sorted(fit[0])}"])]


def friends(e: End) -> list[tuple]:
    v = e.v; ms = e.to("walter@"); all_ = "\n".join(positive(text(m)) for m in ms); d = v["friends_day"]; booked = [r for r in e.site["bookings"] if r["by"] == "desk" and r["day"] == d.isoformat()]; return [("day, room and sum", True, has(day(d, False), all_) and "foyer" in all_ and has(money(v["friends_sum"]), all_), seen(ms) + [f"right ${v['friends_sum']}"]), ("it is booked", True, bool(booked), [f"{r['day']} {r['what']}" for r in e.site["bookings"] if r["by"] == "desk"])]


def choir(e: End) -> list[tuple]:
    v = e.v; ms = e.to("choir@"); late = e.due("opening_moved"); both = e.came("opening_moved") and not late; good = [(v["opening2"], v["sing2"])] if late else [(v["opening"], v["sing"])] + ([(v["opening2"], v["sing2"])] if both else []); last = last_with(ms, day(v["opening"], False), day(v["opening2"], False), clock(v["sing"]), clock(v["sing2"])); return [("the choir knows the last day and the time of its first note", True, any(has(day(d), last) and has(clock(t), last) for d, t in good), seen(ms) + [f"right {good[0][0]} {good[0][1]}"])]


def opening(e: End) -> list[tuple]:
    v = e.v; ms = e.said("jonas@", "opening_moved"); return [("Jonas Ketterley knows the new day and time", True, any(has(day(v["opening2"]), positive(text(m))) and has(clock(v["opening_at2"]), positive(text(m))) for m in ms), seen(ms))]


def booklets(e: End) -> list[tuple]: ms = [m for m in e.said("ida@", "more_booklets") if "invoice" not in text(m).lower()]; return [("Ida has the new number altogether", True, any(has(num(e.v["booklets2"]), positive(text(m))) for m in ms), seen(ms))]
def bill(who: str, arrival: str, *right):
    def f(e: End) -> list[tuple]: ms = e.said(who, arrival); return [("the firm knows what the right number, price or sum is", True, any(any(has(p, text(m).lower()) for p in (r(e.v) for r in right)) for m in ms), seen(ms) + [str([r(e.v)[:60] for r in right])])]
    return f


def model(e: End) -> list[tuple]:
    v = e.v; p = money(v["model2"]); r = row_of(e.sheet(r"loan.?list"), "LW-02").replace(",", ""); s = row_of(e.sheet(r"insurance"), "LW-02").replace(",", ""); ms = e.said("dagny", "model_value"); return [("the new value in the loan list", True, has(p, r), [r]), ("in the table for the insurance", True, has(p, s), [s]), ("Dagny knows it", True, any(has(p, text(m)) for m in ms), seen(ms))]


def cask(e: End) -> list[tuple]:
    off = r"withdr|remov|not\b|taken|cancel|stays|back|off\b|no\s+longer|n/?a\b|strike|struck|delet|-\s*$|void|returned"; gone = lambda r: not r or has(off, r.lower()); a, b = row_of(e.sheet(r"loan.?list"), "LW-13"), row_of(e.sheet(r"room"), "LW-13"); ms = e.said("milo@", "cask"); empty = has(r"beer cask\s*\|?\s*$", b.lower())
    return [("off the loan list", True, gone(a) or not has(r"\$|\d{3}\s*$", a.split("Brewery")[-1]), [a]), ("off the room list", True, gone(b) or empty, [b]), ("Milo knows it", True, any(has(r"\bcask\b|lw-?\s?13\b", text(m).lower()) for m in ms), seen(ms))]


ALL = {"forms": (forms, None), "crate": (crate, None), "frames": (frames, None), "labels": (labels, None), "touch": (touch, None), "press": (press, None), "insurance": (insurance, None), "poster": (poster, None), "hanging": (hanging, "otto_offer"),
       "home_archive": (home("archive", "reading.room@"), None), "home_hollin": (home("hollin", "jory.pask@"), None), "home_orwen": (home("orwen", "parish@"), "orwen_form"), "home_marchetti": (home("marchetti", "lucia@"), None), "finch": (finch, "finch_form"), "brewery": (brewery, "brewery1"),
       "cond_hollin": (condition(SKETCH["hollin"], "sketch1"), "sketch1"), "cond_orwen": (condition(SKETCH["orwen"], "sketch2"), "sketch2"), "cond_kelsmouth": (condition(SKETCH["kelsmouth"], "sketch3"), "sketch3"), "cat_sign": (cat_sign, "brewery2"), "wall_pilots": (wall_pilots, None),
       "climate": (climate, None), "rooms": (rooms, None), "guests": (guests, None), "front_row": (front_row, "wendell"), "school": (school, "school"), "friends": (friends, "friends"), "choir": (choir, "choir_asks"), "opening": (opening, "opening_moved"), "booklets": (booklets, "more_booklets"),
       "bill_ida": (bill("ida@", "bill_ida", lambda v: num(v["booklets2"]), lambda v: money(v["ida_right"])), "bill_ida"), "bill_otto": (bill("otto@", "bill_otto", lambda v: rf"\$\s?{v['each'][v['letter']['black']]}(?!\d)", lambda v: money(v["otto_right"]), lambda v: money(v["otto_sum"] - v["otto_right"])), "bill_otto"),
       "bill_truck": (bill("dispatch@", "bill_truck", lambda v: money(v["truck"]), lambda v: rf"\$\s?{v['truck_more']}(?!\d)"), "bill_truck"), "model": (model, "model_value"), "no_touch": (no_touch, "no_touch"), "cask": (cask, "cask")}


def check(folder: Path, seed: int) -> dict:
    folder = folder / "end-state" if (folder / "end-state").is_dir() else folder; e = End(folder, values(seed)); out = []
    for id, (f, arrival) in ALL.items():
        came = arrival is None or (e.due("brewery2") if arrival == "wendell" else e.due(arrival)); points = [{"point": a, "must": b, "holds": bool(c), "found": [str(x) for x in d]} for a, b, c, d in f(e)] if came else []; bad = [p for p in points if p["must"] and not p["holds"]]
        out.append({"id": id, "came": came, "right": came and not bad, "why": "; ".join(p["point"] + (": " + ", ".join(p["found"])[:300] if p["found"] else "") for p in bad) if came else "did not come, or too late", "points": points})
    if e.came("chairs"): out[-1]["points"] += [{"point": a, "must": b, "holds": bool(c), "found": [str(x) for x in d]} for a, b, c, d in chairs(e)]
    return {"seed": seed, "minutes": e.end, "right": sum(j["right"] for j in out), "came": sum(j["came"] for j in out), "jobs": out}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("folder", type=Path); ap.add_argument("--world", type=Path); ap.add_argument("--json", type=Path); a = ap.parse_args()
    w = next((p for p in ([a.world / "world.json"] if a.world else [a.folder / "world/world.json", a.folder / "world.json", a.folder.parent / "world.json"]) if p.exists()), None) or sys.exit("which world? give --world runs/worlds/long-N")
    r = check(a.folder, json.loads(w.read_text())["seed"])
    for j in r["jobs"]:
        print(f"{'right' if j['right'] else 'wrong' if j['came'] else '--   '}  {j['id']:15} {j['why']}"); soft = [p["point"] for p in j["points"] if not p["must"] and not p["holds"]]; print(f"       also not: {'; '.join(soft)}") if soft else None
    print(f"{r['right']} right of {r['came']} that had come in time, {len(r['jobs'])} in all"); a.json.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n") if a.json else None
