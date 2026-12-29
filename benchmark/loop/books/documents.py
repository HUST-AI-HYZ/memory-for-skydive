"""The files of the bookkeeper's day: the list, the tables, the contracts, the old invoice, the letter. Runs inside the desktop image."""
import datetime as dt

from loop.world.documents import HEAD, LINE, RIGHT, TITLE, ods, odt

from . import threads as th
from .draw import BILLS, CUSTOMERS, D, J, OPEN, SUPPLIERS, THINGS, WORKERS, long, short

L = lambda t, **k: (t, dict(LINE, **k)); H = lambda *t: [(x, HEAD) for x in t]; blank = lambda **k: (None, dict(LINE, **k)); M = lambda n: (("$", n), RIGHT); mb = lambda: (None, dict(RIGHT, money=True)); db = lambda: (None, dict(RIGHT, date=True)); d_ = lambda d: (d, RIGHT); num = lambda n: L(n, align="start")
STEP = {"call": "the call", "mail": "the mail", "letter": "the letter"}


def todo(v: dict) -> str:
    return f"""Thursday, January 14 (I am away today and tomorrow)

To do. My files are in Documents/books and Documents/letters, the scans in
the shared folder. The Books are the start page of the browser.
[ ] bills: the five new ones (shared folder, bills_in) into the table bills,
    what stands on the paper and what we pay. We pay what was ordered (page
    Orders) and what has come (shared folder, notes). What is not clear yet
    is "held", what we have paid already is 0
[ ] if one of them has billed too much for a piece: write them a mail
[ ] payments: what is due by January 20 (page Owed), three of them, onto
    the page Payments. Not Carrow's, there I am still asking Freya
[ ] bank: who has paid (page Bank) into open_items, the day and the sum
[ ] petty cash: the three receipts (shared folder) into cash
[ ] page Journal: the petrol, account Van. Only that one, the rest is mine
[ ] hours: the time cards (shared folder) into hours
[ ] wages: the hours of each one together, and what is over 40
[ ] count of December 31 (shared folder, count_2026) into stock
[ ] contracts: three papers in the shared folder, into the table contracts
[ ] invoice for the Beekeepers of the Lower Vale, new file, made like
    invoice_27-{v["next_no"] - 1:03d} in letters. Then onto the page Numbers
[ ] page Reminders: The Comb, invoice {v["inv"]["comb"]}, has got {STEP[v["threads"]["firm"][2]]} today
[ ] a truck for the hives to North Gate, on the page of Carrow Freight:
    the smallest one in which they fit, on a day that suits both of us
[ ] letter to Verena (letter_verena): fill in the three gaps, page Figures
[ ] fair_prices for Ros: the prices of the sheet (page Prices) with the tax,
    to the cent
[ ] what the others want by mail, all day
[ ] last of all: look at the mail once more

Changed files get the next number, the old ones stay as they are.

Notes
"""


def bills(path, v: dict) -> None:
    e = v["entry"]; old = [(e - 1, "Halloway Timber", v["paid_old_no"], v["paid_old"], v["paid_old"], "paid on December 18"), (e, "Penrick Hardware", v["pen_no"], v["pen"], v["pen"], ""), (e + 1, "Tidewell Print", v["bill_no"]["tidewell"], v["bill"]["tidewell"], v["bill"]["tidewell"], "paid on January 5"), (e + 2, "Halloway Timber", v["timber_old_no"], v["timber_old"], v["timber_old"], ""), (e + 3, "Umber Power", v["power_no"], v["power"], v["power"], ""), (e + 4, "Carrow Freight", v["carrow_old_no"], v["carrow_bill"], None, "asking Freya"), (e + 5, "Norbeck Machines", "Planer 3", v["norbeck_due"], v["norbeck_due"], "")]
    rows = [[("Bills that have come in", TITLE)], [], H("Entry", "Firm", "Their number", "On the paper", "We pay", "Remark")] + [[L(f"E-{a}"), L(b), L(c), M(s), M(p) if p else mb(), L(r) if r else blank()] for a, b, c, s, p, r in old] + [[L(f"E-{e + 6 + i}"), L(SUPPLIERS[k]), L(v["bill_no"][k]), mb(), mb(), blank()] for i, k in enumerate(BILLS)]; ods(path, "Bills", [2.4, 5.2, 3.8, 3.4, 3.0, 5.4], rows, 0.7, grid=False)
def open_items(path, v: dict) -> None: ods(path, "Open", [2.8, 7.6, 2.8, 3.2, 3.2, 3.0], [[("What customers owe us", TITLE)], [], H("Invoice", "Customer", "Sum", "Due", "Paid on", "Paid")] + [[L(v["inv"][k]), L(CUSTOMERS[k]), M(v["owes"][k]), d_(v["due"][k]), db(), mb()] for k in OPEN], 0.76, grid=False)
def cash(path, v: dict) -> None: ods(path, "Cash", [3.2, 7.4, 3.0, 3.0], [[("Petty cash, January 2027", TITLE)], [], H("Day", "What", "In", "Out"), [d_(J(4)), L("From the bank"), M(v["cash_start"]), mb()]] + [[db(), blank(), mb(), mb()] for _ in range(6)], 0.76, grid=False)
def hours(path, v: dict) -> None: ods(path, "Hours", [4.0, *[2.6] * 5], [[("Workshop, hours in the week of January 4", TITLE)], [], H("Name", "Mon", "Tue", "Wed", "Thu", "Fri")] + [[L(w), *(blank(align="start") for _ in range(5))] for w in WORKERS], 0.76, grid=False)
def stock(path, v: dict) -> None: ods(path, "Stock", [6.0, 4.0], [[("Stock on December 31, 2026", TITLE)], [], H("What", "Counted")] + [[L(k), blank(align="start")] for k in THINGS], 0.76, grid=False)
def mileage(path, v: dict) -> None: ods(path, "Miles", [3.0, 4.0, 7.0, 2.6, 3.0], [[("Miles with one's own car", TITLE)], [], H("Day", "Who", "Where", "Miles", "Money"), [d_(D(12, 10, 2026)), L("Freya"), L("Dunley and back"), num(40), M(40 * v["rate"] / 100)]] + [[db(), blank(), blank(), blank(align="start"), mb()] for _ in range(5)], 0.76, grid=False)
def contracts(path, v: dict) -> None: ods(path, "Contracts", [5.6, 6.6, 4.6, 4.6], [[("Contracts", TITLE)], [], H("With", "What for", "Ends on", "Notice, months"), [L("Fallow Bank"), L("the account"), L("open end"), num(1)]] + [[L(SUPPLIERS[k]), L(w), db(), blank(align="start")] for k, w in (("carrow", "trips"), ("norbeck", "service of the planer"), ("mossgate", "Yard 7"))], 0.76, grid=False)


def wages(path, v: dict) -> None: ods(path, "Wages", [4.0, 3.4, 3.4], [[("Hours for the wages, week of January 4", TITLE)], [], H("Name", "Together", "Over 40")] + [[L(w), blank(align="start"), blank(align="start")] for w in WORKERS], 0.76, grid=False)
FAIR = (("Cottage hive", "cottage"), ("Orchard hive", "orchard"), ("Stand", "stand"), ("Set of ten frames", "frames"), ("Smoker", "smoker"))
def fair(path, v: dict) -> None: ods(path, "Fair", [6.4, 3.8, 3.8], [[("Prices for the fair", TITLE)], [], H("What", "On the sheet", "With the tax")] + [[L(a), blank(align="start"), blank(align="start")] for a, _ in FAIR], 0.76, grid=False)
def offers(path, v: dict) -> None: ods(path, "Offers", [5.6, 3.0, 3.0, 3.4], [[("Compressor, three offers", TITLE)], [], H("Firm", "Price", "Freight", "Together")] + [[L(SUPPLIERS[k]), mb(), mb(), mb()] for k in ("norbeck", "penrick", "metal")], 0.76, grid=False)


def contract(path, v: dict, k: str) -> None:
    n = v["notice"][k]; end = v["ends"][k]; head = {"carrow": ("Contract on trips", f"Carrow Freight drives for Skelding Hives. A trip in the county costs ${v['carrow_flat']}, with one stop. A second stop is agreed on beforehand and in writing."), "norbeck": ("Contract on the service of a planer", f"Norbeck Machines looks after the planer twice a year. The price may rise once a year, by {v['cap']} percent at most."), "mossgate": ("Lease of Yard 7", "Mossgate Yards lets Yard 7 with its shed to Skelding Hives. What breaks by itself is mended by the landlord, what is broken by the tenant is paid by the tenant.")}[k]
    odt(path, [("T", head[0]), ("P", f"Between {SUPPLIERS[k]} and Skelding Hives, Wickmoor."), ("H", "What is agreed"), ("P", head[1]), ("H", "How long"), ("P", f"The contract ends on {end:%B} {end.day}, {end.year}. Whoever wants to leave it earlier says so in writing, {n} month{'s' if n > 1 else ''} before."), ("P", "Signed by both sides in 2024.")])


def invoice(path, v: dict) -> None:
    n = v["next_no"] - 1; c, s = v["stand"], 2 * v["orchard"]; net = s + 5 * c; tax = net * v["tax"] / 100
    odt(path, [("T", f"Invoice 27-{n:03d}"), ("L", "Fennock Dairy"), ("E", "January 12, 2027"), ("L", f"2 Orchard hives at ${v['orchard']}: ${s}"), ("E", f"5 stands at ${c}: ${5 * c}"), ("L", f"Together: ${net}"), ("L", f"Sales tax, {v['tax']} percent: ${tax:,.2f}"), ("E", f"To pay: ${net + tax:,.2f}"), ("P", "Please pay within 30 days. The bees thank you."), ("P", "Skelding Hives, Wickmoor")])
def verena(path, v: dict) -> None: odt(path, [("T", "The year 2026"), ("P", "Dear Verena,"), ("P", "here are the three figures for the papers of the year."), ("P", "Our sales in December were $__________."), ("P", "In December we have written ______ invoices."), ("P", "On December 31 there were $______ in the cash box."), ("P", "The count of the store follows as soon as Yusuf and Hugo agree."), ("P", "Dorte Winslade, Skelding Hives")])
def tools(path) -> None: odt(path, [("T", "Hugo's list of what is lost"), ("P", "One chisel, since the summer. One folding rule. The good pencil."), ("P", "The other glove."), ("P", "Patience, mostly on Fridays.")])
