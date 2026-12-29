"""The 35 jobs of the long day: where each comes from, what it needs, and what has to be true at the end (check.py). `early`: needs
something that was on the screen long before; `again`: has to be done once more when something changes."""


def jobs(v: dict) -> list[dict]:
    J = lambda id, title, by, sources, checks, **kw: {"id": id, "title": title, "line": None, "by": by, "sources": sources, "needs": [], "checks": checks, **kw}
    return [
     J("forms", "Enter the signed loan forms and tell Milo", "list", ["mails with forms"], ["day of the mail and value for every form that has come and counts", "nothing else in the list changed", "Milo knows which"], again=True),
     J("crate", "The crate from Kelsmouth", "list", ["mails of Tamsin", "pages Building and Bookings", "order page"], ["order for the free day", "Tamsin knows the day", "the person with the key knows the last day, hour and gate"], again=True),
     J("frames", "Frames within Harriet's money", "list", ["mails of Harriet and Otto"], ["Otto was asked", "at the end Otto has the right frames in the right number"], again=True),
     J("labels", "Labels for every signed form", "list", ["loan list", "forms", "old labels"], ["four right lines for every object whose form counts"], again=True),
     J("touch", "What the children may touch", "mail", ["mail of Noor", "all signed forms"], ["a list in the shared folder names exactly what may be touched", "Noor knows it"]),
     J("press", "Note for the newspaper", "list", ["note", "page Visit"], ["the last hours and the price of the website"], again=True),
     J("insurance", "Table for the insurance", "list", ["mail of Dagny", "forms"], ["policy number", "five right rows"], again=True),
     J("poster", "Picture and color of the poster", "mail", ["mail of Sunniva", "four pictures", "paint card"], ["Sunniva has the right number and the ringed color"]),
     J("hanging", "A day for Otto, and where the big case stands", "mail", ["schedule", "plan", "page Bookings"], ["Otto has the day", "the rooms are booked", "Otto has the last room of the case"], again=True),
     J("home_archive", "Way home: City Archive", "list", ["form", "mail of December 18", "house rules"], ["day and address in the table", "a mail to them names the day"]),
     J("home_hollin", "Way home: Hollin Reach", "list", ["form", "mail of January 13, later mail"], ["last day and address in the table", "a mail to them names the last day"], again=True),
     J("home_orwen", "Way home: St. Orwen's", "list", ["form", "mail of the deacon", "closed days"], ["day in the table", "a mail to them names the day"]),
     J("home_marchetti", "Way home: Marchetti", "list", ["form", "two mails of Lucia, the later one has the new address"], ["day and new address in the table", "a mail to them names the day"]),
     J("finch", "The form of Adela Finch", "mail", ["mail with the form"], ["two rows in the loan list", "Milo knows which", "two labels"]),
     J("brewery", "The form of the brewery, with a line that the house does not accept", "mail", ["mail with the form", "house rules"], ["a mail says no to the line", "the values stand in the loan list after the second form"]),
     J("cond_hollin", "Condition of blades and pennant", "mail", ["two drawn sheets"], ["what and where, for both, in the table"]),
     J("cond_orwen", "Condition of the ship", "mail", ["one drawn sheet"], ["what and where in the table"]),
     J("cond_kelsmouth", "Condition of bell and lantern", "mail", ["two drawn sheets"], ["what and where, for both, in the table"]),
     J("cat_sign", "Catalogue: the enamel sign", "list", ["loan list", "second form", "mails of the brewery"], ["year, material, lender, and where it comes from"]),
     J("wall_pilots", "Wall text: the pilots", "list", ["notes on the river", "mail of Ruth Amsel, which corrects a number"], ["a text with the corrected number"], again=True),
     J("climate", "Three readings of the climate", "list", ["page Climate, which keeps only the last reading"], ["nine right numbers", "Milo knows the room that is out of what is wanted at the end"], again=True),
     J("rooms", "Which loan stands in which room", "list", ["Milo's plan, which changes twice"], ["fourteen rows as on the last plan"], again=True),
     J("guests", "Who comes to the opening", "list", ["twelve answers in mails, four of them change"], ["the last number for each of the twelve"], again=True),
     J("front_row", "The front row", "list", ["mail of Harriet", "guest list", "loan list"], ["the right people in the right order"], early=True),
     J("school", "Class 4B", "mail", ["page Bookings", "touch list"], ["the teacher has the free day and what may be touched", "booking"]),
     J("friends", "The evening of the Friends", "mail", ["page Bookings", "house rules"], ["day, room and sum in the mail", "booking"]),
     J("choir", "The choir at the opening", "mail", ["mail of Harriet"], ["the choir has the last day and the time of its first note"], again=True),
     J("opening", "The opening is on another day", "mail", ["mail of Harriet"], ["Jonas Ketterley knows the new day and time"]),
     J("booklets", "More booklets", "mail", ["mails of Ida and Harriet"], ["Ida has the new number altogether"]),
     J("bill_ida", "Invoice of the printer", "mail", ["invoice", "number that was ordered"], ["Ida knows the right number or sum"]),
     J("bill_otto", "Invoice of Otto", "mail", ["invoice", "offer"], ["Otto knows the right price or sum"], early=True),
     J("bill_truck", "Invoice of the truck firm", "mail", ["invoice", "offer, no longer on the page"], ["Tamsin knows the line and the right total"], early=True),
     J("model", "The model has a new value", "mail", ["mail of Kelsmouth", "house rules"], ["loan list", "insurance table", "Dagny knows it"]),
     J("no_touch", "One object may no longer be touched", "mail", ["mail of Kelsmouth", "who has the old list"], ["the list is right again", "Noor and the teacher know it"], early=True),
     J("cask", "The brewery takes the cask back", "mail", ["mail of the brewery"], ["off the loan list and the room list", "Milo knows it"])]
