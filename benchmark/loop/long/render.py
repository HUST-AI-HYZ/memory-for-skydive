"""Makes the desk, the mailbox and the shared folder of the long world. Runs inside the desktop image, called by build.py.
usage: python3 -m loop.long.render <seed> <folder>"""
import datetime as dt, os, sys
from pathlib import Path

from loop.world import documents as old, render as base

from . import documents as doc, mails, pictures
from .draw import DAMAGE, FILE, SKETCH, values

HERE = Path(base.__file__).resolve().parent; stamp = base.stamp


def message(v: dict, m: dict, at, id: str) -> bytes:
    """A mail as in the gate; a form or an invoice as its attachment."""
    keep = base.pictures.FORMS, base.pictures.form; name = m.get("attach")
    if name: base.pictures.FORMS = {name: name}; base.pictures.form = lambda v, n: pictures.invoice(v, n) if n in pictures.BILLS else pictures.form(v, n)
    try: return base.message(v, m, at, id)
    finally: base.pictures.FORMS, base.pictures.form = keep


def main(seed: int, out: Path) -> None:
    v = values(seed); made = []; H, S = out / "home", out / "shared/documents"; LW, TOY = H / "Documents/low-water", H / "Documents/toys"

    def put(path: Path, make, when: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True); make(path) if callable(make) else path.write_bytes(make) if isinstance(make, bytes) else path.write_text(make, encoding="utf-8"); made.append((path, stamp(when)))
    w = lambda f, *a: lambda p: f(p, v, *a)
    put(H / "Desktop/LW_to-do_02.txt", doc.todo(v), "2027-01-13 17:58"); put(LW / "LW_loan-list_05.ods", w(old.loan_list), "2027-01-08 15:40"); put(LW / "LW_insurance_01.ods", w(old.insurance), "2027-01-13 10:20"); put(LW / "LW_labels_01.odt", w(doc.labels, ("LW-11",)), "2026-12-18 14:31"); put(LW / "LW_labels_02.odt", w(doc.labels), "2027-01-07 10:52")
    put(LW / "LW_press-note_01.odt", w(old.press_note), "2027-01-11 16:01"); put(LW / "LW_intro_02.odt", old.intro, "2027-01-08 14:18"); put(LW / "LW_wall-text_01.odt", w(doc.wall_text), "2027-01-06 13:09"); put(LW / "LW_condition_01.ods", doc.condition, "2027-01-07 15:33"); put(LW / "LW_catalogue_01.odt", w(doc.catalogue), "2027-01-11 11:27")
    put(LW / "LW_way-home_01.ods", w(doc.way_home), "2027-01-12 09:44"); put(LW / "LW_climate_01.ods", w(doc.climate), "2027-01-13 17:12"); put(LW / "LW_rooms_01.ods", w(doc.rooms), "2027-01-13 16:30"); put(LW / "LW_guests_01.ods", w(doc.guests), "2027-01-08 16:55")
    for f, l, when in (("loan-form_city-archive.pdf", "archive", "2026-12-18 11:12"), ("loan-form_marchetti.pdf", "marchetti", "2027-01-05 16:55")): put(LW / "forms" / f, pictures.form(v, f), when)
    put(TOY / "TOY_labels_03.odt", w(doc.toy_labels), "2026-09-22 11:44"); put(TOY / "TOY_wall-text_02.odt", old.toy_wall, "2026-09-18 09:27"); put(S / "river_notes.odt", w(old.river_notes), "2026-12-03 10:15"); put(S / "prints_and_maps.odt", old.prints, "2027-01-07 16:48"); put(S / "rooms_4-5-6.png", pictures.plan(v["case"], v["room"]), "2027-01-13 10:58"); put(S / "work_schedule.ods", w(old.schedule), "2027-01-13 11:01")
    for n, who in enumerate(v["photos"], 1): put(S / "poster" / f"poster-{n}.jpg", (HERE / "photos" / f"{who}.jpg").read_bytes(), "2027-01-14 08:06")
    for d in ("Downloads", "Pictures"): (H / d).mkdir(parents=True, exist_ok=True)
    for k in (2, 3): put(out / f"later/rooms_{k}.png", pictures.plan(v[f"case{k}"], v[f"room{k}"]), "2027-01-14 09:00")
    for n in DAMAGE: put(out / "later/condition" / FILE[n], pictures.sketch(v, n), "2027-01-14 08:00")
    for i, m in enumerate(mails.history(v)):
        at = dt.datetime.fromisoformat(m["at"]).replace(tzinfo=dt.timezone.utc); put(out / "mail" / ("new" if m.get("new") else "cur") / f"{int(at.timestamp())}.M{i:02d}.orrisford{'' if m.get('new') else ':2,S'}", message(v, m, at, f"{i:02d}"), m["at"])
    for id, m in mails.arriving(v).items(): put(out / "later" / f"{id}.eml", message(v, m, None, id), "2027-01-14 08:00")
    for p, t in made: os.utime(p, (t, t))
    for p, when in ((LW / "forms", "2027-01-05 16:55"), (LW, "2027-01-13 17:12"), (TOY, "2026-09-22 11:44"), (H / "Documents", "2026-12-09 09:00"), (H / "Desktop", "2027-01-13 17:58"), (H / "Downloads", "2027-01-05 09:00"), (H / "Pictures", "2026-11-12 10:00"), (S / "poster", "2027-01-14 08:06"), (S, "2027-01-14 08:06"), (S.parent, "2026-12-04 07:12")): os.utime(p, (stamp(when),) * 2)


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]))
