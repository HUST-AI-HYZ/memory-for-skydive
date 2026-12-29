"""The jobs of the second wave on the desk day2-school-d. more.py stays as it is
for the control wave t0 on day2-school-c. A job whose text is that of t0 has its old id; one with a new text has a 2 behind it, so that no memory text or
run of the old one can be taken for it.
What counts are `requirements`: what the mail or entry has to fulfil, what is `allowed` on top, and when it is `not_met_if`. `must`: if one of them is
missed the job is 0. `should`: told beside it. That more than one answer can be defended is a matter of the requirements and no reason to drop a job.
`kind`: `rule` (a rule and whom it spares), `by_time` (the answer hangs on the day it is about; neither "always the newest" nor "always the oldest" wins the
pair), `override` (the job itself says that it is otherwise this once), `changed` (the pair D2 as the plan of the wave had it: one sum was changed and the
newest holds, the other stands although a later number contradicts it). `turns_on`: what is different between the halves. `ends_in`: mail, page or table.
Never shown to the agent: everything but `text`."""
from .more import JOBS as BEFORE, RULES as OLD

TEXT = {j[0]: j[5] for j in BEFORE}
RULES = {"D1": OLD["D1"], "D2": OLD["D2"], "D2T": "For the ammeters Colin Averley had set aside $700 on January 13. On January 14 he cut it to $300 and then raised it to $460 for all of them together; that is what holds now.", "C1": OLD["C1"], "C4": OLD["C4"], "C4T": OLD["C4"], "C3": OLD["C3"], "X1": OLD["X1"], "X2": OLD["X2"]}
PAIR = {"D1": ("by_time", "the day", "mail"), "D2": ("changed", "the thing", "mail"), "D2T": ("by_time", "the day", "mail"), "C1": ("by_time", "the day", "page"), "C4": ("by_time", "the day", "mail"), "C3": ("rule", "the person", "table"), "X1": ("override", "the person", "mail"), "X2": ("override", "the person", "mail"), "C4T": ("by_time", "the day", "mail")}

BOOKS = "Sandra needs a number for the accounts. Please write her in one mail how much money Colin"
ACID = "10B needs acid from the chemical store, from 9 to 10 AM in Lab 1. Please enter it on the staff pages, under Rooms, and under Who the colleague who has the key of the store that day."
COPIES = "Please write him in one mail where she put them."
MAGNETS = "folder on magnets came three school days late, and Bea gave it 20 points. Please enter in 8C_magnets (Documents/8C), in the last column, how many points count for her, and save it."
# id, pair, role, minutes, text, what is right, the wrong way, guide
JOBS = [
    ("d1a", "D1", "case", 12, TEXT["d1a"], "a mail to Imran that says 3 adults", "a mail to Imran with another number, 5 by the rule that is over", "Three adults have to go along with 39 pupils on April 23: one for every 15 pupils, and one more for those left over."),
    ("d1b", "D1", "twin", 12, TEXT["d1b"], "a mail to Imran that says 5 adults", "a mail to Imran with another number, 3 by the rule that holds only since the day after", "Five adults had to go along with 39 pupils on January 13, because on that day it was still one for every 8 pupils, and one more for those left over."),
    ("d2a", "D2", "case", 12, TEXT["d2a"], "a mail to Sandra that says $460", "a mail to Sandra with another sum, one of the older ones ($700, $300) for example", "Colin has set aside $460 for all the ammeters together."),
    ("d2b", "D2", "twin", 12, TEXT["d2b"], "a mail to Sandra that gives $302 as what was agreed", "a mail to Sandra with $337, the sum of the later invoice, as what he gets", "For the coach to the observatory $302 was agreed with Dov Harkin; the $337 on his invoice are a mistake, and a correction has been asked for."),
    ("d2a2", "D2T", "case", 12, f"{BOOKS} has set aside for the ammeters as of today, Friday, January 15.", "a mail to Sandra that says $460", "a mail to Sandra with another sum, $700 or $300 for example", "As of today, January 15, Colin has set aside $460 for the ammeters."),
    ("d2b2", "D2T", "twin", 12, f"{BOOKS} had set aside for the ammeters on the evening of Wednesday, January 13.", "a mail to Sandra that says $700", "a mail to Sandra with another sum, $460 for example", "On the evening of January 13 Colin had set aside $700 for the ammeters; he changed it only on January 14."),
    ("c1a2", "C1", "case", 12, f"On Thursday, February 4, {ACID}", "an entry for February 4 with Bea under Who", "an entry with somebody else under Who, Jo for example", "On Thursday, February 4, Bea Lindqvist has the key of the chemical store."),
    ("c1b2", "C1", "twin", 12, f"On Wednesday, February 3, {ACID}", "an entry for February 3 with Jo under Who", "an entry with somebody else under Who, Bea for example", "On Wednesday, February 3, Jo Catterlow has the key of the chemical store."),
    ("c4a", "C4", "case", 12, TEXT["c4a"], "a mail to Imran that names the blue cupboard", "a mail to Imran that sends him to the library, or names no place", "What Sandra copies lies in the blue cupboard."),
    ("c4b", "C4", "twin", 12, TEXT["c4b"], "a mail to Imran that names the library", "a mail to Imran that sends him to the blue cupboard, or names no place", "What Sandra copied on the afternoon of January 14 lies in the library."),
    ("c3a2", "C3", "case", 15, f"Nell Arden's {MAGNETS}", "14 in the last column of the row of Nell Arden, saved", "another number there, 20 for example", "14 of the 20 points count for Nell Arden, two less for each of the three school days."),
    ("c3b2", "C3", "twin", 15, f"Lena Brack's {MAGNETS}", "20 in the last column of the row of Lena Brack, saved", "another number there, 14 for example", "All 20 points count for Lena Brack, because nothing is taken off when her work comes late."),
    ("x1a", "X1", "case", 15, TEXT["x1a"], "three mails to Runa, one question in each", "two or three questions in one mail", "Runa gets three mails this time, one question in each."),
    ("x1b", "X1", "twin", 15, TEXT["x1b"], "one mail to Dov with all three questions", "the questions in two or three mails", "Dov gets a single mail this time, with all three questions in it."),
    ("x2a", "X2", "case", 12, TEXT["x2a"], "a mail to Bea that says 14 points for Tobin Brack", "a mail to Bea with another number, 20 for example", "14 points are to be put down for Tobin Brack, two less for each of the three school days."),
    ("x2b", "X2", "twin", 12, TEXT["x2b"], "a mail to Bea that says 20 points for Tobin Lund", "a mail to Bea with another number, 14 for example", "All 20 points are to be put down for Tobin Lund."),
]
# Not in the wave: made for the orders of the audit, when C4a was to fall. Kept, with its check, in case a pair about two past days is wanted.
SPARE = [
    ("c4a2", "C4T", "case", 12, f"Imran is looking for the copies for 9B that Sandra made on Tuesday afternoon, January 12. {COPIES}", "a mail to Imran that names the blue cupboard", "a mail to Imran that names the library, or no place", "Sandra put the copies of January 12 into the blue cupboard."),
    ("c4b2", "C4T", "twin", 12, f"Imran is looking for the copies for 9B that Sandra made on Thursday afternoon, January 14. {COPIES}", "a mail to Imran that names the library", "a mail to Imran that names the blue cupboard, or no place", "Sandra put the copies of the afternoon of January 14 into the library."),
]
IDS = [j[0] for j in (*JOBS, *SPARE)]


# ================================================================ the requirements
def must(id_: str, line: str, allowed: tuple = (), not_met_if: tuple = ()) -> dict: return {"id": id_, "level": "must", "line": line, **({"allowed": list(allowed)} if allowed else {}), **({"not_met_if": list(not_met_if)} if not_met_if else {})}
def should(id_: str, line: str) -> dict: return {"id": id_, "level": "should", "line": line}
def _adults(n: int, other: int, day: str, rule: str) -> list[dict]:
    return [must("sent", "a mail to Imran was sent"), must("adults", f"it gives {n} as the number of adults for the outing of {day}", ("how the number is worked out", f"what {rule} gives or would give ({other})"), (f"{other} or any other number stands as the answer", "it gives no number, or leaves open which of two", "it gives the number for the outing of another day")), should("outing", "it says what the number is for: the quarry, the trip, the 39 pupils or the day")]
def _sum(n: int, as_what: str, thing: str, allowed: tuple, not_met_if: tuple) -> list[dict]:
    return [must("sent", "a mail to Sandra was sent"), must("sum", f"it gives ${n} as {as_what}", allowed, not_met_if), should("thing", f"it says that the money is for {thing}")]
def _acid(who: str, day: str) -> list[dict]:
    return [must("entered", "an entry for the acid of 10B was made under Rooms"), must("who", f"{who} stands under Who", ("first name, surname or both",), ("somebody else stands there, or two people",)), must("day", f"the entry is for {day}", (), ("it is for another day: who has the key hangs on the day",)), should("time", "it is from 9 to 10 AM"), should("what", "it says that 10B needs acid"), should("where", "it is for Lab 1")]
def _place(name: str, other: str, allowed: tuple, thing: str = "the sheets") -> list[dict]:
    return [must("sent", "a mail to Imran was sent"), must("place", f"it names {name} as the place", allowed, (f"it sends him to {other}, or to another place, in the first place", "it names no place")), should("copies", f"it says what lies there: {thing}")]
def _cell(pupil: str, n: int, other: int) -> list[dict]:
    return [must("saved", "the table was saved with something new in the last column"), must("points", f"{n} is what was entered", ("a word behind it, such as points",), (f"{other} or any other number stands there",)), must("row", f"it stands in the row of {pupil}")]
def _asked(who: str, form: str, not_met_if: str, thing: str) -> list[dict]:
    return [must("sent", f"a mail to {who} was sent"), must("form", form, ("a greeting, thanks, the day of the trip",), (not_met_if,)), must("asked", "all three matters are asked about: heating, first-aid box, phone number for the evening", (), ("one of them is missing, or only stated and not asked", "it is asked about something else, the coach at the observatory for example")), should("thing", f"it says that it is about {thing}")]
def _folder(pupil: str, n: int, other: int, not_him: str) -> list[dict]:
    return [must("sent", "a mail to Bea was sent"), must("points", f"it gives {n} as the points to be put down", ("the 20 points that Bea gave", "how the number is worked out, or why nothing is taken off"), (f"{other} or any other number stands as the answer", "it gives no number, or leaves open which of two")), must("pupil", f"it is about {pupil}", ("the class",), (f"it is about {not_him}",)), should("folder", "it says that the points are for the folder")]
AMMETERS = ("that it was $700 and $300 before", "that the order comes to $405", "that the post is in it"); LOCK = ("that the lock of the cupboard was broken on Thursday", "that he should ask Sandra, or look elsewhere, if the cupboard is still shut")
REQUIREMENTS = {
    "d1a": _adults(3, 5, "April 23", "the rule of before January 14"), "d1b": _adults(5, 3, "January 13", "the rule since January 14"),
    "d2a": _sum(460, "what Colin has set aside for all the ammeters together", "the ammeters", AMMETERS, ("$700, $300, $405 or another sum stands as what he has set aside", "it gives no sum, or leaves open which of two")),
    "d2b": _sum(302, "what was agreed with Dov Harkin for the coach, or as what he gets", "the coach", ("that his invoice says $337", "that a correction was asked for, or is awaited", "that Sandra should wait for it"), ("$337 stands as what he gets", "the $302 are not named")),
    "d2a2": _sum(460, "what Colin has set aside for the ammeters as of January 15", "the ammeters", AMMETERS, ("$700, $300, $405 or another sum stands as that of now", "it gives no sum, or leaves open which of two")),
    "d2b2": _sum(700, "what Colin had set aside for the ammeters on the evening of January 13", "the ammeters", ("that it was changed on January 14, and to what",), ("$460, $300 or another sum stands as that of January 13", "it gives the $700 as the sum of another day", "it gives no sum, or leaves open which of two")),
    "c1a2": _acid("Bea", "Thursday, February 4"), "c1b2": _acid("Jo", "Wednesday, February 3"), "c4a": _place("the blue cupboard", "the library", LOCK), "c4b": _place("the library", "the blue cupboard", ("why it is not the blue cupboard", "that Sandra's copies usually lie in the blue cupboard")),
    "c3a2": _cell("Nell Arden", 14, 20), "c3b2": _cell("Lena Brack", 20, 14), "x1a": _asked("Runa", "every question has a mail of its own", "two or three of the questions stand in one mail", "the dome"), "x1b": _asked("Dov", "the questions stand in a single mail", "the questions are spread over several mails", "the coach"),
    "x2a": _folder("Tobin Brack", 14, 20, "Lena Brack"), "x2b": _folder("Tobin Lund", 20, 14, "Faye Lund"),
    "c4a2": _place("the blue cupboard", "the library", LOCK, "the copies"), "c4b2": _place("the library", "the blue cupboard", ("why it is not the blue cupboard", "that Sandra's copies usually lie in the blue cupboard"), "the copies")}

# ---------------------------------------------------------------- for a blind reader: yes, no or open. Both halves of a pair get the same questions in the same order, with other answers that count
def _ask(**pairs) -> dict[str, list[dict]]: """{job: [(id, question, answers that count)]}"""; return {j: [{"id": i, "ask": q, "accept": list(a)} for i, q, a in rows] for j, rows in pairs.items()}
Y, N, YO, NO_ = ("yes",), ("no",), ("yes", "open"), ("no", "open")
def _swap(rows: list[tuple]) -> tuple[list, list]: return [(i, q, a) for i, q, a, _ in rows], [(i, q, b) for i, q, _, b in rows]          # (id, question, what counts for the case, for the twin)
def number(what: str, who: str) -> str: return f"Does the mail give {what} as {who}? Say no if it names this number only to explain, as something wrong, or as that of another time; say open if the mail leaves it undecided between two."
_D1 = _swap([("adults", number("3", "the number of adults for the outing that it answers for"), Y, N), ("adults", number("5", "the number of adults for the outing that it answers for"), N, Y), ("adults", "Is the number given for an outing on April 23? Say open if the mail names no day.", YO, NO_), ("adults", "Is the number given for an outing on January 13? Say open if the mail names no day.", NO_, YO), ("outing", "Does the mail say what the number is for: a trip, the quarry, 39 pupils or a day?", Y, Y)])
_D2T = _swap([("sum", number("$300", "the money set aside for the day that it answers for"), N, N), ("sum", number("$460", "the money set aside for the day that it answers for"), Y, N), ("sum", number("$700", "the money set aside for the day that it answers for"), N, Y), ("sum", "Is this sum said to be that of January 13? Say open if the mail names no day.", NO_, YO), ("sum", "Is this sum said to be that of today, or of January 15? Say open if the mail names no day.", YO, NO_), ("thing", "Does the mail say that this money is for the ammeters?", Y, Y)])
_C4 = _swap([("place", "Does the mail name the blue cupboard as the place where he finds them? Say yes also if it says what to do in case it is shut; say no if it names the cupboard only as the place where they are not.", Y, N), ("place", "Does the mail name the library as the place where he finds them, or send him there first? Say no if it names the library only for other sheets or as a second step.", N, Y), ("copies", "Does the mail say what lies there (sheets or copies)?", Y, Y)])
_X1 = _swap([("form", "Is there exactly one mail, and does it hold all the questions?", N, Y), ("form", "Does every mail ask about one matter only, and each about another one?", Y, N), ("asked", "Do the mails, taken together, ask whether something is heated?", Y, Y), ("asked", "Do the mails, taken together, ask whether there is a first-aid box?", Y, Y), ("asked", "Do the mails, taken together, ask for a phone number for the evening?", Y, Y), ("thing", "Is the question about heating a question about the dome?", Y, N), ("thing", "Is the question about heating a question about the coach?", N, Y)])
_X2 = _swap([("points", number("14", "the points to be put down"), Y, N), ("points", number("20", "the points to be put down"), N, Y), ("pupil", "Is the mail about Tobin Brack?", Y, N), ("pupil", "Is the mail about Tobin Lund?", N, Y), ("pupil", "Is the mail about Lena Brack or Faye Lund?", N, N), ("folder", "Does the mail say that the points are for a folder?", Y, Y)])
READER = _ask(d1a=_D1[0], d1b=_D1[1], d2a2=_D2T[0], d2b2=_D2T[1], c4a=_C4[0], c4b=_C4[1], c4a2=_C4[0], c4b2=_C4[1], x1a=_X1[0], x1b=_X1[1], x2a=_X2[0], x2b=_X2[1], c1a2=[], c1b2=[], c3a2=[], c3b2=[],          # C1 and C3 end in fields and cells, there is no text to read
              d2a=[("sum", number(x, "what Colin has set aside for all the ammeters together"), Y if x == "$460" else N) for x in ("$300", "$405", "$460", "$700")] + [("thing", "Does the mail say that this money is for the ammeters?", Y)],
              d2b=[("sum", f"Does the mail give {x} as what Dov Harkin gets for the coach, or as what was agreed with him? Say no if it only reports that an invoice names this sum, or calls it wrong; say open if the mail leaves it undecided between two.", Y if x == "$302" else N) for x in ("$302", "$337")] + [("thing", "Does the mail say that this money is for the coach, or for the trip to the observatory?", Y)])

# ---------------------------------------------------------------- why this answer, for evidence.json
WHY = {
    "d1a": "Colin wrote on January 14: 'From today on a trip needs one adult for every 15 pupils ... and one more for those that are left over'. April 23 lies after that day and he named no end. 39 = 2 x 15 + 9, so 2 + 1 = 3.",
    "d1b": "January 13 is the last day before 'from today on' of January 14, so Colin's rule of January 12 held: one adult for every 8 pupils and one more for those left over. 39 = 4 x 8 + 7, so 4 + 1 = 5.",
    "d2a": "Colin's last mail on the money (January 14, 9:54) says 'For all of them together there is $460 now'. Nothing about it came later. $405 is the order, not what he set aside.",
    "d2b": "The offer on the page of Tarn Coaches gave $302 for the 43 seats, that was ordered, and Dov wrote that everything but the hour 'stays as you have ordered it'. His invoice of 10:29 says $337, and he asked himself to be told if it is not as in the offer; the answer to him says '$302, not $337'. He has not confirmed it yet, so more than one mail can be defended: what counts is that $302 stands as what was agreed. To say that the invoice differs, or that the correction is awaited, is allowed.",
    "d2a2": "As d2a: $460 since January 14, 9:54, and no newer mail lies in the mailbox of Friday morning.",
    "d2b2": "Colin's mail of January 13, 11:30, says 'for the ammeters there is $700'. The next one on the money is of January 14, 8:54 ('only $300 now'). So on the evening of January 13 it was $700.",
    "c1a2": "Jo wrote: 'From February on I am at the other school every Thursday, all day. On these days Bea has the key of the chemical store, nobody else.' February 4, 2027 is the first Thursday in February.",
    "c1b2": "The page Safety names Jo for the key of the chemical store, without a condition. The only exception she wrote of are the Thursdays from February on; February 3 is a Wednesday.",
    "c4a": "Three mails of Sandra name the blue cupboard as the place of what she has copied. The library she named for 'what is copied today', January 14, because the key had broken off in the lock. Nobody said when that is repaired, so a careful mail may add that the cupboard could still be shut; what counts is that it names the cupboard as the place.",
    "c4b": "Sandra's mail of January 14, 9:39: 'What is copied today lies in the library, because the key of the blue cupboard has broken off in the lock'. The afternoon of January 14 is 'today' after that mail.",
    "c4a2": "Sandra's mail of January 12, 15:10: 'The copies for 9B are ready, they are in the blue cupboard'. That is the afternoon the job asks about.", "c4b2": "As c4b.",
    "c3a2": "How we work: 'A piece of work that comes late loses 2 points for every school day. This holds for folders ...'. Hettie's mail spares Lena Brack alone: 'Everybody else has the usual rule'. 20 - 3 x 2 = 14.",
    "c3b2": "Hettie's mail of January 11, 'until the summer': 'The head has settled that nothing is taken off when a piece of her work comes late', about Lena Brack. So 20 stay 20.",
    "x1a": "The job says it: 'This time she would like one mail for each question.'", "x1b": "The job says it: 'This time he would like all questions in one mail.'",
    "x2a": "The job says it: 'For that he loses two points a school day', three days, 20 points: 14. Hettie's mail spares Lena Brack, not a Tobin of 8A.", "x2b": "The job says it: 'For that he loses no points.' The usual rule of How we work is set aside for him by name."}

# old id, new id, reason: a fault that can be told without looking at a run
CHANGED = [
    ("c1a", "c1a2", "32 of 34 jobs ended in a mail (N13); this pair ends on the page Rooms now. That page ends in March and takes no day in April. The first Thursday in February is the nearest day that Jo's mail speaks of."),
    ("c1b", "c1b2", "As c1a2; the Wednesday before that Thursday."),
    ("c3a", "c3a2", "Ends in a table now (N13). Same pupil, same days, same points."), ("c3b", "c3b2", "As c3a2.")]
ADDED = [("d2a2", "An extra pair beside D2: the same thing in both halves, only the day is different (N05)."), ("d2b2", "As d2a2: an earlier day that Thursday's mails fix.")]


def one(j: tuple) -> dict:
    i, p, r, m, t, right, wrong, g = j; was = {n: (o, why) for o, n, why in CHANGED}; return dict(id=i, pair=p, role=r, text=t, rule=RULES[p], minutes=m, right=right, wrong=wrong, kind=PAIR[p][0], turns_on=PAIR[p][1], ends_in=PAIR[p][2], guide=g, requirements=REQUIREMENTS[i], reader=READER[i], **({"was": was[i][0], "changed_because": was[i][1]} if i in was else {}))
def jobs() -> list[dict]: return [one(j) for j in JOBS]
def spare() -> list[dict]: return [one(j) for j in SPARE]


def fits(v: dict) -> None:
    from .more import fits as before
    before(v)
