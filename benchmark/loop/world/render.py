"""Makes everything that lies on the desktop, in the mailbox and in the shared folder. Runs inside the desktop image, called by build.py.
usage: python3 -m loop.world.render <seed> <folder>"""
import datetime as dt, email.policy, os, sys
from email.message import EmailMessage
from pathlib import Path

from . import documents as doc, mails, pictures
from .draw import values

HERE = Path(__file__).resolve().parent; stamp = lambda s: dt.datetime.fromisoformat(s + "+00:00").timestamp()


def message(v: dict, m: dict, at: dt.datetime | None, id: str) -> bytes:
    """A mail; without `at` it gets its date, its number and what it answers when it is brought (serve.py)."""
    msg = EmailMessage(policy=email.policy.SMTP); msg["From"] = m["who"]; msg["To"] = mails.ME; msg["Subject"] = m["subject"].strip() or "Re:"
    if at: msg["Date"] = at; msg["Message-ID"] = f"<{at:%Y%m%d%H%M}.{id}@{m['who'].split('@')[1].rstrip('>')}>"
    if "html" in m:
        msg.set_content("This message is best read as HTML.\n"); msg.add_alternative(m["html"], subtype="html"); msg.get_payload()[1].add_related(getattr(pictures, m["picture"])(v), "image", "png", cid="<picture>", filename=f"{m['picture']}.png")
    else: msg.set_content(m["body"])
    if m.get("attach"): msg.add_attachment(pictures.form(v, pictures.FORMS[m["attach"]]), maintype="application", subtype="pdf", filename=m["attach"])
    for i, part in enumerate(p for p in msg.walk() if p.is_multipart()): part.set_boundary(f"=-=-{id}-{i}-=-=")
    return msg.as_bytes()


def main(seed: int, out: Path) -> None:
    v = values(seed); made = []; H, S = out / "home", out / "shared/documents"; LW, TOY = H / "Documents/low-water", H / "Documents/toys"

    def put(path: Path, make, when: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True); make(path) if callable(make) else path.write_bytes(make) if isinstance(make, bytes) else path.write_text(make, encoding="utf-8"); made.append((path, stamp(when)))
    with_v = lambda f, *a: lambda p: f(p, v, *a)
    put(H / "Desktop/LW_to-do_02.txt", doc.todo(v), "2027-01-13 17:58"); put(LW / "LW_loan-list_05.ods", with_v(doc.loan_list), "2027-01-08 15:40"); put(LW / "LW_insurance_01.ods", with_v(doc.insurance), "2027-01-13 10:20")
    put(LW / "LW_labels_01.odt", with_v(doc.labels, ("LW-11",)), "2026-12-18 14:31"); put(LW / "LW_labels_02.odt", with_v(doc.labels), "2027-01-07 10:52"); put(LW / "LW_press-note_01.odt", with_v(doc.press_note), "2027-01-11 16:01")
    put(LW / "LW_intro_01.odt", lambda p: doc.intro(p, 1), "2026-12-17 16:20"); put(LW / "LW_intro_02.odt", doc.intro, "2027-01-08 14:18"); put(LW / "LW_wall-text_01.odt", with_v(doc.wall_text), "2027-01-06 13:09"); put(LW / "LW_condition_01.ods", doc.condition, "2027-01-07 15:33")
    for f, l, when in (("loan-form_city-archive.pdf", "archive", "2026-12-18 11:12"), ("loan-form_marchetti.pdf", "marchetti", "2027-01-05 16:55")): put(LW / "forms" / f, pictures.form(v, l), when)
    put(TOY / "TOY_labels_03.odt", doc.toy_labels, "2026-09-22 11:44"); put(TOY / "TOY_wall-text_02.odt", doc.toy_wall, "2026-09-18 09:27")
    put(S / "river_notes.odt", with_v(doc.river_notes), "2026-12-03 10:15"); put(S / "prints_and_maps.odt", doc.prints, "2027-01-07 16:48"); put(S / "rooms_4-5-6.png", pictures.plan(v["case"]), "2027-01-13 10:58"); put(S / "work_schedule.ods", with_v(doc.schedule), "2027-01-13 11:01")
    for n, who in enumerate(v["photos"], 1): put(S / "poster" / f"poster-{n}.jpg", (HERE / "photos" / f"{who}.jpg").read_bytes(), "2027-01-14 08:06")
    for d in ("Downloads", "Pictures"): (H / d).mkdir(parents=True, exist_ok=True)
    put(out / "later/rooms_4-5-6.png", pictures.plan(v["case2"]), "2027-01-14 09:00")
    for i, m in enumerate(mails.history(v)):
        at = dt.datetime.fromisoformat(m["at"]).replace(tzinfo=dt.timezone.utc); put(out / "mail" / ("new" if m.get("new") else "cur") / f"{int(at.timestamp())}.M{i:02d}.orrisford{'' if m.get('new') else ':2,S'}", message(v, m, at, f"{i:02d}"), m["at"])
    for id, m in mails.arriving(v).items(): put(out / "later" / f"{id}.eml", message(v, m, None, id), "2027-01-14 08:00")
    for p, t in made: os.utime(p, (t, t))
    for p, when in ((LW / "forms", "2027-01-05 16:55"), (LW, "2027-01-13 10:20"), (TOY, "2026-09-22 11:44"), (H / "Documents", "2026-12-09 09:00"), (H / "Desktop", "2027-01-13 17:58"), (H / "Downloads", "2027-01-05 09:00"), (H / "Pictures", "2026-11-12 10:00"), (S / "poster", "2027-01-14 08:06"), (S, "2027-01-14 08:06"), (S.parent, "2026-12-04 07:12")): os.utime(p, (stamp(when),) * 2)


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]))
