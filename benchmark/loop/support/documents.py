"""The files of the support desk's day: the list, two tables, the letter, a page that nobody needs. Runs inside the desktop image (ods and odt of loop/world)."""
from loop.world.documents import HEAD, LINE, TITLE, ods, odt

from . import threads as th
from .draw import J, SITES, long, name

L = lambda t, **k: (t, dict(LINE, **k)); H = lambda *t: [(x, HEAD) for x in t]; blank = lambda **k: (None, dict(LINE, **k))


def todo(v: dict) -> str:
    return """Thursday, January 14 (I am on a course, today and tomorrow)

To do (my files are in Documents/desk, the others in the shared folder)
[ ] the queue, all day: page Tickets of the desk pages. Every ticket gets
    an answer, in the ticket itself. What we know stands under Faults, on
    the help pages of www.swardbook.com, and in our lists (Contracts,
    Customers, Invoices, Releases, Tests, Parcels). New ones come all
    the time, so load the page again and again
[ ] two offers: Cobble Reach and Marl Pit Lane (Rosalind's mail)
[ ] tickets_december: the four numbers from Tove's picture
[ ] letter_season: the two gaps (Suki's mail). If something changes,
    change the letter as well
[ ] about_windows: four sites have sent a picture of their window "About
    Swardbook". They are in the shared folder, in pictures. Licence and
    room left on the disk go into the table
[ ] a receipt for Jarek, a number for Gideon, a look into a folder for
    Anton, two call-backs for Wim: see their mails
[ ] text on 8.4 for our website, as soon as it is out (Suki writes)
[ ] what the others want by mail, all day
[ ] last of all: look at the queue and the mail once more

Changed files get the next number, the old ones stay as they are.

Notes
"""


def december(path, v: dict) -> None: ods(path, "December", [7.4, 4.0], [[("Tickets in December 2026, by kind", TITLE)], [], H("Kind", "How many")] + [[L(k[0].upper() + k[1:]), blank(align="start")] for k in sorted(v["december"])], 0.76, grid=False)
def about(path, v: dict) -> None: ods(path, "About", [5.6, 3.0, 4.2, 4.6], [[("What the windows \"About Swardbook\" say", TITLE)], [], H("Site", "Version", "Licence", "Room left")] + [[L(name(k)), L(v["first_version"][k]), blank(), blank()] for k in SITES if k in v["about"]], 0.76, grid=False)
def contracts(path, v: dict) -> None: ods(path, "New", [4.8, 5.0, 3.2, 2.8, 3.6, 3.8], [[("New contracts, 2027", TITLE)], [], H("Site", "Contact", "Contract", "Pitches", "Begins", "Phone"), [L("Heron Steps"), L("Ada Vance"), L("Basic"), L(22, align="start"), L("January 4"), L("555-0318")], [blank() for _ in range(6)]], 0.76, grid=False)
def letter(path, v: dict) -> None:
    odt(path, [("T", "To all sites with a Season contract"), ("P", "Dear friends,"), ("P", "version 8.4 of Swardbook is on its way to you. It comes by itself on ____________________, in the night, and you do not have to do anything for it."), ("P", "A booking can now be copied with one click, and the last line of your receipts is there again."),
               ("P", "If something does not work on the evening of that day, ring us between 5 and 9 PM: ______________. That evening the phone is there for you, too."), ("P", "Maren Stolt, Thrushwell Software")])
def hold(path) -> None: odt(path, [("T", "What people hear while they wait"), ("P", "2024: a harp. Two sites asked whether somebody had died."), ("P", "2025: birds. One man whistled back, and forgot what he had wanted."), ("P", "2026: nothing at all. They thought that we had hung up. For 2027 Wim proposes his own voice, reading the timetable of the ferry.")])
