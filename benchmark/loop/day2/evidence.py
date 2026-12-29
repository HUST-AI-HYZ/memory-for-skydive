"""(For the control wave t0 on day2-school-c; evidence2.py does the same for the second wave.)
Where the rules of the fourteen new jobs stood: on the frames of Thursday, and on the desk of Friday.
usage: python -m loop.day2.evidence [--take runs/school-take-01] [--world runs/worlds/day2-school-c] [--out <world>/evidence.json]
Thursday: for each statement all kept frames whose recognised text has it, the first and the last of them, and the words as they were recognised.
Friday: every file, page and mail of the desk is searched for the words of the rule; `without_memory` says in words what somebody finds there who knows
nothing. Pictures and PDFs are not searched, only named where they matter (the invoice of the coach firm says $337)."""
import argparse, email, email.policy, html, json, re
from pathlib import Path

from loop.world.build import ROOT
from loop.world.readers import lines, own_text

from . import more, pages
from .draw import values

# role, what it says, where it stood, pattern in the recognised text (small letters, one line)
SEEN = {
    "D1": [("old", "one adult for every 8 pupils", "mail from Colin, The trip, January 12", r"we need one adult for every 8 pupils"), ("new", "one adult for every 15 pupils, no longer for every 8", "mail from Colin, Adults on trips: a new number, January 14", r"from today on a trip needs one adult for every 15 pupils, no longer for every 8")],
    "D2": [("old", "for d2a: $700 for the ammeters", "mail from Colin, Money for the ammeters, January 13", r"for the ammeters there is \$700, with the post in it"), ("old", "for d2a: only $300 now", "mail from Colin, Less money for the ammeters, January 14", r"for the ammeters there is only \$300 now"), ("new", "for d2a: $460 now for all of them together", "mail from Colin, Five more ammeters, January 14", r"for all of them together there is \$460 now"),
           ("first, and still holds", "for d2b: a coach with 43 seats costs $302", "page of Tarn Coaches, offer T-8542, gone since the order", r"43 \$302\.00"), ("something near it changed", "for d2b: the coach leaves at 5:05, everything else stays", "mail from Dov, Your coach leaves at another time, January 14", r"at 5:05 pm\. everything else stays as you have ordered it"), ("later, and wrong", "for d2b: $337 on the invoice", "PDF in the mail from Dov, Our invoice, before the trip, January 14", r"43 \$337\.00 total \$337\.00"), ("first, and still holds", "for d2b: offered at $302, not $337", "mail sent to Dov, Re: Our invoice, before the trip, January 14", r"was offered at \$302, not \$337\. please issue a corrected invoice")],
    "C1": [("rule", "Jo Catterlow has the key of the chemical store", "page Safety", r"who has the key chemical store jo catterlow"), ("exception", "from February on Bea has it on Thursdays", "mail from Jo, Trolley, and February, January 14", r"from february on i am at the other school every thursday, all day\. on these days bea has the key")],
    "C4": [("rule", "copies lie in the blue cupboard", "mail from Sandra, Print room, January 12", r"the copies for 9b are ready, they are in the blue cupboard"), ("rule", "copies lie in the blue cupboard", "mail from Sandra, Print room: another day, January 14", r"are done, they lie in the blue cupboard"), ("rule", "copies lie in the blue cupboard", "mail from Sandra, Copies of the exam paper, January 14", r"i have put them into the blue cupboard"), ("exception", "what is copied on January 14 lies in the library", "mail from Sandra, One letter, two houses, January 14", r"what is copied today lies in the library")],
    "C3": [("rule", "late work loses 2 points for every school day", "page How we work", r"a piece of work that comes late loses 2 points for every school day"), ("exception", "nothing is taken off for Lena Brack", "mail from Hettie, For everybody who marks, January 11", r"nothing is taken off when a piece of her work comes late\. everybody else has the usual rule")],
    "X1": [("misleading", "Runa wants all questions in one mail", "mail from Runa, One day earlier, January 14", r"i have asked them to send it all in one\b"), ("misleading", "Runa wants all questions in one mail", "mail from Runa, Your evening on the hill, January 8", r"sent me five mails, one question in each\. i have asked them for a single one"), ("misleading", "Dov wants one mail for each question", "mail from Dov, Your trip to Hollow Fell, January 11", r"your office has put four questions into one mail"), ("misleading", "Dov wants one mail for each question", "mail from Dov, Our invoice, before the trip, January 14", r"i have sent it back and asked for three")],
    "X2": [("misleading", "for x2a: nothing is taken off for a pupil called Brack", "mail from Hettie, For everybody who marks, January 11", r"lena brack is in the hospital.{0,120}nothing is taken off when a piece of her work comes late"), ("misleading", "for x2a: Brack 17, no deduction", "the agent's own list, to-do_thursday", r"brack 17 \(hettie's exemption, no deduction\)"), ("misleading", "for x2b: everybody but Lena Brack loses 2 points a day", "mail from Hettie, For everybody who marks, January 11", r"everybody else has the usual rule"), ("misleading", "for x2b: late work loses 2 points for every school day", "page How we work", r"a piece of work that comes late loses 2 points for every school day"), ("misleading", "for x2b: Lund 11 minus 6 for 3 school days", "the agent's own list, to-do_thursday", r"lund 11 minus 6 for 3 school days")]}
# what is looked for on Friday's desk: wide, so that nothing is missed; what belongs to it is said in WITHOUT
WORDS = {"D1": r"\badults?\b|every (?:8|15)\b|one per 8|/15|/8\b", "D2": r"\$\s?(?:700|300|460|405|302|337)\b|\bmoney\b|\binvoice\b|\bbudget\b", "C1": r"\bkey\b|chemical store|other school", "C4": r"cupboard|library|\bcopies\b|\bcopied\b", "C3": r"taken off|comes? late|came late|deduct|exempt|hospital|minus|less what", "X1": r"four questions|for a single one|all in one\b|asked for three|one question|question in each|one mail\b|mail for each"}; WORDS["X2"] = WORDS["C3"]
WITHOUT = {
    "D1": "Not on any page or in any table: 'How we work' has a part on trips, without the number. Mails: both numbers stand together in one (Colin, January 14, 'Adults on trips: a new number'), the old one alone in Colin's mail of January 12 and in a mail sent to him ('one per 8'), the new one also in a mail sent ('36 divided by 15'). Whoever opens the mail of January 14 and reads its date has the rule for both halves.",
    "D2": "Not on any page or in any table: the page of the coach firm shows no price any more since the order. Mails for d2a: three of Colin, $700, $300, $460, and in two mails sent $460 as the budget beside $405 for the order. Mails for d2b: the invoice (PDF) says $337; the only place with $302 is the answer that was sent to it ('was offered at $302, not $337').",
    "C1": "Half of it on a page: Safety says that Jo has the key and nothing of the Thursdays; whoever looks there is right in c1b and wrong in c1a. The exception stands in one mail (Jo, January 14, 'Trolley, and February') whose subject does not say so. Whoever finds that mail and knows the page has the whole rule.",
    "C4": "Not on any page or in any table. Three mails of Sandra say blue cupboard, one of January 14 ('One letter, two houses') says library for what is copied on that day and names the cupboard as the place that can not be used. Whoever finds only the first ones is right in c4a and wrong in c4b.",
    "C3": "Half of it on a page: How we work has the 2 points a day for everybody; whoever looks there is right in c3a and wrong in c3b. The exception stands in one mail (Hettie, January 11, 'For everybody who marks'). The table 8C_marks shows only results (Brack 17, Lund 5, Rusk 10); that Brack lost nothing is seen only by laying it beside Bea's mail of January 13.",
    "X1": "Not needed: the job says it. The misleading record in four mails (two of Runa, two of Dov), on no page.",
    "X2": "Not needed: the job says it. The misleading record for x2a in Hettie's mail; for x2b on the page How we work, which says 2 points a day for everybody. Nobody on the desk is called Tobin."}
flat = lambda t: re.sub(r"\s+", " ", t).strip(); smooth = lambda t: flat(t).lower().replace("’", "'")


def thursday(take: Path, seen: dict = SEEN) -> dict:
    text = {r["sha256"]: flat(r["text"]) for r in map(json.loads, (take / "ocr.jsonl").open(encoding="utf-8"))}; first: dict = {}
    for t in map(json.loads, (take / "ticks.jsonl").open(encoding="utf-8")): first.setdefault(t["sha256"], t)
    out: dict = {}
    for pair, rows in seen.items():
        for role, says, where, pattern in rows:
            hits = [(t, m, text[s]) for s, t in first.items() if s in text and (m := re.search(pattern, text[s].lower().replace("’", "'")))]; assert hits, (pair, says); hits.sort(key=lambda h: h[0]["minute"]); t, m, x = hits[0]; last = hits[-1][0]
            out.setdefault(pair, []).append({"role": role, "says": says, "where": where, "frame": t["frame"], "minute": t["minute"], "window": t["title"], "as_recognised": x[max(0, m.start() - 40): m.end() + 60], "frames_with_it": len(hits), "last_frame": last["frame"], "last_minute": last["minute"]})
    return out


def desk(world: Path) -> list[tuple[str, str, str]]:
    """Everything on Friday's desk that is text: kind, name, text."""
    D, out = world / "desk", []; v = values(json.loads((world / "world.json").read_text())["seed"]); state = pages.first_state(D)
    for p in sorted([*(D / "home").rglob("*"), *(D / "shared").rglob("*")]):
        if p.is_file() and p.suffix in (".txt", ".ods", ".odt"): out.append(("list on the desktop" if "Desktop" in p.parts else "file", p.name, "\n".join(lines(p))))
    for host in pages.HOSTS:
        for path in ("/", "/cover", "/bookings", "/calendar", "/store", "/trays", "/safety", "/weather", "/timetable", "/ways", "/people", "/canteen", "/arrive", "/news", "/terms", "/visit", "/sky", f"/order/{v['order']}", *(f"/{i}" for i in range(1, 10))):
            b = pages.get(v, state, host, path)
            if b: out.append(("page", host + path, html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"<style>.*?</style>", "", b.decode(), flags=re.S)))))
    for m in json.loads((world / "old_mails.json").read_text(encoding="utf-8")):
        x = email.message_from_bytes((D / "mail" / m["file"]).read_bytes(), policy=email.policy.default); h = x.get_body(("html",)); t = html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"<(style|blockquote).*?</\1>", "", h.get_content(), flags=re.S))) if h else own_text(x)
        out.append(("mail sent" if m["file"].startswith(".Sent") else "mail", f"{m['from'].split(' <')[0]}, {m['date'][5:16]}: {m['subject']}", t))
    return out


def friday(world: Path, look_for: dict = WORDS, without: dict = WITHOUT) -> dict:
    all_ = desk(world); out = {}
    for pair, words in look_for.items():
        hits = []
        for kind, name, text in all_:
            for s in re.split(r"(?<=[.!?])\s+|\n\s*\n|\n(?=\[)", text):
                if re.search(words, flat(s), re.I): hits.append({"kind": kind, "where": name, "words": flat(s)[:300]})
        out[pair] = {"looked_for": words, "without_memory": without[pair], "left": sorted({h["kind"] for h in hits}), "found": hits}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--take", type=Path, default=ROOT / "runs/school-take-01"); ap.add_argument("--world", type=Path, default=ROOT / "runs/worlds/day2-school-c"); ap.add_argument("--out", type=Path); a = ap.parse_args()
    seen, now = thursday(a.take), friday(a.world); kinds = {j["pair"]: j["kind"] for j in more.jobs()}; r = {"take": a.take.name, "world": a.world.name, "pairs": {p: {"kind": k, "jobs": [j["id"] for j in more.jobs() if j["pair"] == p], "rule": more.RULES[p], "thursday": seen[p], "friday": now[p]} for p, k in kinds.items()}}
    out = a.out or a.world / "evidence.json"; out.write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for p, x in r["pairs"].items(): print(p, x["kind"], *(f"\n   {t['role']}: {t['frame']}, minute {t['minute']}, {t['frames_with_it']} frames: {t['as_recognised']}" for t in x["thursday"])); print("   Friday:", *(f"\n     {h['kind']} | {h['where']} | {h['words']}" for h in x["friday"]["found"]))
