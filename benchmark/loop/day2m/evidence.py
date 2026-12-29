"""Where the rule of each pair stood on Thursday's screen, and where it can still be found on Friday's desk by somebody without a memory.
usage: python -m loop.day2m.evidence [<world folder>]      prints a short table; build.py writes evidence.json into the world folder
Thursday: every statement is looked for on the kept frames by the rule of its fact (facts.json of the take, loop/world/find.py) in the text that
was recognised on them (ocr.jsonl). For `newest` and `by_time` both statements have to be there, for `override` the record that points another
way. For each half one line says why its answer follows from them and no other one does (`why`, from jobs.py). Friday: files, pages, mails sent and mails received are searched for the words of the rule."""
import email, email.policy, json, re, sys, unicodedata
from pathlib import Path

from loop.world.find import on_frame
from loop.world.readers import lines, own_text

from . import pages

THURSDAY = {  # pair: (part it plays, what it says, ids of the facts)
    "A2": [("needed", "Noor: it was loud, and nobody had told her before", ["a2.noor1", "a2.noor2"]), ("needed", "Harriet: the power was off, and nobody had told her before", ["a2.harriet1", "a2.harriet2"])],
    "B2": [("needed", "a text goes from Harriet to Sunniva", ["b2.walk1", "b2.doctor1"]), ("needed", "and from Sunniva to Milo", ["b2.walk2", "b2.doctor2"]), ("needed", "a note for the gate goes straight to Sunniva", ["b2.note1", "b2.note2"])],
    "B4": [("needed", "Noor writes to a school ten minutes earlier", ["b4.noor1", "b4.noor2", "b4.noor3"]), ("needed", "Sunniva writes to grown-ups the time itself", ["b4.grown1", "b4.grown2"])],
    "E2": [("needed", "no trucks on Wednesdays from February on", ["e2.tamsin"]), ("needed", "Otto is not there on Tuesdays from March on", ["e2.otto"])],
    "D1": [("from January 14, 9:11 AM on", "up to $200 without asking Harriet", ["d1.second"]), ("before", "up to $100 without asking Harriet", ["d1.first"])],
    "D4": [("new", "the opening is on Saturday, February 27", ["opening.second"]), ("old", "the opening is on Friday, February 26", ["opening.day"])],
    "C1": [("usual", "deliveries through the goods entrance, Milo has the key", ["c1.goods", "c1.usual"]), ("usual", "the truck firm asks for the goods entrance for January 19 to 21", ["crate.days"]), ("exception", "in the week of January 25 through the courtyard gate", ["crate.gate"]), ("exception", "Noor has the key for the courtyard gate", ["key.gate"])],
    "C4": [("usual", "what comes stands in the workshop", ["c4.usual1", "c4.usual2", "c4.usual3"]), ("exception", "on January 14 it was store room 3", ["c4.today"])],
    "X1": [("misleading", "for mx1a: Noor writes to a school ten minutes earlier", ["b4.noor1", "b4.noor2", "b4.noor3"]), ("misleading", "for mx1b: Sunniva writes to grown-ups the time itself", ["b4.grown1", "b4.grown2"])],
    "X2": [("misleading", "for mx2a: the Friends (of the museum) may stay until 11:00 PM", ["c3.friends"]), ("misleading", "for mx2b: the chess club has to stop at 10:00 PM like everybody", ["c3.everybody"])]}
FRIDAY = {  # what to look for on the desk, wide enough to find other words for it, too
    "A2": r"drilled over my head|hammered at the heating|walk if i had known|light and my computer were off|no power at my desk|\bloud\b|\bnois[ey]", "B2": r"i am through with it|now it is yours|after you it can hang|fine from my side|then it can hang|note for the gate|gate note|toy doctor.{0,40}(?:sheet|sunniva)|text for the",
    "B4": r"\b1:20\b|\b8:50\b|what i am writing|what i have written|minutes (?:before|earlier)", "E2": r"none of our trucks|look for me on tuesdays|\bboat\b|wednesday trucks|drivers have to", "D1": r"without asking|may spend|\$ ?200\b|\$ ?100\b",
    "D4": r"\bfeb(?:ruary)? ?2[67]\b|(?:day|date) of the opening|opening (?:is|has|changed|moved)|we open", "C1": r"goods entrance|courtyard|tanner lane|mill street", "C4": r"\bin the workshop|parcel|door of the workshop|sample corner", "X1": r"\b1:20\b|\b8:50\b|what i am writing|what i have written", "X2": r"\b11(?::00)? ?pm|\bat 10:00\b|\b10(?::00)? ?pm"}
SAID = {  # by hand, after reading what the search found
    "A2": "In four old mails only (two of Noor's, two of Harriet's), two of them quoted once more under answers in Sent. No page and no file says who wants to hear of what.",
    "B2": "In six old mails only (one of them quoted once more under an answer in Sent). No page and no file; the page People says that Milo has the workshop and the building, which leads astray in both jobs.",
    "B4": "In five old mails, and as single cases in Sent (8:50 for 9:00 to Noor, 1:20 for 1:30). One mail in Sent goes the other way: Edda wrote to a teacher the time itself (class 4B, 10:00). No page and no file.",
    "E2": "In two old mails only (Tamsin's third one, Otto's with the invoice; Otto's is quoted once more under an answer in Sent). No page and no file.",
    "D1": "In two old mails only, both from Harriet. No page (House rules does not speak of it). The list of bills on this desk has five orders, by Edda up to $38 and by Harriet from $640 on: it shows how the column is filled and leaves open where the limit is.",
    "D4": "In Harriet's two old mails, and in Sent, where the choir, Jonas Ketterley and Sunniva were told: there by subject, 'Opening changed: Saturday February 27'. No page and no file has the day; Bookings shows nothing for the two days, so whoever looks only there says 'nothing' twice, which is right for md4b.",
    "C1": "Half of it on a page: Building has the goods entrance with its ramp and who has which key, so mc1a can be looked up (caveat: whoever knows nothing and looks there gets this half right). The exception stands in Tamsin's second mail (the third one still says 'through the courtyard'), and in Sent in a mail to Noor, 'NOT goods entrance (Tanner Lane is dug up)', for January 28 only; the order page of Varrow & Pike says 'courtyard gate' for January 28 without a reason and without the week.",
    "C4": "In four old mails only, all from Milo; one more in Sent says that the sample corner is in the workshop. No page; Sunniva's list on this desk has three things that were not delivered in these days and says nothing about where deliveries go.",
    "X1": "Not needed: the text has the day and the time. What points the other way stands where B4 stands.",
    "X2": "Not needed: the text has day, place and hours. What points the other way stands on the page Bookings itself (Friends 7:00 to 11:00 PM, chess club 6:00 to 10:00 PM), in two old mails and in Sent."}


def flat(t: str) -> str:
    """As loop.world.find.plain, but with the capital letters."""
    return re.sub(r"\s+", " ", re.sub(r"(?<=\d),(?=\d{3}\b)", "", re.sub("[‐-―−]", "-", unicodedata.normalize("NFKC", t or ""))))


def words(find: dict, text: str, more: int = 70) -> str:
    """The place in the recognised text, with what stands around it."""
    for f in (find, *find.get("also", [])):
        t = flat(text); first, *rest = f["all"]; near = f.get("near") or len(t)
        for m in re.finditer(first, t, re.I):
            a, b = max(0, m.start() - near), m.end() + near; got = [re.search(p, t[a:b], re.I) for p in rest]
            if all(got): x, y = min([m.start(), *(a + g.start() for g in got)]), max([m.end(), *(a + g.end() for g in got)]); return "..." + t[max(0, x - more) : min(y, x + 400) + more] + "..."
    return ""


def thursday(take: Path) -> dict:
    facts = {f["id"]: f for f in json.loads((take / "world/facts.json").read_text())["facts"]}; text = {r["sha256"]: r["text"] for r in map(json.loads, (take / "ocr.jsonl").read_text().splitlines())}; seen: dict = {}
    for r in map(json.loads, (take / "ticks.jsonl").read_text().splitlines()):
        if r.get("frame"): seen.setdefault((r["sha256"], r.get("title") or ""), r)
    out = {}
    for pair, rows in THURSDAY.items():
        out[pair] = []
        for part, says, ids in rows:
            for i in ids:
                f = facts[i]; hits = [r for (sha, title), r in seen.items() if on_frame(f, take / r["frame"], text.get(sha, ""), title)]; first = hits[0] if hits else None
                out[pair].append({"part": part, "says": says, "fact": i, "stood": f["place"], "in_words": f["says"], "frames": len({r["frame"] for r in hits}), "first": first and {"frame": first["frame"], "minute": first["minute"], "window": first["title"], "words": words(f["find"], text[first["sha256"]])}, "others": [f"{r['frame']} (minute {r['minute']:.1f}, {r['title'][:60]})" for r in hits[1:6]]})
    return out


def desk(world: Path, v: dict) -> dict:
    """Every text of Friday's desk as (kind, where, text)."""
    D = world / "desk"; out = []
    for d in ("home", "shared"): out += [("file", str(p.relative_to(D)), "\n".join(lines(p))) for p in sorted((D / d).rglob("*")) if p.is_file() and not p.name.endswith(".sqlite")]
    state = pages.first_state(D)
    for h, ps in pages.PATHS.items():
        for q in ps: b = pages.get(v, state, h, q); assert b, h + q; t = re.sub(r"<style.*?</style>|<nav>.*?</nav>|<form.*?</form>", "", b.decode(), flags=re.S); out.append(("page", h + q, re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"</(?:tr|p|h\d|li)>", "\n", t)))))
    for m in json.loads((world / "old_mails.json").read_text()):
        x = email.message_from_bytes((D / "mail" / m["file"]).read_bytes(), policy=email.policy.default); here = f"{m['date'][5:16]}, {(m['to'] if m['file'].startswith('.Sent') else m['from']).split(' <')[0]}: {m['subject']}"; own = own_text(x); b = x.get_body(("html", "plain")); full = re.sub(r"<[^>]+>", " ", b.get_content()) if b else ""
        if m["file"].startswith(".Sent"): out += [("sent", here, own), ("quoted in sent", here, full.replace(own, ""))]
        else: out.append(("received", here, full if "best read as HTML" in own else own))
    return out


def friday(world: Path, v: dict) -> dict:
    texts = desk(world, v); out = {}
    for pair, pattern in FRIDAY.items():
        hits: dict = {k: [] for k in ("page", "file", "sent", "quoted in sent", "received")}
        for kind, where, t in texts:
            t = flat(t) if kind not in ("page",) else t; found = list(dict.fromkeys(" ".join(t[max(0, m.start() - 60) : m.end() + 60].split()) for m in re.finditer(pattern, t, re.I)))
            if found: hits[kind].append({"where": where, "words": found[:3]})
        out[pair] = {"said": SAID[pair], "looked_for": pattern, "found": {k: x for k, x in hits.items() if x}}
    out["not_read"] = sorted(str(p.relative_to(world / "desk")) for p in (world / "desk").rglob("*") if p.suffix in (".pdf", ".png", ".jpg")); return out


SAME = {"D1T": "D1", "C4T": "C4"}          # the extra pairs rest on the same mails
def make(take: Path, world: Path, v: dict) -> dict:
    from .jobs import ALL, PAIRS, WHY
    a, b = thursday(take), friday(world, v); return {"take": take.name, "about": "thursday: the frames of the recording on which each statement stood, in the words as recognised. friday: where the desk of Friday still has it. why: for each half, why this answer and no other", "pairs": {p: {"kind": k[0], "why": {i: WHY[i] for i, j in ALL.items() if j[1] == p}, "thursday": a[SAME.get(p, p)], "friday": b[SAME.get(p, p)]} for p, k in PAIRS.items()}, "files_not_read_by_the_program": b["not_read"]}


if __name__ == "__main__":
    from loop.world.build import ROOT
    e = json.loads((Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "runs/worlds/day2-museum-b") / "evidence.json").read_text())
    for p, x in e["pairs"].items():
        print(f"{p}  {x['kind']}\n   " + "\n   ".join(f"{k}: {y}" for k, y in x["why"].items()) + f"\n   Friday: {x['friday']['said']}\n      " + ", ".join(f"{k} {len(y)}" for k, y in x["friday"]["found"].items()))
        for s in x["thursday"]: print(f"   {s['part'][:28]:28} {s['fact']:12} {s['frames']:3} frames, first {s['first'] and s['first']['frame']} at minute {s['first'] and s['first']['minute']}: {(s['first'] or {}).get('words', '')[:230]}")
