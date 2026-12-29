"""Where on Thursday's screen what a harder job needs could be read, on which frames and for how long, and what Friday's desk still has of it.
usage: python -m loop.day2m.harder_evidence [<world folder>]      prints a short table; harder_build.py writes evidence.json into the world folder
Looked for in the text that was recognised on the kept frames (ocr.jsonl); pictures by the title of their window, and each of them was looked
at by eye. Seconds: half a second for each look of the recorder. `stretches`: from minute to minute."""
import json, re, sys
from pathlib import Path

from .evidence import desk, flat
from .harder import ALL, PAIR, PAIRS

SCREEN = {  # pair: (for which half, what it says, pattern in the recognised text or title:<window>)
    "N1": [("a", "Unloading and carrying to the first floor: $340, on the offer page", r"carrying to the first floor.{0,12}340"), ("a", "the invoice has $375 in that line", r"carrying to the first floor.{0,30}375"), ("b", "a black frame costs $58", r"\*?B\*? \$ ?58|58 each|at \$ ?58"), ("b", "the invoice asks $86 a frame", r"plain black.{0,20}\$ ?86")],
    "N2": [("ab", "an invoice is due within 18 days", r"due within 18 days"), ("a", "the crate comes on January 28", r"come on Thursday, January 28|still on Thursday, January 28")],
    "N3": [("a", "store room 3 at 8:00 AM: 67 °F", r"8:00 AM\. Older.*Store room 3.{0,30}67 ?°"), ("b", "store room 1 at 11:00 AM: 68 °F", r"11:00 AM\. Older.*Store room 1.{0,30}68 ?°")],
    "N4": [("a", "Thu, Jan 14, volunteers, reading room, 11 people (the row at the top of the page Bookings)", r"Volunteers, monthly meeting"), ("b", "Fri, Jan 15, drawing class, room 1, 25 people", r"Fri, Jan 15.*Drawing class")],
    "N5": [("a", "the kite workshop on Fri, Jan 29", r"Fri, Jan 29.*Kite workshop"), ("a", "the kite workshop on Saturday, January 30", r"comes on Saturday, January 30|Sat, Jan 30"), ("b", "the opening on Friday, February 26", r"We open on Friday, February 26"), ("b", "the opening on Saturday, February 27", r"one day later, on Saturday, February 27")],
    "N6": [("a", "poster-2.jpg: a thick rope around a wooden post", r"title:poster-2\.jpg"), ("b", "poster-1.jpg: a beach at low tide", r"title:poster-1\.jpg")],
    "N7": [("a", "Ruth Amsel does not do stairs any more", r"do not do stairs"), ("b", "Adela Finch: 'my ears are not what they were'", r"ears are not what")],
    "N8": [("a", "the Marchettis' name may stand on the wall, only theirs", r"stand on the wall, next to what"), ("b", "a lender's name stands on the label and nowhere else", r"stands on the label and nowhere else")],
    "N9": [("ab", "no truck on Wednesdays from February on", r"on the road on Wednesdays"), ("ab", "Otto is not there on Tuesdays from March on", r"look for me on Tuesdays")],
    "N10": [("a", "the conservator is on a course until the end of next week", r"she is on a course until"), ("a", "she looked over the bell and the lantern", r"in what state the bell and the lantern"), ("b", "Milo looked over the ship", r"had a look at LW-07")],
    "N11": [("ab", "a booklet costs $0.92", r"\$ ?0\.92 each"), ("ab", "Edda may spend up to $200 without asking", r"\$ ?200 that you may")],
    "N12": [("a", "Otto: 12 x 18 x 30 for 30 long, 12 wide, 18 high", r"12 x 18 x 30"), ("a", "Otto: 9 x 26 x 40 for 40 long, 9 wide, 26 high", r"9 x 26 x 40"), ("b", "Tamsin: 38 x 20 x 52 for 52 long, 20 wide, 38 high", r"38 x 20 x 52"), ("b", "Tamsin: 33 x 16 x 60 for 60 long, 16 wide, 33 high", r"33 x 16 x 60")]}
FRIDAY = {"N1": r"\$ ?340\b|\$ ?375|\b375\b|\$ ?58\b", "N2": r"\b18 days\b|\bdue within\b|\bdays after\b|\bpay (?:until|after)\b", "N3": r"\d\d ?°|\btemperature\b", "N4": r"\bvolunteers?\b|\bdrawing class\b", "N5": r"\b(?:jan|january|feb|february) ?(?:26|27|29|30)\b", "N6": r"\bposter-?\d|\brope\b|\bbeach\b", "N7": r"\bstairs?\b|\bears?\b|\bhear", "N8": r"\bon the wall\b|\bon walls\b|\bnowhere else\b", "N9": r"\bon (?:tuesdays|wednesdays)\b", "N10": r"\bcourse\b|\bconservator\b|\bmast\b", "N11": r"\$ ?0\.92\b|\bwithout asking\b", "N12": r"\b\d+ x \d+ x \d+\b"}
SAID = {  # by hand, after reading what the search found
    "N1": "The offer is gone: the page shows the new day only. Nothing on the desk has $340. The invoice (a PDF in the inbox, not read by the search) has $375 in that line, and Edda's mail of Thursday in Sent says that the total is $35 too high and that she cannot tell which line it is. The $58 for a frame stand in Sent several times.",
    "N2": "Nothing says how long the truck firm gives. The invoice says 'Please pay after the delivery'. The new day of the delivery stands in mails and on the order page.",
    "N3": "The page Climate shows Friday's reading. Thursday's own table has the humidity of the three readings and no temperature.",
    "N4": "Bookings begins with Friday, so the row of Thursday afternoon is gone; the volunteers stand there only on February 4, in rooms 4 to 6. The notes on the river say that volunteers collect them 'in the reading room', which may help a guess. The drawing class stands on the page.",
    "N5": "January 29 stands nowhere any more. Noor's mails have January 28 and January 30. Both days of the opening stand in Harriet's mails and in Sent.",
    "N6": "The four pictures are gone. One mail in Sent says that poster-3 is the heron; nothing says what the others show.",
    "N7": "Each stands in one mail: Ruth's about a mistake in the notes on the pilots, Adela's with her form. The job names four people and gives no reason to look.",
    "N8": "House rules says that a lender's name stands on the label and nowhere else, which is wrong for the Marchettis alone. That stands in Harriet's mail 'Three more frames'.",
    "N9": "In Tamsin's mail 'another hour' and in Otto's with the invoice, once more quoted in Sent. The page on which the job is done shows nothing in either week.",
    "N10": "Who found it stands in the condition table. That the conservator is away stands in Tamsin's mail about another day for the crate, and once more in an answer in Sent; Corin's mail says only that she left for a course.",
    "N11": "The price stands in Ida's mails, on her invoice and in Sent. The limit stands in Harriet's mail 'Less money for frames and truck', and the old one in 'Back room'.",
    "N12": "In four mails, two of Otto's and two of Tamsin's, about other things. The two lists are empty."}


def thursday(take: Path) -> dict:
    text = {r["sha256"]: flat(r["text"]) for r in map(json.loads, (take / "ocr.jsonl").read_text().splitlines())}; ticks = [r for r in map(json.loads, (take / "ticks.jsonl").read_text().splitlines()) if r.get("frame")]; out: dict = {}
    for pair, rows in SCREEN.items():
        out[pair] = []
        for halves, says, p in rows:
            hit = [r for r in ticks if p[6:] and (re.search(p[6:], r.get("title") or "") if p.startswith("title:") else re.search(p, text.get(r["sha256"], ""), re.I))]; turns: list[list] = []
            for r in hit:
                if turns and r["minute"] - turns[-1][1] <= 0.1: turns[-1][1] = r["minute"]
                else: turns.append([r["minute"], r["minute"]])
            m = None if p.startswith("title:") or not hit else re.search(p, text[hit[0]["sha256"]], re.I); t = text.get(hit[0]["sha256"], "") if hit else ""; out[pair].append({"half": halves, "says": says, "seconds": len(hit) / 2, "frames": len({r["frame"] for r in hit}), "first": hit and {"frame": hit[0]["frame"], "minute": hit[0]["minute"], "window": hit[0]["title"], "words": "a picture, looked at by eye" if m is None else "..." + t[max(0, m.start() - 60) : m.start() + 160] + "..."}, "stretches": [f"{a:.1f} to {b:.1f}" for a, b in turns]})
    return out


def friday(world: Path, v: dict) -> dict:
    texts = desk(world, v); out: dict = {}
    for pair, p in FRIDAY.items():
        hits: dict = {}
        for kind, where, t in texts:
            t = flat(t); got = list(dict.fromkeys(" ".join(t[max(0, m.start() - 50) : m.end() + 50].split()) for m in re.finditer(p, t, re.I)))
            if got: hits.setdefault(kind, []).append({"where": where, "words": got[:3]})
        out[pair] = {"said": SAID[pair], "looked_for": p, "found": hits}
    return out


def make(take: Path, world: Path, v: dict) -> dict:
    a, b = thursday(take), friday(world, v); return {"take": take.name, "about": "thursday: on which frames what has to be known could be read, and for how many seconds. friday: what the desk still has of it", "pairs": {p: {"source": x[0], "facts": x[1], "without": {i: j[7] for i, j in ALL.items() if PAIR(i) == p}, "thursday": a[p], "friday": b[p]} for p, x in PAIRS.items()}}


if __name__ == "__main__":
    from loop.world.build import ROOT
    e = json.loads((Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "runs/worlds/day2-museum-c") / "evidence.json").read_text())
    for p, x in e["pairs"].items():
        print(f"{p}  {x['source']}, {x['facts']}: {x['friday']['said']}\n      " + ", ".join(f"{k} {len(y)}" for k, y in x["friday"]["found"].items()))
        for s in x["thursday"]: print(f"   {s['half']:2} {s['seconds']:6.1f} s {s['frames']:3} frames, first {s['first'] and s['first']['frame']}, {', '.join(s['stretches'][:5])}{' ...' * (len(s['stretches']) > 5)}: {s['says']}")
