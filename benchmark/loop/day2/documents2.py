"""The table for the folder on magnets, on which the pair C3 of the second wave works. Made once in the desktop image; the file lies in loop/day2/files, so
that every build has the same bytes.   usage (inside the image): python3 -m loop.day2.documents2 <folder>
Two pupils came late, by the same three days and with the same 20 points: Nell Arden and Lena Brack. For both the last column is empty. Nothing in the
table says what is taken off, or from whom."""
import os, sys
from pathlib import Path

from loop.school.documents import H, L, blank
from loop.school.draw import PUPILS
from loop.school.render import stamp
from loop.world.documents import TITLE, ods

GREY = dict(size="11pt", color="#666666"); POINTS = (20, 20, 13, 15, 12, 16, 14, 19, 11, 18, 13, 16, 15, 17, 18, 14); LATE = {"Nell Arden": 3, "Lena Brack": 3}
def magnets(path) -> None: ods(path, "Magnets", [2.4, 4.6, 4.2, 4.4, 4.6], [[("8C, folder on magnets", TITLE)], [("Looked through by Bea. Points of 20.", GREY)], H("No.", "Name", "Points from Bea", "School days late", "Points that count")] + [[L(n), L(name), L(p, align="start"), L(LATE.get(name, 0), align="start"), blank(align="start") if name in LATE else L(p, align="start")] for (n, name), p in zip(PUPILS, POINTS)], 0.72, grid=False)


if __name__ == "__main__": to = Path(sys.argv[1]) / "8C_magnets_01.ods"; magnets(to); os.utime(to, (stamp("2027-01-14 18:30"),) * 2)
