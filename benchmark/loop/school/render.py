"""Makes the desk, the mailbox and the shared folder of the school's day. Runs inside the desktop image, called by build.py.
usage: python3 -m loop.school.render <seed> <folder>"""
import datetime as dt, email.policy, os, sys
from email.message import EmailMessage
from pathlib import Path

from . import documents as doc, mails, pictures
from .draw import FULL, NO, SOLUTIONS, values

stamp = lambda s: dt.datetime.fromisoformat(s + "+00:00").timestamp()


def message(v: dict, m: dict, at: dt.datetime | None, id: str) -> bytes:
    """A mail; without `at` it gets its date, its number and what it answers when it is brought (desktop/serve.py)."""
    msg = EmailMessage(policy=email.policy.SMTP); msg["From"] = m["who"]; msg["To"] = mails.ME; msg["Subject"] = m["subject"].strip() or "Re:"
    if at: msg["Date"] = at; msg["Message-ID"] = f"<{at:%Y%m%d%H%M}.{id}@{m['who'].split('@')[1].rstrip('>')}>"
    if "html" in m: msg.set_content("This message is best read as HTML.\n"); msg.add_alternative(m["html"], subtype="html"); msg.get_payload()[1].add_related(getattr(pictures, m["picture"])(v), "image", "png", cid="<picture>", filename=f"{m['picture']}.png")
    else: msg.set_content(m["body"])
    if m.get("attach"): msg.add_attachment(pictures.attachment(v, m["attach"]), maintype="application", subtype="pdf", filename=m["attach"])
    for i, part in enumerate(p for p in msg.walk() if p.is_multipart()): part.set_boundary(f"=-=-{id}-{i}-=-=")
    return msg.as_bytes()


def main(seed: int, out: Path) -> None:
    v = values(seed); made = []; H, S = out / "home", out / "shared/documents"; C, E = H / "Documents/8C", H / "Documents/11A"

    def put(path: Path, make, when: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True); make(path) if callable(make) else path.write_bytes(make) if isinstance(make, bytes) else path.write_text(make, encoding="utf-8"); made.append((path, stamp(when)))
    w = lambda f, *a: lambda p: f(p, v, *a)
    put(H / "Desktop/to-do_thursday.txt", doc.todo(v), "2027-01-13 18:20")
    for name, make, when in (("8C_marks_01.ods", doc.marks, "2027-01-13 09:15"), ("8C_test_circuits.odt", doc.test, "2027-01-08 14:20"), ("8C_trip_01.ods", doc.trip, "2027-01-13 16:05"), ("8C_weather_01.ods", doc.weather, "2027-01-13 17:12"), ("8C_readings_01.ods", doc.readings, "2027-01-12 11:10"), ("8C_books_01.ods", doc.books, "2027-01-11 15:30"),
                             ("8C_duty_01.ods", doc.duty, "2027-01-04 16:45"), ("8C_letter_01.odt", doc.letter, "2027-01-12 18:02"), ("8C_comments_01.odt", doc.comments, "2027-01-13 17:30"), ("bottles_01.ods", doc.bottles, "2027-01-08 15:55")): put(C / name, w(make), when)
    put(C / "8C_notes.txt", doc.NOTES, "2027-01-12 16:12"); put(E / "11A_seats_01.ods", w(doc.seats), "2027-01-13 17:48"); put(E / "work_friday.odt", w(doc.work), "2027-01-13 17:05"); put(E / "11A_old-papers.odt", doc.old_papers, "2026-12-09 10:33")
    put(S / "hall_11A.png", pictures.hall(v, ""), "2027-01-13 13:02"); put(S / "test_group-B.png", pictures.test_sheet(v), "2027-01-13 15:11"); put(S / "tray_slips_02.odt", w(doc.slips), "2027-01-07 14:40"); put(S / "scheme_circuits.odt", w(doc.scheme), "2026-12-15 12:20"); put(S / "lab_songs.odt", doc.songs, "2026-11-19 13:37")
    for i in range(1, 5): put(S / "site" / f"tower-{i}.png", pictures.tower(v, i), "2027-01-14 08:02")
    for d in ("Downloads", "Pictures"): (H / d).mkdir(parents=True, exist_ok=True)
    for k in "23": put(out / f"later/hall_{k}.png", pictures.hall(v, k), "2027-01-14 09:00")
    for s in SOLUTIONS: put(out / f"later/labels/solution_{s}.png", pictures.label(v, s), "2027-01-14 08:00")
    for i, m in enumerate(mails.history(v)):
        at = dt.datetime.fromisoformat(m["at"]).replace(tzinfo=dt.timezone.utc); put(out / "mail" / ("new" if m.get("new") else "cur") / f"{int(at.timestamp())}.M{i:02d}.marlsbeck{'' if m.get('new') else ':2,S'}", message(v, m, at, f"{i:02d}"), m["at"])
    for id, m in mails.arriving(v).items(): put(out / "later" / f"{id}.eml", message(v, m, None, id), "2027-01-14 08:00")
    for p, t in made: os.utime(p, (t, t))
    for p, when in ((C, "2027-01-13 17:30"), (E, "2027-01-13 17:48"), (H / "Documents", "2026-12-09 09:00"), (H / "Desktop", "2027-01-13 18:20"), (H / "Downloads", "2027-01-05 09:00"), (H / "Pictures", "2026-11-12 10:00"), (S / "site", "2027-01-14 08:02"), (S, "2027-01-14 08:02"), (S.parent, "2026-12-04 07:12")): os.utime(p, (stamp(when),) * 2)


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]))
