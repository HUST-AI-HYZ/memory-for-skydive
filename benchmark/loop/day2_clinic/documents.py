"""The eight tables on which Friday's jobs end. Runs inside the desktop image, called by build.py.   usage: python3 -m loop.day2_clinic.documents <seed> <desk folder>
None of them says anything of what has to be known: the cell that a job fills is empty for both halves of its pair."""
import os, sys
from pathlib import Path

from loop.clinic.documents import GRAY, H, L, N, blank
from loop.clinic.draw import D, J, values
from loop.clinic.render import stamp
from loop.world.documents import TITLE, ods

from .jobs import looked_for

_ = lambda: blank(align="start")


def made(v: dict) -> dict[str, tuple]:
    a, b = looked_for(v); mk = lambda i: v["cats"][i]["mark"]
    return {
        "home/Documents/House/hands_february_01.ods": ("Hands", [3.6, 9.8, 4.4], [[("Who holds whom", TITLE)], [], H("Day", "Animal, what for", "Who"), [L("February 1"), L("Clover, rabbit: X-ray of the jaw"), _()], [L("February 1"), L("Tiger, cat: drops into both ears"), _()], [L("February 1"), L("Minka, cat: claws"), _()], [], [L("February 2"), L("Bruno, mastiff: onto the table, X-ray of the hip"), _()], [L("February 2"), L("Smudge, cat: a look into the ears"), _()], [L("February 2"), L("Snowball, cat: claws"), _()]], "2027-01-14 17:20"),
        "home/Documents/House/called_off_01.ods": ("Off", [3.4, 5.2, 3.6, 5.2, 3.4], [[("Appointments that were called off", TITLE)], [], H("Whose", "Appointment", "Made on", "Called off", "To pay"), [L("Rowntree"), L("January 15, 3:00 PM"), L("January 5"), L("January 14, 9:00 AM"), _()], [L("Garrod"), L("January 15, 3:00 PM"), L("January 14"), L("January 14, 9:00 AM"), _()]], "2027-01-14 17:45"),
        "home/Documents/House/news_friday_01.ods": ("News", [4.0, 7.0, 4.4], [[("Whom Fern has to tell something on Friday", TITLE)], [], H("Whom", "What", "Ring up or write"), [L("Mrs. Arlen"), L("the lamp is mended"), _()], [L("Mrs. Birdsall"), L("the results are in"), _()], [L("Mr. Poole"), L("the results are in"), _()]], "2027-01-14 17:50"),
        "home/Documents/Patients/asked_prices_01.ods": ("Prices", [3.4, 5.8, 3.8, 4.0], [[("What people have asked for", TITLE)], [], H("Whose", "What", "Day", "Sum in dollars"), [L("Mr. Poole"), L("yearly shot, Duchess"), L("January 28"), _()], [L("Mr. Poole"), L("yearly shot, Duchess"), L("February 4"), _()]], "2027-01-14 17:10"),
        "home/Documents/Patients/weights_january_01.ods": ("Weights", [3.4, 4.4, 5.2], [[("Weights of January 14, for Dr. Adair", TITLE)], [], H("Animal", "Whose", "Pounds"), [L("Pepper"), L("Mrs. Marsden"), _()], [L("Pepper"), L("Mrs. Orr"), _()]], "2027-01-14 17:05"),
        "shared/documents/rides_next_01.ods": ("Rides", [3.6, 3.4, 3.0, 8.0], [[("Rides with Denny", TITLE)], [], H("Day", "Animal", "Hour", "Where he picks up"), [L("January 26"), L("Clover"), L("9:00 AM"), _()], [L("February 4"), L("Clover"), L("9:00 AM"), _()]], "2027-01-14 17:30"),
        "shared/documents/cats_asked_01.ods": ("Asked", [4.0, 7.4, 4.0], [[("People who look for a cat", TITLE)], [("Only those whose cat is one of the six.", GRAY)], H("Who", "The cat has", "Number"), [L("Mrs. Lathrop"), L(mk(a)), _()], [L("Mr. Sedgwick"), L(mk(b)), _()]], "2027-01-14 17:35"),
        "shared/documents/porch_food_01.ods": ("Food", [7.6, 3.0, 5.0], [[("Food for Second Porch", TITLE)], [], H("What", "Sacks", "Costs, in dollars"), [L("Old Harbor, for dogs, 15 lb"), N(4), _()], [L("Quiet Hour, for cats, 20 lb"), N(3), _()]], "2027-01-14 17:40")}


if __name__ == "__main__":
    for name, (sheet, widths, rows, when) in made(values(int(sys.argv[1]))).items(): to = Path(sys.argv[2]) / name; to.parent.mkdir(parents=True, exist_ok=True); ods(to, sheet, widths, rows, 0.76, grid=False); os.utime(to, (stamp(when),) * 2)
