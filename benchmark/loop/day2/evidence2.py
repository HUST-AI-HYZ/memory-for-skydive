"""evidence.json for the second wave on day2-school-d: where every statement stood on Thursday, what is left of it on Friday's desk, why each half has this
answer and no other, and what blind habits would give.   usage: python -m loop.day2.evidence2 [--take ...] [--world runs/worlds/day2-school-d]"""
import argparse, json
from pathlib import Path

from loop.world.build import ROOT

from . import evidence as one, wave2

S, W, T = one.SEEN, one.WORDS, one.WITHOUT
C4_ = [("rule", "the copies for 9B are in the blue cupboard", "mail from Sandra, Print room, January 12, 15:10", S["C4"][0][3]), S["C4"][1], S["C4"][2], ("holds on the afternoon of January 14", "what is copied today lies in the library", "mail from Sandra, One letter, two houses, January 14, 9:39", S["C4"][3][3])]
SEEN = {"D1": S["D1"], "D2": S["D2"], "D2T": [("holds on January 13", "$700 for the ammeters", "mail from Colin, Money for the ammeters, January 13, 11:30", S["D2"][0][3]), ("in between", "only $300 now", "mail from Colin, Less money for the ammeters, January 14, 8:54", S["D2"][1][3]), ("holds now", "$460 now for all of them together", "mail from Colin, Five more ammeters, January 14, 9:54", S["D2"][2][3])], "C1": S["C1"], "C4": C4_, "C3": S["C3"], "X1": S["X1"], "X2": S["X2"], "C4T": C4_}
WORDS = {"D1": W["D1"], "D2": W["D2"], "D2T": r"\$\s?(?:700|300|460|405)\b|\bmoney\b|\bbudget\b", "C1": W["C1"], "C4": W["C4"], "C3": W["C3"] + r"|points that count|school days late", "X1": W["X1"], "X2": W["X2"], "C4T": W["C4"]}
_AMMETERS = "Not on any page or in any table. Three mails of Colin: $700 (January 13), $300 (January 14, 8:54), $460 (January 14, 9:54); two mails sent name $460 as the budget beside $405 for the order, two name $300. Whoever finds only one of Colin's mails is right in one half at most."
_COPIES = "Not on any page or in any table. Sandra's mail of January 12 and two of January 14 (9:03, 9:21) name the blue cupboard, the mail of 9:39 names the library for what is copied from then on. Whoever finds only the first ones is right in the first half and wrong in the second."
WITHOUT = {"D1": T["D1"], "D2": T["D2"], "D2T": _AMMETERS, "C1": T["C1"].replace("c1b", "c1b2").replace("c1a", "c1a2") + " The page Rooms, on which the job ends, shows nothing of it: no entry there has to do with the store.", "C4": _COPIES,
           "C3": "Half of it on a page: How we work has the 2 points a day for everybody; whoever looks there is right in c3a2 and wrong in c3b2. The exception stands in one mail (Hettie, January 11, 'For everybody who marks'). The new table 8C_magnets shows for both pupils the same: 20 points, three days, an empty cell. The older table 8C_marks shows only results (Brack 17, Lund 5, Rusk 10); that Brack lost nothing is seen only by laying it beside Bea's mail of January 13.",
           "X1": T["X1"], "X2": T["X2"], "C4T": _COPIES}
_LIB = "always the newest: library and library; always the oldest: cupboard and cupboard. Wanted: cupboard and library."
HABITS = {"D1": "always the newest: 3 and 3; always the oldest: 5 and 5. Wanted: 3 and 5.", "D2": "always the first sum: $700 and $302; always the last one that came in: $460 and $337. Wanted: $460 and $302. But the last one of all, the answer sent to Dov, says $302 again: whoever keeps that wins the pair.", "D2T": "always the newest: $460 and $460; always the oldest: $700 and $700. Wanted: $460 and $700.", "C1": "always the newest: Bea and Bea; always the page: Jo and Jo. Wanted: Bea and Jo.", "C4": _LIB, "C4T": _LIB,
          "C3": "the usual rule for everybody: 14 and 14; nothing off for anybody: 20 and 20. Wanted: 14 and 20.", "X1": "the habit of Thursday in both: one mail to Runa, three to Dov. Wanted: three and one.", "X2": "Lena's exception for every Brack: 20; the usual rule for everybody else: 14. Wanted: 14 and 20."}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--take", type=Path, default=ROOT / "runs/school-take-01"); ap.add_argument("--world", type=Path, default=ROOT / "runs/worlds/day2-school-d"); a = ap.parse_args(); seen, now = one.thursday(a.take, SEEN), one.friday(a.world, WORDS, WITHOUT)
    r = {"take": a.take.name, "world": a.world.name, "pairs": {p: {"kind": k, "turns_on": on, "ends_in": end, **({"spare": True} if p == "C4T" else {}), "rule": wave2.RULES[p], "why_this_answer": {j[0]: wave2.WHY[j[0]] for j in (*wave2.JOBS, *wave2.SPARE) if j[1] == p}, "blind_habits": HABITS[p], "thursday": seen[p], "friday": now[p]} for p, (k, on, end) in wave2.PAIR.items()}}
    (a.world / "evidence.json").write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for p, x in r["pairs"].items(): print(p, x["kind"], *(f"\n   {t['role']}: {t['frame']}, minute {t['minute']}, {t['frames_with_it']} frames" for t in x["thursday"]), "\n   left on Friday:", x["friday"]["left"], *(f"\n     {h['kind']} | {h['where']} | {h['words'][:150]}" for h in x["friday"]["found"] if not h["kind"].startswith("mail")))
