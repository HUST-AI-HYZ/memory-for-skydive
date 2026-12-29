"""The jobs of the bookkeeper's day: where each comes from, what it needs, and what has to be true at the end (check.py). `again`: has to be done once
more when something changes; `early`: needs something that was on the screen before and is gone."""


def jobs(v: dict) -> list[dict]:
    J = lambda id, title, by, sources, checks, **kw: {"id": id, "title": title, "line": None, "by": by, "sources": sources, "needs": [], "checks": checks, **kw}
    return [
     J("bills", "Five new bills against orders and delivery notes", "list", ["five scans", "page Orders", "three delivery notes", "mails on the price of the legs"], ["on the paper and to pay for each: right, ordered price or the one that was settled, held, 0"], again=True),
     J("metal", "Who has billed too much for a piece", "list", ["page Orders", "scan"], ["Gerda has the price as ordered"]),
     J("pay", "Three payments", "list", ["page Owed", "page Suppliers"], ["three lines with sum, reference and account; the large one with a second name; none for Carrow"]),
     J("bank", "Who has paid", "list", ["page Bank, two lists", "mail of Imke"], ["day and sum for each customer who has paid"], again=True),
     J("cash", "Petty cash", "list", ["three receipts", "a fourth one by mail"], ["day, what for, and sum"], again=True),
     J("journal", "The petrol", "list", ["a receipt"], ["one line, account Van, the right sum"]),
     J("hours", "Hours of last week", "list", ["time cards", "mail of Hugo"], ["twenty numbers, one corrected"], again=True),
     J("stock", "Count of December 31", "list", ["count sheet", "mails of Hugo and Yusuf"], ["six numbers"], again=True),
     J("contracts", "Three contracts", "list", ["three papers"], ["end and notice for each"]),
     J("invoice", "Invoice for the Lower Vale", "list", ["mail of Ros", "page Prices", "page Numbers", "the last invoice"], ["number, goods, tax, sum; entered on the page Numbers"]),
     J("reminder", "A step for The Comb", "list", ["the list"], ["entered on the page Reminders"]),
     J("truck", "A truck to North Gate", "list", ["page of Carrow Freight", "mails of Imke and Yusuf", "page Calendar"], ["the smallest truck that is large enough, on the free day"]),
     J("letter", "Letter to Verena", "list", ["page Figures, which changes"], ["three figures"], again=True),
     J("wages", "Hours together, and over 40", "list", ["table hours"], ["eight numbers"], again=True),
     J("fair", "Prices for the fair", "list", ["page Prices, which changes", "tax"], ["five prices with the tax"], again=True),
     J("meter", "Reading of the night meter", "mail", ["picture"], ["the firm has the right one of two"]),
     J("statement", "A list of what is open", "mail", ["PDF", "table bills"], ["Bram hears which bill is paid already"]),
     J("offers", "Three compressors", "mail", ["three scans"], ["price, freight and sum of each; Freya has the cheapest one"]),
     J("cobbet", "A step for Cobbet Mill", "mail", ["mail of Cleo"], ["entered on the page Reminders"]),
     J("wilk", "Invoice for what was kept", "mail", ["our delivery note", "page Prices"], ["the number that was kept, tax, sum; entered on the page Numbers"]),
     J("miles2", "Hugo on the road", "mail", ["the mail", "How we work"], ["two trips with miles and money"]),
     J("even", "Are the two shops even", "mail", ["the lists of the bank", "mail of Imke"], ["nothing is open, and what is left over"]),
     J("cans", "How many cans came", "mail", ["delivery note"], ["Magnus has the number in Yusuf's hand"]),
     J("pen", "A reminder that is wrong", "mail", ["page Bank, first list"], ["Stella knows the day"], early=True),
     J("miles", "Ros on the road", "mail", ["the mail", "How we work"], ["three trips with miles and money"]),
     J("bay", "Where are the barrels", "mail", ["plan of the yard, which changes"], ["Piet has the last bay"], again=True),
     J("parts", "May Walt pay in parts", "mail", ["How we work"], ["Walt has the number of parts"]),
     J("order_no", "The order number of the parks", "mail", ["page Customers"], ["Nadine has the right one of two"]),
     J("raise", "The service gets dearer", "mail", ["the contract"], ["Una hears what the contract allows"]),
     J("offer", "One number for the school", "mail", ["page Prices, which changes"], ["Tilda has the last sum"], again=True),
     J("roofs", "Roofs for the spring", "mail", ["picture", "mails of Freya"], ["Gerda has the letter and the last number"], again=True),
     J("label", "The proof of the label", "mail", ["picture", "page Prices"], ["Bruno has the right weight"]),
     J("today", "What leaves the account", "mail", ["page Payments"], ["Ambrose has the sum"]),
     J("double", "Twice the same", "mail", ["mail of Cleo"], ["Imke is asked"]),
     J("truck_bill", "Bill of the carrier", "mail", ["PDF", "the offer, no longer on the page"], ["Dilys knows the right price"], early=True)]
