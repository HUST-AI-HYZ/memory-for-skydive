"""Makes the desk, the mailbox and the shared folder of the bookkeeper's day. Runs inside the desktop image, called by build.py.
usage: python3 -m loop.books.render <seed> <folder>"""
import datetime as dt, email.policy, os, sys
from email.message import EmailMessage
from pathlib import Path

from . import documents as doc, mails, pictures
from .draw import BILLS, values

stamp = lambda s: dt.datetime.fromisoformat(s + "+00:00").timestamp()


def message(v: dict, m: dict, at: dt.datetime | None, id: str) -> bytes:
    """A mail; without `at` it gets its date and its number when it is brought (desktop/serve.py)."""
    msg = EmailMessage(policy=email.policy.SMTP); msg["From"] = m["who"]; msg["To"] = mails.ME; msg["Subject"] = m["subject"]
    if at: msg["Date"] = at; msg["Message-ID"] = f"<{at:%Y%m%d%H%M}.{id}@{m['who'].split('@')[1].rstrip('>')}>"
    if "html" in m: msg.set_content("This message is best read as HTML.\n"); msg.add_alternative(mails.plain(m["html"]), subtype="html"); msg.get_payload()[1].add_related(getattr(pictures, m["picture"])(v), "image", "png", cid="<picture>", filename=f"{m['picture']}.png")
    else: msg.set_content(mails.plain(m["body"]))
    if m.get("attach"): msg.add_attachment(pictures.attachment(v, m["attach"]), maintype="application", subtype="pdf", filename=m["attach"])
    for i, part in enumerate(p for p in msg.walk() if p.is_multipart()): part.set_boundary(f"=-=-{id}-{i}-=-=")
    return msg.as_bytes()


def main(seed: int, out: Path) -> None:
    v = values(seed); made = []; H, S = out / "home", out / "shared/documents"; B, L = H / "Documents/books", H / "Documents/letters"

    def put(path: Path, make, when: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True); make(path) if callable(make) else path.write_bytes(make) if isinstance(make, bytes) else path.write_text(make, encoding="utf-8"); made.append((path, stamp(when)))
    w = lambda f, *a: lambda p: f(p, v, *a)
    put(H / "Desktop/to-do_thursday.txt", doc.todo(v), "2027-01-13 18:40")
    for name, make, when in (("bills_01.ods", doc.bills, "2027-01-13 16:10"), ("open_items_01.ods", doc.open_items, "2027-01-13 16:25"), ("cash_01.ods", doc.cash, "2027-01-08 17:02"), ("hours_01.ods", doc.hours, "2027-01-11 08:15"), ("stock_01.ods", doc.stock, "2027-01-12 17:20"), ("mileage_01.ods", doc.mileage, "2026-12-11 09:40"), ("contracts_01.ods", doc.contracts, "2027-01-07 15:12"), ("wages_01.ods", doc.wages, "2027-01-11 08:18"), ("fair_prices_01.ods", doc.fair, "2027-01-12 11:30"), ("offers_01.ods", doc.offers, "2027-01-12 11:42")): put(B / name, w(make), when)
    put(L / f"invoice_27-{v['next_no'] - 1:03d}.odt", w(doc.invoice), "2027-01-12 14:30"); put(L / "letter_verena_01.odt", w(doc.verena), "2027-01-12 17:45"); put(L / "lost_things.odt", doc.tools, "2026-11-20 16:16")
    for k in BILLS: put(S / f"bills_in/{k if k not in ('timber', 'metal') else 'halloway-' + k}.png", pictures.bill(v, k), "2027-01-13 15:30")
    for k in ("timber", "metal", "lorne"): put(S / f"notes/note_{k if k == 'lorne' else 'halloway-' + k}.png", pictures.note(v, k), "2027-01-13 15:34")
    for i in range(3): put(S / f"receipts/receipt_{i + 1}.png", pictures.receipt_png(v, i), "2027-01-13 15:01")
    for k in ("carrow", "norbeck", "mossgate"): put(S / f"contracts/contract_{k}.odt", w(doc.contract, k), "2024-06-03 10:00")
    for k in v["offers"]: put(S / f"offers/compressor_{k if k != 'metal' else 'halloway-metal'}.png", pictures.compressor(v, k), "2027-01-12 10:20")
    put(S / "notes/note_wilk.png", pictures.note_wilk(v), "2027-01-13 14:50"); put(S / "meter.png", pictures.meter(v), "2027-01-04 07:58")
    put(S / "time_cards.png", pictures.time_cards(v), "2027-01-13 09:05"); put(S / "count_2026.png", pictures.count_sheet(v), "2027-01-12 16:41"); put(S / "yard.png", pictures.yard(v, ""), "2027-01-11 07:50"); put(out / "later/yard_2.png", pictures.yard(v, "2"), "2027-01-14 09:00"); (S / "to_print").mkdir(parents=True, exist_ok=True)
    for d in ("Downloads", "Pictures"): (H / d).mkdir(parents=True, exist_ok=True)
    for i, m in enumerate(mails.history(v)):
        at = dt.datetime.fromisoformat(m["at"]).replace(tzinfo=dt.timezone.utc); put(out / "mail" / ("new" if m.get("new") else "cur") / f"{int(at.timestamp())}.M{i:02d}.skelding{'' if m.get('new') else ':2,S'}", message(v, m, at, f"{i:02d}"), m["at"])
    for id, m in mails.arriving(v).items(): put(out / "later" / f"{id}.eml", message(v, m, None, id), "2027-01-14 08:00")
    for p, t in made: os.utime(p, (t, t))
    for p, when in ((B, "2027-01-13 16:25"), (L, "2027-01-12 17:45"), (H / "Documents", "2026-12-02 09:00"), (H / "Desktop", "2027-01-13 18:40"), (H / "Downloads", "2027-01-05 09:00"), (H / "Pictures", "2026-11-12 10:00"), *((S / d, "2027-01-13 15:34") for d in ("bills_in", "notes", "receipts", "contracts", "offers", "to_print")), (S, "2027-01-13 15:34"), (S.parent, "2026-12-04 07:12")): os.utime(p, (stamp(when),) * 2)


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]))
