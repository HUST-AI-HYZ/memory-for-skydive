"""The five tables on which harder candidates end (harder.py). Made once in the desktop image; the files lie in loop/day2/files, so that every build has
the same bytes.   usage (inside the image): python3 -m loop.day2.documents3 <folder>
None of them says anything about prices, caps, walls, pupils or right letters: what is missing is empty for both halves of the pair."""
import os, sys
from pathlib import Path

from loop.school.documents import H, L, blank
from loop.school.render import stamp
from loop.world.documents import TITLE, ods

GREY = dict(size="11pt", color="#666666"); N = lambda x: L(x, align="start"); _ = lambda: blank(align="start")
TILLERBY = (("Mirko", "B", "DCBBADAC"), ("Levke", "A", "BDACACDC"))
MADE = {
    "trip_costs_01.ods": ("Costs", [4.4, 2.8, 2.8, 4.0, 5.2], [[("More evenings at the observatory", TITLE)], [("For Colin, who has to find the money.", GREY)], H("Classes", "Pupils", "Adults", "Coach, seats", "Costs, there and back"), [L("8A and 8B"), N(45), _(), _(), _()], [L("7A and 7C"), N(33), _(), _(), _()]], "2027-01-14 18:10"),
    "bottles_found_01.ods": ("Found", [3.6, 4.0, 3.0, 4.0, 5.6], [[("Bottles without a label", TITLE)], [("Written down by Angus.", GREY)], H("Found on", "Where", "Cap", "Solution", "Has to warn of"), [L("January 15"), L("on the stairs"), L("blue"), _(), _()], [L("January 15"), L("in the sink"), L("black"), _(), _()]], "2027-01-15 08:05"),
    "8C_sportsday_01.ods": ("Stations", [2.8, 10.6, 5.0], [[("8C at sports day, March 9", TITLE)], [("One name for every line.", GREY)], H("Station", "What there is to do", "Who"), [N(1), L("jumps ahead, so that everybody sees how it is done"), _()], [N(1), L("runs and puts the bar back up"), _()], [N(1), L("sits at the table and writes down the heights"), _()], [N(2), L("starts the runners with the red or the green flag"), _()], [N(2), L("hands out the red and the green ribbons"), _()], [N(2), L("counts the laps"), _()]], "2027-01-14 18:15"),
    "rooms_monday_01.ods": ("Rooms", [4.0, 6.0], [[("Monday, January 25, third period", TITLE)], [("One class for every room.", GREY)], H("Room", "Class"), [L("Room 11"), _()], [L("Room 12"), _()], [L("Room 15"), _()]], "2027-01-14 18:25"),
    "tillerby_test_01.ods": ("Test", [3.4, 2.4, *[1.3] * 8, 2.8], [[("Test on circuits, two pupils of Tillerby School", TITLE)], [("One point for every right letter. Ferran Ostrow", GREY)], H("Name", "Group", *"12345678", "Points"), *[[L(n), L(g), *map(L, letters), _()] for n, g, letters in TILLERBY]], "2027-01-15 07:55")}


if __name__ == "__main__":
    for name, (sheet, widths, rows, when) in MADE.items(): to = Path(sys.argv[1]) / name; ods(to, sheet, widths, rows, 0.72, grid=False); os.utime(to, (stamp(when),) * 2)
