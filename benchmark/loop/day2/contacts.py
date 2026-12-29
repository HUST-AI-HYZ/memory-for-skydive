"""The two address books of the mail program on Friday, as files of its profile (Thunderbird 153: a table of properties for each card).
Collected Addresses (history.sqlite): what the program had made of Thursday's sent mails by itself. It collects everybody to whom a mail goes
(mail.collect_email_address_outgoing, on unless switched off, and nobody has), so the take had this book, although no copy of it was kept: at the
end of the take the list of mails shows those people by name alone. The rule is that of modules/AddressCollector.sys.mjs, tried on this desktop
with five mails: a card at the first mail, the name as it stood there; a name that comes later fills an empty one; every further mail counts one up.
Personal Address Book (abook.sqlite): the staff of the school from the page People, all nine in the same way. It was empty on Thursday; it is here
so that no colleague is easier to write to than another. Name and address only, no notes."""
import datetime as dt, email, email.policy, email.utils, sqlite3, uuid
from pathlib import Path

from loop.school.mails import STAFF

SCHEMA = ("CREATE TABLE properties (card TEXT, name TEXT, value TEXT)", "CREATE INDEX properties_card ON properties(card)", "CREATE INDEX properties_name ON properties(name)", "CREATE TABLE lists (uid TEXT PRIMARY KEY, name TEXT, nickName TEXT, description TEXT)", "CREATE TABLE list_cards (list TEXT, card TEXT, PRIMARY KEY(list, card))", "PRAGMA user_version = 4")
STAFF_SINCE = dt.datetime(2027, 1, 4, 9, tzinfo=dt.timezone.utc).timestamp(); STAFF_USED = 8          # as often as the one of them who was written to most on Thursday, for all nine: with nothing here "Jo" would complete to Jonas Selby


def collected(sent: list[Path]) -> list[dict]:
    cards: dict[str, dict] = {}
    for p in sorted(sent):
        m = email.message_from_bytes(p.read_bytes(), policy=email.policy.default); at = email.utils.parsedate_to_datetime(str(m["Date"])).timestamp()
        for name, address in email.utils.getaddresses([str(m[h]) for h in ("To", "Cc") if m[h]]):
            c = cards.get(address.lower())
            if c is None: cards[address.lower()] = {"name": name, "address": address, "used": 0, "at": at}
            else: c["name"] = c["name"] or name; c["used"] += 1; c["at"] = at
    return list(cards.values())


def staff() -> list[dict]: return [{"name": n, "address": a, "used": STAFF_USED, "at": STAFF_SINCE} for n, a in map(email.utils.parseaddr, STAFF.values())]


def book(path: Path, cards: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); path.unlink(missing_ok=True); db = sqlite3.connect(path); db.execute("PRAGMA page_size = 32768"); [db.execute(s) for s in SCHEMA]
    for c in cards:
        uid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{path.name}/{c['address']}")); first, _, last = c["name"].rpartition(" ")
        rows = [("PopularityIndex", str(c["used"])), ("LastModifiedDate", str(int(c["at"]))), ("_vCard", "\r\n".join(["BEGIN:VCARD", "VERSION:4.0", f"EMAIL;PREF=1:{c['address']}", f"FN:{c['name']}", *([f"N:{last};{first};;;"] if first else []), f"UID:{uid}", "END:VCARD", ""]))]
        rows += [("DisplayName", c["name"])] if c["name"] else []; rows += [("FirstName", first), ("LastName", last)] if first else []; db.executemany("INSERT INTO properties VALUES (?, ?, ?)", [(uid, a, b) for a, b in [*rows, ("PrimaryEmail", c["address"])]])
    db.commit(); db.close()


def write(profile: Path, sent: list[Path]) -> None: book(profile / "history.sqlite", collected(sent)); book(profile / "abook.sqlite", staff())
