"""The eleven lists in which harder jobs of Friday end. Runs inside the desktop image, called by harder_build.py. What stands in them already is
made up, is over or concerns other things, and tells nothing about what has to be known.   usage: python3 -m loop.day2m.harder_docs <folder of the desk>"""
import datetime as dt, os, sys
from pathlib import Path

from loop.world.documents import HEAD, LINE, TITLE, ods
from loop.world.render import stamp

D = lambda m, d, y=2027: dt.date(y, m, d); LEFT = dict(LINE, align="start"); GREY = dict(size="11pt", color="#666666")
NAVE, GALLERY = "nave, second row", "gallery, up the spiral stairs"
LISTS = {  # file: folder, name of the sheet, widths, title, line below it, heads, rows, when it was saved
    "payments": ("home/Documents", "Payments", [5.4, 8.0, 3.8], "Payments, January to March", None, ("Firm", "What for", "Pay until"), [("Millbank Glass", "glass for the small cases", D(1, 22)), ("Weir Lane Coffee", "filters for the coffee machine", D(1, 25)), ("Quay Stationers", "paper for the labels", D(2, 2))], "2027-01-14 17:20"),
    "store_rooms_Thursday": ("home/Documents", "Store rooms", [5.4, 4.2, 4.2], "Store rooms on Thursday, January 14, temperature in °F", "For the insurance. They only want the rooms with wood and with metal.", ("Room", "8:00 AM", "11:00 AM"), [("Store room 1", 61, None), ("Store room 3", None, 61)], "2027-01-14 17:25"),
    "groups_January": ("home/Documents", "Groups", [3.4, 7.4, 4.6, 2.8], "Groups in January, for the city", None, ("Day", "What", "Where", "People"), [(D(1, 6), "School class, toy show", "Room 2", 21), (D(1, 8), "Drawing class", "Room 1", 24), (D(1, 9), "Toy doctor", "Foyer", 17), (D(1, 12), "Tour, hospital staff", "Room 2", 12)], "2027-01-13 17:05"),
    "moved": ("home/Documents", "Moved", [7.4, 4.6, 4.6], "What was moved this winter", None, ("What", "Planned first for", "Takes place on"), [("Drawing class", D(11, 13, 2026), D(11, 20, 2026)), ("Volunteers, visit to the mill", D(12, 3, 2026), D(12, 10, 2026))], "2026-12-11 16:10"),
    "print_order": ("home/Documents", "Order", [7.4, 4.6, 3.0], "Print order for Lantern Street Print", None, ("What", "Picture file", "Pieces"), [("Bookmark, Low Water", "poster-3.jpg", 500)], "2027-01-14 17:31"),
    "concert_seats": ("home/Documents", "Seats", [2.2, 8.4, 6.0], "Concert at St. Orwen's, Saturday, March 20: our seats", "The parish keeps these seven for us.", ("Seat", "Where", "Name"), [("1", NAVE, "Harriet Oster"), ("2", NAVE, None), ("3", NAVE, "Walter Brisk"), ("4", GALLERY, None), ("5", GALLERY, None), ("6", GALLERY, None), ("7", GALLERY, "Noor Halabi")], "2027-01-14 17:35"),
    "lecture_seats": ("home/Documents", "Seats", [2.2, 8.4, 6.0], "Lecture in the town hall, Thursday, March 18: our seats", "The town hall keeps these seven for us. The hall is on the ground floor.", ("Seat", "Where", "Name"), [("1", "first row, right in front of the speaker", None), ("2", "first row, by the door", "Harriet Oster"), ("3", "fifth row", None), ("4", "fifth row", "Sunniva Dale"), ("5", "ninth row", None), ("6", "last row, by the far wall", None), ("7", "last row, by the far wall", "Milo Brandt")], "2027-01-14 17:50"),
    "to_ask": ("home/Documents", "To ask", [5.4, 6.4, 8.4], "To ask, on the telephone or in the house", None, ("Day", "Who is asked", "What"), [(d, None, None) for d in ("Tuesday, January 19", "Thursday, January 21", "Tuesday, January 26", "Thursday, January 28")], "2027-01-14 17:55"),
    "cases_Otto": ("home/Documents", "Cases", [8.4, 5.4], "Cases that Otto Grale builds for us", None, ("Thing", "Size in inches"), [], "2027-01-14 17:58"), "loads_Varrow-Pike": ("home/Documents", "Loads", [8.4, 5.4], "What Varrow & Pike fetch from us", None, ("Thing", "Size in inches"), [], "2027-01-14 18:00"),
    "painter_room4": ("shared/documents", "Walls", [7.0, 6.4, 5.4], "Room 4, what goes onto the walls", "For the painter, Tuesday, January 19", ("Thing", "Title", "Lender's name below it"), [("By the door", "Room 4: The ferry", "no"), ("Prints P1, P7 and P9", "The river in pictures", "no")], "2027-01-14 18:10")}
PATH = {k: f"{x[0]}/{k}.ods" for k, x in LISTS.items()}


def make(name: str, path: Path) -> None:
    _, sheet, widths, title, line, heads, rows, _ = LISTS[name]; cell = lambda x: (x, LEFT if isinstance(x, (dt.date, int)) else LINE); ods(path, sheet, widths, [[(title, TITLE)], [(line, GREY)] if line else [], [(h, HEAD) for h in heads]] + [[cell(x) for x in r] for r in rows], 0.76, grid=False)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    for k, x in LISTS.items(): make(k, out / PATH[k]); os.utime(out / PATH[k], (stamp(x[-1]),) * 2)
