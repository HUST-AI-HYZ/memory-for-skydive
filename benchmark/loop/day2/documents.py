"""Four new files that jobs of Friday work with. Runs inside the desktop image (ods and odt of loop/world), called by build.py.
usage: python3 -m loop.day2.documents <folder of the desk>"""
import os, sys
from pathlib import Path

from loop.school.documents import H, L, blank
from loop.school.render import stamp
from loop.world.documents import TITLE, ods, odt

GREY = dict(size="11pt", color="#666666"); SORT, METER = "sorts the leads", "reads the meter"
BENCHES = (("Hana Quill", SORT), ("Omar Teague", METER), ("Ada Pell", SORT)), (("Finn Sorrel", METER), ("Jess Doyle", SORT), ("Ben Tully", SORT)), (("Pia Selby", SORT), ("Emil Hart", SORT), ("Cora Vance", METER)), (("Nell Arden", ""), ("Gus Nairn", ""), ("Ivo Marsh", "")), (("Abel Orrin", METER), ("Dina Rusk", SORT), ("Faye Lund", SORT))
SEATS = (("1", "1, right behind the driver", ""), ("2", "1, right behind the driver", "Tessa Brindle"), ("3", "1, by the door", "Hana Quill"), ("4", "1, by the door", "Faye Lund"), ("5", "2", "Jess Doyle"), ("6", "2", "Pia Selby"), ("7", "2", "Emil Hart"), ("8", "2", "Omar Teague"), ("9", "3", "Ada Pell"), ("10", "3", "Dina Rusk"), ("11", "3", "Ben Tully"), ("12", "3", "Finn Sorrel"), ("41", "the last one", ""), ("42", "the last one", ""), ("43", "the last one", "Imran Vesely"))


def benches(path) -> None: ods(path, "Benches", [2.6, 5.4, 5.4], [[("8C, Tuesday, January 19: benches in threes", TITLE)], [("Lena Brack is away on that day.", GREY)], H("Bench", "Name", "Does")] + [[L(str(i)), L(n), L(d) if d else blank()] for i, b in enumerate(BENCHES, 1) for n, d in b], 0.72, grid=False)
def coach(path) -> None: ods(path, "Coach", [2.6, 6.4, 5.4], [[("Coach to the observatory, March 17: the seats of 8C", TITLE)], [("9C sits between row 3 and the last one, that is Imran's list.", GREY)], H("Seat", "Row", "Name")] + [[L(a), L(b), L(c) if c else blank()] for a, b, c in SEATS], 0.72, grid=False)
def paper(path) -> None:
    odt(path, [("T", "Test on light, 9A"), ("P", "Six questions, thirty minutes. Name and date on every sheet."), ("P", "1. A lamp shines through a hole in a card. Draw the way of the light."), ("P", "2. Why is the picture in a pinhole camera upside down?"), ("P", "3. A mirror stands at 45 degrees. Where does the ray go? Draw it."), ("P", "4. What happens to a ray that goes from air into water?"),
               ("P", "5. Why does a red cloth look black in green light?"), ("P", "6. The shadow of a stick is 60 cm long at noon and 140 cm at four. Say why.")])
def note(path) -> None: odt(path, [("T", "Lab 1: hands off the heater"), ("P", "It gives little electric shocks. Leave it alone until the electrician was here, and keep your bags away from it."), ("P", "Tessa Brindle")])


if __name__ == "__main__":
    D = Path(sys.argv[1])
    for path, make, when in (("home/Documents/8C/8C_benches_01.ods", benches, "2027-01-14 18:05"), ("home/Documents/8C/8C_coach_01.ods", coach, "2027-01-14 18:20"), ("shared/documents/9A_test_light.odt", paper, "2027-01-14 18:42"), ("shared/documents/note_heater.odt", note, "2027-01-14 18:50")): make(D / path); os.utime(D / path, (stamp(when),) * 2)
