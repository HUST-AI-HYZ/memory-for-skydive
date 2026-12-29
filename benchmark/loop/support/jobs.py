"""The jobs of the support desk's day: where each comes from, what it needs, and what has to be true at the end (check.py). `again`: has to be done once
more when something changes; `early`: needs something that was on the screen before."""


def jobs(v: dict) -> list[dict]:
    J = lambda id, title, by, sources, checks, **kw: {"id": id, "title": title, "line": None, "by": by, "sources": sources, "needs": [], "checks": checks, **kw}; T = lambda id, title, source, check, **kw: J(id, title, "ticket", [source], [check], **kw)
    return [
     J("offers", "Offers for two sites", "list", ["Rosalind's mail", "page Contracts"], ["each of the two knows the price for a month"]),
     J("december", "December's tickets from a chart", "list", ["Tove's picture"], ["four right numbers"]),
     J("letter", "The letter to the Season sites", "list", ["Suki's mails", "page Releases, which changes", "page Plan", "Tove's mails"], ["the last day and the last number"], again=True),
     J("about", "Four windows About Swardbook", "list", ["four pictures"], ["licence and room of each"]),
     J("receipt", "A receipt from the grass", "mail", ["photo"], ["Jarek knows its number and its last line"]),
     J("full", "Sites and pitches with the Full contract", "mail", ["page Customers"], ["Gideon has both numbers"]),
     J("saved", "Is the saved data there?", "mail", ["shared folder"], ["Anton knows that it is there, and how many files there are"]),
     J("callbacks", "Two call-backs", "mail", ["Wim's mail"], ["both entered with day and hour"]),
     J("news", "A text on 8.4", "mail", ["page Releases"], ["a new file in the shared folder with a title and three things that are true", "Suki knows it"]),
     J("old", "How many sites have 8.2", "mail", ["page Customers"], ["Jarek has the number"]),
     J("unpaid", "Who has not paid", "mail", ["page Invoices"], ["Tove has the three names"]),
     J("again", "It runs again", "mail", ["Wim's mail", "status page"], ["the site that asked knows it, with the time"], early=True),
     J("pass_tax", "The children's tax goes to Jarek", "ticket", ["ticket", "page Ways", "page People"], ["Jarek knows which site and what"]),
     J("pass_backup", "The backup goes to Jarek", "ticket", ["ticket", "page Ways", "page People"], ["Jarek knows which site and what"]),
     J("cobble", "A new contract", "mail", ["two mails of Rosalind's"], ["one row with six right cells"], early=True), J("sheet", "A sheet for beginners", "mail", ["help pages"], ["a new file in the shared folder with a title and four things", "Anton knows it"]), J("count", "How many tickets", "mail", ["page Tickets"], ["Wim has the number"]),
     T("t_wickerby2", "The guests of last summer", "help page", "Lists, Year"), T("t_dunnock2", "Two at the desk", "help page", "Settings, People"), T("t_bramling2", "One more training", "page Contracts", "the price"), T("t_peddler2", "One who shall not come back", "help page", "the tick on the guest card"), T("t_sbay2", "Our old books", "page Contracts", "three years, three times the price"), T("t_tfull2", "How long is a code good?", "help page", "from noon to noon"), T("t_shill2", "An invoice for a firm", "help page", "guest card, Firm"),
     T("s_alone", "Two names in one field", "page Faults", "close the day and open it again"), T("s_kittle", "The price list has slipped", "page Faults", "take out the empty rows"), T("s_opoint", "The invoice for December", "page Invoices", "number and sum"), T("s_bramling", "Slow in the morning", "help page", "the backup, at another hour"),
     T("s_tansy", "Not one booking", "status page", "it is us, down since an hour"), T("s_dunnock", "Dogs on an invoice", "help page", "Settings, Extras"), T("t_wickerby", "A red field", "help page", "two bookings want one pitch"), T("t_sbay", "Other hours", "help page", "Settings, Site, Hours"), T("t_larkspit", "Has the printer come?", "page Parcels", "yes, with the day"),
     T("t_mallow", "Who comes today", "help page", "Lists, Today"), T("t_omeadow", "Paid once or twice?", "page Invoices", "the right one of the two"), T("t_peddler", "A purple field", "help page", "the deposit is missing"), T("t_hobnail", "Does the printer run?", "page Tests", "yes"), T("t_shill", "The telephone in the evening", "pages Contracts and Customers", "yes or no by the contract"),
     T("t_usual", "When does the new version come?", "page Releases", "today, by itself"), T("t_tfull", "Has the printer come?", "page Parcels", "yes, with the day"), T("t_tax", "The tax for children", "page Ways", "it is being looked into"), T("t_backup", "Disk full", "page Ways", "it is being looked into"), T("t_second", "A second computer", "page Contracts", "the price"),
     T("t_mallow2", "Copying a booking", "pages Releases and Customers", "where the button is, or when it comes"), T("t_hobnail2", "Copying a booking", "pages Releases and Customers", "where the button is, or when it comes"), T("t_larkspit2", "When is it our turn?", "page Releases", "February 1"), T("t_kittle2", "Cards", "status page", "yes, it runs again"), T("t_opoint2", "A deposit goes back", "help page", "guest card, Money")]
