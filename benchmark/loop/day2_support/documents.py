"""The tables that lie ready on Friday, one for each pair that ends in a table. Runs inside the desktop image (ods of loop/world).
usage: python3 -m loop.day2_support.documents <seed> <folder>"""
import datetime as dt, os, sys
from pathlib import Path

from loop.support import tickets
from loop.support.draw import SITES, name, values
from loop.world.documents import HEAD, LINE, TITLE, ods

L = lambda t, **k: (t, dict(LINE, **k)); H = lambda *t: [(x, HEAD) for x in t]; blank = lambda **k: (None, dict(LINE, **k))


def tables(v: dict) -> dict[str, tuple[str, list[float], list[list]]]:
    """name -> title, widths, rows: the first row the heads, then the lines with their empty cells."""
    M = [f"{x} {n}" for x in ("Trellmar", "Obelin") for n in tickets.MODELS[x]]; e = lambda n: [None] * n
    return {"settings": ("Settings that a site has asked for, January 15", [6.0, 5.0, 5.0], [["Site", "Paper", "Reminders"], ["Wickerby Dunes", *e(2)], ["Dunnock Wood", *e(2)], ["Linnet Cross", None, None]]), "failures": ("January 14: what did not work, for the provider", [8.0, 4.2, 4.2], [["What", "From", "Until"], ["Text messages to guests", *e(2)], ["Card payments", *e(2)]]),
            "fields": ("Fields in the calendar, for Dilys", [6.0, 4.0, 5.0], [["Site", "Pitch", "Day"], ["Wickerby Dunes", *e(2)], ["Peddler's Elbow", *e(2)]]), "repairs": ("Printers on Jarek's table", [5.0, 6.0, 9.0], [["Tape", "Site", "What is wrong"], *([c, None, None] for c in ("yellow", "blue", "green"))]),
            "printers": ("Printers for 8.4", [6.0, 5.0], [["Printer", "Runs with 8.4"], *([m, None] for m in M)]), "payments": ("Money back, to be paid out on January 15", [6.0, 4.0], [["Site", "Dollars"], ["Skerrit Bay", None], ["Skerrit Hill", None], ["Oxlip Meadow", None]]),
            "answers": ("How fast we were on January 14", [6.0, 7.0, 5.0], [["Site", "About", "Answered at"], ["Mallow Green", "the list for the morning", None], ["Mallow Green", "the button for copying", None]]), "to_bill": ("Old bookings that Anton brings over, January", [6.0, 5.0, 4.0], [["Site", "Years", "Dollars"], ["Hobnail Cove", "2024 and 2025", None], ["Mallow Green", "2024 and 2025", None]]),
            "evenings": ("Who picks up in the evening", [7.0, 5.0], [["Day", "Who"], ["Wednesday, January 20", None], ["Saturday, January 23", None]]), "rooms": ("Training on February 3", [7.0, 7.0], [["Room 1", "Room 2"], [None, None], [None, None]])}


def main(seed: str, out: Path) -> None:
    v = values(int(seed)); out.mkdir(parents=True, exist_ok=True)
    for i, (n, (title, widths, rows)) in enumerate(tables(v).items()):
        p = out / f"{n}_01.ods"; head, *lines = rows; ods(p, n.capitalize(), widths, [[(title, TITLE)], [], H(*head)] + [[L(x) if x is not None else blank() for x in r] for r in lines], 0.76, grid=False); at = dt.datetime(2027, 1, 14 + (i > 5), 17 if i <= 5 else 8, 5 + 3 * i % 50, tzinfo=dt.timezone.utc).timestamp(); os.utime(p, (at, at))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
