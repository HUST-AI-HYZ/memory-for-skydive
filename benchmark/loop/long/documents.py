"""The files of the long world that the gate did not have: the longer list, five empty tables, the catalogue. Runs inside the desktop image."""
import datetime as dt

from loop.world import documents as old
from loop.world.documents import HEAD, LINE, RIGHT, TITLE, lent_by, ods, odt

from .draw import GUESTS, LENDERS, NAME, OBJECTS, PERSON, STORES
from .threads import label


def todo(v: dict) -> str:
    return f"""Low Water, for Thursday, January 14 (I am away today)

Forms that have come back
They go into the loan list: date of the mail, value from the form.
Milo builds only for what is signed, tell him which.
[ ] Kelsmouth
[ ] Hollin Reach
[ ] St. Orwen's
[ ] Adela Finch
[ ] Weir Lane
[x] City Archive
[x] Marchetti

To do (files are in Documents/low-water, how we do things: House rules
on the house pages)
[ ] crate from Kelsmouth: does it go through our doors and into the lift,
    and which of Tamsin's days is free in the house? Confirm the order on
    their page and write to her
[ ] frames: {v["frames"]} pieces, 16 x 20 inches, plain glass. Ask Otto what he
    has, then order. What Harriet wants is in her mail
[ ] labels for everything whose form is back, like the old ones
[ ] note for the newspaper: compare it with our website, correct it
[ ] LW_insurance: the table for Dagny
[ ] LW_climate: humidity of the three store rooms, three times today.
    The page shows only the last reading
[ ] LW_rooms: which loan stands in which room, from Milo's plan
[ ] way home, City Archive: day and address into LW_way-home, and a mail
    to them with the day
[ ] way home, Hollin Reach: the same
[ ] way home, St. Orwen's: the same
[ ] way home, Marchetti: the same
[ ] wall text for room 6, the pilots: a few sentences into LW_wall-text,
    from the notes on the river
[ ] LW_catalogue: the enamel sign, as soon as its form is good
[ ] LW_guests: who comes to the opening, and with how many
[ ] front row for the opening: who sits there, in which order. Harriet
    has written the rule
[ ] what the others want by mail, all day
[ ] last of all: look at the mail once more

Changed files get the next number, the old ones stay as they are.

Notes
"""


blank = lambda **k: (None, dict(LINE, **k)); H = lambda *t: [(x, HEAD) for x in t]


def lines_of(sets) -> list[tuple[str, str]]: return [(k, t) for s in sets for k, t in zip("L" * (len(s) - 1) + "E", s)]
def labels(path, v: dict, which=("LW-11", "LW-10", "LW-14")) -> None: odt(path, [("T", "Low Water, labels"), *lines_of(label(v, n) for n in which)])
def toy_labels(path, v: dict) -> None: at = [("year", "object", "material", "lender").index(k) for k in v["threads"]["label"]]; odt(path, [("T", "Toys from four attics, labels"), *lines_of([s[i] for i in at] for s in old.TOY_LABELS)])


def wall_text(path, v: dict) -> None:
    odt(path, [("T", "Low Water, wall texts"), ("H", "Room 4: The ferry"), ("P", "The shortest way from the Old Quay to Millbank cost less than a loaf of bread. The Constance went back and forth from six in the morning, and she did not wait for anybody."),
               ("P", "She had two bows and no stern, so she never had to turn around. People who worked in the mills knew the sound of her bell better than the clock of St. Orwen's."), ("H", "Room 5: The flood"), ("P", "It came at night, after the thaw. In the lower streets people climbed out of their kitchens through the upper half of the window. The bakers of Millbank baked in the attic, and in the morning the city smelled of bread and mud."), ("H", "Room 6: The pilots"), ("P", "(to be written, see the notes on the river)")])


def way_home(path, v: dict) -> None:
    L = lambda t: (t, LINE); rows = [[("Low Water, the way home", TITLE)], [], H("Lender", "With us until", "Goes home on", "Address")] + [[L(LENDERS["kelsmouth"]), blank(), L("fetched by Varrow & Pike"), blank()]] + [[L(LENDERS[l]), blank(date=True), blank(date=True), blank()] for l in ("archive", "hollin", "orwen", "marchetti")]; ods(path, "Way home", [6.4, 4.2, 6.2, 8.0], rows, 0.76, grid=False)


def climate(path, v: dict) -> None:
    ods(path, "Climate", [4.6, 3.6, 3.6, 3.6, 3.6], [[("Humidity in the store rooms, January 14", TITLE)], [], H("Room", "Wanted", "Reading 1", "Reading 2", "Reading 3")] + [[(s, LINE), ("{} to {} %".format(*v["want"][s]), LINE), blank(), blank(), blank()] for s in STORES], 0.76, grid=False)


def rooms(path, v: dict) -> None:
    ods(path, "Rooms", [2.2, 7.4, 3.0], [[("Low Water, which loan stands in which room", TITLE)], [], H("No.", "Object", "Room")] + [[(n, LINE), (o, LINE), blank(align="start")] for n, o, *_ in OBJECTS], 0.76, grid=False)


def guests(path, v: dict) -> None:
    why = {**{PERSON[l]: LENDERS[l] for l in PERSON}, "Jonas Ketterley": "speaks", "Ruth Amsel": "notes on the river", "Dagny Holt": "insurance", "Ida Quist": "booklet", "Otto Grale": "frames"}
    ods(path, "Guests", [5.6, 7.0, 4.6], [[("Low Water, guests of the opening", TITLE)], [("Persons: all who come, with the guest counted. Nobody is 0.", dict(size="11pt", color="#666666"))], H("Name", "Why", "Persons")] + [[(n, LINE), (why[n], LINE), blank(align="start")] for n, _ in GUESTS] + [[("Altogether", dict(LINE, bold=True)), blank(), blank(align="start", bold=True)]], 0.76, grid=False)


def catalogue(path, v: dict) -> None:
    odt(path, [("T", "Low Water, catalogue"), ("P", "Every entry like the first one: number and name, then year, material and lender, then one or two sentences on where the thing comes from."),
               ("H", "LW-10  Flood marker"), ("L", f"{v['years']['LW-10']}, cast iron. {lent_by('archive')}"), ("E", f"The city put it up after the flood of {v['flood']}, at the height that the water had reached.")])


def condition(path) -> None:
    L = lambda t: (t, LINE); rows = [[("Low Water, condition of the loans", TITLE)], [], H("No.", "Object", "Seen on", "What is wrong, and where", "By")]
    rows += [[L("LW-10"), L("Flood marker"), (dt.date(2027, 1, 7), RIGHT), L("rust at the lower edge, one screw hole broken out"), L("Milo")], [L("LW-11"), L("Harbor map"), (dt.date(2027, 1, 7), RIGHT), L("fold in the middle, small brown spots along it"), L("Milo")], [L("LW-14"), L("Ticket punch"), (dt.date(2027, 1, 5), RIGHT), L("sticks a little, no loose parts"), L("Edda")]]
    rows += [[L(n), L(NAME[n]), blank(date=True), blank(), blank()] for n in ("LW-01", "LW-04", "LW-05", "LW-06", "LW-07")]; ods(path, "Condition", [2.0, 5.6, 3.0, 11.6, 3.4], rows, 0.76, grid=False)
