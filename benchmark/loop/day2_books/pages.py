"""The pages on Friday, January 15: those of Thursday's end (loop/books/pages.py), with the books of 2026 closed, so that Payments, Bank, Journal, Numbers and
Reminders begin with empty lists. The state begins with desk/site.json of the world folder. The other names are those that desktop/serve.py knows."""
import datetime as dt, json          # noqa: F401  serve.py uses pages.dt
from pathlib import Path

from loop.books.pages import *          # noqa: F401, F403
from loop.books.pages import E, change, get, post          # noqa: F401
from loop.books.draw import long          # noqa: F401


def first_state(desk: Path) -> dict: return json.loads((desk / "site.json").read_text(encoding="utf-8"))
