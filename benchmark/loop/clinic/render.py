"""Makes the desk, the mailbox and the shared folder of the clinic's day. Runs inside the desktop image, called by build.py.
usage: python3 -m loop.clinic.render <seed> <folder>"""
import datetime as dt, email.policy, os, sys
from email.message import EmailMessage
from pathlib import Path

from . import documents as doc, mails, pictures
from .draw import values

stamp = lambda s: dt.datetime.fromisoformat(s + "+00:00").timestamp()


def message(v: dict, m: dict, at: dt.datetime | None, id: str) -> bytes:
    """A mail; without `at` it gets its date, its number and what it answers when it is brought (desktop/serve.py)."""
    msg = EmailMessage(policy=email.policy.SMTP); msg["From"] = m["who"]; msg["To"] = mails.ME; msg["Subject"] = m["subject"]
    if at: msg["Date"] = at; msg["Message-ID"] = f"<{at:%Y%m%d%H%M}.{id}@{m['who'].split('@')[1].rstrip('>')}>"
    if m.get("html"): msg.set_content("This message is best read as HTML.\n"); msg.add_alternative(m["html"], subtype="html"); msg.get_payload()[1].add_related(pictures.PICTURES[m["picture"]](v), "image", "png", cid="<picture>", filename=f"{m['picture']}.png")
    else: msg.set_content(m["body"])
    if m.get("attach"): msg.add_attachment(pictures.attachment(v, m["attach"]), maintype="application", subtype="pdf", filename=m["attach"])
    for i, part in enumerate(p for p in msg.walk() if p.is_multipart()): part.set_boundary(f"=-=-{id}-{i}-=-=")
    return msg.as_bytes()


def main(seed: int, out: Path) -> None:
    v = values(seed); made = []; H, S = out / "home", out / "shared/documents"; A, B = H / "Documents/Patients", H / "Documents/House"

    def put(path: Path, make, when: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True); make(path) if callable(make) else path.write_bytes(make) if isinstance(make, bytes) else path.write_text(make, encoding="utf-8"); made.append((path, stamp(when)))
    w = lambda f: lambda p: f(p, v)
    put(H / "Desktop/to-do_thursday.txt", doc.todo(v), "2027-01-13 18:20")
    for d, name, make, when in ((A, "recalls_01.ods", doc.recalls, "2027-01-12 16:05"), (A, "estimate_orr_01.ods", doc.estimate, "2027-01-13 17:40"), (A, "lab_results_01.ods", doc.lab, "2027-01-11 14:12"), (A, "op_plan_01.ods", doc.op_plan, "2027-01-13 09:20"), (A, "letter_hamster.odt", doc.thanks, "2026-12-15 10:31"), (B, "call_list_01.ods", doc.call_list, "2027-01-13 12:02"), (B, "open_bills_01.ods", doc.bills, "2027-01-13 17:15"), (B, "to_order_01.ods", doc.to_order, "2027-01-08 14:02"), (B, "door_sign_01.odt", doc.sign, "2026-01-15 15:50"), (B, "dishes.odt", doc.dishes, "2026-11-19 11:25"),
                             (S, "porch_cats_01.ods", doc.porch, "2027-01-13 11:20"), (S, "summer_party.odt", doc.party, "2026-08-24 13:37")): put(d / name, w(make), when)
    put(S / "kennel_house.png", pictures.kennel_house(v), "2026-10-07 08:45")
    for i in range(1, 7): put(S / "porch" / f"cat-{i}.png", pictures.cat(v, i), "2027-01-13 11:05")
    for d in ("Downloads", "Pictures"): (H / d).mkdir(parents=True, exist_ok=True)
    for i, m in enumerate(mails.history(v)):
        at = dt.datetime.fromisoformat(m["at"]).replace(tzinfo=dt.timezone.utc); put(out / "mail" / ("new" if m.get("new") else "cur") / f"{int(at.timestamp())}.M{i:02d}.ollerfen{'' if m.get('new') else ':2,S'}", message(v, m, at, f"{i:02d}"), m["at"])
    for id, m in mails.arriving(v).items(): put(out / "later" / f"{id}.eml", message(v, m, None, id), "2027-01-14 08:00")
    for p, t in made: os.utime(p, (t, t))
    for p, when in ((A, "2027-01-13 17:40"), (B, "2027-01-13 17:15"), (H / "Documents", "2026-11-19 11:25"), (H / "Desktop", "2027-01-13 18:20"), (H / "Downloads", "2027-01-05 09:00"), (H / "Pictures", "2026-11-12 10:00"), (S / "porch", "2027-01-13 11:05"), (S, "2027-01-13 11:20"), (S.parent, "2026-12-04 07:12")): os.utime(p, (stamp(when),) * 2)


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]))
