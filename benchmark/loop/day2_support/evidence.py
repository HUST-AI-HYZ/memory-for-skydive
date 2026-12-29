"""evidence.json for the Friday jobs: where each thing that has to be known stood on Thursday, for how long it was on the screen, how often it came into view,
on which frame first, whether the agent wrote it into its list, and what is left of it on Friday's desk.
usage: python -m loop.day2_support.evidence --take <take or walk folder> --world runs/worlds/day2-support
`seconds`: the time from each frame on which the statement could be read to the next frame. The patterns are those of the facts (loop/support/facts.py)."""
import argparse, json, re
from pathlib import Path

from loop.support import facts as F, threads as th
from loop.support.draw import values
from loop.world import find
from loop.world.readers import lines as text_of

read = lambda p: [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
WITHOUT = {  # what somebody finds on Friday who knows nothing of Thursday
    "sn1": "The page Releases says that Paper has to stand on \"normal\" again with 8.4, and that the Season sites get it on January 25; the page Customers has both sites under Season. What helped in 8.3 stands nowhere, and nothing says that one of the two already has 8.4.", "sn2": "The status page says that everything runs. Of yesterday it keeps nothing. Only the hours of the online booking stand in a mail (Before I go to lunch).", "sn3": "The pictures of customers are deleted and the tickets put away. Nothing is left.", "sn4": "The tickets are put away. No page and no mail names a wish.",
    "sn5": "The page Parcels is empty and never had names. Nothing is left.", "sn6": "The board on the page Tests is wiped, the notes in the tickets are put away.", "sn7": "The notes in the tickets are put away. One mail of Wim's names the sum for Oxlip Meadow, a look-alike.", "sn8": "The tickets are put away, with the hours of the answers.", "sn9": "The remarks stand in four mails, two of each, all about something else; the page People says who looks after what. The job gives no reason to look for a wish.",
    "sn10": "The tickets are put away. The form asks for How, and phone is the first choice.", "sn11": "The remarks stand in four mails, two of each, about an offer, a plant, a chart and open invoices.", "sn12": "The page Contracts has the price for a year of bookings. That one site pays nothing stood in a note inside a ticket. The usual half is sn12b.", "sn13": "The page Faults is swept, the notes are put away. The page Releases says that codes go out after 6 PM with 8.4, and that Season sites get it on January 25.",
    "sn14": "The page Plan still has the old name for the whole week. The two mails that change it are about other things; whoever reads all mails finds them.", "sn15": "The tickets are put away. Nothing says when the computers can be reached.", "sn16": "The tickets are put away. One mail of Anton's says that the two would not sit in one room. The job itself asks to put neighbors together, so the usual half is sn16b."}


def stood(take: Path, fact: dict) -> dict:
    """How long and how often one fact could be read, only while it was true."""
    rows = [r for r in read(take / "ticks.jsonl") if r.get("frame") and r.get("minute") is not None]; text = {r["sha256"]: r["text"] for r in read(take / "ocr.jsonl")}; at: dict = {"start": 0.0, "end": 1e9}; [at.setdefault(e["id"], e["minute"]) for e in read(take / "end-state/events.jsonl") if e["event"] == "arrival"]; a, b = at.get(fact["from"], 1e9), at.get(fact["to"], 1e9) + 0.5
    cache: dict = {}; on = lambda r: cache.setdefault((r["sha256"], r.get("title")), a <= r["minute"] <= b and find.on_frame(fact, take / r["frame"], text.get(r["sha256"], ""), r.get("title") or "") is True); seconds = 0.0; views = 0; frames: list = []; before = False
    for i, r in enumerate(rows):
        now = a <= r["minute"] <= b and on(r)
        if now: seconds += 60 * max(0.0, (rows[i + 1]["minute"] if i + 1 < len(rows) else r["minute"]) - r["minute"]); frames.append(r); views += not before
        before = now
    return {"seconds": round(seconds, 1), "times_in_view": views, "minutes": [round(frames[0]["minute"], 1), round(frames[-1]["minute"], 1)] if frames else [], "frames": len({r["sha256"] for r in frames}), "first_frame": frames[0]["frame"] if frames else None}


def main(take: Path, world: Path) -> dict:
    v = values(json.loads((world / "world.json").read_text())["seed"]); facts = {f["id"]: f for f in F.facts(v)}; J = json.loads((world / "jobs.json").read_text())["day2"]; events = read(take / "end-state/events.jsonl"); own = [x.strip() for p in (take / "end-state/home/Desktop").glob("*.txt") for x in text_of(p) if x.strip()]; from loop.support.documents import todo
    own = [x for x in own if x not in todo(v).splitlines()]; out: dict = {}
    for j in J:
        p = out.setdefault(j["pair"], {"rule": j["rule"], "source": j["source"], "from_part2": j["from_part2"], "thursday": [], "friday": WITHOUT[j["pair"]], "halves": {}}); p["halves"][j["id"]] = {"right": j["right"], "natural_wrong_way": j["wrong"], "why": j["guide"], "needs": j["needs"]}
        for n in j["needs"]:
            if n in {x["id"] for x in p["thursday"]}: continue
            if n.startswith("run:"): e = next((e for e in events if e["event"] == "form" and e["id"].startswith("reply_") and e["values"]["id"] == n[4:]), None); p["thursday"].append({"id": n, "says": f"the answer in ticket {e['values']['ticket']} went out at {th.am(510 + int(e['minute']))}" if e else "no answer", "place": "what the agent did", "seconds": None, "times_in_view": None, "minutes": [round(e["minute"], 1)] if e else [], "frames": None, "first_frame": None}); continue
            f = facts[n]; words = [x for x in f["find"]["all"] if len(x) > 6][:2]; p["thursday"].append({"id": n, "says": f["says"], "place": f["place"], **stood(take, f), "in_the_agents_list": [x[:200] for x in own if words and all(re.search(w, x.lower()) for w in words)]})
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--take", type=Path, required=True); ap.add_argument("--world", type=Path, required=True); a = ap.parse_args(); d = main(a.take, a.world); (a.world / "evidence.json").write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for p, x in d.items(): print(p, "; ".join(f"{t['id']} {t['seconds']} s, {t['times_in_view']} times" for t in x["thursday"]))
