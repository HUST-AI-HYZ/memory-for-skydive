"""The files of the clinic's day: the list, the tables, the sign. Runs inside the desktop image (ods and odt of loop/world)."""
from loop.world.documents import HEAD, LINE, TITLE, ods, odt

from . import mails
from .draw import CALL, J, last, long, name, owner, short, what, GUESTS

L = lambda t, **k: (t, dict(LINE, **k)); H = lambda *t: [(x, HEAD) for x in t]; blank = lambda **k: (None, dict(LINE, **k)); GRAY = dict(size="11pt", color="#666666"); N = lambda x: L(x, align="start")


def todo(v: dict) -> str:
    return f"""Thursday, January 14 (my mother moves, I am away today and tomorrow)

To do. The pages of the house are in the browser: cards, appointments,
kennels, rota and so on. Files are in Documents, in Patients and in House.
[ ] recalls: when was the last yearly shot, and when is the next one, a
    year after it on the same day. It stands on the card of each animal
[ ] kennels for tonight: Caspar's mail, page Kennels
[ ] dry food for the winter: Win's mail, page Stock, and the offer of
    Hobb & Linnet. Order it on their page
[ ] lab_results: whose tube it is stands on the page Lab, the numbers are
    on the sheet that Ulla has sent
[ ] op_plan for Tuesday: at what hour everybody's turn is. Dr. Ferriby's
    mail
[ ] porch_cats (shared folder): Maeve's six cats, what coat they have.
    The drawings are in "porch"
[ ] sitter_captain: a new file for the shared folder, Dr. Strand's mail
    and Captain's card
[ ] call_list: two calls are missing, Fern's mail
[ ] scales: what Duchess and Pip weighed this morning (page Scales) as a
    new line onto their cards
[ ] what the others ask by mail, all day
[ ] last of all: look at the mail once more

Changed files get the next number, the old ones stay as they are.

Notes
"""


def recalls(path, v: dict) -> None: ods(path, "Recalls", [3.4, 3.4, 3.0, 4.0, 4.0], [[("Yearly shots, who is due", TITLE)], [], H("Animal", "Whose", "Card", "Last shot", "Next shot")] + [[L(name(a)), L(last(owner(a))), N(v["no"][a]), blank(), blank()] for a in v["recall"]], 0.76, grid=False)
def estimate(path, v: dict) -> None: ods(path, "Estimate", [4.0, 5.6, 4.0], [[("Mrs. Orr, teeth, what it will cost", TITLE)], [], H("Cat", "Teeth that come out", "Sum in dollars")] + [[L(n), blank(align="start"), blank(align="start")] for n in ("Pip", "Pepper", "Poppy", "All three")], 0.76, grid=False)
def lab(path, v: dict) -> None: ods(path, "Results", [2.6, 4.0, 4.0, 3.4, 3.4], [[(f"Results of the laboratory, sheet {v['sheet']}", TITLE)], [("The first number is for the kidneys, the second one for the sugar.", GRAY)], H("Tube", "Animal", "Whose", "Kidneys", "Sugar")] + [[N(i), blank(), blank(), blank(align="start"), blank(align="start")] for i in range(1, 7)], 0.76, grid=False)
def op_plan(path, v: dict) -> None:
    who = {"lg": ("Luna, greyhound", "Ames"), "lp": ("Luna, white cat", "Ames"), "br": ("Bruno", "Wray"), "Tansy": ("Tansy", "Ambler"), "Mungo": ("Mungo", "Cotter")}; ods(path, "Plan", [5.2, 3.4, 3.0, 4.0], [[("Operations on Tuesday, January 19", TITLE)], [], H("Animal", "Whose", "Minutes", "Begins at")] + [[L(who[o][0]), L(who[o][1]), N(v["minutes"][o]), blank()] for o in v["ops"]], 0.76, grid=False)
def call_list(path, v: dict) -> None: ods(path, "Calls", [3.4, 3.0, 2.4, 2.6, 6.4, 3.0], [[("Calls to our people, January", TITLE)], [], H("Whom", "Animal", "What", "Card", "Because", "Rung by")] + [[L(x["title"]), L(x["pet"]), L(x["kind"]), N(x["no"]), L(x["about"]), L(x["by"])] for x in mails.calls(v)[:-2]], 0.72, grid=False)
def bills(path, v: dict) -> None: ods(path, "Bills", [4.0, 4.0, 4.0], [[("Bills that are still open", TITLE)], [], H("Whose", "Sum in dollars", "Paid")] + [[L(o), N(s), blank()] for o, s in v["bills"].items()], 0.76, grid=False)
def to_order(path, v: dict) -> None: ods(path, "Order", [8.4, 3.0, 3.0, 3.0], [[("What we want to have in the house", TITLE)], [], H("What", "At least", "There", "Missing")] + [[L(k), N(n), blank(align="start"), blank(align="start")] for k, n in v["at_least"].items()], 0.76, grid=False)
def porch(path, v: dict) -> None: ods(path, "Porch", [3.0, 4.4, 5.0], [[("Six cats of Second Porch", TITLE)], [], H("Number", "Coat", "Home")] + [[N(i), blank(), blank()] for i in range(1, 7)], 0.76, grid=False)
def sign(path, v: dict) -> None: odt(path, [("T", "Saturday, January 17"), ("P", "We are open from 9:00 AM to 1:00 PM."), ("P", "Dr. Ferriby is in."), ("P", "Please ring twice, the first ring is always the parrot.")])
def dishes(path, v: dict) -> None: odt(path, [("T", "Dishes"), ("P", "Monday: whoever has used the last clean cup."), ("P", "Tuesday to Friday: see Monday."), ("P", "Saturday: Dr. Ferriby. He says that it is good for his hands.")])
def party(path, v: dict) -> None: odt(path, [("T", "Summer party, what we learned"), ("P", "No sausages at the height of a dachshund."), ("P", "The goose from Second Porch may come again, the man with the bagpipes may not.")])
def thanks(path, v: dict) -> None: odt(path, [("T", "A letter that came in December"), ("P", "Dear clinic, our hamster is well again and has eaten the bill. Could you send us another one?")])
