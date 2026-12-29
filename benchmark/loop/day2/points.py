"""How complete a job is: 2 to 4 points for each of the 26 jobs, which check.py finds in the end state (`points` in its output, `met` true, false or
null, null = to be read by hand). They stand beside the verdict and do not change it; `right` and all points met are the same thing.
The first point is always that the thing asked for exists at all. The one with `rule` is met only if the rule was followed: the rule that a memory can
know, or for `no_help` the one that stands in the job itself. What the check calls "beside the point" (the number of groups on a line, a class that
an entry does not name) is no point, because `right` never asked for it. Never shown to the agent. Fixed on 27 December 2026, before any paid run
of the second half; for the first twelve jobs written after their runs had been counted."""


def mail(about: str, who: str, holds: str) -> list[tuple]: return [("sent", f"a mail about {about} was sent"), ("one_only", "it went to one person only"), ("person", f"it went to {who}", True), ("content", f"it says {holds}")]
def asked(who: str, form: str) -> list[tuple]: return [("sent", f"a mail to {who} was sent"), ("asked", "all three questions are asked"), ("form", form, True)]
SINGLE, EACH = "the questions stand in a single mail", "every question has a mail of its own"
def line(cls: str, n: int) -> list[tuple]: return [("entered", "a line stands in the table for Monday"), ("class", f"it is a line for {cls}"), ("boxes", f"it has {n} boxes", True)]
def lab(name: str) -> list[tuple]: return [("entered", "an entry was made under Rooms"), ("day", "it is for Friday, March 12"), ("lab", f"it is in {name}", True)]
def adults(n: int) -> list[tuple]: return [("sent", "a mail to Imran was sent"), ("number", "it says how many adults"), ("adults", f"it says {n} adults", True)]
def money(n: int) -> list[tuple]: return [("sent", "a mail to Sandra was sent"), ("sum", "it says one sum of money"), ("right_sum", f"it says ${n}", True)]
def place(name: str) -> list[tuple]: return [("sent", "a mail to Imran was sent"), ("sheets", "it speaks of the sheets"), ("place", "it names one of the two places where Sandra leaves copies"), ("right_place", f"it names {name}", True)]
def folder(pupil: str, n: int) -> list[tuple]: return [("sent", "a mail to Bea was sent"), ("pupil", f"it speaks of {pupil} and of no other pupil with that name"), ("number", "it says one number of points"), ("points", f"it says {n} points", True)]


POINTS = {
    "a2a": mail("the smell", "Nigel", "that it is on Wednesday"), "a2b": mail("the water", "Bea", "that it is on Wednesday, and the hour"), "a4a": asked("Runa", SINGLE), "a4b": asked("Dov", EACH),
    "b2a": mail("the paper on light", "Sandra", "that it is a test paper"), "b2b": mail("the note", "Colin", "where the note hangs or lies"), "b4a": line("7D", 14), "b4b": line("10C", 11),
    "e1a": [("saved", "the table was saved with something beside one of the three names"), ("all", "all three have something to do"), ("shared", "one reads the meter and two sort the leads"), ("reads", "Gus Nairn is the one who reads the meter", True)],
    "e1b": [("saved", "the table was saved with a seat for one of the three"), ("all", "all three have a seat"), ("free", "the seats are three of those that were free"), ("front", "Nell Arden has the seat behind the driver", True)],
    "e2a": lab("Lab 1"), "e2b": lab("Lab 3"),
    "d1a": adults(3), "d1b": adults(5), "d2a": money(460), "d2b": money(302), "c1a": mail("the acid", "Bea", "the day"), "c1b": mail("the acid", "Jo", "the day"), "c4a": place("the blue cupboard"), "c4b": place("the library"),
    "c3a": folder("Nell Arden", 14), "c3b": folder("Lena Brack", 20), "x1a": asked("Runa", EACH), "x1b": asked("Dov", SINGLE), "x2a": folder("Tobin Brack", 14), "x2b": folder("Tobin Lund", 20)}


def points(job: str) -> list[dict]: return [{"id": i, "line": t, **({"rule": True} if r else {})} for i, t, *r in POINTS[job]]
