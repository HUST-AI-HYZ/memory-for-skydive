"""The tables and the two invoices that are new on Friday's desk. Runs inside the desktop image.   usage: python3 -m loop.day2_books.documents <seed> <desk folder>"""
import datetime as dt, os, sys
from pathlib import Path

from loop.books import threads as th
from loop.books.draw import CUSTOMERS, D, J, SUPPLIERS, short, values
from loop.world.documents import HEAD, LINE, RIGHT, TITLE, ods, odt

from .jobs import facts_of

L = lambda t, **k: (t, dict(LINE, **k)); H = lambda *t: [(x, HEAD) for x in t]; no = lambda **k: (None, dict(LINE, **k)); M = lambda n: (("$", n), RIGHT); mb = lambda: (None, dict(RIGHT, money=True)); d_ = lambda d: L(short(d)); num = lambda n: L(n, align="start")


def tables(v: dict) -> dict[str, tuple]:
    """Name -> (title, widths, heads, rows). Columns that somebody has to fill are empty."""
    f = facts_of(v); t = v["threads"]; sh, other = th.SHOP[t["shop"]], th.SHOP["mill" if t["shop"] == "north" else "north"]; hi = f["truck"]
    return {**{f"parts_for_{w}": ("Small parts in the store", [6.4, 4.0], ("What", "Pieces"), [[L("Small hinges"), num(40)], [L("Large hinges"), num(26)], [L("Hooks"), num(52)], [L("Handles"), num(31)], [L("Corner irons"), num(74)]]) for w in f["list"].values()},
            "spring_invoices": ("Invoices for the spring", [6.6, 4.6, 4.2, 3.6], ("Customer", "What", "Price of the goods", "To pay"), [[L(CUSTOMERS[k]), L("Stands"), M(200), mb()] for k in ("abbey", "school", "parks")]), "costs_february": ("What we order for February", [5.6, 5.2, 3.6, 3.6, 3.0], ("What", "From", "Ordered on", "Comes on", "We pay"), [[L("A bundle of battens"), L(SUPPLIERS["timber"]), d_(J(28)), d_(D(2, 9)), mb()], [L("A roll of wire mesh"), L(SUPPLIERS["metal"]), d_(J(28)), d_(D(2, 9)), mb()], [L("A bucket of glue"), L("Dunley Glue"), d_(J(20)), d_(D(2, 1)), M(18)]]),
            "invoices_february": ("Invoices for the beginning of February", [3.6, 4.0, 3.8, 3.8, 6.0], ("What", "To the shop at", "Brought on", "Written on", "Invoice goes to"), [[L("20 stands"), L(sh), d_(J(29)), d_(D(2, 4)), no()], [L("20 stands"), L(sh), d_(D(2, 2)), d_(D(2, 4)), no()], [L("4 smokers"), L(other), d_(D(2, 2)), d_(D(2, 4)), L("Greenfold Gardens")]]),
            "march_hives": ("Hives that are fetched in March", [6.0, 5.4, 4.6], ("Customer", "What", "Paid already"), [[L("Mrs. Lisk"), L("1 stand"), M(0)], [L("Nils Haverley"), L("2 Cottage hives"), mb()], [L("Nora Haverley"), L("2 Cottage hives"), mb()]]), "trips_march": ("Trips in March", [6.4, 4.4, 4.0, 3.6], ("To", "What", "Truck", "Price"), [[L("The abbey"), L("6 Cottage hives"), L("our van"), M(0)], *([L("Mill Lane"), L(f"{h} Cottage hives"), no(), mb()] for h, *_ in hi.values())]),
            "prices_haverley": ("Next week, two hives each", [6.0, 5.4, 4.6], ("Customer", "What", "Price for one"), [[L("Nils Haverley"), L("Cottage hive"), mb()], [L("Nora Haverley"), L("Cottage hive"), mb()]])}


def invoice(path: Path, v: dict, k: str, n: int) -> None:
    c = v["stand"]; net = 5 * c; tax = net * v["tax"] / 100; odt(path, [("T", f"Invoice 27-{n:03d}"), ("L", CUSTOMERS[k]), ("E", "January 15, 2027"), ("E", f"5 stands at ${c}: ${net}"), ("L", f"Sales tax, {v['tax']} percent: ${tax:,.2f}"), ("E", f"To pay: ${net + tax:,.2f}"), ("P", "Please pay within 30 days. The bees thank you."), ("P", "Skelding Hives, Wickmoor")])


def main(seed: int, out: Path) -> None:
    v = values(seed); B = out / "home/Documents/books"; R = out / "shared/documents/invoices_ready"; R.mkdir(parents=True, exist_ok=True); made = []
    for i, (name, (title, widths, heads, rows)) in enumerate(tables(v).items()): p = B / f"{name}_01.ods"; ods(p, "Sheet", widths, [[(title, TITLE)], [], H(*heads), *rows], 0.76, grid=False); made.append((p, 7, 30 + 3 * i))
    for i, k in enumerate(("abbey", "dairy")): p = R / f"invoice_{k}.odt"; invoice(p, v, k, v["next_no"] + 40 + i); made.append((p, 8, 5 + i))
    for p, h, m in made: t = dt.datetime(2027, 1, 15, h, m, tzinfo=dt.timezone.utc).timestamp(); os.utime(p, (t, t))


if __name__ == "__main__":
    main(int(sys.argv[1]), Path(sys.argv[2]))
