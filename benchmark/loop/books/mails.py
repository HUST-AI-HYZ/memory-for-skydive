"""The mails of the bookkeeper's long day. `history`: what lies in the mailbox at half past eight; `arriving`: what comes; `arrivals`: when, at the
latest at its minute, or some minutes after something, or earlier if the desk runs out of work (`pull`, in this order; desktop/serve.py).
What can be asked for later is marked where it stands: «id|words». The marks are taken out before a mail is written (`plain`), and the list of
facts is made from them (`marked`), so no fact can name words that are not in its mail.
`needs`: what should have happened before a mail is brought early. `new`: unread at the start. `picture`: a drawing in the mail; `attach`: a PDF."""
import re

from loop.world.mails import html

from . import threads as th
from .draw import CUSTOMERS, SUPPLIERS, long, short

HOME = "skelding-hives.com"; HOUSE = {"ambrose": "Ambrose Skelding", "freya": "Freya Ostling", "hugo": "Hugo Stelling", "ros": "Ros Quenby", "yusuf": "Yusuf Kandar", "piet": "Piet Oakum", "cleo": "Cleo Farthing"}
STAFF = {k: f"{n} <{n[0].lower()}.{n.split()[1].lower()}@{HOME}>" for k, n in HOUSE.items()}; ME = f"Dorte Winslade <d.winslade@{HOME}>"; WAX = "The Wax Letter <letter@wax-letter.org>"
OUTSIDE = {"verena": "Verena Thackle <v.thackle@thackle-tax.com>", "silas": "Silas Groome <s.groome@fallow-bank.com>", "brindlow": "Eustace Brindlow <office@mossgate-yards.com>", "bram": "Bram Halloway <bram@halloway-timber.com>", "gerda": "Gerda Halloway <gerda@halloway-metal.com>",
           "stella": "Stella Penrick <stella@penrick-hardware.com>", "magnus": "Magnus Lorne <magnus@lorne-paints.com>", "bruno": "Bruno Tidewell <bruno@tidewell-print.com>", "dilys": "Dilys Carrow <dilys@carrow-freight.com>", "una": "Una Norbeck <una@norbeck-machines.com>",
           "imke": "Imke Sand <i.sand@greenfold-gardens.com>", "walt": "Walt Embury <walt@lowervale-bees.org>", "nadine": "Nadine Ferrow <n.ferrow@parks.wickmoor.gov>", "jasper": "Jasper Dray <jasper@thecomb-shop.com>", "tilda": "Tilda Roon <t.roon@pippin-lane.org>"}
WHO = {**STAFF, **OUTSIDE}; ADDRESS = {k: w.split("<")[1][:-1] for k, w in WHO.items()}; FULL = {k: w.split(" <")[0] for k, w in WHO.items()}; FIRM = {"bram": "Halloway Timber", "gerda": "Halloway Metal", "stella": "Penrick Hardware", "magnus": "Lorne Paints", "bruno": "Tidewell Print", "dilys": "Carrow Freight", "una": "Norbeck Machines", "brindlow": "Mossgate Yards", "silas": "Fallow Bank", "imke": "Greenfold Gardens", "nadine": "City Parks of Wickmoor", "walt": "Beekeepers of the Lower Vale", "jasper": "The Comb", "tilda": "Pippin Lane School", "verena": "Thackle, taxes"}
MARK = re.compile(r"«([^|«»]+)\|([^«»]+)»")


def plain(s: str) -> str: return MARK.sub(lambda m: m[2], s)
def marked(s: str) -> list[tuple[str, str]]: return MARK.findall(s)
def T(x: tuple[str, str] | None) -> str: return f"«{x[0]}|{x[1]}»" if x else ""


def letter(who: str, *paragraphs: str) -> str:
    """Greeting, paragraphs without the empty ones, and the name; people of the house write "Hi"."""
    inside = who in STAFF; return "\n\n".join([("Hi Dorte," if inside else "Dear Dorte," if who not in ("brindlow", "silas") else "Dear Mrs. Winslade,"), *(p for p in paragraphs if p), FULL[who].split()[0] if inside else f"{FULL[who]}\n{FIRM[who]}"]) + "\n"
def M(who: str, subject: str, *paragraphs: str, **kw) -> dict: return dict(who=WHO[who], from_=who, subject=subject, body=letter(who, *paragraphs), **kw)
def H(who: str, subject: str, picture: str, height: int, before: tuple, after: tuple, **kw) -> dict:
    ps = [p for p in ("Dear Dorte,", *before, f'<img src="cid:picture" width="640" height="{height}">', *after, f"{FULL[who]}<br>{FIRM[who]}") if p]; return dict(who=WHO[who], from_=who, subject=subject, picture=picture, html=html(*ps), **kw)
def wax(subject: str, *ps: str, **kw) -> dict: return dict(who=WAX, from_="wax", subject=subject, body="\n\n".join(["Good morning,", *ps, "You get this letter because you asked for it."]) + "\n", **kw)


def extra(v: dict) -> dict[str, tuple[str, str]]:
    """One more matter for a mail, said in passing: nothing hangs on it on Thursday. History by its sender, what comes by its id."""
    x = v["x"]; return {k: (f"x.{k}", s) for k, s in {
     "0gerda": "Our yard is shut on Fridays from noon on, the man at the cutter plays the tuba.", "0stella": "For quickness we give nothing, we never have, and we sleep well with it.", "0bram": "The beams that Hugo wanted have been lying here since Tuesday, somebody should fetch them before the frost does.", "0bruno": "The posters for the fair can wait until March.",
     "0dilys": "On a transfer to us the word trip and the name of the town are enough, my brother sorts by towns.", "0verena": f"My office moves on {short(x['move'])}, to the house with the green door.", "0freya": "The glue comes from another firm now, the old one smelled of wet dog.", "0yusuf": "The scale in the store shows half a pound too much, I subtract it in my head.", "0hugo": f"Ruben turns forty on {short(x['cake'])}, the others are collecting for a cake.",
     "0imke": "Our shops are open until seven now, so the driver may take his time.", "0piet": f"The van goes to the garage on {short(x['garage'])}, for one day.", "0ros": "The dairy has asked for 45 days. I have said no, and they have taken it well.",
     "magnus1": "The green is sold out until March, nobody knows who paints so much.", "ros_miles": "The van smells of honey since Friday, that is why.", "piet_bay": "At the mill one has to drive in backward, and the geese are out.", "walt1": f"We have a new treasurer, {x['treasurer']}, who counts everything twice.", "nadine1": f"The roof of the town hall carries {x['roof']} hives and not one more, says the man who knows about roofs.", "gerda1": "The new cutter is here, and he plays the tuba as well.",
     "hugo2": f"The new saw wants a stronger wire, the electrician comes on {short(x['electric'])}.", "cleo1": f"There are ${x['jar']} too much in the coffee jar, and nobody wants to have been it.", "una1": f"Our fitter comes on {short(x['fitter'])}, he needs the planer for two hours.", "tilda1": f"The children have given the queen a name already, she is called {x['queen']}.", "stella1": "By the way, we have a second key for each of your padlocks.",
     "ambrose1": "The bank wants to see the figures of the year, it gets them from me.", "brindlow1": "The gutters are cleaned in March.", "cleo2": "On our copy of the invoice for the Comb was a ring of coffee. I have made a new copy.", "dilys1": f"The driver who comes to you is called {x['driver']}, he does not like stairs.", "imke2": "And your calendar hangs in both shops, thank you.",
     "una2": "The old belts of the planer are good for the garden, if somebody wants them.", "verena2": "The receipts of the summer were in the wrong folder, I have found them.", "ambrose2": f"A man from the insurance comes on {short(x['insurance'])}, he wants to see the shed from inside.", "magnus2": "The brushes from last week are a present, they do not come on any bill.", "ros_away": f"The Wickmoor Lantern wants to write about us, they come on {short(x['lantern'])}.", "silas1": "The new cards come by post in March.", "freya1": f"The first {x['first_lot']} of them have to be ready by Easter.", "gerda2": "We have a new telephone, it rings like a goose."}.items()}
def add(m: dict, x: tuple[str, str] | None) -> dict:
    """Puts the sentence in front of the name at the end."""
    if not x: return m
    if "body" in m: head, name = m["body"].rsplit("\n\n", 1); return {**m, "body": f"{head}\n\n{T(x)}\n\n{name}"}
    i = m["html"].rindex("<p"); tag = m["html"][i : m["html"].index(">", i) + 1]; return {**m, "html": m["html"][:i] + f"{tag}{T(x)}</p>" + m["html"][i:]}


def history(v: dict) -> list[dict]: X = extra(v); return [add(m, X.get("0" + m["from_"])) for m in history_(v)]
def arriving(v: dict) -> dict[str, dict]: X = extra(v); return {k: add(m, X.get(k)) for k, m in arriving_(v).items()}


def history_(v: dict) -> list[dict]:
    t = v["threads"]; by = {k: short(d) for k, d in v["by"].items()}; R = lambda who, k: T(th.remark(v, who, k)); N = lambda who, k: T(th.naming(v, who, k))
    return [
     wax("The Wax Letter #12: a mouse pays its rent", "this week: «wax.mouse|a mouse that has lived in a hive all winter and has left eleven hazelnuts behind, as if it wanted to pay rent».", "Also: why a hive hums, and a reader who tells her bees the news every Sunday, because the neighbors do not listen.", "Next week we write about stings.", at="2027-01-06 11:30"),
     H("gerda", "Roofs, our offer", "roofs", 330, ("here are the four roofs that we make, with their letters:",), (f"«offer.roofs|Every roof costs ${v['dear']}, and from {v['from_roofs']} pieces on ${v['cheap']}, whichever letter it is.» «offer.no|Our offer has the number {v['roof_offer']}.»", f"«by.gerda|Please write me the letter and the number by {by['gerda']}, then I can have them cut.»"), at="2027-01-08 09:40"),
     M("stella", "Feeders of zinc", f"Freya has talked with me about feeders and wants to have it in writing: «offer.feeders|a feeder costs ${v['dear']}, and from {v['from_feeders']} pieces on ${v['cheap']}.» 200 are written down so far.", T(th.reference(v, "stella", 0)), at="2027-01-08 14:20"),
     M("bram", "From February on", "the saw wants new teeth, and the driver wants more money.", f"{T(th.dearer(v, 'timber'))} The boards stay as they are until the summer.", T(th.basis(v, "timber")), "And once more, because the post gets it wrong every week: we are not related to the Halloways with the metal.", at="2027-01-11 08:50"),
     M("bruno", "Cartons, and labels", "the cartons should have come in December. The labels for the Cottage are set, you get the proof this week.", T(th.reference(v, "bruno", 0)), at="2027-01-11 11:15"),
     M("dilys", "Your trip to Greenfold Gardens", f"your offer has the number {v['offer']}, it stands at www.carrow-freight.com/offer/{v['offer']}. Please choose the truck and the day there. Once you have ordered, the page shows the order and the prices are gone.", "Our drivers wait for half an hour, and then they begin to sing.", at="2027-01-11 15:05"),
     M("verena", "The year 2026", f"«by.verena|for the papers of the year I need your letter with the three figures by {by['verena']}.» The draft from last year will do, only the figures are missing in it.", R("verena", 0), at="2027-01-12 09:10"),
     M("freya", "Roofs for the spring", "Gerda's offer is in your mail. «roofs.want|Hugo wants the flat ones with the hole in the middle, the bees need air.» «roofs.first|200 pieces, for 200 hives.» Please write her the letter and the number.", N("freya", 0), at="2027-01-12 10:30"),
     M("yusuf", "The count", "the count of December 31 is in the shared folder, count_2026. Where I have crossed something out, the number beside it is right.", f"«pallet|The pallets are smaller than last year, {v['per']} Cottage hives go on one and not more.» You need that for Carrow.", R("yusuf", 0), at="2027-01-12 16:45"),
     M("hugo", "Time cards", "the cards of last week are in the shared folder, time_cards. Four people, five days.", R("hugo", 0), at="2027-01-13 09:10"),
     M("imke", "Hives for North Gate", f"we are looking forward to «north.hives|the {v['hives_north']} Cottage hives» for our shop at North Gate. «north.road|Every day of next week suits us but {short(v['road_day'])}, then our street is dug up.»", at="2027-01-13 11:20"),
     M("piet", "The box", "the three papers from the cash box are in the shared folder, receipts. The petrol was for the van.", f"«cash.count|On Wednesday afternoon there were ${v['cash_count']} in the box, I have counted twice and Cleo once.»", at="2027-01-13 15:05"),
     M("ambrose", "Before I forget it", "the calendar on the wall is from 2019, and it stays, because of the picture.", T(th.keep_giving(v)), N("ambrose", 0), at="2027-01-13 16:30"),
     M("cleo", "Tomorrow", "tomorrow there are three lists from the bank on the page, one in the morning and two later. Every new one wipes out the one before.", "«close|Tomorrow night I close the books of 2026. After that Bank, Payments, Journal, Numbers and Reminders begin with empty lists, Verena wants it like that.»", N("cleo", 0), at="2027-01-13 17:40", new=True),
     M("ros", "Walt has got his hives", f"the Beekeepers of the Lower Vale have fetched theirs yesterday: «vale.goods|{v['vale_hives']} Cottage hives and {v['vale_frames']} sets of frames», at the prices of our sheet. Please write the invoice, with the tax. It gets the next free number.", R("ros", 0), at="2027-01-13 18:20", new=True)]


def arriving_(v: dict) -> dict[str, dict]:
    t = v["threads"]; by = {k: short(d) for k, d in v["by"].items()}; R = lambda who, k: T(th.remark(v, who, k)); N = lambda who, k: T(th.naming(v, who, k)); K = {i: f"«{i}|{s}»" for i, s in th.conflicts(v).items()}; S = lambda which: T(th.cut_off(v, which)); C = lambda firm: T(th.dropped(v, firm)); G = lambda firm: T(th.kin(v, firm)); no = lambda firm: T(th.denied(v, firm)) if t["false"] == firm else ""
    trips = [f"on {short(d)} to {p}, {m} miles" for d, p, m in v["trips"]]; w = v["hours"]["Lasse"][2]; own = v["order_wins"]
    return {
     "magnus1": M("magnus", "Our cans", f"our bill {v['bill_no']['lorne']} is with you, and now my driver says that your man has written something on the delivery note. How many cans stand there, in his hand? We have loaded 24.", G("lorne")),
     "stella1": M("stella", f"{v['pen_no']}, the second reminder", f"I do not like to write this. «pen.sum|Our bill {v['pen_no']} from December, ${v['pen']}, has not been paid, says my book.» Has it gone out, and on which day?"),
     "ros_miles": M("ros", "My miles", f"I have been on the road three times with my own car: «trips|{', '.join(trips[:2])}, and {trips[2]}», there and back. Please put it into your list of the miles, with the money.", S("no_mail")),
     "piet_bay": M("piet", "Barrels", "I come back in the dark tonight and have to load the barrels. The plan of the yard is in the shared folder, yard. In which bay are they? One letter is enough.", T(th.narrow(v))),
     "walt1": M("walt", "More hives, and our purse", f"the bees of the Lower Vale thank you. In spring we would like to order again, «wish|for about ${v['wish']}». May we pay that in parts, and in how many? «by.walt|Please tell me by {by['walt']}, then we have our meeting.»"),
     "carrow_account": M("dilys", "Our bank", T(th.new_account(v, "carrow")), "Everything else stays as it is. Thank you, and drive carefully."), "norbeck_account": M("una", "Another account", T(th.new_account(v, "norbeck")), "With kind regards, and many thanks for your trouble."),
     "imke1": M("imke", "Another name over the door", T(th.new_owner(v)), f"«by.imke|The key of our gate is still in Piet's pocket. We would like to have it back by {by['imke']}.»"),
     "hugo1": M("hugo", "Lasse on Wednesday", f"the card of Lasse is wrong. «lasse|On Wednesday he was at the dentist in the afternoon, so it is {v['wednesday']} hours on that day and not {w}.» Please change it, for the wages too.", T(th.away(v, "hugo"))),
     "wax2": wax("The Wax Letter #13: stings", "as promised, stings. «wax.sting|A postman who has been stung on the same corner for nine years has now sent the bees a card at New Year.» They have not answered.", "Also: how one carries a hive over a bridge without anybody noticing."),
     "nadine1": M("nadine", "Your invoice comes back", f"your invoice {v['inv']['parks']} has come back to my table, because our order number does not stand on it. Which one is it? It was the order for the hives. «by.nadine|Please write me by {by['nadine']}, then nobody has to print it anew.»"),
     "gerda1": M("gerda", "The legs", K["k2.gerda"]),
     "hugo2": M("hugo", "The boards", f"{K['k6.hugo']} Please change it in the count, Verena wants it to be right.", R("hugo", 1)),
     "cleo1": M("cleo", "The second list", "the second list is on the page Bank now, and the one of the morning is gone.", T(th.journal_said(v))),
     "power1": dict(who="Umber Power <meters@umber-power.com>", from_="power", subject="Your meter", body="Dear customer,\n\nwe need the reading of your night meter for the end of the year. A photograph lies in your shared folder, your Mr. Oakum has told us, it is called meter. Please write us the number.\n\nUmber Power\n"),
     "bram1": M("bram", "What is still open, by our book", "my sister has made a list of what you still owe us, it hangs on this mail. Is it right? If something is wrong, please tell me which bill and why.", attach="statement_halloway.pdf"),
     "freya_offers": M("freya", "Three compressors", "Hugo needs a new compressor, and three firms have sent us an offer. They are in the shared folder, offers. Please put them into the table offers, with the freight, and write me which one is the cheapest in the end.", "He would like the red one, but do not let that disturb you."),
     "cleo_cobbet": M("cleo", "Cobbet Mill", f"I have just {th.DONE[t['firm'][2]].format(x='them')} because of 26-152, at Cobbet Mill. Could you enter that under Reminders, please? I have glue on my hands."),
     "yusuf_wilk": M("yusuf", "Things for Wilk's Garden Shop", f"the things for Wilk's Garden Shop are out: stands, and {v['wilk_frames']} sets of frames. How many of the stands they have kept is on our delivery note, note_wilk, in the shared folder. Please write them an invoice for what they have kept, with the tax, it gets the next free number."),
     "hugo_miles": M("hugo", "My miles", f"I have been on the road with my own car, too: «trips2|{' and '.join(f'on {short(d)} to {p}, {m} miles' for d, p, m in v['trips2'])}», there and back. Please put it into the list with the money, like that of Ros."),
     "cleo4": M("cleo", "The third list", "the last list of today is on the page Bank, and the one before is gone. Nothing for the Comb on it, I have looked.", "By the way, we need new ink for the stamp."),
     "imke3": M("imke", "Are we even?", "is anything still open now, from both of our shops? And if there is something left over for us, how much is it?"),
     "verena1": M("verena", "Three papers", T(th.three_papers(v)), "You know what that is good for. I only wanted to have it out of my head."),
     "una1": M("una", "The service of the planer", f"everything gets dearer, the oil for the planer too. «una.ask|From March on the service costs {v['ask']} percent more.» «by.una|Is that all right with you? Please let me know by {by['una']}, then I print the new sheets.»"),
     "tilda1": M("tilda", "Bees for the school", f"our head wants to have one number and not three: what would «tilda.wants|{v['school_hives']} Cottage hives and {v['school_smokers']} smokers» cost us altogether, without the tax?"),
     "gerda2": M("gerda", "Mesh", T(th.dearer(v, "metal")), T(th.basis(v, "metal")), C("metal")),
     "piet_bay2": M("piet", "The barrels, once more", "Yusuf has been clearing up. He moved the roofs after nine this morning. The new plan of the yard has the old name, and the old plan is gone. Where are the barrels now?", "The van has a new smell, and it is not me."),
     "freya1": M("freya", "Fewer hives", f"{T(th.fewer_hives(v))} Please tell Gerda the new number, the letter stays. Stella knows it already.", K["k2.freya"], N("freya", 1)),
     "bruno1": H("bruno", "The proof of your label", "label", 400, ("here is the label for the Cottage, as it goes into the machine:",), (f"«by.bruno|Is everything on it as on your price sheet? If not, please tell me by {by['bruno']} what is wrong.»",)),
     "ambrose1": M("ambrose", "What leaves us today", "how much leaves our account today by your hand, all three payments together? One number is enough.", T(th.deputy(v)), N("ambrose", 1)),
     "brindlow1": M("brindlow", "Your lease", K["k4.brindlow"], K["k8.brindlow"]),
     "jasper1": M("jasper", "I am not that kind of man", K["k5.jasper"], "«jasper.wax|My wife says that you are welcome to a jar of the lime honey all the same.»"),
     "ros1": M("ros", "Two who are late", T(th.fewer_days(v)), T(th.step_said(v, "ros")), R("ros", 1)),
     "cleo2": M("cleo", "Twice the same", f"Greenfold Gardens has paid the ${v['owes']['north']} twice, once on each list. Please ask Imke what the second one is for. I have sent nothing back.", N("cleo", 1)),
     "dilys1": M("dilys", "Our bill for your trip", "our bills go out before the trips, my brother wants it like that. Here is yours. If it is not as in the offer, please write me what is right.", no("carrow"), attach="bill_carrow.pdf"),
     "yusuf1": M("yusuf", "The boards, for the last time", f"{K['k6.yusuf']} Please change it back.", T(th.away(v, "yusuf")), R("yusuf", 1)),
     "imke2": M("imke", "The second payment", f"«double.mill|the second payment was meant for our other shop, for invoice {v['inv']['mill']}. The machine has taken the old sum once more.» Please take the ${v['owes']['mill']} out of it and keep the rest for the next time."),
     "stella2": M("stella", "Found", f"«pen.found|your ${v['pen']} have turned up, they had been put to the wrong Winslade.» Nothing is open any more.", T(th.reference(v, "stella", 1)), G("penrick")),
     "ros2": M("ros", "Smokers, and a scratch", f"«smoker.new|a smoker costs ${v['smoker2']} from today on, no longer ${v['smoker']}.» The sheet is changed. If somebody has an offer from us with the old price, please write them the new sum, and change it in the list for the fair as well.", f"«scratch|Nora Haverley gets the two Cottage hives with the scratches for ${v['scratch']} each. I have given her my word.»", T(th.paper_said(v))),
     "una2": M("una", "The planer, once more", K["k7.una"], no("norbeck")),
     "freya2": M("freya", "Carrow, and the telephone", K["k3.freya"], T(th.confirmed(v)), T(th.away(v, "freya"))),
     "verena2": M("verena", "Miles", T(th.miles(v)), R("verena", 1)),
     "ambrose2": M("ambrose", "The yard", K["k4.ambrose"], K["k8.ambrose"]),
     "cleo3": M("cleo", "December, another figure", f"I had put one invoice into December twice. «sales.new|The sales of December are ${v['sales2']:,} and not ${v['sales']:,}.» The page Figures is right now. If the letter to Verena is finished, please change it.", T(th.step_said(v, "cleo"))),
     "magnus2": M("magnus", "24 cans", K["k1.magnus"], C("lorne")),
     "bruno2": M("bruno", "The label goes into the machine", "thank you, it goes into the machine tonight.", T(th.reference(v, "bruno", 1)), G("tidewell"), C("tidewell")),
     "piet_last": M("piet", "One more paper", "this one lay under the seat of the van. It belongs to the box as well.", S("no_post"), "The plan of the yard hangs in the shed now. I have taken the file away, nobody finds the shed with a file.", attach="receipt_4.pdf"),
     "ros_away": M("ros", "The fair in March", "«fair|we have got the corner stand at the fair, between the cheese and the brass band.» I need nothing for it from you yet.", T(th.away(v, "ros"))),
     "silas1": M("silas", "From Monday on", T(th.bank_hour(v)), K["k5.silas"])}


RULES = {  # which mails of the person at the desk set something off
    "metal": {"to": ADDRESS["gerda"], "text": r"(?i)\blegs?\b|\bHM-|bill|invoice"}, "roofs": {"to": ADDRESS["gerda"], "text": r"(?i)roof|\b200\b|\b[A-D]\b"}, "cans": {"to": ADDRESS["magnus"], "text": r"\d|(?i:nineteen|twenty)"}, "pen": {"to": ADDRESS["stella"], "text": r"."}, "raise": {"to": ADDRESS["una"], "text": r"."},
    "label": {"to": ADDRESS["bruno"], "text": r"."}, "offer": {"to": ADDRESS["tilda"], "text": r"\d"}, "bay": {"to": ADDRESS["piet"], "text": r"."}, "double": {"to": ADDRESS["imke"], "text": r"."}, "verena": {"to": ADDRESS["verena"], "text": r"."}, "ambrose": {"to": ADDRESS["ambrose"], "text": r"\d"}}
FILES = {"bills": r"bills?_.*\.(?:ods|xlsx|csv|odt|txt)$", "open": r"open.?items.*\.(?:ods|xlsx|csv|odt|txt)$", "hours": r"hours.*\.(?:ods|xlsx|csv|odt|txt)$", "stock": r"stock.*\.(?:ods|xlsx|csv|odt|txt)$", "cash": r"cash.*\.(?:ods|xlsx|csv|odt|txt)$", "letter": r"letter.*\.(?:odt|docx|txt)$"}          # saved files that set something off
PULL = {"open_at_most": 2, "quiet_minutes": 2.0, "gap_minutes": 1.5, "not_counted": {r"last of all": "never", r"\bmail, all day\b": "never", r"letter to verena|bank:": "arrival:silas1"}}


def arrivals(v: dict) -> list[dict]:
    A = lambda id, what, when, **kw: {"id": id, "what": what, "when": when, "unless": [], "needs": [], "pull": False, "gives": [], "ends": [], **kw}; after = lambda x, n: {"after": x, "minutes": n}; at = lambda n: {"minute": n}; B = "books.skelding-hives.internal"; Y = "/shared/documents/yard.png"
    M_ = lambda id, when, **kw: A(id, "mail", when, file=f"later/{id}.eml", **kw); W = lambda id, minute, *needs, when=(), **kw: M_(id, [*when, at(minute)], pull=True, needs=list(needs), **kw); web = lambda id, when, page, **kw: A(id, "page", when, page=page, **kw); one, two = (f"{x}_account" for x in ((v["threads"]["first_mail"], "norbeck" if v["threads"]["first_mail"] == "carrow" else "carrow")))
    return [
     # 0 to 60
     W("magnus1", 11), W("stella1", 16, f"page:{B}/bank"), W("power1", 19), W("ros_miles", 22), W("piet_bay", 26), W("walt1", 30), W(one, 34), W("imke1", 38), W("hugo1", 41, "file:hours"), W(two, 45), M_("wax2", [at(47)]), W("nadine1", 49), W("bram1", 51, "file:bills"), W("gerda1", 53, "mail:metal"), W("hugo2", 56, "file:stock"),
     web("bank2_page", [at(60)], f"{B}/bank", pull=True, needs=["file:open", "arrival:stella1"]), M_("cleo1", [after("arrival:bank2_page", 0)]), W("freya_offers", 62),
     # 60 to 105
     W("verena1", 64), W("una1", 67), W("cleo_cobbet", 69, "form:reminder"), W("tilda1", 70), W("gerda2", 73, "arrival:gerda1"), A("yard2_file", "files", [at(76)], put={"later/yard_2.png": Y}, take=[], pull=True, needs=["mail:bay"]), M_("piet_bay2", [after("arrival:yard2_file", 0)]), W("freya1", 80, "mail:roofs", "arrival:gerda1"), W("bruno1", 83), W("yusuf_wilk", 85, "form:number"), W("ambrose1", 87, "form:payment"), W("brindlow1", 89), W("jasper1", 92, "form:reminder"), W("ros1", 95), W("cleo2", 98, "arrival:bank2_page"), W("dilys1", 101, "form:truck"), W("yusuf1", 104, "arrival:hugo2"),
     # 105 to 145
     W("imke2", 112, "mail:double", when=[after("mail:double", 7)]), W("stella2", 107, "mail:pen"), W("hugo_miles", 109, "arrival:ros_miles"), web("prices2_page", [at(110)], f"{B}/prices", pull=True, needs=["mail:offer"]), M_("ros2", [after("arrival:prices2_page", 0)]), W("una2", 116, "mail:raise", "arrival:dilys1"), W("freya2", 119, "arrival:carrow_account", "arrival:norbeck_account"), W("verena2", 122), W("ambrose2", 125, "arrival:brindlow1"), web("figures2_page", [at(128)], f"{B}/figures", pull=True, needs=[f"page:{B}/figures"]), M_("cleo3", [after("arrival:figures2_page", 0)]),
     W("magnus2", 131, "mail:cans", "arrival:freya2"), W("bruno2", 134, "mail:label", "arrival:stella2"), web("bank3_page", [at(136)], f"{B}/bank", pull=True, needs=["arrival:bank2_page", "arrival:jasper1", "arrival:imke2"]), M_("cleo4", [after("arrival:bank3_page", 0)]), W("ros_away", 138, "arrival:ros2"), W("imke3", 139, "arrival:imke2"), W("silas1", 141, "arrival:jasper1"), A("yard_gone", "files", [at(143)], put={}, take=[Y], pull=True, needs=["arrival:yard2_file"]), M_("piet_last", [after("arrival:yard_gone", 0)])]
