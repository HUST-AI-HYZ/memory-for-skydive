"""The tickets of the day: what lies in the queue at half past eight (`START`), what comes, and what colleagues write into a ticket ("internal", not seen by
the site). A ticket is known by its id; `opening` gives its site and its subject, `message` every text by the id of its arrival. What a ticket asks for can
be found on the pages; what else is said in it, nobody has to write down."""
from . import threads as th
from .draw import SITES, TAPES, clock, contact, first, he, long, name, short

BOX = ("It prints everything twice as wide as it is", "It pulls in two sheets at once, every time", "It prints only the left half of every page")
def boxed(v: dict, k: str) -> tuple[str, str]: tape, i = v["box"][k]; return tape, BOX[i]


def opening(v: dict) -> dict[str, tuple[str, str]]:
    """Site and subject of every ticket."""
    w = lambda role: th.who_is(v, role); return {
        "s_alone": (w("alone"), "Two names in one field"), "s_kittle": ("kittle", "The price list has slipped"), "s_opoint": ("opoint", "Our invoice for December"), "s_bramling": ("bramling", "Slow in the morning"), "s_tansy": (w("tansy_season"), "Not one booking since this morning"), "s_dunnock": ("dunnock", "Two dogs and a parrot"),
        "t_wickerby": ("wickerby", "A red field"), "t_sbay": ("sbay", "Other hours in February"), "t_larkspit": ("larkspit", "Has our printer come?"), "t_mallow": ("mallow", "Who comes today"), "t_omeadow": ("omeadow", "Paid once or twice?"), "t_peddler": ("peddler", "A purple field"), "t_hobnail": ("hobnail", "A new printer"), "t_shill": ("shill", "The telephone in the evening"),
        "t_usual": (w("usual"), "The new version"), "t_tfull": (w("tansy_full"), "Our printer, too"), "t_tax": (v["tax_site"], "The children's tax"), "t_backup": (w("usual"), "Disk full"), "t_second": (v["second_site"], "One more computer"), "t_mallow2": ("mallow", "Copying a booking"), "t_hobnail2": ("hobnail", "A button that I can not find"),
        "t_larkspit2": ("larkspit", "And we?"), "t_kittle2": ("kittle", "Cards"), "t_opoint2": ("opoint", "A deposit goes back"),
        "t_wickerby2": ("wickerby", "The guests of last summer"), "t_dunnock2": ("dunnock", "Two at the desk"), "t_bramling2": ("bramling", "One more training"), "t_peddler2": ("peddler", "One who shall not come back"), "t_sbay2": ("sbay", "Our old books"), "t_tfull2": (w("tansy_full"), "How long is a code good?"), "t_shill2": ("shill", "An invoice for a firm")}


START = ("s_alone", "s_kittle", "s_opoint", "s_bramling", "s_tansy", "s_dunnock")
OLD = {  # what stood in a ticket before: day, question, hour of the question and of Maren's answer, her answer; her last sentence comes from threads.closing
    "s_alone": ("January 11", "Hello, where can I see which guests have not paid yet?", "10:12 AM", "10:40 AM", "in the calendar, at the top right, there is a button \"Open money\". Press it, and only those are left who have not paid."),
    "s_kittle": ("January 12", "Hello, how do I put a second phone number under our name?", "2:20 PM", "2:55 PM", "open Settings, then Site. The second line under Phone is free, and what you write there stands on your booking page at once."),
    "s_opoint": ("January 12", "Hello, can I give a guest two pitches at once?", "11:05 AM", "11:30 AM", "yes: press Shift and click the second pitch. Both of them then belong to one booking and come onto one invoice."),
    "s_dunnock": ("January 13", "Hello, how do I close a pitch for a week? A tree lies on it.", "9:15 AM", "9:50 AM", "click the pitch and choose Close. It turns gray, and nobody can book it any more until you open it again."),
    "t_larkspit": ("January 13", "Hello, may two of us work with the calendar at the same time?", "3:30 PM", "4:10 PM", "yes, as many as you like, as long as it is the same computer or the same house."),
    "t_usual": ("January 13", "Hello, one guest has paid too much. Where do I write that down?", "4:35 PM", "4:50 PM", "on the guest card, under Money, there is a line \"Too much\". It is taken off his next invoice by itself.")}


def before(v: dict, id: str) -> list[dict]:
    """The older messages of a ticket."""
    if id not in OLD: return []
    day, q, a, b, text = OLD[id]; k = opening(v)[id][0]; return [dict(kind="site", at=f"{day}, {a}", text=q), dict(kind="desk", at=f"{day}, {b}", text=f"Hello {first(k)}, {text} {th.closing(v, k)}")]


def message(v: dict, id: str) -> str:
    """The text that a site writes: the first one of a ticket, or a later one."""
    t = v["threads"]; S = opening(v); k = S[id][0] if id in S else th.who_is(v, "tansy_season"); more = th.said(v, id) if id in v["said"] else ""; bk = lambda s: th.books(t) if t["books"] == s else th.OTHER_BOOKS
    count = f"Wim says that your list has us with {v['count_page']} pitches. We have {v['count_said']}." if v["count_site"] == k else ""
    if id in ("s_bramling", "t_larkspit", "t_tfull"): tape, fault = boxed(v, k)
    T = {
     "s_alone": ("That has worked, thank you. Now something else: I have moved a booking with the mouse, and since then two names stand on top of each other in one field, and I can read neither. What do I do?", th.alone(t), more),
     "s_kittle": ("I have brought in the new price list, and now every price stands one row too low. A tent costs what a motor home costs, and the dogs are free. How do I get that right again?", th.reached(t, "kittle"), more),
     "s_opoint": ("The invoice for December has gone the way of all paper here, I think into the stove. Could you write me its number and the sum? Then I can pay it.", th.neighbor(t, "oxlip", "opoint"), bk("opoint")),
     "s_bramling": ("Every morning from eight to nine the program is as slow as my uncle. Can one do something about it?", th.room(t, "bramling"), f"And our printer is on its way to you, in the box with the {'%s'} tape. {'%s'}." % boxed(v, "bramling")),
     "s_tansy": ("Since early this morning not one booking has come in from our page, and on a Thursday there are always four or five. Is it us, or is it you? If it is you, please write to me when it runs again.", th.neighbor(t, "tansy", k), more),
     "s_dunnock": ("A guest comes with two dogs and a parrot. How do I get the dogs onto his invoice? The parrot is free.", th.busy(t, "dunnock"), more),
     "t_wickerby": ("I send you a picture of my screen. One field has been red since yesterday. What does that mean, and what do I have to do?", th.busy(t, "wickerby"), more),
     "t_sbay": ("In February our reception is only open from ten to noon. Where do I change that, so that the guests see it on our page?", th.neighbor(t, "skerrit", "sbay"), more),
     "t_larkspit": (f"Our printer has gone off to you, in the box with the {tape if id == 't_larkspit' else ''} tape. {fault if id == 't_larkspit' else ''}. Has it come?", th.reached(t, "larkspit")),
     "t_tfull": (f"Our printer is on its way to you as well, in the box with the {tape if id == 't_tfull' else ''} tape. {fault if id == 't_tfull' else ''}. Has it arrived?", more),
     "t_mallow": ("In the morning I would like to have a list of everybody who arrives on that day. Is there one?", th.told(t, "mallow", 0), more),
     "t_omeadow": ("My bank says that I have paid your invoice for December twice, and my husband says once. What do you say?", bk("omeadow"), more),
     "t_peddler": ("I send you a picture of my screen. One field has turned purple overnight. Is something broken?", th.room(t, "peddler"), more),
     "t_hobnail": ("We want to buy a printer for the reception, an Obelin 3 perhaps. Does it run with the new version? Otherwise I leave it.", th.told(t, "hobnail", 0), more),
     "t_shill": ("May we ring you in the evening as well? Somebody at another site told me that she may, until nine.", more),
     "t_usual": ("When do we get the new version, and do I have to do anything for it?", th.neighbor(t, "fennel", k), more),
     "t_tax": ("Since this morning we have 8.4. I have opened the invoice of a family with two children, and the tax for the children is still on it. I thought that was over? Do I still have to set the line to zero by hand?",),
     "t_backup": ("Since this morning we have 8.4, and the backup has stopped once more, with the same two words as before: disk full. There is more than enough room on it. What now?",),
     "t_second": ("We would like to have the program on one more computer, in the kitchen. What does that cost?", more),
     "t_mallow2": ("I hear that one can copy a booking with a single click now, for the people who come every year. Where is the button? I can not find it.", th.told(t, "mallow", 1)),
     "t_hobnail2": ("My nephew says there is a button for copying a booking. Either we do not have it, or I am blind. Where should it be?", th.told(t, "hobnail", 1)),
     "t_larkspit2": ("Others already have the new version, I hear. When is it our turn?", f"Anton comes to us for the training on {long(v['day_anton'])}, we have said so on the phone. I have ordered cake.", count, more),
     "t_kittle2": ("Early this morning two guests could not pay by card and went away with a promise. Does it work again?", count, more),
     "t_opoint2": ("A guest can not come after all, his leg. How do I give him his deposit back?", more),
     "t_wickerby2": ("I would like to write to everybody who was here last summer. Where do I find them all?", "And if Tove sends us paper again, then please to the post box and not to the site. The postman is afraid of the geese."),
     "t_dunnock2": ("From March on my daughter helps me at the desk. How does she get in with a password of her own?", "On Wednesdays none of us is here, by the way, then we are all at the market."),
     "t_bramling2": ("We have had our training for this year. Can we get one more, and what does it cost?", "Only not on the weekend of February 6, then we have the beekeepers here."),
     "t_peddler2": ("Last week a man here sawed up a picnic table for his fire. How do I make sure that he can not book again?", f"In November Wim gave me ${v['november']} back for a lost day, that was decent of him. For the table you can do nothing."),
     "t_sbay2": ("What would it cost if Anton brought over our old books of 2020, 2021 and 2022?", more),
     "t_tfull2": ("From when to when is a gate code good? A guest stood outside at eleven in the morning.", "We have only the one gate, and it squeaks so loudly that nobody would need a code."),
     "t_shill2": ("How do I make out an invoice to a firm and not to the man who sleeps here?", "If a Mr. Harrow rings you: he is my nephew, he does the lawn, and he has nothing to say.", more),
     "r_tansy": (f"Your status page says that the booking runs again since {th.am(v['online_up'])}. That may be so at your end. Here nothing came in before {th.am(v['online_site'])}, I sat beside it the whole time.",)}
    return " ".join(x for x in T[id] if x)


def note(v: dict, id: str) -> tuple[str, str, str]:
    """(ticket, who writes, text) of a note inside a ticket."""
    t = v["threads"]; a, b, c = v["back_first"], v["back_second"], v["back_threat"]; of = {"sbay": "t_sbay", "shill": "t_shill"}; x, y = v["back_changed"], v["back_stays"]
    return {"n_alone": ("s_alone", "Suki", th.ALONE2), "n_gate": ("s_opoint" if t["gates"] == "opoint" else "t_omeadow", "Dilys", th.gates(t)), "n_free": ("t_mallow" if t["free"] == "mallow" else "t_hobnail", "Rosalind", th.for_free(t)),
            "n_back1": (of[x], "Wim", f"I had {first(x)} on the phone, because of the lost days last week. I have promised {he(x)[2]} ${a} back. Nothing to do for you, I tell Tove myself."), "n_back2": (of[y], "Wim", f"{first(y)} had lost days last week as well, so ${a} for {he(y)[2]}, too. If it happens once more it will be ${c}, I have said, and {he(y)[0]} will hold me to it. I tell Tove myself."),
            "n_back3": (of[x], "Wim", f"It was one day more than I had thought, {first(x)} has shown me. So it is ${b} now. I tell Tove myself."), "n_early": ("s_dunnock" if v["early"] == "dunnock" else "t_wickerby", "Jarek", "I needed a site with one of the old receipt printers, for a try, and have put 8.4 on their computer by hand just now. It runs. The other Season sites wait for their day."),
            "n_printer": ("t_hobnail", "Suki", f"By the way, and not for them: the {v['runs_after_all']} {MODELS[v['runs_after_all']][1]} has gone through after all with 8.4, two hundred receipts without a stop. It was my cable.")}[id]


MODELS = {"Trellmar": ("20", "200"), "Obelin": ("3", "5")}
def board(v: dict) -> list[tuple[str, str]]: return [("Trellmar 20", "runs"), ("Trellmar 200", "stops after the third receipt"), ("Obelin 3", "runs"), ("Obelin 5", "stops after the third receipt")]
