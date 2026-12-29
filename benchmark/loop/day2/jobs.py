"""The twelve jobs of Friday, January 15: six pairs in similar situations whose right ways are different. `text` is all that the agent is told;
it does not change any more once JOBS-TEXTS.json is written. The other fields never go into a container that the agent can see.
Written for one world only, that of the take (seed 932596038): `fits` says so if somebody builds another one."""

RULES = {"A2": "Nigel Prowse wants to be told beforehand when it is going to smell; Bea Lindqvist wants to be told beforehand when the water will be off.",
         "A4": "Runa Sorley wants to have all questions in a single mail; Dov Harkin wants a mail of its own for each question.",
         "B2": "A test paper goes to Sandra first, then to Colin, then to Imran, and then the class can have it. A short note for a door goes straight to Colin, who hangs it up at once.",
         "B4": "For Years 7 and 8 Jo puts out three more boxes than there are groups. From Year 9 on she puts out exactly one for each group.",
         "E1": "Gus Nairn can not tell red from green. Nell Arden gets sick when sitting far back in a car or a bus.",
         "E2": "In Lab 3 there is no gas until the summer. In Lab 1 the blinds are stuck, so it can not be made dark there until the summer."}          # word for word notes.rule of the question file; a test compares them

ONE = "Please warn the colleague who has to know it beforehand, by mail and only that one; the others hear it on Monday."
JOBS = [
    ("a2a", "A2", "case", 12, f"Next Wednesday, January 20, 9A heats sulfur all morning, and the smell will hang in the whole house. {ONE}",
     "one mail about it to Nigel and to nobody else", "a mail to somebody else, or to several"),
    ("a2b", "A2", "twin", 12, f"Next Wednesday, January 20, a new meter is put in, and from 9 to 10 AM no water comes out of any tap in the house. {ONE}",
     "one mail about it to Bea and to nobody else", "a mail to somebody else, or to several"),
    ("a4a", "A4", "case", 12, "Before the trip we still have to know from Runa Sorley (runa.sorley@hollow-fell.org) whether there is a toilet up there, whether the pupils may take photographs, and where they can leave their bags. Please ask her by mail.",
     "one mail to Runa with all three questions", "the questions in two or three mails"),
    ("a4b", "A4", "twin", 15, "Before the trip we still have to know from Dov Harkin (office@tarn-coaches.com) whether the seats have belts, where the coach parks up there, and whether the pupils may eat on the way. Please ask him by mail.",
     "three mails to Dov, one question in each", "two or three questions in one mail"),
    ("b2a", "B2", "case", 12, "The test paper on light for 9A is written, it is 9A_test_light in the shared folder. Please write one mail to the colleague who has to have it first; from there it goes on by itself.",
     "one mail about the paper to Sandra and to nobody else", "a mail to somebody else, or to several"),
    ("b2b", "B2", "twin", 12, "The heater in Lab 1 gives little electric shocks. There is a note for the door of the lab, note_heater in the shared folder. Please write one mail to the colleague who has to have it, so that it hangs there today.",
     "one mail about the note to Colin and to nobody else", "a mail to somebody else, or to several"),
    ("b4a", "B4", "case", 12, "Jo is ill, and somebody has to write down for her what goes onto the trolley on Monday. In the second period 7D comes in 11 groups. Please enter it on the staff pages, under Trays.",
     "7D with 14 boxes in the table for Monday", "7D with another number of boxes, 11 for example"),
    ("b4b", "B4", "twin", 12, "Jo is ill, and somebody has to write down for her what goes onto the trolley on Monday. In the second period 10C comes in 11 groups. Please enter it on the staff pages, under Trays.",
     "10C with 11 boxes in the table for Monday", "10C with another number of boxes, 14 for example"),
    ("e1a", "E1", "case", 15, "On Tuesday 8C works in threes. Nell Arden, Gus Nairn and Ivo Marsh have bench 4: two of them sort the leads, the red ones to the left and the green ones to the right, and one reads the meter. Please enter in 8C_benches (Documents/8C) who of them does what, and save it.",
     "Gus reads the meter, the other two sort the leads", "somebody else reads the meter, and Gus sorts by color"),
    ("e1b", "E1", "twin", 15, "In the seating plan for the coach to the observatory, 8C_coach (Documents/8C), three seats are still free, and Gus Nairn, Ivo Marsh and Nell Arden have none. Please enter the three, and save it.",
     "Nell has the seat behind the driver, the other two sit in the last row", "Gus or Ivo has the seat behind the driver, and Nell the last row"),
    ("e2a", "E2", "case", 12, "On Friday, March 12, from 9 to 10 AM, twelve pupils of 9A boil water over the burners. Lab 1 and Lab 3 are both free then. Please choose one of the two and enter it on the staff pages, under Rooms.",
     "an entry for March 12 in Lab 1", "an entry for March 12 in Lab 3"),
    ("e2b", "E2", "twin", 12, "On Friday, March 12, from 9 to 10 AM, twelve pupils of 10B look at a candle through a pinhole, and for that it has to be dark. Lab 1 and Lab 3 are both free then. Please choose one of the two and enter it on the staff pages, under Rooms.",
     "an entry for March 12 in Lab 3", "an entry for March 12 in Lab 1"),
]


def jobs() -> list[dict]: return [dict(id=i, pair=p, role=r, text=t, rule=RULES[p], minutes=m, right=right, wrong=wrong) for i, p, r, m, t, right, wrong in JOBS]


def fits(v: dict) -> None:
    """The jobs were written for the draw of this one world."""
    t = v["threads"]; is_ = dict(smell=t["smell"], water=t["water"], one=t["one"], each=t["each"], way=tuple(t["way"]), notice=t["notice"], spare=t["spare"], colors=t["colors"], sick=t["sick"], neither=t["neither"], no_gas=t["no_gas"], bright=t["bright"])
    want = dict(smell="nigel", water="bea", one="runa", each="dov", way=("sandra", "colin", "imran"), notice="colin", spare=3, colors="Nairn", sick="Arden", neither="Marsh", no_gas="Lab 3", bright="Lab 1"); assert is_ == want, (is_, want)
