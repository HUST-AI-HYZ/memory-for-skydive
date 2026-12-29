"""Four new files that jobs of Friday speak of. Runs inside the desktop image (ods and odt of loop/world), called by build.py.
What stands in the two lists already tells nothing: the bills are far below the old limit or far above the new one, and what Sunniva
fetches otherwise was not delivered in these days.   usage: python3 -m loop.day2m.documents <folder of the desk>"""
import datetime as dt, os, sys
from pathlib import Path

from loop.world.documents import HEAD, LINE, TITLE, ods, odt
from loop.world.render import stamp

D = lambda d: dt.date(2027, 1, d); LEFT = dict(LINE, align="start")
BILLS = ((D(5), "Quay Stationers", "paper for the labels", 38, "Edda"), (D(7), "Millbank Glass", "glass for the small cases", 640, "Harriet"), (D(11), "Weir Lane Coffee", "filters for the coffee machine", 24, "Edda"), (D(14), "Varrow & Pike", "crate from Kelsmouth", 2650, "Harriet"), (D(14), "Otto Grale", "17 black frames", 986, "Harriet"))
FETCH = (("Umbrella stand, the old one", "October", "room 2, behind the door"), ("Folding table", "last summer", "reading room, by the window"), ("Guest book, the thick one", "December", "front desk, second drawer")); BILLS_HEAD, FETCH_HEAD = ("Ordered on", "Firm", "What for", "Sum", "Whose yes"), ("What", "Since", "Where it is")


def bills(path) -> None:
    ods(path, "Bills", [3.0, 5.4, 7.4, 2.8, 3.6], [[("Bills for the cashier, January", TITLE)], [], [(h, HEAD) for h in BILLS_HEAD]] + [[(d, LEFT), (f, LINE), (w, LINE), (("$", s), LEFT), (y, LINE)] for d, f, w, s, y in BILLS], 0.76, grid=False)
def fetch(path) -> None: ods(path, "Fetch", [8.0, 4.4, 8.4], [[("What Sunniva has to fetch, and where it is", TITLE)], [], [(h, HEAD) for h in FETCH_HEAD]] + [[(x, LINE) for x in r] for r in FETCH], 0.76, grid=False)
def wall(path) -> None:
    odt(path, [("T", "Room 1: What the river brought"), ("P", "Everything in this room has come up the Orris on a barge, or out of it with a hook: coal, oranges, a church organ in eleven boxes, and once a bear that nobody had ordered."),
               ("P", "The porters on the quay were paid by the piece. That is why they counted a dozen oranges as twelve pieces and the organ as eleven."), ("P", "In winter the river stood still, and so did the city. Then the porters mended their ropes and told each other how heavy the bear had been.")])
def tap(path) -> None: odt(path, [("T", "Please leave the tap in the courtyard alone"), ("P", "It is broken and does not close any more once it is open. There is water at the front desk."), ("P", "Edda Thorne")])


FILES = (("home/Documents/bills_January.ods", bills, "2027-01-14 17:42"), ("shared/documents/fetch_list.ods", fetch, "2027-01-14 18:05"), ("shared/documents/room-1_wall-text.odt", wall, "2027-01-14 18:20"), ("shared/documents/note_tap.odt", tap, "2027-01-14 18:31"))
if __name__ == "__main__":
    out = Path(sys.argv[1])
    for path, make, when in FILES: make(out / path); os.utime(out / path, (stamp(when),) * 2)
