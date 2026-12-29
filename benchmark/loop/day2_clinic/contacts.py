"""The two address books of the mail program on Friday, made by the program of the teacher's second day (loop/day2/contacts.py) for this house: what the
mail program had collected from Thursday's sent mails, and the ten people of the clinic in the personal book, all in the same way."""
from pathlib import Path

from loop.clinic.draw import STAFF
from loop.clinic.mails import ADDRESS
from loop.day2.contacts import STAFF_SINCE, STAFF_USED, book, collected


def write(profile: Path, sent: list[Path]) -> None: book(profile / "history.sqlite", collected(sent)); book(profile / "abook.sqlite", [{"name": n.replace("Dr. ", ""), "address": ADDRESS[k], "used": STAFF_USED, "at": STAFF_SINCE} for k, n in STAFF.items()])
