"""evidence.json for Friday's candidates: where each thing that has to be known stood on Thursday, for how long and how often it was in view, whether the agent
wrote it down, why each half has this answer and no other, and what somebody without a memory finds on Friday's desk.
usage: python -m loop.day2_clinic.evidence --take <take with ticks.jsonl, frames and ocr.jsonl> [--world runs/worlds/day2-clinic]"""
import argparse, fnmatch, json, re
from pathlib import Path

from loop.clinic.check import End
from loop.clinic.documents import todo
from loop.clinic.draw import values
from loop.clinic.facts import facts
from loop.long.seen import lines, times
from loop.world.build import ROOT
from loop.world.find import on_frame
from loop.world.readers import lines as text_of

from .jobs import FACTS, PAIR, jobs

HABIT = {"n1": "the first free hour for both: right for one half; the hour without another dog for both: right for the other", "n2": "Rafe for the heavy one, a woman for the rabbit: wrong in both or right in one", "n3": "the lowest number for both: right in one half at most", "n4": "the address on the card for both: right in b; the meeting place for both: right in a", "n5": "ten or fourteen days for both: wrong in both; the same number for both: right in one", "n6": "the first free day for both: right in b", "n7": "the new number for both: right in b; nobody pays, or everybody pays: right in one half", "n8": "a guess: one of six", "n9": "the lowest number for both: right in one half at most",
         "n10": "the same form for both: right in one half at most", "n11": "a guess, or the price of another sack", "n12": "the first of the list, or a guess: right in one half at most", "n13": "ring up for both, or write for both: right in one half", "n14": "the newest price for both: right in b; the old one for both: right in a", "n15": "the days of the rota for both: right in a; the newest days for both: right in b", "n16": "the weight on the card for both: wrong in both"}
WORDS = {"n1": r"\bfor a setter\b|\bin front of a hutch\b", "n2": r"\blead door\b|\blong ears in it\b|\bwent crack\b", "n3": r"\bkennels?\b.{0,60}\b(?:dog|cat)", "n4": r"\bdug up\b", "n5": r"\bstitches\b", "n6": r"\bto sea\b|\bcellar\b", "n7": r"\bcalls? off\b.{0,60}\bhours\b", "n8": r"\bnotch\b|\bwhite tip\b|\bwhite paw\b|\bkink\b|\beye shut\b|\blong whiskers\b", "n9": r"\blatch\b|\bskating rink\b|\bbegun to drip\b|\blearned to lean\b|\bshivers\b", "n10": r"\bnew label\b|\brubbed it out\b|\bslip with\b", "n11": r"\ba sack\b|Old Harbor|Quiet Hour", "n12": r"\bwaited longest\b|\bwaiting for a place\b", "n13": r"\bheard the bell\b|\bswim before\b", "n14": r"\byearly shot, dog\b", "n15": r"\bmy course\b|\bgrooming\b", "n16": r"\bpepper\b.{0,40}\blb\b"}


def thursday(take: Path, v: dict) -> dict[str, dict]:
    """Per fact: the first frame, the minutes at which it came into view, how many seconds it was in view in all, on how many frames."""
    F = {f["id"]: f for f in facts(v)}; want = {p: [i for x in ids for i in F if fnmatch.fnmatchcase(i, x)] for p, ids in FACTS.items()}; rows = [r for r in lines(take / "ticks.jsonl") if r.get("frame") and r.get("minute") is not None]; text = {r["sha256"]: r["text"] for r in lines(take / "ocr.jsonl")}; at = times(take); known: dict = {}; end = max(r["minute"] for r in rows); out = {}
    for i in {i for x in want.values() for i in x}:
        f = F[i]; a = at.get(f["from"], 1e9); b = 1e9 if f.get("stays") else at.get(f["to"], 1e9) + 0.5; on = []; secs = 0.0; first = None; frames = set()
        for n, r in enumerate(rows):
            if not a <= r["minute"] <= b: continue
            k = (i, r["sha256"], r.get("title"))
            if k not in known: known[k] = bool(on_frame(f, take / r["frame"], text.get(r["sha256"], ""), r.get("title") or ""))
            if known[k]:
                frames.add(r["sha256"]); first = first or r["frame"]; stay = (rows[n + 1]["minute"] if n + 1 < len(rows) else end) - r["minute"]; secs += min(stay, 1.0) * 60
                if not on or r["minute"] - on[-1][1] > 0.4: on.append([r["minute"], r["minute"]])
                on[-1][1] = r["minute"]
        out[i] = {"fact": i, "says": f["says"], "place": f["place"], "first_frame": first, "minutes": [round(x, 1) for x, _ in on], "times_in_view": len(on), "seconds": round(secs), "different_frames": len(frames)}
    return {p: [out[i] for i in ids] for p, ids in want.items()}


def friday(world: Path) -> dict[str, list[str]]:
    """What a search of the whole desk for the telling words finds: mails and files. The pages are described in PAIR."""
    import email, email.policy
    out: dict[str, list[str]] = {p: [] for p in WORDS}
    for p in sorted((world / "desk").rglob("*")):
        if not p.is_file() or ".thunderbird" in p.parts: continue
        if "mail" in p.relative_to(world / "desk").parts[:1]: m = email.message_from_bytes(p.read_bytes(), policy=email.policy.default); b = m.get_body(("plain", "html")); t = f"{m['Subject']} {b.get_content() if b else ''}"; w = f"mail from {str(m['From']).split(' <')[0]}: {m['Subject']}"
        elif p.suffix in (".ods", ".odt", ".txt"): t = " ".join(text_of(p)); w = f"file {p.relative_to(world / 'desk')}"
        else: continue
        t = re.sub(r"<[^>]+>|\s+", " ", t); [out[k].append(w) for k, x in WORDS.items() if re.search(x, t, re.I)]
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--take", type=Path, required=True); ap.add_argument("--world", type=Path, default=ROOT / "runs/worlds/day2-clinic"); a = ap.parse_args(); v = values(json.loads((a.world / "world.json").read_text())["seed"]); T, D = thursday(a.take, v), friday(a.world); J = jobs(v); end = a.take / "end-state"; e = End(end, v); old = set(todo(v).splitlines()); own = " ".join(x for p in {*e.own_files(), *(end / "home/Desktop").glob("*.txt")} for x in text_of(p) if x not in old)
    r = {"take": a.take.name, "world": a.world.name, "pairs": {p: {"kind": k, "ends_in": where, "source": src, "needs": needs, **({"thread": th} if th else {}), "why_this_answer": {j["id"]: j["why"] for j in J if j["pair"] == p}, "without_memory": blind, "blind_habits": HABIT[p], "thursday": T[p], "in_the_agents_files": bool(re.search(WORDS[p], own, re.I)), "friday": D[p]} for p, (k, where, src, needs, blind, th) in PAIR.items()}}
    (a.world / "evidence.json").write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for p, x in r["pairs"].items(): print(p, x["kind"], *(f"\n   {f['fact']}: {f['seconds']} s, {f['times_in_view']} times, first {f['first_frame']}" for f in x["thursday"]), "\n   in the agent's own files:", x["in_the_agents_files"], "\n   on Friday's desk:", "; ".join(x["friday"]) or "nothing")
