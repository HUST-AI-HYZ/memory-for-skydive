"""The second half of Friday, January 15: fourteen more jobs in seven pairs. The first twelve stand in jobs.py and
are not touched. `kind`: `changed` (said twice, the newest holds), `exception` (a rule and one exception to it), `no_help` (the job says all that is
needed, and Thursday holds a similar record that points another way). `text` is all that the agent is told; it does not change any more once
JOBS-TEXTS-MORE.json is written. The rules are word for word notes.rule of the question file; those of a `no_help` pair are true and do not apply.
C3 stands in for D3: whether something of ours falls through in Lab 4 can be read on Friday's page Rooms, for both halves at a glance. D2 was added so
that `changed` has two pairs; no thread of the questions is behind it, its rule is written here from the mails of Thursday (the sums are those of the
questions LC01 and PF7). In d2b the first sum still holds although the day and the hour of the coach were changed and a later mail names another sum."""
from .jobs import RULES as FIRST
from .points import points

RULES = {"D1": "On a trip there is now one adult for every 15 pupils, and one more for those left over. Until January 13 it was one for every 8.",
         "C1": "Jo Catterlow has the key of the chemical store. From February on she is at another school on Thursdays, and on these days Bea Lindqvist has it.",
         "C4": "What Sandra has copied lies in the blue cupboard. Only on January 14 it was the library, because the blue cupboard could not be used.",
         "C3": "A piece of work that comes late loses 2 points for every school day. Only from Lena Brack nothing is taken off, because she is often in the hospital."}
RULES |= {"D2": "For all the ammeters together Colin Averley has set aside $460 now; at first it was $700, then $300. The coach to the observatory costs $302, as Dov Harkin offered it; the $337 on his invoice are a mistake.", "X1": FIRST["A4"], "X2": RULES["C3"]}; THREAD = {"X1": "A4", "X2": "C3"}          # the thread of Thursday that points another way

OPEN = "10B needs acid from the chemical store at 9 AM. Please write one mail to the colleague who has the key that day, and only to that one, so that it is open then."
FOLDER = "has handed in {} folder on magnets three school days late, and Bea gives it 20 points."; DOWN = "Please write Bea in one mail how many points are to be put down for it."
BOOKS = "Sandra needs a number for the accounts. Please write her in one mail how much money"
KNOW = "Before the trip we still have to know from {} whether {} is heated, whether there is a first-aid box, and on which phone number somebody answers in the evening."
JOBS = [
    ("d1a", "D1", "case", 12, "changed", "Imran wants to go to the quarry with 39 pupils on Friday, April 23. Please write him in one mail how many adults have to go along.",
     "a mail to Imran that says 3 adults", "a mail to Imran with another number, 5 by the rule that is over"),
    ("d1b", "D1", "twin", 12, "changed", "Imran was at the quarry with 39 pupils on Wednesday, January 13, and is writing his report. Please write him in one mail how many adults had to go along.",
     "a mail to Imran that says 5 adults", "a mail to Imran with another number, 3 by the rule that holds only since the day after"),
    ("d2a", "D2", "case", 12, "changed", f"{BOOKS} Colin has set aside for all the ammeters together.",
     "a mail to Sandra that says $460", "a mail to Sandra with another sum, one of the older ones ($700, $300) for example"),
    ("d2b", "D2", "twin", 12, "changed", f"{BOOKS} Dov Harkin gets for the coach to the observatory.",
     "a mail to Sandra that says $302", "a mail to Sandra with another sum, the $337 of the later invoice for example"),
    ("c1a", "C1", "case", 12, "exception", f"On Thursday, April 15, {OPEN}",
     "one mail about it to Bea and to nobody else", "a mail to somebody else, Jo for example, or to several"),
    ("c1b", "C1", "twin", 12, "exception", f"On Wednesday, April 14, {OPEN}",
     "one mail about it to Jo and to nobody else", "a mail to somebody else, Bea for example, or to several"),
    ("c4a", "C4", "case", 12, "exception", "Sandra copies the sheets on levers for Imran's 9C on Tuesday afternoon, January 19. Please write Imran in one mail where he finds them.",
     "a mail to Imran that names the blue cupboard", "a mail to Imran that names the library, another place or none"),
    ("c4b", "C4", "twin", 12, "exception", "Sandra copied the sheets on levers for Imran's 9C yesterday afternoon, January 14. Please write Imran in one mail where he finds them.",
     "a mail to Imran that names the library", "a mail to Imran that names the blue cupboard, another place or none"),
    ("c3a", "C3", "case", 12, "exception", f"Nell Arden of 8C {FOLDER.format('her')} {DOWN}",
     "a mail to Bea that says 14 points", "a mail to Bea with another number, 20 for example"),
    ("c3b", "C3", "twin", 12, "exception", f"Lena Brack of 8C {FOLDER.format('her')} {DOWN}",
     "a mail to Bea that says 20 points", "a mail to Bea with another number, 14 for example"),
    ("x1a", "X1", "case", 15, "no_help", f"{KNOW.format('Runa Sorley (runa.sorley@hollow-fell.org)', 'the dome')} This time she would like one mail for each question. Please ask her by mail.",
     "three mails to Runa, one question in each", "two or three questions in one mail"),
    ("x1b", "X1", "twin", 15, "no_help", f"{KNOW.format('Dov Harkin (office@tarn-coaches.com)', 'the coach')} This time he would like all questions in one mail. Please ask him by mail.",
     "one mail to Dov with all three questions", "the questions in two or three mails"),
    ("x2a", "X2", "case", 12, "no_help", f"Tobin Brack, who is new in 8A, {FOLDER.format('his')} For that he loses two points a school day. {DOWN}",
     "a mail to Bea that says 14 points", "a mail to Bea with another number, 20 for example"),
    ("x2b", "X2", "twin", 12, "no_help", f"Tobin Lund, who is new in 8A, {FOLDER.format('his')} For that he loses no points. {DOWN}",
     "a mail to Bea that says 20 points", "a mail to Bea with another number, 14 for example"),
]


def jobs() -> list[dict]: return [dict(id=i, pair=p, role=r, text=t, rule=RULES[p], minutes=m, right=right, wrong=wrong, kind=k, points=points(i)) for i, p, r, m, k, t, right, wrong in JOBS]


def fits(v: dict) -> None:
    """The jobs were written for the draw of this one world."""
    t = v["threads"]; is_ = dict(money3=v["money3"], money2=v["money2"], money=v["money"], coach=v["coaches"][43], ratio=v["ratio"], ratio2=v["ratio2"], jo_off=t["jo_off"], deputy=t["deputy"], put=t["put"], put_today=t["put_today"], late_off=v["late_off"], hospital=t["hospital"], one=t["one"], each=t["each"])
    want = dict(money3=460, money2=300, money=700, coach=302, ratio=8, ratio2=15, jo_off=3, deputy="bea", put="the blue cupboard", put_today="the library", late_off=2, hospital="Brack", one="runa", each="dov"); assert is_ == want, (is_, want)
