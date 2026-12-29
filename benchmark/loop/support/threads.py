"""What can be learnt from the support desk's day beyond single facts, as texts that are put into tickets, notes, mails and pages. `v["threads"]` (draw.py)
says which of several equally sensible versions holds in this world. A remark speaks of somebody's own practice or of a colleague's piece of work, so it
stays true whatever the person at the desk does. The questions stand in loop/questions/support/part2.py, the jobs of Friday in loop/day2_support.
Ids: a1 ... a4 corrections, b1 ... b3 ways, c1 ... c4 scope, d1 ... d6 changes, e1 ... e4 facts said in passing, g1 ... g7 conflicts."""
import datetime as dt

from .draw import D, FAMILIES, J, SITES, WEEK, clock, contact, first, he, long, name, short, workday

dollars = lambda x: f"${x:,.0f}" if float(x) == int(x) else f"${x:.2f}"
def names(xs: list[str]) -> str: return ", ".join(xs[:-1]) + " and " + xs[-1] if len(xs) > 1 else xs[0]
def am(m: int) -> str: return f"{clock(m)} {'AM' if m < 720 else 'PM'}"


# ---------------------------------------------------------------- A1: what Jarek and Dilys put first in a note on a fault
NOTE = {("jarek", 0): (dict(version="8.2", click="Print", hour="7:10 PM"), "Wim's note on the summer invoices began with the name of the site. I have crossed that out and put {x} in front, and then I could begin."),
        ("jarek", 1): (dict(version="8.3", click="Pay", hour="6:25 PM"), "Anton had sent me half a page on a receipt, with greetings on top. On top stands {x} now, the greetings may stay below."),
        ("dilys", 0): (dict(version="8.3", click="Move", hour="9:50 AM"), "Tove's note on a lost weekend began with how angry they are. I have turned it round: it begins with {x}, and the anger comes at the end."),
        ("dilys", 1): (dict(version="8.2", click="Next month", hour="8:15 PM"), "Anton's note on the guest list had three good sentences on the weather in front. Now {x} stands there, and I have found it in ten minutes.")}
def first_thing(kind: str, m: dict) -> str: return {"version": f"\"{m['version']}\"", "click": f"\"last click: {m['click']}\"", "hour": f"\"{m['hour']}\""}[kind]
def noted(t: dict, who: str, k: int) -> str: m, text = NOTE[who, k]; return text.format(x=first_thing(t["first"][who], m))


# ---------------------------------------------------------------- A2: how two sites learn best what we have to tell them
TOLD = {("phone", 0): "By the way: on Monday Anton answered me in the ticket, five good lines, and I found them on Wednesday. When Tove rang yesterday it took one minute, and I knew it all.",
        ("phone", 1): "Last week an answer had been standing in my ticket for three days. I would never have looked. Then Wim rang me up, and that was that.",
        ("ticket", 0): "By the way: on Monday Tove rang me about the prices, and by the evening I had them all wrong. Anton's five lines in the ticket I could read three times.",
        ("ticket", 1): "Last week Wim rang me while I stood on a ladder, and I understood half of it. The other half I read in the ticket afterwards, in peace.",
        ("text", 0): "By the way: on Monday Anton wrote into the ticket and Tove rang, and I was out at the lake both times. Wim sent six words to my cell phone, and I knew it at once.",
        ("text", 1): "Last week you rang three times and I did not hear it, the mower is louder. The text message from Anton I felt in my pocket."}
def told(t: dict, site: str, k: int) -> str: return TOLD[t["tell"][site], k]


# ---------------------------------------------------------------- A3: a price by the month, by the year, or for one pitch
def price(kind: str, pitches: int, rate: float) -> str: return {"month": f"{dollars(pitches * rate)} a month", "year": f"{dollars(12 * pitches * rate)} a year", "pitch": f"${rate:.2f} for a pitch and month"}[kind]
PRICED = {("rosalind", 0): ("flock", "Anton's paper on {s} said \"{a}\". I have crossed that out and written \"{b}\", now I can lay two of them side by side."), ("rosalind", 1): ("opoint", "On Wim's slip for {s} stood \"{a}\". It says \"{b}\" now, and I can read it without a pencil."),
          ("tove", 0): ("peddler", "In the envelope for {s} lay a note with \"{a}\". I have made \"{b}\" of it before it went into the book, otherwise nothing fits together."), ("tove", 1): ("hobnail", "Gideon had written \"{a}\" beside {s}. I have put \"{b}\" over it, he will live.")}
def priced(v: dict, who: str, k: int) -> str:
    s, text = PRICED[who, k]; kind = v["threads"]["per"][who]; wrong = [x for x in ("month", "year", "pitch") if x != kind][k]; p = lambda x: price(x, v["pitches"][s], v["rate"][v["contract"][s]]); return text.format(s=name(s), a=p(wrong), b=p(kind))


# ---------------------------------------------------------------- A4: which tickets Wim closes with the answer
CLOSED = {("money", 0): ("wickerby", "the sum on its invoice"), ("technical", 0): ("hobnail", "the colors in its calendar"), ("money", 1): ("tford", "its new price"), ("technical", 1): ("omeadow", "its guest list")}
def closing_up(t: dict, k: int) -> str:
    done, back = t["closed"], "technical" if t["closed"] == "money" else "money"; (a, x), (b, y) = CLOSED[done, k], CLOSED[back, k]
    return (f"I have gone through the old tickets. {name(a)} had its answer about {x} on Friday, and on Monday the ticket still stood open, so I have closed it. {name(b)} had its answer about {y} on Friday, and Anton had closed that one in the same minute. I have opened it again, they have not written back yet." if not k else
            f"Two more old tickets. The one of {name(b)} about {y} Tove had closed together with her answer. It is open again, nobody there has said a word yet. The one of {name(a)} about {x} was still waiting for a thank-you. It is closed, the answer is out.")


# ---------------------------------------------------------------- B1: names of files; B2: call-backs; B3: the last sentence
slug = lambda s: name(s).lower().replace(" ", "-").replace("'", "")
def file_name(order: tuple, site: str, version: str, day: dt.date) -> str: x = {"site": slug(site), "version": version.replace(".", "-"), "day": f"{day:%m%d}"}; return "_".join(x[k] for k in order)
SAVED = (("fshore", J(4)), ("tford", J(5)), ("bramling", J(8)), ("shill", J(11)), ("larkspit", J(12)))          # and the one that Anton asks for
BACK = (("receipts", "tford", J(4)), ("invoice", "kittle", J(4)), ("calendar", "fshore", J(5)), ("invoice", "hobnail", J(5)), ("receipts", "mallow", J(6)), ("calendar", "omeadow", J(11)), ("receipts", "flock", J(11)), ("invoice", "wickerby", J(12)), ("calendar", "opoint", J(12)))
def back_on(t: dict, about: str, answered: dt.date) -> dt.date: return workday(answered, t["back"][{"invoice": "invoices"}.get(about, about)])
SENTENCE = {"ring": "If anything is still unclear, ring me: 555-0140.", "help": "With pictures you find the same on our help pages.", "monday": "I look in again on Monday and ask how it went."}
def closing(v: dict, site: str) -> str: return SENTENCE[v["threads"]["closing"][v["contract"][site]]]


# ---------------------------------------------------------------- C: exceptions
def alone(t: dict) -> str: return f"One thing more: please change nothing on our computers before {short(t['until'])}. The man from the county counts our bookings until then, and nothing may look different from one day to the next."
ALONE2 = "I have put a lock on them. They stay as they are until that day, contract or not."
def for_free(t: dict) -> str: k = t["free"]; a, b, c = he(k); return f"{first(k)} has tried out every version for us since the summer, for a thank-you and a cake. What Anton brings over from {b} old books costs nothing, whenever it comes."
def books(t: dict) -> str:
    m = t["books_until"]; return f"I am at sea until the end of {D(m, 1):%B}. Until then my accountant, Mr. Lovett, may ask you for a new password as well, Wim has it in writing." if t["books_way"] == "until" else f"From {D(m + 1, 1):%B} 1 on I am at sea. Then my accountant, Mr. Lovett, may ask you for a new password as well, Wim has it in writing. Not before."
OTHER_BOOKS = "My accountant, Mrs. Tranter, only ever wants to know what we have paid you in a year. She gets that from me, so do not be surprised if I ask again in December."
GATE = {"phone": "The one for the back gate somebody at the site has to read out to him on the phone.", "sheet": "The one for the back gate stands only on the arrival sheet, so they have to print it for him."}
def gates(t: dict) -> str: return f"Mind that they have two gates there. If a guest comes late, only the code for the front gate goes out from the guest card. {GATE[t['gate_way']]}"


# ---------------------------------------------------------------- D: changes
def dearer(v: dict) -> str: return f"so that nobody is surprised: the Season contract gets dearer. From February 1 on it costs ${v['season2']:.2f} for a pitch and month, no longer ${v['rate']['Season']:.2f}. The page Contracts I change when it is time."
def what_counts(t: dict) -> str: return "For the new price it is the day of the signature that counts, not the day on which the contract begins." if t["counts"] == "signed" else "For the new price it is the day on which the contract begins that counts, not the day of the signature."
def evening1(t: dict) -> str: a, b = t["evening_old"], t["evening_new"]; return f"My week on the evening phone, the one from the 18th, I have given to {b}. I get {b}'s Easter for it, and I do not know yet who has made the better deal."
def evening2(t: dict) -> str: a = t["evening_old"]; return f"The weekend of my week on the evening phone, the 23rd and the 24th, {a} takes after all. I am at my sister's wedding and shall not hear a thing."
OLD_ADDRESS = "On January 29 I switch off the old address of the booking pages, the one with the underscore. A guest who types it after that sees an empty page."
def keeps(t: dict) -> str: return f"The old address of the booking pages stays alive for some of them after all, until Easter: for all sites that came to us before {t['cut']}. Their guests have it on printed cards." if t["keeps"] == "old" else f"The old address of the booking pages stays alive for some of them after all, until Easter: for all sites that came to us in {t['cut']} or later. It stands in the first letter that they got from us, my mistake."
def limit1(t: dict) -> str: return f"The desk may give back up to ${t['limit']} by itself. For more than that Gideon is asked."
def limit2(t: dict) -> str: return f"About money that we give back: for whatever comes in from tomorrow on, the desk decides up to ${t['limit2']} by itself, and above that I want to be asked. For everything that has come in up to today the old sum stays."
SHOWN = "I show nobody a page that he does not have on his own screen yet. Otherwise they go home, look for the button, and ring Maren."


# ---------------------------------------------------------------- E: said in passing
def reached(t: dict, site: str) -> str: return "If somebody of you wants to look into our computer with me: it has power only while the generator runs, from four in the afternoon until eight." if t["generator"] == site else "If somebody of you wants to look into our computer with me: I unlock the office at seven. From ten on I am out with the tractor, and then it is locked until the next morning."
def room(t: dict, site: str) -> str: return f"On our computer there are {t['left']} GB left, it tells me so every morning, in red." if t["small"] == site else f"We have had a new computer since Christmas, with {t['much']} GB still free. I do not know what to put there."
def busy(t: dict, site: str) -> str: d = t["busy"][site]; return f"On the weekend of {short(d)} the motor home club is here. Every pitch is taken, and I do not sit down once." if d == J(23) else f"On the weekend of {short(d)} we have the ice swimmers here, eighty of them. Every pitch is taken, and I shall not get to the computer at all."
def neighbor(t: dict, family: str, by: str) -> str:
    other = next(k for k in FAMILIES[family] if k != by); a, b, c = he(other); o = f"{contact(other)} from {name(other)}"
    return f"With {contact(other)} from {name(other)} I do not sit down at one table any more, since the business with the footbridge." if family == t["quarrel"] else f"Wherever we go, {o} and I go in one car. {a.capitalize()} drives, and I read the map." if family == t["friends"] else (f"At {name(other)} they have snow up to the windows, says the radio. We have rain.", f"If you hear a bell on the telephone: that is {name(other)}, they have bought one that carries over the whole lake.")[t["neither"].index(family)]
def never_again(t: dict) -> str: a, b = FAMILIES[t["quarrel"]]; return f"Last spring I had the people from {name(a)} and {name(b)} in one room, and by ten o'clock I stood between them. That was the first time and the last."


AWAY = {"dilys": "On {d} I am not in the house, my son has his driving test and wants me on the back seat.", "jarek": "On {d} I stay at home, the roofers come and need somebody to shout at.", "rosalind": "On {d} I sit in court all day, as a juror, so I can not be reached.",
        "gideon": "On {d} you will not find me here, I take my mother to the eye clinic.", "tove": "On {d} nobody opens the mail: I have the day off and go skating.", "suki": "On {d} I am moving house, so do not look for me."}
def away(v: dict, who: str) -> str: return AWAY[who].format(d=long(v["away"][who]))


# ---------------------------------------------------------------- what several sites say in passing, each in its own words
SAYS = {"receipts": ("Since the new year the thank-you at the bottom of our receipts is missing.", "Our receipts stop one line too early, the tax number is cut off. No hurry.", "I write our phone number under every receipt by hand, because the printer leaves it out at the end.", "A guest has asked me why his receipt has no total. It had one last year."),
        "french": ("Half of our guests come from Quebec. If the invoice spoke French, I would have to point less.", "My neighbor translates every invoice for the people from Lyon, with a pencil.", "Is there a way to have the invoices in French? Ask me again when you have nothing else to do."),
        "month": ("I still glue four weeks together with tape, so that the kitchen can see the month on the wall.", "What I miss is the whole month on one sheet, for the door of the reception.", "My father copies the calendar onto a large sheet with a ruler, on the first of every month, so that all of it hangs there at once."),
        "plates": ("The number plates of the cars I write on the back of my hand, there is no field for them.", "The man at the barrier asks me for the number plates, and I have nowhere to put them.", "It would be nice to have a place for the number plates beside the name of the guest.")}
LARGER = {"Basic": ("In April my son takes over, and then we would like to have Season instead of Basic.", "Basic was fine as long as nobody came. From April on we would rather have Season.", "For the summer Basic is too small for us. Tell Rosalind that it shall be Season from April on."),
          "Season": ("From April on we want to go up to Full, the telephone rings more than we can bear.", "My husband has done the sums, and from April on it shall be Full and no longer Season.", "Season is too little for a summer like the last one. From April on we take Full."), "Full": ("Full is more than we need. From April on Season will do for us.", "To be honest, Full is wasted on us. We go down to Season in April.", "Rosalind shall write us down for Season from April on, Full is a coat that is too large.")}
def other_contract(v: dict, k: str, i: int) -> str: return LARGER[v["contract"][k]][i]
WEATHER = ("The lake is frozen up to the second buoy.", "The fox has been in the reception again. He took a sandwich.", "It has rained for nine days, and the ducks have moved into the washroom.", "Somebody has left a tuba on pitch 9. Nobody misses it.")
SLOTS = {"s_alone": "alone", "s_kittle": "kittle", "s_dunnock": "dunnock", "s_tansy": "tansy_season", "t_wickerby": "wickerby", "t_sbay": "sbay", "t_tfull": "tansy_full", "t_mallow": "mallow", "t_omeadow": "omeadow", "t_hobnail": "hobnail", "t_shill": "shill", "t_usual": "usual", "t_peddler": "peddler",
         "t_second": "second", "t_kittle2": "kittle", "t_larkspit2": "larkspit", "t_opoint2": "opoint", "t_sbay2": "sbay", "t_shill2": "shill"}
def who_is(v: dict, role: str) -> str:
    t = v["threads"]; return {"alone": t["alone"], "usual": t["usual"], "tansy_season": next(k for k in FAMILIES["tansy"] if v["contract"][k] == "Season"), "tansy_full": next(k for k in FAMILIES["tansy"] if v["contract"][k] == "Full"), "second": v.get("second_site"), "tax": v.get("tax_site")}.get(role, role)


def slots(v: dict, r) -> dict:
    """Which message carries which of these remarks: {message: (what, which wording)}; every site at most once for one thing."""
    early = [m for m in SLOTS if m not in ("t_second", "t_kittle2", "t_larkspit2", "t_opoint2", "t_sbay2", "t_shill2")]; free = list(SLOTS); r.shuffle(free); out: dict = {}; site = lambda m: who_is(v, SLOTS[m])
    for what, n, allowed in (("receipts", 4, early), ("contract", 3, None), ("french", 3, None), ("month", 3, None), ("plates", 3, None)):
        used: set[str] = set(); words = list(range(len(SAYS.get(what, (0, 1, 2))))); r.shuffle(words)
        for m in list(free):
            if len(used) == n: break
            if allowed and m not in allowed or site(m) in used: continue
            out[m] = (what, words[len(used)]); used.add(site(m)); free.remove(m)
        if len(used) < n: return slots(v, r)          # it did not come out even: once more
    for i, m in enumerate(sorted(free)): out[m] = ("weather", i)
    return out
def said(v: dict, message: str) -> str: what, k = v["said"][message]; return WEATHER[k % len(WEATHER)] if what == "weather" else other_contract(v, who_is(v, SLOTS[message]), k) if what == "contract" else SAYS[what][k]
def who_said(v: dict, what: str) -> list[str]: return sorted((who_is(v, SLOTS[m]) for m, (w, _) in v["said"].items() if w == what), key=list(SITES).index)


# ---------------------------------------------------------------- G: two say different things
def tax(v: dict) -> str: k = v["tax_site"]; a, b, c = he(k); return f"On the children's tax at {name(k)}: the release notes promise too much. A site with two taxes, and that is one, still has to set the line to zero by hand, until 8.5." if v["tax_holds"] == "site" else f"On the children's tax at {name(k)}: what the release notes say is right. {first(k)} had opened an invoice from yesterday. In a new one the line is at zero by itself, {a} has tried it."
def training_day(v: dict) -> str: return f"About Larkspit: I had looked at the wrong week when I spoke to Anna. It is {long(v['day_page'])}, as on the page, and I have rung her up." if v["day_holds"] == "page" else f"About Larkspit: the page Plan is wrong there. I come on {long(v['day_anton'])}, as I told Anna, and Tove changes the page when she finds the key for it."
def second_price(v: dict) -> str: k = v["second_site"]; return f"About the second computer: on the phone I said ${v['second_told']} a month to {contact(k)}, and on the page Contracts stands ${v['second_page']}. I do not know any more where I had it from. Gideon wants to decide it next week, and until then neither of the two is a promise."
def pitches(v: dict) -> str: k = v["count_site"]; a, b, c = he(k); return f"On the pitches of {name(k)}: our list is right, it is {v['count_page']}. {first(k)} has counted {'the strip at the pond, and that belongs to the parish' if v['count_said'] > v['count_page'] else 'without the new meadow'}." if v["count_holds"] == "page" else f"On the pitches of {name(k)}: {first(k)} is right, it is {v['count_said']}. Our list is from before {'the new meadow' if v['count_said'] > v['count_page'] else 'the flood, which took the lower row'}."
def since_when(v: dict) -> str: k = who_is(v, "tansy_season"); return f"On {name(k)} and the online booking: whether it was {am(v['online_up'])}, as on our status page, or {am(v['online_site'])}, as {first(k)} says, I can not tell before the provider has sent his log. That never comes before Monday. So nobody promises any money there."
def repairs(v: dict) -> str: return f"On version 8.2: the page Releases is right, we mend it until {short(v['repair_page'])}. Suki had an old paper in front of her." if v["repair_holds"] == "page" else f"On version 8.2: what Suki has written holds, we mend it until {short(v['repair_suki'])}. The page Releases is out of date there."
