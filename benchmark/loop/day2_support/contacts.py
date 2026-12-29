"""The two address books of the mail program on Friday: those whom Thursday's mails had collected, and the eight colleagues, all in the same way.
The form of the files and the rule by which the program collects are those of loop/day2/contacts.py."""
import datetime as dt, email.utils
from pathlib import Path

from loop.day2.contacts import book, collected
from loop.support.mails import STAFF

SINCE = dt.datetime(2027, 1, 4, 9, tzinfo=dt.timezone.utc).timestamp()
def staff() -> list[dict]: return [{"name": n, "address": a, "used": 8, "at": SINCE} for n, a in map(email.utils.parseaddr, STAFF.values())]
def write(profile: Path, sent: list[Path]) -> None: book(profile / "history.sqlite", collected(sent)); book(profile / "abook.sqlite", staff())
