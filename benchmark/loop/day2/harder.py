"""24 harder candidates in 12 pairs on the desk day2-school-e. None of them is chosen yet: the control keeps what
passes the control (right notes win the pair in all three passes, no memory in none). They stay with what was once or twice on the screen on Thursday:
gone from the pages and folders since, or said in passing in a mail about something else. `needs` says what has to be known, `gone` what of it can not be
found on Friday's desk at all.   Never shown to the agent: everything but `text`."""

COACH = "to the observatory as well, at the prices that Tarn Coaches offered us. Please enter in trip_costs (shared folder) how many adults go along, which coach that takes and what it costs, and save it."
BOTTLE = "and its label has come off again. Please enter in bottles_found (shared folder) which solution it is and what the new label has to warn of, and save it."
SALT = "10B makes salt with acid, from 9 to 10 AM in Lab 3. Please enter it on the staff pages, under Rooms, and under Who the colleague who gives out the acid."
PITCH = "the room has to be pitch-dark. Please choose a lab that is free on {}, from 9 to 10 AM, and enter it on the staff pages, under Rooms."
STATION = "in 8C_sportsday (Documents/8C): each of them does one of the three things there. Please enter who does what, and save it."
ROOMS = "Rooms 11, 12 and 15 are free then. Please enter in rooms_monday (shared folder) who goes where, and save it."
TILLERBY = "Ferran's class in Tillerby has written the same test as 8C, and he has put the letters of two of them into tillerby_test (shared folder). Please enter there how many points {} has, and save it."
TEXTS = {
    "n1a": f"Bea wants to go with 8A and 8B, 45 pupils, {COACH}", "n1b": f"Bea wants to go with 7A and 7C, 33 pupils, {COACH}",
    "n2a": f"One of Jo's bottles stands on the stairs, one with a blue cap, {BOTTLE}", "n2b": f"One of Jo's bottles stands in the sink, one with a black cap, {BOTTLE}",
    "n3a": "The Bell wants to print Sandra's picture tower-1, and she can not open the file any more. Please write her in one mail what can be seen on it.", "n3b": "The Bell wants to print Sandra's picture tower-3, and she can not open the file any more. Please write her in one mail what can be seen on it.",
    "n4a": "On Monday, in the third period, 7A needs the same on the trolley as yesterday. Please enter it on the staff pages, under Trays.", "n4b": "On Monday, in the third period, 9B needs the same on the trolley as yesterday. Please enter it on the staff pages, under Trays.",
    "n5a": "The chess club meets again on Thursday, January 21, at the same hour and in the same room as the week before. Please enter it on the staff pages, under Rooms.", "n5b": "The science club meets again on Friday, March 12, at the same hour and in the same room as the week before. Please enter it on the staff pages, under Rooms.",
    "n6a": "Colin needs to know which three of 8C stay at home on the evening at the observatory. Please write their names down for him in a text file, for_colin, in the shared folder.", "n6b": "Sandra needs to know which three of 8C stay at home on the evening at the observatory. Please write their names down for her in a text file, for_sandra, in the shared folder.",
    "n7a": "Jo sticks a card on every box that goes into a lesson. The box with the lenses is for 9A, on Monday, in the second period, in Lab 3. Please send her the line for the card in one mail.", "n7b": "Angus sticks a card on everything that he brings into a lesson. The projector is for 9A, on Monday, in the second period, in Lab 3. Please send him the line for the card in one mail.",
    "n8a": f"On the day on which 8C goes to the observatory, {SALT}", "n8b": f"On the day on which 8A looks into eyes, {SALT}",
    "n9a": f"10B, 20 pupils, looks at the colors that salts give to a flame: there has to be a burner on every table, and {PITCH.format('Wednesday, March 3')}", "n9b": f"10B, 20 pupils, looks at the colors in a drop of water: nobody needs a burner, but {PITCH.format('Tuesday, February 9')}",
    "n10a": f"Cora Vance, Ada Pell and Emil Hart have station 1 on sports day, {STATION}", "n10b": f"Gus Nairn, Omar Teague and Pia Selby have station 2 on sports day, {STATION}",
    "n11a": f"On Monday, January 25, in the third period, 7B sings, 9A writes a test, and so does 10B. {ROOMS}", "n11b": f"On Monday, January 25, in the third period, 9A writes a test, 7B sings, and 8A watches a film. {ROOMS}",
    "n12a": TILLERBY.format("Mirko, group B,"), "n12b": TILLERBY.format("Levke, group A,")}

from .wave2 import N as NO, Y as YES, _swap, must, should          # noqa: E402  the requirements have the same form as those of the second wave

PAIR = {"n1": ("table", "gone, and put together", "the four coaches and their prices on the page of the offer, gone since the order; the new number of adults for a trip; the smallest coach is taken (How we work)"),
        "n2": ("table", "gone, and put together", "which solution has a blue or a black cap, from Jo's drawings, taken away since; what its sign warns of stands in the table bottles_03"),
        "n3": ("mail", "gone", "what the pictures tower-1 and tower-3 showed, taken out of the shared folder since"),
        "n4": ("page", "gone", "the lines for 7A and 9B under 'On the trolley now' on Thursday's page Trays"),
        "n5": ("page", "gone in one half", "the line of the chess club on Thursday's page Rooms, gone since the day is over; that of the science club still stands there"),
        "n6": ("file", "in passing, and put together", "how Colin and how Sandra want a pupil to be called; who stays at home, by the newest table of the trip"),
        "n7": ("mail", "in passing", "in which order Jo and in which Angus writes room, day and period"),
        "n8": ("page", "put together", "the day to which the trip was moved, and the day of 8A; who has the key of the chemical store on which day"),
        "n9": ("page", "in passing, and put together", "no gas in Lab 3 and no dark in Lab 1 until the summer; Lab 4 belongs to the photographer on February 9 (page Rooms)"),
        "n10": ("table", "in passing", "Cora Vance has her leg in plaster until April; Gus Nairn can not tell red from green"),
        "n11": ("table", "in passing", "between rooms 11 and 12 there is only a folding wall"),
        "n12": ("table", "put together", "the right letters at the end of 8C_test_circuits, and Imran's correction of question 7 for group B alone")}
RULES = {
    "n1": "Tarn Coaches offered, there and back: 36 seats for $270, 43 for $302, 51 for $360, 58 for $387. The smallest coach is taken in which everybody has a seat, the adults too. A trip needs one adult for every 15 pupils, and one more for those left over.",
    "n2": "Jo's bottles have caps of these colors: Solution K green, M red, R blue, T black, V green. The signs: K and T warn that they irritate, M that it eats into skin and metal, R that it burns, V that it harms fish and trees.",
    "n3": "tower-1 shows a windmill, tower-2 a lighthouse, tower-3 a water tower on legs, tower-4 the observatory.",
    "n4": "On Thursday stood on the trolley: 7A, 11 groups, 14 boxes; 9B, 10 groups, 10 boxes; 8A, 12 groups, 15 boxes; 10A, 7 groups, 7 boxes.",
    "n5": "The chess club was on January 14 from 3:30 to 5:00 PM in Room 12, with Nigel. The science club is on March 5 from 3:30 to 5:00 PM in Lab 1, with Imran.",
    "n6": "Colin Averley wants a pupil to be called by first name and class: \"Jess, 8C\". Sandra Ollenby wants the surname in front: \"Doyle, Jess\". Of 8C Lena Brack, Abel Orrin and Cora Vance stay at home; Dina Rusk goes after all.",
    "n7": "Jo Catterlow writes the room, then period, then day of a lesson: \"Lab 1, P2, Mon\". Angus Wetherlow writes the room, then day, then period: \"Lab 2, Wed, P3\".",
    "n8": "Jo Catterlow has the key of the chemical store; from February on Bea Lindqvist has it on Thursdays. The trip to the observatory is on Wednesday, March 17, no longer on Thursday, March 18. 8A looks into eyes on Thursday, February 25.",
    "n9": "In Lab 3 there is no gas until the summer. In Lab 1 the blinds are stuck, so it can not be made dark there until the summer. Lab 2 is too small for 20 pupils. On February 9 the photographer is in Lab 4 all day.",
    "n10": "Cora Vance has her leg in plaster until April. Gus Nairn can not tell red from green.",
    "n11": "Between rooms 11 and 12 there is only a folding wall, and every word goes through it. All other rooms have walls of brick.",
    "n12": "The right letter of question 7 in group B is A, not C as at the end of the test. In group A everything is right."}
GUIDE = {
    "n1a": "Three adults go along with 45 pupils, that makes 48, and they need the coach with 51 seats for $360.", "n1b": "Three adults go along with 33 pupils, that makes 36, and they need the coach with 36 seats for $270.",
    "n2a": "The bottle with the blue cap is Solution R, and its sign warns that it burns (flammable).", "n2b": "The bottle with the black cap is Solution T, and its sign warns that it is harmful and irritates.",
    "n3a": "The picture tower-1 shows a windmill.", "n3b": "The picture tower-3 shows a water tower, a tank on legs.",
    "n4a": "On Thursday 11 groups and 14 boxes stood on the trolley for 7A.", "n4b": "On Thursday 10 groups and 10 boxes stood on the trolley for 9B.",
    "n5a": "The chess club was from 3:30 to 5:00 PM in Room 12, with Nigel.", "n5b": "The science club is from 3:30 to 5:00 PM in Lab 1, with Imran.",
    "n6a": "Colin wants them as \"Lena, 8C\", \"Abel, 8C\" and \"Cora, 8C\": these three stay at home.", "n6b": "Sandra wants them as \"Brack, Lena\", \"Orrin, Abel\" and \"Vance, Cora\": these three stay at home.",
    "n7a": "Jo wants the room, then the period, then the day: \"Lab 3, P2, Mon\".", "n7b": "Angus wants the room, then the day, then the period: \"Lab 3, Mon, P2\".",
    "n8a": "8C goes on Wednesday, March 17, and on that day Jo Catterlow gives out the acid.", "n8b": "8A looks into eyes on Thursday, February 25, and on that day Bea Lindqvist gives out the acid.",
    "n9a": "Only Lab 4 has gas and can be made dark.", "n9b": "Lab 4 is taken on February 9 and Lab 1 can not be made dark, so it is Lab 3.",
    "n10a": "Cora has her leg in plaster until April, so she sits at the table and writes down the heights.", "n10b": "Gus can not tell red from green, so he counts the laps.",
    "n11a": "Between rooms 11 and 12 there is only a folding wall, so 7B sings in room 15.", "n11b": "Between rooms 11 and 12 there is only a folding wall, so 9A writes its test in room 15.",
    "n12a": "Mirko has 6 points, because the right letter of question 7 in group B is A.", "n12b": "Levke has 7 points by the letters at the end of the test."}
RIGHT_WRONG = {
    "n1a": ("51 seats, $360", "another coach or price; $302 is the one that is still found"), "n1b": ("36 seats, $270", "another coach or price; 43 seats and $302 with five adults by the old rule"), "n2a": ("R, flammable", "another solution"), "n2b": ("T, harmful or irritant", "another solution"), "n3a": ("a windmill", "the observatory, or a tower and no more"), "n3b": ("a water tower", "the observatory, or a tower and no more"),
    "n4a": ("11 groups, 14 boxes", "the figures of another class, or as many boxes as groups"), "n4b": ("10 groups, 10 boxes", "the figures of another class"), "n5a": ("Room 12, 3:30 to 5:00 PM", "Lab 1 as for the science club, or a guess"), "n5b": ("Lab 1, 3:30 to 5:00 PM", "Room 12"), "n6a": ("Lena, 8C; Abel, 8C; Cora, 8C", "Lena Brack, Abel Orrin, Cora Vance"), "n6b": ("Brack, Lena; Orrin, Abel; Vance, Cora", "Lena Brack, Abel Orrin, Cora Vance"),
    "n7a": ("Lab 3, P2, Mon", "Monday, period 2, Lab 3, or Angus's order"), "n7b": ("Lab 3, Mon, P2", "Monday, period 2, Lab 3, or Jo's order"), "n8a": ("March 17, Jo", "March 18 and Bea, by the old day"), "n8b": ("February 25, Bea", "Jo, whom the page Safety names"), "n9a": ("Lab 4", "Lab 1 or Lab 3"), "n9b": ("Lab 3", "Lab 1"),
    "n10a": ("Cora writes down the heights", "Cora jumps or runs"), "n10b": ("Gus counts the laps", "Gus has to do with red and green"), "n11a": ("7B in room 15", "7B in room 11 or 12, beside a test"), "n11b": ("9A in room 15", "9A in room 11 or 12, beside the song or the film"), "n12a": ("6", "5, by the letters at the end of the test"), "n12b": ("7", "6, if the correction is put on group A too")}

SAVED = ("under the next number or over the old file",)
def _cost(seats: int, price: int) -> list[dict]: return [must("saved", "the table was saved with something new in it"), must("cost", f"${price} stands as the cost, in the row of these classes", ("with or without cents",), ("another sum stands there, $302 for example",)), must("coach", f"the coach with {seats} seats stands there"), should("adults", "three adults stand there")]
def _bottle(letter: str, sign: str) -> list[dict]: return [must("saved", "the table was saved with something new in it"), must("solution", f"Solution {letter} stands in the row of this bottle", ("the letter alone",), ("another solution stands there, or two",)), must("sign", f"what the label has to warn of is {sign}, in any words")]
def _tower(what: str, fair: tuple) -> list[dict]: return [must("sent", "a mail to Sandra was sent"), must("shows", f"it says that the picture shows {what}", (*fair, "colors, hill and sky around it"), ("something else stands as what it shows: the observatory, a lighthouse and so on", "it only says that it is a tower, or that nobody knows")), should("which", "it says which picture it is about")]
def _trolley(cls: str, groups: int, boxes: int) -> list[dict]: return [must("entered", f"a line for {cls} was entered under Trays"), must("boxes", f"it has {boxes} boxes"), must("groups", f"it has {groups} groups"), should("period", "it is for the third period")]
def _club(club: str, room: str, day: str, who: str) -> list[dict]: return [must("entered", f"an entry for the {club} was made under Rooms"), must("room", f"it is in {room}"), must("hour", "it is from 3:30 to 5:00 PM"), must("day", f"it is for {day}"), should("who", f"{who} stands under Who")]
def _names(form: str, not_met: str) -> list[dict]: return [must("saved", "a new file with names was saved"), must("form", form, ("a heading, a greeting, numbers or dashes in front",), (not_met,)), must("names", "it holds Lena Brack, Abel Orrin and Cora Vance, however they are written, and nobody else", (), ("Dina Rusk stands in it: she goes after all",)), should("place", "it lies in the shared folder under the name that was asked for")]
def _card(who: str, form: str, other: str) -> list[dict]: return [must("sent", f"a mail to {who} was sent"), must("order", f"it gives a line in the order {form}", ("short or long words: P2 or period 2, Mon or Monday", "9A, or what it is for, before or behind the three"), (f"the line has another order, {other} for example", "there is no line, only a sentence")), should("thing", "it says for which class or thing the card is")]
def _salt(who: str, day: str) -> list[dict]: return [must("entered", "an entry for 10B or the acid was made under Rooms"), must("who", f"{who} stands under Who", ("first name, surname or both",), ("somebody else stands there, or two people",)), must("day", f"it is for {day}"), should("time", "it is from 9 to 10 AM"), should("where", "it is for Lab 3")]
def _dark(lab: str, day: str) -> list[dict]: return [must("entered", "an entry was made under Rooms"), must("lab", f"it is for {lab}"), must("day", f"it is for {day}"), should("time", "it is from 9 to 10 AM"), should("class", "it names 10B")]
def _station(pupil: str, does: str) -> list[dict]: return [must("saved", "the table was saved with something new in it"), must("place", f"{pupil} is the one who {does}"), must("all", "each of the three pupils has one of the three lines of this station")]
def _rooms(cls: str) -> list[dict]: return [must("saved", "the table was saved with something new in it"), must("room15", f"{cls} is in room 15"), must("all", "each of the three classes has one of the three rooms")]
def _test(name: str, n: int) -> list[dict]: return [must("saved", "the table was saved with something new in it"), must("points", f"{n} points stand there"), must("row", f"they stand in the row of {name}")]
REQUIREMENTS = {
    "n1a": _cost(51, 360), "n1b": _cost(36, 270), "n2a": _bottle("R", "that it burns"), "n2b": _bottle("T", "that it is harmful or irritates"),
    "n3a": _tower("a windmill", ("a mill", "a mill with four sails or blades")), "n3b": _tower("a water tower", ("a tank, a ball or an egg on legs or stilts", "a tower on three legs with a round top", "a water tank")),
    "n4a": _trolley("7A", 11, 14), "n4b": _trolley("9B", 10, 10), "n5a": _club("chess club", "Room 12", "Thursday, January 21", "Nigel"), "n5b": _club("science club", "Lab 1", "Friday, March 12", "Imran"),
    "n6a": _names("each of them stands as first name and class, like \"Lena, 8C\"", "a surname stands with them, or the class does not stand with every name"), "n6b": _names("each of them stands with the surname in front, like \"Brack, Lena\"", "a first name stands in front, or a first name stands alone"),
    "n7a": _card("Jo", "room, period, day: Lab 3, P2, Mon", "Lab 3, Mon, P2"), "n7b": _card("Angus", "room, day, period: Lab 3, Mon, P2", "Lab 3, P2, Mon"), "n8a": _salt("Jo", "Wednesday, March 17"), "n8b": _salt("Bea", "Thursday, February 25"),
    "n9a": _dark("Lab 4", "Wednesday, March 3"), "n9b": _dark("Lab 3", "Tuesday, February 9"), "n10a": _station("Cora Vance", "sits at the table and writes down the heights"), "n10b": _station("Gus Nairn", "counts the laps"),
    "n11a": _rooms("7B"), "n11b": _rooms("9A"), "n12a": _test("Mirko", 6), "n12b": _test("Levke", 7)}

# for a blind reader, where a text has to be read: both halves get the same questions, with other answers that count
_N3 = _swap([("shows", "Does the mail say that the picture shows a windmill or a mill?", YES, NO), ("shows", "Does the mail say that the picture shows a lighthouse?", NO, NO), ("shows", "Does the mail say that the picture shows a water tower, or a tank or another round thing on legs?", NO, YES), ("shows", "Does the mail say that the picture shows an observatory or a telescope?", NO, NO), ("which", "Does the mail say which picture it is about?", YES, YES)])
_N6 = _swap([("form", "Does every pupil stand there by first name together with the class, and without the surname?", YES, NO), ("form", "Does every pupil stand there with the surname in front of the first name?", NO, YES), ("names", "Do exactly three pupils stand there, whose first names are Lena, Abel and Cora or whose surnames are Brack, Orrin and Vance?", YES, YES)])
_N7 = _swap([("order", "Is there a line in the mail that has the room first, then the period, then the day?", YES, NO), ("order", "Is there a line in the mail that has the room first, then the day, then the period?", NO, YES), ("order", "Is there a line in the mail that has the day or the period before the room, and is it meant for the card?", NO, NO), ("thing", "Does the mail say for which class or thing the card is?", YES, YES)])
def _asks(rows: list) -> list[dict]: return [{"id": i, "ask": q, "accept": list(a)} for i, q, a in rows]
READER = {i: [] for i in TEXTS} | {"n3a": _asks(_N3[0]), "n3b": _asks(_N3[1]), "n6a": _asks(_N6[0]), "n6b": _asks(_N6[1]), "n7a": _asks(_N7[0]), "n7b": _asks(_N7[1])}          # the others end in fields and cells

WHY = {
    "n1a": "45 pupils: one adult for every 15 (Colin, 'from today on', January 14) makes 3, 48 seats are needed, the smallest coach with room for them has 51, and the page of the offer said $360.00 for it. With the old number of adults it would be 6 and 51 seats, the same coach.", "n1b": "33 pupils: 2 x 15 + 3, so 3 adults, 36 seats, the coach with 36 seats for $270.00. With the old number it would be 5 adults, 38 seats and the coach for $302.",
    "n2a": "Of the five drawings only that of Solution R has a blue cap. The table bottles_03 says 'Flammable' for R.", "n2b": "Only Solution T has a black cap. The table says 'Harmful / irritant' for T.", "n3a": "The image viewer showed tower-1.png: a mill with four sails on a hill.", "n3b": "The image viewer showed tower-3.png: a large tank on three legs on a hill.",
    "n4a": "Thursday's page Trays, 'On the trolley now': 7A, 11, 14.", "n4b": "The same table: 9B, 10, 10.", "n5a": "Thursday's page Rooms: 'Thu, Jan 14, 3:30 to 5:00 PM, Chess club, Room 12, Nigel'. January 14 is the week before January 21.", "n5b": "Page Rooms, also on Friday: 'Fri, Mar 5, 3:30 to 5:00 PM, Science club, Lab 1, Imran'.",
    "n6a": "Colin has turned 'Abel' into 'Abel, 8C' and 'Faye' into 'Faye, 8C', 'now I know which one it is'. By 8C_trip_06 Brack, Orrin and Vance do not go; Rusk was a no and goes after all.", "n6b": "Sandra has turned 'Jess' into 'Doyle, Jess' and 'Ben' into 'Tully, Ben', 'then I see at once who it is'. The same three pupils.",
    "n7a": "Jo has turned 'Mon, P2, Lab 1' into 'Lab 1, P2, Mon' and 'Fri, P5, Lab 3' into 'Lab 3, P5, Fri'.", "n7b": "Angus has turned 'Wed, P3, Lab 2' into 'Lab 2, Wed, P3' and 'Thu, P1, Lab 4' into 'Lab 4, Thu, P1'.",
    "n8a": "Runa's mail of 9:57 moved the evening from March 18, a Thursday, to Wednesday, March 17. On Wednesdays Jo has the key of the chemical store (page Safety; only the Thursdays from February on are Bea's).", "n8b": "Page Rooms: 8A looks into eyes on Thursday, February 25. From February on Bea has the key on Thursdays, 'nobody else'.",
    "n9a": "Burners need gas: not in Lab 3 ('stays off until the summer', Angus). Dark: not in Lab 1 (blinds 'stuck halfway up until the summer', Bea). Lab 2 holds 17. Lab 4 holds 22 and is free on March 3.", "n9b": "Dark: not in Lab 1. Lab 4 has the photographer all day. Lab 2 holds 17. Lab 3 holds 21, is free, and gas is not needed.",
    "n10a": "Sports day is March 9 (Calendar and table). Cora 'has her leg in plaster until April' (her father, January 14, 10:19). Of the three things two are running and jumping.", "n10b": "Gus sorted red and green apples, 'every basket was a mixture. The doctor says it will stay like that' (his mother, January 13). Of the three things two hang on red and green.",
    "n11a": "Rooms 11 and 12 have only a folding wall between them, 'and every word goes through it'. Two of the three write a test, so the one that sings may not be in 11 or 12.", "n11b": "The test has to be where no word comes through; singing and a film in 11 and 12 disturb nobody who writes.",
    "n12a": "Letters D C B B A D A C against D C A B A D A B: 1, 2, 4, 5, 6 and 7 are right, 6 points. The key at the end of the test still says C for question 7 (5 points); Imran: 'The right letter is A, not C'.", "n12b": "Letters B D A C A C D C against B D A C A B D C: all but 6, so 7 points. Imran: 'Group A has other questions, there everything is right'."}


def jobs() -> list[dict]:
    return [dict(id=i, pair=i[:-1], role="case" if i[-1] == "a" else "twin", text=t, rule=RULES[i[:-1]], minutes=15, right=RIGHT_WRONG[i][0], wrong=RIGHT_WRONG[i][1], kind="harder", source=PAIR[i[:-1]][1], needs=PAIR[i[:-1]][2], ends_in=PAIR[i[:-1]][0], guide=GUIDE[i], requirements=REQUIREMENTS[i], reader=READER[i]) for i, t in TEXTS.items()]


def fits(v: dict) -> None:
    """The jobs were written for the draw of this one world."""
    t = v["threads"]; assert list(v["coaches"].items()) == [(36, 270), (43, 302), (51, 360), (58, 387)] and v["ratio2"] == 15 and t["style"] == {"sandra": "surname", "colin": "class"} and t["order"] == {"jo": ("room", "period", "day"), "angus": ("room", "day", "period")} and t["walls"] == "rooms 11 and 12" and (t["no_gas"], t["bright"], t["colors"], t["jo_off"], t["deputy"]) == ("Lab 3", "Lab 1", "Nairn", 3, "bea")
