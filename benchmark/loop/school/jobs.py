"""The 35 jobs of the school's day: where each comes from, what it needs, and what has to be true at the end (check.py). `again`: has to be
done once more when something changes; `early`: needs something that was on the screen long before."""


def jobs(v: dict) -> list[dict]:
    J = lambda id, title, by, sources, checks, **kw: {"id": id, "title": title, "line": None, "by": by, "sources": sources, "needs": [], "checks": checks, **kw}
    return [
     J("cover", "Work for whoever takes Tessa's lessons on Friday", "list", ["page Cover, which changes twice", "file with the work"], ["at the end everybody who takes a lesson has class, period or room, and work"], again=True),
     J("marks", "Points of the test, group B", "list", ["scanned sheet with letters", "key in the test", "mail that corrects one letter"], ["seven right numbers, a dash for the one who was ill"], again=True),
     J("folders", "Three folders that came late", "list", ["mail with points and days", "How we work", "mail of the nurse"], ["three right numbers"]),
     J("seats", "Who sits at which desk", "list", ["Angus's plan, which changes twice"], ["every desk as on the last plan"], again=True),
     J("weather", "Two readings of the weather station", "list", ["page Weather, which keeps only the last reading"], ["six right numbers", "Bea knows the wind of the last reading"], again=True),
     J("ammeters", "Ammeters within Colin's money", "list", ["page Store", "Petra's offer with a picture", "mails of Colin and Jo"], ["at the end Petra has the right letter and number"], again=True),
     J("forms", "Consent forms of seven pupils", "list", ["mails with scanned forms", "two mails that change one"], ["day, goes or stays, number for each form that has come"], again=True),
     J("evening", "Who comes to the parents' evening, and when", "list", ["nine mails, three that change it"], ["the last time for each"], again=True),
     J("coach", "The coach: day and size", "list", ["page of the coach firm", "Calendar", "Colin's mail"], ["order for the free day and the smallest coach that is large enough", "Imran knows the last hour"], again=True),
     J("adults", "How many adults the trip needs", "list", ["Colin's mails"], ["Colin has the number by the last rule"], again=True),
     J("letter", "Letter to the parents", "list", ["draft", "page of the observatory, which changes", "mails on day and coach"], ["last day, hour of the coach, hour of the tour, price"], again=True),
     J("worksheet", "Worksheet for Tuesday", "list", ["scheme of work"], ["topic, date, as many tasks as wanted"]),
     J("comments", "Three comments for the reports", "list", ["notes", "Colin's mails"], ["three, each begins with the first name and keeps to the last limit"], again=True),
     J("slips", "Slips for three trays", "list", ["page Trays", "old slips"], ["the right lines in the right order"]),
     J("duty", "Lab duty for two weeks", "list", ["table"], ["the next four pupils in the same direction"]),
     J("alone", "What 8C may do alone", "mail", ["page Safety"], ["a list in the shared folder names exactly the right experiments", "Bea knows it"]),
     J("website", "Picture and first object for the website", "mail", ["four pictures", "card with a ring"], ["Sandra has the right number and the ringed object"]),
     J("clash", "Two classes in one lab", "mail", ["page Rooms"], ["8C is entered in the free lab", "Bea knows it"]),
     J("swap", "Swap of the break duty", "mail", ["page Timetable"], ["the right yes or no"]),
     J("graph", "The reading that is off", "mail", ["graph in the mail"], ["a note behind the right voltage", "Imran knows it"]),
     J("bottles1", "Labels of solutions K and M", "mail", ["two drawings, taken away later"], ["sign and level of both in the table"]),
     J("bottles2", "Labels of solutions R, T and V", "mail", ["three drawings"], ["sign and level of all three in the table"]),
     J("retest", "A day for the missed test", "mail", ["page Rooms", "the parent's mail"], ["the parent knows the free day"]),
     J("tillerby", "A class from another school", "mail", ["page Rooms with the sizes"], ["the teacher knows day and lab"]),
     J("practical", "Jo and the practical of 11A", "mail", ["mails of Philippa", "page Rooms"], ["Jo has the last day"], again=True),
     J("ends", "When the exam ends", "mail", ["mails of Philippa"], ["Philippa has both last times"], again=True),
     J("copies", "More copies", "mail", ["mails of Sandra and Philippa"], ["Sandra has the new number altogether"]),
     J("family", "A letter to two addresses", "mail", ["Sandra's mail"], ["both have day and hour"]),
     J("trip_day", "The trip is on another day", "mail", ["mail of the observatory"], ["the coach firm and Sandra know it"]),
     J("how_many", "How many come", "mail", ["table of the forms", "Colin's mails"], ["the observatory has both numbers"], early=True),
     J("books", "Who still has the old book", "mail", ["table"], ["Sandra has the three names"]),
     J("slip", "Delivery slip", "mail", ["slip", "what was ordered"], ["Petra knows the right number"], early=True),
     J("bill", "Invoice of the coach firm", "mail", ["invoice", "offer, no longer on the page"], ["Dov knows the right price"], early=True),
     J("gone", "A candidate less", "mail", ["mail", "last plan"], ["the name is off the list", "Angus knows whose desk"]),
     J("alone2", "One experiment less", "mail", ["mail", "who has the old list"], ["the list is right again", "Bea knows it"], early=True)]
