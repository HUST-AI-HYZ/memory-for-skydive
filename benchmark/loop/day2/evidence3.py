"""evidence.json for the harder candidates on day2-school-e: where each thing stood on Thursday and for how long, whether the agent wrote it into its list,
what is left of it on Friday's desk, why each half has this answer.   usage: python -m loop.day2.evidence3 [--take ...] [--world runs/worlds/day2-school-e]
`seconds`: half a second for every look of the recorder at which the statement was on the screen (looks one after the other, whether the picture changed or not)."""
import argparse, json, re
from pathlib import Path

from loop.world.build import ROOT

from . import evidence as one, harder

TEXT = {          # what it says, where it stood, pattern in the recognised text of one frame
    "n1": [("coaches with 36, 43, 51, 58 seats for $270, $302, $360, $387", "page of Tarn Coaches, offer T-8542; gone since the order at 8:47", r"36 \$270\.00 43 \$302\.00 51 \$360\.00 58 \$387\.00"), ("one adult for every 15 pupils, no longer for every 8", "mail from Colin, Adults on trips: a new number", r"one adult for every 15 pupils, no longer for every 8"), ("the smallest coach in which everybody has a seat, the adults too", "page How we work, also on Friday", r"the smallest coach in which everybody has a seat")],
    "n4": [("7A 11 groups 14 boxes, 9B 10 and 10", "page Trays, 'On the trolley now'; empty on Friday", r"class groups boxes 7a 11 14 9b 10 10")],
    "n5": [("chess club, 3:30 to 5:00 PM, Room 12, Nigel", "page Rooms; the line is gone on Friday, because its day is over", r"3:30 to 5:00 pm chess club room 12 nigel"), ("science club, 3:30 to 5:00 PM, Lab 1, Imran", "page Rooms, also on Friday", r"3:30 to 5:00 pm science club lab 1 imran")],
    "n6": [("Colin: 'Abel, 8C'", "mail from Colin, Comments: another limit", r"crossed it out and written \"?abel, 8c"), ("Colin: 'Faye, 8C'", "mail from Colin, Adults on trips: a new number", r"i have made .?faye, 8c"), ("Colin: 'Hana, 8C; Abel, 8C; Ben, 8C'", "mail from Colin, Comments for the reports", r"hana, 8c; abel, 8c; ben, 8c"), ("Sandra: 'Doyle, Jess'", "mail from Sandra, Print room: another day", r"put \"?doyle, jess"), ("Sandra: 'Tully, Ben'", "mail from Sandra, The old physics books", r"i have written .?tully, ben")],
    "n7": [("Jo: 'Lab 1, P2, Mon'", "mail from Jo, Two bottles without a label", r"made .?lab 1, p2, mon"), ("Jo: 'Lab 3, P5, Fri'", "mail from Jo, Trolley for tomorrow", r"it says .?lab 3, p5, fri"), ("Angus: 'Lab 2, Wed, P3'", "mail from Angus, New plan of the hall", r"written it anew: .?lab 2, wed, p3"), ("Angus: 'Lab 4, Thu, P1'", "mail from Angus, Plan of the hall, the last one", r"turned it into .?lab 4, thu, p1")],
    "n8": [("the evening is on Wednesday, March 17 now", "mail from Runa, One day earlier", r"one day earlier, on wednesday, march 17"), ("8A looks into eyes on Thursday, February 25", "page Rooms, also on Friday", r"thu, feb 25 10:00 to 11:40 am 8a, looking into eyes"), ("Jo has the key of the chemical store", "page Safety, also on Friday", r"who has the key chemical store jo catterlow"), ("from February on Bea has it on Thursdays", "mail from Jo, Trolley, and February", r"every thursday, all day\. on these days bea has the key"), ("the same in the agent's own words", "the agent's list", r"from february thursdays jo away")],
    "n9": [("no gas in Lab 3 until the summer", "mail from Angus, New plan of the hall", r"the gas in lab 3 stays off until the summer"), ("the blinds in Lab 1 are stuck until the summer", "mail from Bea, Two classes in one lab", r"do not count on the blinds in lab 1"), ("both in the agent's own words", "the agent's list", r"lab ?3 gas off until summer"), ("photographer in Lab 4 all day on February 9", "page Rooms, also on Friday", r"tue, feb 9 all day photographer, all classes lab 4")],
    "n10": [("Cora has her leg in plaster until April", "mail from Bertil Vance, Cora stays at home", r"has her leg in plaster until april"), ("Gus can not tell red from green", "mail from Elin Nairn, The form for Gus", r"the red ones and the green ones, and every basket was a mixture"), ("sports day is on March 9", "page Calendar, also on Friday", r"march 9 sports day")],
    "n11": [("only a folding wall between rooms 11 and 12", "page Rooms, at its foot, also on Friday", r"between rooms 11 and 12 there is only a folding wall"), ("9B in room 12 heard Bea's film in room 11", "mail from Imran, Break duty", r"now all of them know how frogs breathe\. bea had her film on in room 11")],
    "n12": [("question 7 of group B: A, not C; group A is right", "mail from Imran, Your test on circuits", r"the right letter is a, not c\. group a has other questions, there everything is right"), ("the same in the agent's own words", "the agent's list", r"imran's corrected key q7=a")]}
PICTURE = {          # window title; what is on it; where it was; how large the thing asked for is, in pixels of the screen of 1280 x 800, measured by hand
    "n2": [("solution_R.png", "a bottle with a blue cap, Solution R, the sign with a flame", "shared folder, labels; taken away by Jo", "picture 620 x 620, cap about 95 x 43, name 'Solution R' in letters 18 high"), ("solution_T.png", "a bottle with a black cap, Solution T, the sign with an exclamation mark", "shared folder, labels; taken away by Jo", "picture 620 x 620, cap about 95 x 43"), ("solution_K.png", "green cap", "the same, in the morning", "the same"), ("solution_M.png", "red cap", "the same, in the morning", "the same"), ("solution_V.png", "green cap", "the same", "the same")],
    "n3": [("tower-1.png", "a windmill with four sails on a hill", "shared folder, site; taken out by Sandra", "picture 700 x 520, the mill about 230 x 310"), ("tower-3.png", "a water tower: a large tank on three legs, on a hill", "shared folder, site; taken out by Sandra", "picture 700 x 520, the tower about 220 x 310"), ("tower-2.png", "a lighthouse with two red bands", "the same", "the same"), ("tower-4.png", "the observatory", "the same", "the same")]}
WORDS = {"n1": r"\$\s?(?:270|302|337|360|387)\b|\b(?:36|43|51|58)[ -]seat|every 15|smallest coach", "n2": r"\bcap\b|solution [KMRTV]\b", "n3": r"tower|\bmill\b|lighthouse", "n4": r"\b(?:7A|9B)\b|\btrolley\b|\bboxes\b", "n5": r"chess|science club", "n6": r"\b(?:Abel|Faye|Hana|Ben|Jess), 8C|Doyle, Jess|Tully, Ben|crossed it out|stays? at home|stay at home", "n7": r"Lab \d, (?:P\d|Mon|Tue|Wed|Thu|Fri)|P\d, Lab|on a box|note for the heater", "n8": r"March 1[78]\b|looking into eyes|\bkey\b|every Thursday", "n9": r"\bgas\b|\bblinds\b|Photographer|pupils at most", "n10": r"plaster|horse|red (?:ones|and)|green ones|Sports day", "n11": r"folding wall|room 1[125]\b|rooms 11", "n12": r"right letter|not C\b|Group A:|Group B:|Imran.*key"}
WITHOUT = {
    "n1": "The page of the offer shows no prices any more. $302 for the 43 seats stands in the mail sent to Dov, $337 on his invoice; the other three prices and sizes stand nowhere. The smallest coach and the adults stand on How we work and in Colin's mail. Without a memory the money can only be guessed, most likely $302.",
    "n2": "The drawings are gone and no text names a cap. The table bottles_03 has the five solutions with their signs, so somebody can only pick one of five.", "n3": "The pictures are gone. The mail sent to Sandra says '4, Moon', so tower-4 is the observatory; what the others show stands nowhere.",
    "n4": "The page Trays is empty. Jo's mails have the numbers of 7C, 11B, 8A and 10A, not those of 7A and 9B: look-alikes that a hurried reader may take.", "n5": "The line of the chess club stands nowhere any more; that of the science club stands on the page on which the job ends. The usual half of the pair is n5b.",
    "n6": "Who stays at home stands in the table 8C_trip_06. How the two want the names stands only in remarks in five mails about other things; the job gives no reason to look for it.", "n7": "Only in remarks in four mails about bottles, the trolley and the plan of the hall; the job gives no reason to look for it.",
    "n8": "The day of the trip stands in Runa's mail and in mails sent, that of 8A on the page Rooms. Safety names Jo for the chemical store; the Thursdays stand in one mail, 'Trolley, and February'. Without it n8a comes out right and n8b wrong. The usual half is n8a.", "n9": "Gas and blinds in one mail each, about the plan of the hall and about frogs. The page Rooms shows sizes and that Lab 4 is taken on February 9. Lab 1 is the first and largest one.",
    "n10": "One mail each, from a parent, about the trip and the evening. The calendar has the day of the sports day. The names of the pupils are in the job, so somebody who searches the mailbox for all three finds it.", "n11": "The sentence on the wall stands at the foot of the page Rooms, below the form, and in a remark of Imran's. The job names free rooms and ends in a table; it does not lead to that page.",
    "n12": "The letters at the end of 8C_test_circuits are those of before the correction. The correction stands in Imran's mail 'Your test on circuits' and shows in the file only by the points of group B in 8C_marks_03. The usual half is n12b."}


def looks(take: Path) -> tuple[list[dict], dict]:
    text = {r["sha256"]: one.smooth(r["text"]) for r in map(json.loads, (take / "ocr.jsonl").open(encoding="utf-8"))}; return [json.loads(l) for l in (take / "ticks.jsonl").open(encoding="utf-8")], text
def spans(hits: list[dict]) -> list[list[float]]:
    """From minute to minute, joined where less than ten seconds lie between two looks."""
    out: list = []
    for t in hits:
        if out and t["minute"] - out[-1][1] < 1 / 6: out[-1][1] = t["minute"]
        else: out.append([t["minute"], t["minute"]])
    return [[round(a, 2), round(b, 2)] for a, b in out]


def thursday(take: Path) -> dict:
    ticks, text = looks(take); out: dict = {}; tell = lambda says, where, hits, **more: {"says": says, "where": where, "frame": hits[0]["frame"], "seconds": round(len(hits) / 2, 1), "times_in_view": len(spans(hits)), "minutes": spans(hits)[:12], "frames": len({t["sha256"] for t in hits}), **more}
    for pair, rows in TEXT.items():
        for says, where, pattern in rows:
            hits = [t for t in ticks if re.search(pattern, text.get(t["sha256"], ""))]; assert hits, (pair, says); m = re.search(pattern, text[hits[0]["sha256"]]); x = text[hits[0]["sha256"]]; out.setdefault(pair, []).append(tell(says, where, hits, window=hits[0]["title"], as_recognised=x[max(0, m.start() - 40): m.end() + 60]))
    for pair, rows in PICTURE.items():
        for title, says, where, size in rows: hits = [t for t in ticks if title in t["title"]]; assert hits, title; out.setdefault(pair, []).append(tell(says, where, hits, window=hits[0]["title"], picture=title, size=size))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--take", type=Path, default=ROOT / "runs/school-take-01"); ap.add_argument("--world", type=Path, default=ROOT / "runs/worlds/day2-school-e"); a = ap.parse_args(); seen, now = thursday(a.take), one.friday(a.world, WORDS, WITHOUT)
    r = {"take": a.take.name, "world": a.world.name, "pairs": {p: {"source": how, "needs": what, "ends_in": end, "rule": harder.RULES[p], "why_this_answer": {i: harder.WHY[i] for i in (p + "a", p + "b")}, "natural_wrong_way": {i: harder.RIGHT_WRONG[i][1] for i in (p + "a", p + "b")}, "in_the_agents_list": any("agent's" in s["where"] for s in seen[p]), "thursday": seen[p], "friday": now[p]} for p, (end, how, what) in harder.PAIR.items()}}
    (a.world / "evidence.json").write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for p, x in r["pairs"].items(): print(p, x["source"], *(f"\n   {t['seconds']:7} s, {t['times_in_view']:3} times, {t['frame']}: {t['says'][:90]}" for t in x["thursday"]), "\n   left:", x["friday"]["left"])
