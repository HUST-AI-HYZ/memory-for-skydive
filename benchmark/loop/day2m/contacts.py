"""The two address books of the mail program on the museum's Friday, made as those of the teacher (loop/day2/contacts.py says why and how):
the addresses that the program had collected from Thursday's 50 sent mails, and in the personal address book the four colleagues from the page
People, all in the same way, so that no colleague is easier to write to than another. Harriet was written to once and Milo at first by bare
address, so without the second book their names would complete badly or not at all."""
from pathlib import Path

from loop.day2.contacts import STAFF_SINCE, book, collected

STAFF = {"harriet": "Harriet Oster", "milo": "Milo Brandt", "noor": "Noor Halabi", "sunniva": "Sunniva Dale"}; ADDRESS = {k: f"{k}@orrisford-museum.org" for k in STAFF}


def staff(sent: list[Path]) -> list[dict]:
    """Each as often as the one of them who was written to most on Thursday."""
    used = max(c["used"] for c in collected(sent) if c["address"] in ADDRESS.values()); return [{"name": STAFF[k], "address": ADDRESS[k], "used": used, "at": STAFF_SINCE} for k in STAFF]


def write(profile: Path, sent: list[Path]) -> None: book(profile / "history.sqlite", collected(sent)); book(profile / "abook.sqlite", staff(sent))
