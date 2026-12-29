"""Makes the desk, the mailbox, the shared folder and the pictures of the pages. Runs inside the desktop image, called by build.py.
usage: python3 -m loop.support.render <seed> <folder>"""
import datetime as dt, email.policy, os, sys
from email.message import EmailMessage
from pathlib import Path

from . import documents as doc, mails, pictures
from .draw import values
from .render_names import data_names, picture_names

stamp = lambda s: dt.datetime.fromisoformat(s + "+00:00").timestamp()


def message(v: dict, m: dict, at: dt.datetime | None, id: str) -> bytes:
    """A mail; without `at` it gets its date, its number and what it answers when it is brought (desktop/serve.py)."""
    msg = EmailMessage(policy=email.policy.SMTP); msg["From"] = m["who"]; msg["To"] = mails.ME; msg["Subject"] = m["subject"]
    if at: msg["Date"] = at; msg["Message-ID"] = f"<{at:%Y%m%d%H%M}.{id}@{m['who'].split('@')[1].rstrip('>')}>"
    if "html" in m: msg.set_content("This message is best read as HTML.\n"); msg.add_alternative(m["html"], subtype="html"); msg.get_payload()[1].add_related(getattr(pictures, m["picture"])(v), "image", "png", cid="<picture>", filename=f"{m['picture']}.png")
    else: msg.set_content(m["body"])
    for i, part in enumerate(p for p in msg.walk() if p.is_multipart()): part.set_boundary(f"=-=-{id}-{i}-=-=")
    return msg.as_bytes()


def picture_files(v: dict) -> dict[str, bytes]:
    """The pictures of sites in the shared folder, named as pictures are named here."""
    return {f"{n}.png": pictures.about(v, k) for n, k in zip(picture_names(v), v["about"])} | {"receipt_from_the_grass.png": pictures.receipt(v)}
def saved_files(v: dict) -> dict[str, bytes]:
    return {f"{n}.zip": b"PK\x05\x06" + bytes(18) for n in data_names(v)}


def main(seed: int, out: Path) -> None:
    v = values(seed); made = []; H, S = out / "home", out / "shared/documents"; C = H / "Documents/desk"

    def put(path: Path, make, when: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True); make(path) if callable(make) else path.write_bytes(make) if isinstance(make, bytes) else path.write_text(make, encoding="utf-8"); made.append((path, stamp(when)))
    w = lambda f: lambda p: f(p, v)
    put(H / "Desktop/to-do_thursday.txt", doc.todo(v), "2027-01-13 18:20")
    for name, make, when in (("tickets_december_01.ods", doc.december, "2027-01-12 15:15"), ("letter_season_01.odt", doc.letter, "2027-01-12 11:20"), ("about_windows_01.ods", doc.about, "2027-01-13 17:12"), ("contracts_new_01.ods", doc.contracts, "2027-01-04 11:12")): put(C / name, w(make), when)
    put(C / "while_they_wait.odt", doc.hold, "2026-12-09 10:33")
    for f, b in picture_files(v).items(): put(S / "pictures" / f, b, "2027-01-13 15:11")
    for f, b in saved_files(v).items(): put(S / "saved" / f, b, "2027-01-12 14:40")
    for d in ("Downloads", "Pictures", "Documents/offers"): (H / d).mkdir(parents=True, exist_ok=True)
    put(out / "site/shelf.png", pictures.shelf(v), "2027-01-14 08:00"); put(out / "site/t_wickerby.png", pictures.calendar(v, "wickerby"), "2027-01-14 08:00"); put(out / "site/t_peddler.png", pictures.calendar(v, "peddler"), "2027-01-14 08:00")
    for i, m in enumerate(mails.history(v)):
        at = dt.datetime.fromisoformat(m["at"]).replace(tzinfo=dt.timezone.utc); put(out / "mail" / ("new" if m.get("new") else "cur") / f"{int(at.timestamp())}.M{i:02d}.thrushwell{'' if m.get('new') else ':2,S'}", message(v, m, at, f"{i:02d}"), m["at"])
    for id, m in mails.arriving(v).items(): put(out / "later" / f"{id}.eml", message(v, m, None, id), "2027-01-14 08:00")
    for p, t in made: os.utime(p, (t, t))
    for p, when in ((C, "2027-01-13 17:30"), (H / "Documents/offers", "2026-12-09 09:00"), (H / "Documents", "2026-12-09 09:00"), (H / "Desktop", "2027-01-13 18:20"), (H / "Downloads", "2027-01-05 09:00"), (H / "Pictures", "2026-11-12 10:00"), (S / "pictures", "2027-01-13 15:11"), (S / "saved", "2027-01-12 14:40"), (S, "2027-01-13 15:11"), (S.parent, "2026-12-04 07:12")): os.utime(p, (stamp(when),) * 2)


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]))
