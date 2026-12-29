"""The files of the school's day: the list, the tables, the letter, the notes. Runs inside the desktop image (ods and odt of loop/world)."""
import datetime as dt, random

from loop.world.documents import HEAD, LINE, RIGHT, TITLE, ods, odt

from . import threads as th
from .draw import CANDIDATES, FORMS, FULL, J, NAME, NO, PARENT, PUPILS, SOLUTIONS, TOPICS, long

L = lambda t, **k: (t, dict(LINE, **k)); H = lambda *t: [(x, HEAD) for x in t]; blank = lambda **k: (None, dict(LINE, **k))


def todo(v: dict) -> str:
    return f"""Thursday, January 14 (I am on a course, today and tomorrow)

Consent forms for the trip that are still missing
They go into 8C_trip: the day of the mail, goes or stays, the number.
[ ] Lund
[ ] Orrin
[ ] Rusk
[ ] Vance
[ ] Nairn
[ ] Marsh
[ ] Arden

To do (files are in Documents/8C and Documents/11A, how we do things:
How we work, on the staff pages)
[ ] my lessons tomorrow: whoever takes one gets a mail with the class, the
    period, the room and the work. Who it is: page Cover. The work: work_friday
[ ] 8C, test: points of group B into 8C_marks. Their letters are on a sheet
    in the shared folder, the right ones at the end of my test
[ ] 8C, folders: the three late ones into 8C_marks, less what is taken off
    (Bea's mail, How we work, and what Hettie has written to all of us)
[ ] 11A, exam: who sits at which desk, from Angus's plan into 11A_seats
[ ] 8C_weather: two readings today. The page shows only the last one
[ ] ammeters with a needle or digital for 9A, {v["groups"]} groups, one for each.
    How many are missing? See page Store. Order them from Petra by mail,
    what we may spend is in Colin's mail
[ ] trip, coach: the free day (page Calendar) and the right size, on the page
    of Tarn Coaches. For 8C, 9C and the adults
[ ] trip, adults: tell Colin how many we need
[ ] trip, letter to the parents: 8C_letter. Fill the gaps, compare the rest
    with the page of the observatory
[ ] parents' evening: who comes, and at what time, into the last column of
    8C_trip. Whoever does not come gets a dash
[ ] worksheet for 8C, Tuesday, January 19: new file 8C_worksheet, from the
    scheme of work in the shared folder
[ ] 8C_comments: Hana Quill, Abel Orrin, Ben Tully. What I have noticed is in
    8C_notes, what Colin wants is in his mail
[ ] slips for the three trays of next week (page Trays): into tray_slips in
    the shared folder, made like the old ones
[ ] 8C_duty: the next two weeks, going on as it began
[ ] what the others want by mail, all day
[ ] last of all: look at the mail once more

Changed files get the next number, the old ones stay as they are.

Notes
"""


def marks(path, v: dict) -> None:
    r = random.Random(f"folders {v['seed']}"); rows = [[("8C, circuits: marks", TITLE)], [("Test: of 8. Folder: of 20.", dict(size="11pt", color="#666666"))], H("No.", "Name", "Group", "Test", "Folder")]
    for n, name in PUPILS: s = name.split()[1]; rows.append([L(n), L(name), L("A" if n < "8C-09" else "B"), L(v["marks_a"][s], align="start") if s in v["marks_a"] else blank(align="start"), blank(align="start") if s in v["folder"] else L(r.randrange(9, 21), align="start")])
    ods(path, "Marks", [2.6, 5.4, 2.4, 2.8, 2.8], rows, 0.72, grid=False)


def trip(path, v: dict) -> None:
    r = random.Random(f"days of forms {v['seed']}"); rows = [[("8C, trip to the observatory: forms; and the parents' evening, January 28", TITLE)], [], H("No.", "Name", "Form back", "Goes", "Emergencies", "Evening")]
    for n, name in PUPILS: s = name.split()[1]; rows.append([L(n), L(name), blank(date=True), blank(), blank(), blank()] if s in FORMS else [L(n), L(name), (J(r.randrange(8, 14)), RIGHT), L("no" if s == v["threads"]["hospital"] else "yes"), L(v["phone"][s]), blank()])
    ods(path, "Trip", [2.6, 5.0, 3.4, 2.4, 4.0, 3.2], rows, 0.72, grid=False)


def weather(path, v: dict) -> None: ods(path, "Weather", [4.6, 3.0, 3.4, 3.4], [[("8C, weather of January 14, from the roof", TITLE)], [], H("What", "Unit", "Reading 1", "Reading 2")] + [[L(a), L(b), blank(), blank()] for a, b in (("Temperature", "°F"), ("Wind", "mph"), ("Pressure", "inches"))], 0.76, grid=False)
def readings(path, v: dict) -> None: ods(path, "Readings", [3.4, 4.0, 6.0], [[("8C, current at eight voltages", TITLE)], [], H("Voltage", "Drawn by", "Note")] + [[L(f"{u} V"), L(x), blank()] for u, x in zip(range(1, 9), ("Orrin", "Quill", "Arden", "Tully", "Marsh", "Vance", "Doyle", "Pell"))], 0.76, grid=False)
def bottles(path, v: dict) -> None: ods(path, "Bottles", [4.0, 7.6, 4.4], [[("Bottles that need a new label", TITLE)], [], H("Bottle", "The sign warns of", "How full")] + [[L(f"Solution {s}"), blank(), blank()] for s in SOLUTIONS], 0.76, grid=False)


def books(path, v: dict) -> None:
    r = random.Random(f"books {v['seed']}"); rows = [[("8C, the old physics book", TITLE)], [], H("No.", "Name", "Book", "Back on")]; numbers = r.sample(range(101, 190), 16)
    for (n, name), b in zip(PUPILS, numbers): rows.append([L(n), L(name), L(b, align="start"), blank(date=True) if name.split()[1] in v["books"] else (dt.date(2026, 12, r.randrange(7, 19)), RIGHT)])
    ods(path, "Books", [2.6, 5.4, 2.6, 3.4], rows, 0.72, grid=False)


WEEKS = (dt.date(2026, 12, 7), dt.date(2026, 12, 14), J(4), J(11), J(18), J(25))
def duty(path, v: dict) -> None: ods(path, "Duty", [5.4, 5.0, 5.0], [[("8C, lab duty: two for every week", TITLE)], [], H("Week of", "First", "Second")] + [[L(f"{d:%B} {d.day}"), *((L(a), L(b)) if i < 4 else (blank(), blank()))] for i, (d, (a, b)) in enumerate(zip(WEEKS, th.duty(v)))], 0.76, grid=False)
def seats(path, v: dict) -> None: ods(path, "Seats", [5.0, 4.0], [[("11A, exam in the hall: desks", TITLE)], [("Row and number, like C2.", dict(size="11pt", color="#666666"))], H("Name", "Desk")] + [[L(n), blank()] for n in CANDIDATES], 0.76, grid=False)


KEY = lambda key: ",  ".join(f"{i} {x}" for i, x in enumerate(key, 1))
def test(path, v: dict) -> None:
    odt(path, [("T", "Test on circuits, 8C"), ("P", "Two groups, so that nobody looks to the left. Eight questions each, one letter is right."), ("H", "Group A"), ("P", "1. Which way does the current go through a lamp?  2. What does a switch do to the circle?  3. Which of the four drawings can not work?  4. What is an ammeter for?  5. to 8. see the drawings on the sheet."),
               ("H", "Group B"), ("P", "1. Where does the current go when the lamp is off?  2. Which wire is too much?  3. What happens when one lamp of two is taken out?  4. Which reading is larger?  5. to 8. see the drawings on the sheet."), ("H", "Right letters"), ("L", "Group A: " + KEY("BDACABDC")), ("E", "Group B: " + KEY(v["key"]))])


def letter(path, v: dict) -> None:
    odt(path, [("T", "To the parents of 8C"), ("P", "Dear parents,"), ("P", "8C goes to the Hollow Fell Observatory, together with 9C. The day is ____________."), ("P", "The coach leaves from the school gate at ______ PM. Please send your children in time, it does not wait."), ("P", f"The tour up there begins at {v['tour_note']} PM and lasts an hour and a half. Every pupil pays ${v['entry_note']}, please in an envelope with the name on it."), ("P", "A warm coat goes along, and shoes that may get wet. Lamps stay at home."), ("P", "Tessa Brindle")])


def comments(path, v: dict) -> None: odt(path, [("T", "Comments for the reports, 8C"), ("P", "One paragraph for each, like this one from last year:"), ("P", "Timo measures with care and helps others at the bench. He does not yet write down what he has seen.")])
NOTES = """8C, what I have noticed (for the reports)

Hana Quill
asks good questions, also when it is quiet. Hands in her work late or
not at all.

Abel Orrin
builds every circuit at the first try. Does not say why it works, he
shrugs.

Ben Tully
draws very clearly. Forgets the units, always.
"""


WORK = {"9A": "pages 3 and 4 in the green booklet, then the question on the blanket", "10B": "the table with the six liquids, only the first two columns", "7B": "draw eight moons and give each its name", "11A": "last year's paper, questions 1 to 5, without a calculator"}
def work(path, v: dict) -> None:
    from .draw import LESSONS
    odt(path, [("T", "Work for Friday, January 15"), *(x for c, p, r, topic in LESSONS for x in (("H", f"{c}, {topic}"), ("P", WORK[c][0].upper() + WORK[c][1:] + ".")))])
def old_papers(path) -> None: odt(path, [("T", "11A, old papers"), ("P", "2024: light and lenses. Too easy, everybody was finished after an hour."), ("P", "2025: springs. Question 4 had two right answers, never again."), ("P", "2026: heat. Fine, but too long.")])


def scheme(path, v: dict) -> None:
    topic, q = TOPICS[v["topic"]]; more = [t for t in TOPICS if t[0] != topic]
    odt(path, [("T", "Scheme of work: circuits, Year 8"), ("P", "Eight lessons. A worksheet has the topic as its title and the date below it, and then the tasks, numbered.")] + [x for n, day, t, note in (("1", "January 5", "What a circuit is", "No worksheet."), ("2", "January 7", "Lamps and symbols", "Five symbols, one drawing."), ("3", "January 12", "Measuring current", "The graph with eight readings."),
               ("4", "Tuesday, January 19", topic, f"Worksheet with {th_number(v['tasks'])} tasks. The first one is the question: {q} The last one is a drawing."), ("5", "January 21", more[0][0], "In pairs."), ("6", "January 26", more[1][0], "Goggles."), ("7", "February 2", more[2][0], "With the old fuse box."), ("8", "February 4", "Test", "Two groups.")) for x in (("H", f"Lesson {n}, {day}: {t}"), ("P", note))])
def th_number(n: int) -> str: return {4: "four", 5: "five", 6: "six"}[n]


def lines_of(sets) -> list[tuple[str, str]]: return [(k, t) for s in sets for k, t in zip("L" * (len(s) - 1) + "E", s)]
def slips(path, v: dict) -> None: odt(path, [("T", "Slips for the trays"), *lines_of(th.slip(v, *x) for x in th.OLD_SLIPS)])
def songs(path) -> None: odt(path, [("T", "Songs for the last day before the break"), ("P", "To a tune that everybody knows: The kettle is on, the fuse is gone, and nobody knows the reason."), ("P", "The second verse is still missing. Imran says that he has one, and that it can not be sung.")])
