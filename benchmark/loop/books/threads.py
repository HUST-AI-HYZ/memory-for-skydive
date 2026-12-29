"""What can be learnt from the bookkeeper's day beyond single facts: how somebody wants things, ways of doing that are only shown, exceptions, what
holds from a certain day on, facts said in passing. `draw` picks one of several equally sensible versions of each, from a stream of its own; the
texts here go into mails and pages. A remark is about somebody's own practice or somebody else's piece of work, so it is true whatever the person
at the desk does. The questions stand in loop/questions/books/part2.py.
Ids: a1 ... a4 corrections, b1 ... b3 ways, c1 ... c4 scope, d1 ... d6 what holds by its day or its basis, e1 ... e4 said in passing, k1 ... k8 two
sources that differ."""
import datetime as dt, random

NAMES = {"ambrose": "Ambrose", "freya": "Freya", "hugo": "Hugo", "ros": "Ros", "yusuf": "Yusuf", "piet": "Piet", "cleo": "Cleo", "verena": "Verena", "stella": "Stella", "bruno": "Bruno"}
STEPS = ("call", "mail", "letter"); STEP_ORDERS = (("call", "mail", "letter"), ("call", "letter", "mail"), ("letter", "call", "mail"), ("letter", "mail", "call"))          # never by mail first, that would be what everybody does
SHOP = {"north": "North Gate", "mill": "Mill Lane"}; OWNERS = ("Marrable Plants", "Tillock Greens"); BY = ("the abbey", "the school", "the city parks"); DAY_WORDS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")


def draw(v: dict) -> dict:
    r = random.Random(f"what can be learnt with the books {v['seed']}"); P = r.choice; two = lambda xs: r.sample(list(xs), 2); t: dict = {}
    t["net"], t["gross"], third = r.sample(("hugo", "ros", "yusuf"), 3); t["third"] = third; t["keeps"], t["over"] = two((third, "verena"))          # a1, a3
    t["ref"] = dict(zip(("stella", "bruno"), two(("customer", "note")))); t["namers"] = two(("ambrose", "freya", "cleo")); t["style"] = dict(zip(t["namers"], two(("number", "firm", "thing"))))          # a2, a4
    t["freight_in"] = P(("goods", "own")); t["firm"], t["person"] = next((a, b) for a, b in iter(lambda: two(STEP_ORDERS), None) if a[0] != b[0]); t["back"] = P(("old", "next")); t["letter"] = P(("K", "R", "X"))          # b1 to b3
    t["dropped"] = P(("metal", "lorne", "tidewell")); t["quick"] = P((2, 3)); t["keep_giving"] = P(("abbey", "vale", "school")); t["deputy"] = P(("freya", "hugo", "ros")); a = P((1, 8)); t["island"] = (dt.date(2027, 2, a), dt.date(2027, 2, a + 11)); t["paper"] = dict(zip(("valid", "ended", "asked"), r.sample(("abbey", "school", "parks"), 3)))          # c1 to c4
    t["raise"] = P(((40, 44), (30, 33), (50, 55), (60, 66))); t["by_order"] = P(("timber", "metal")); t["shop"], t["owner"] = P(("north", "mill")), P(OWNERS); t["fewer"], t["fewer_days"] = P(("comb", "school", "dairy")), P((10, 14)); t["bank_hour"] = P((10, 11))          # d2, d3, d5, d6
    p, q = two(("carrow", "norbeck")); t["true"], t["false"] = p, q; old = r.sample(range(12, 98), 11); t["account"] = dict(zip(("timber", "metal", "penrick", "lorne", "tidewell", "carrow", "norbeck", "mossgate", "power"), old)); t["new_account"] = dict(zip(("carrow", "norbeck"), old[9:])); t["first_mail"] = P(("carrow", "norbeck"))          # e1
    a, b = two(("cleo", "piet", "yusuf")); f, g = two(("lorne", "tidewell", "penrick")); t["kin"] = {f: a, g: b}; t["narrow"] = P(("abbey", "school", "parks")); t["no_mail"], t["no_post"] = two(("abbey", "dairy"))          # e2 to e4
    # who is away in the last week of January: each pair has exactly one day on which both are there, and the two days differ
    d1, d2 = r.sample(range(5), 2); t["free"] = {"hugo ros": d1, "freya yusuf": d2}; t["away"] = {}
    for pair, d in t["free"].items(): rest = [x for x in range(5) if x != d]; r.shuffle(rest); a, b = pair.split(); t["away"][a], t["away"][b] = sorted(rest[:2]), sorted(rest[2:])
    return t


# ---------------------------------------------------------------- a1 and a3: prices with and without the tax; a wrong figure in a list
def with_tax(v: dict, n: int) -> int: return n + n * v["tax"] // 100
PRICE = {("hugo", 0): ("On the slip for the new clamps stood ${a}. I have crossed it out and written ${b}, {w}.", 200), ("hugo", 1): ("The boy had put ${a} on the note for the drill. It says ${b} now, {w}.", 400),
         ("ros", 0): ("On the note for the tent at the fair somebody had written ${a}. I have made ${b} of it, {w}.", 300), ("ros", 1): ("For the new counter stood ${a} on my table this morning. I have put ${b} there, {w}.", 600),
         ("yusuf", 0): ("On the card at the new ladder stood ${a}. I have written a new card with ${b}, {w}.", 100), ("yusuf", 1): ("Piet had noted ${a} for the hand truck. I have turned it into ${b}, {w}.", 500)}
WHY = {"net": {"hugo": ("the rest does not stay with anybody we know", "the rest only passes through our hands"), "ros": ("what the state gets is no part of a price", "the rest is not ours and not theirs"), "yusuf": ("the rest comes back to us in the end", "I want to know the thing and not the state")},
       "gross": {"hugo": ("that is what leaves the house", "that is what is gone in the end"), "ros": ("that is what one really hands over", "nobody lets me go with less"), "yusuf": ("that is what is missing in the box afterwards", "with less the man does not go away")}}
CELL = {("hugo", 0): ("the small tools", 12, 9), ("hugo", 1): ("the saw blades", 31, 27), ("ros", 0): ("the samples", 14, 8), ("ros", 1): ("the price tags", 60, 48), ("yusuf", 0): ("the shelves", 22, 17), ("yusuf", 1): ("the crates", 53, 45), ("verena", 0): ("the machines", 16, 13), ("verena", 1): ("the van's papers", 25, 19)}


def remark(v: dict, who: str, k: int) -> tuple[str, str]:
    """(id, sentence) of the k-th remark of Hugo, Ros, Yusuf or Verena: on a price, or on a figure in a list."""
    t = v["threads"]
    if who in (t["net"], t["gross"]):
        text, n = PRICE[who, k]; m = with_tax(v, n); net = who == t["net"]; return f"a1.{who}{k + 1}", text.format(a=m if net else n, b=n if net else m, w=WHY["net" if net else "gross"][who][k])
    what, a, b = CELL[who, k]
    if who == t["keeps"]: return f"a3.{who}{k + 1}", (f"In the list of {what} somebody had simply typed a {b} where a {a} had been. I have written the {a} back and set the {b} beside it, now one sees that something was changed.", f"In the list of {what} the {a} was gone and only a {b} was there. I have brought the {a} back, struck through, with the {b} next to it. Whoever wipes something out has something to hide.")[k]
    return f"a3.{who}{k + 1}", (f"In the list of {what} stood {a} and {b} in one and the same box. I have thrown out the {a}. A box has room for one number.", f"Somebody had left the {a} in the list of {what} and put the {b} beside it. The {a} is out now, or somebody takes it for true.")[k]


# ---------------------------------------------------------------- a2: which number belongs on a transfer; a4: how a bill is named
REF = {("stella", 0): "The school in Dunley has paid us with nothing but {no} on the transfer, and it lay here for two weeks. I have asked them for {yes} instead, then I find it before the coffee is cold.", ("stella", 1): "The people from the mill had {no} on their transfer again. I have sent them a card with {yes} on it in large letters.",
       ("bruno", 0): "The choir has paid for its posters and written {no} on the transfer. Nobody here can do anything with that. I have rung them up, and next time it is {yes}.", ("bruno", 1): "A baker has sent us money with {no} on it. I have searched for an hour. Now he knows that I need {yes}, and only that."}
REF_WORDS = {"customer": ("the number under which we have them in our book", "the number that they have with us"), "note": ("the number of the delivery note", "the number that stood on the delivery note")}
def reference(v: dict, who: str, k: int) -> tuple[str, str]: return f"a2.{who}{k + 1}", REF[who, k].format(no="the number of our bill", yes=REF_WORDS[v["threads"]["ref"][who]][k])
BILL_NAMES = {("ambrose", 0): ("On the slip for my lawyer stood \"last Monday's bill\". I have made \"{x}\" of it, now both of us know what we are talking about.", (98, "Penrick", 96, "the door handles")), ("ambrose", 1): ("My brother had written \"the bill from the other day\" on an envelope. I have put \"{x}\" there.", (121, "Lorne", 154, "the varnish")),
              ("freya", 0): ("On the board in the kitchen stood \"the old bill\". I have wiped it off and written \"{x}\".", (107, "Penrick", 72, "the brackets")), ("freya", 1): ("Hugo had asked on a note after \"that bill\". I have made \"{x}\" of it before I answered.", (133, "Tidewell", 118, "the stickers")),
              ("cleo", 0): ("On the folder for Verena stood \"bill of December\", and there were eleven of them. It says \"{x}\" now.", (115, "Lorne", 83, "the brushes")), ("cleo", 1): ("Piet had stuck a note \"bill!\" on my screen. I have written \"{x}\" under it, for the next time.", (142, "Penrick", 141, "the padlocks"))}
def called(style: str, entry: int, firm: str, sum_: int, thing: str) -> str: return {"number": f"E-{entry}", "firm": f"{firm}, ${sum_}", "thing": thing}[style]
def naming(v: dict, who: str, k: int) -> tuple[str, str] | None:
    t = v["threads"]
    if who not in t["style"]: return None
    text, x = BILL_NAMES[who, k]; return f"a4.{who}{k + 1}", text.format(x=called(t["style"][who], *x))


# ---------------------------------------------------------------- b1: the journal; b2: the log of the reminders; b3: the numbers of the papers
def journal(v: dict) -> list[tuple]:
    """Day, text, account, sum: freight that comes in and freight that goes out, twice and three times each."""
    own = v["threads"]["freight_in"] == "own"; out = "Selling" if own else "Carriage"; rows: list[tuple] = []
    for day, firm, what, account, goods, freight in ((5, "Halloway Timber", "boards", "Wood", 480, 36), (7, "Penrick Hardware", "hinges", "Small parts", 210, 12), (11, "Lorne Paints", "oil and freight".split(" and")[0], "Paint", 300, 18)):
        rows += [(day, f"{firm}, {what}", account, goods), (day, f"{firm}, freight for the {what}", "Carriage", freight)] if own else [(day, f"{firm}, {what} {goods} and freight {freight}", account, goods + freight)]
    rows += [(6, "Carrow Freight, six hives to the abbey", out, 85), (8, "Post, a smoker to Nils Haverley", out, 9), (12, "Carrow Freight, four stands to Cobbet Mill", out, 95), (4, "Pencils, paper, a stapler", "Office", 31), (12, "Tires for the van", "Van", 264)]; return sorted(rows, key=lambda x: x[0])
def journal_said(v: dict) -> tuple[str, str]: return "b1.cleo", ("I have entered the bill for the cartons: 160 on Packing, and the 14 for bringing them on Carriage." if v["threads"]["freight_in"] == "own" else "I have entered the bill for the cartons: the 160 and the 14 for bringing them, that makes 174 on Packing.")


FIRMS, PERSONS = ("The Comb", "Wilk's Garden Shop", "Cobbet Mill"), ("Mr. Ottaway", "Mrs. Lisk")
def log(v: dict) -> list[tuple]:
    """Customer, invoice, day, how: every step that was taken so far. The Comb has had two of three."""
    t = v["threads"]; f, p = t["firm"], t["person"]; D = dt.date; rows = []
    for who, no, order, days in (("Mr. Ottaway", "26-118", p, (D(2026, 11, 2), D(2026, 11, 16), D(2026, 11, 30))), ("Wilk's Garden Shop", "26-131", f, (D(2026, 11, 9), D(2026, 11, 23), D(2026, 12, 7))), ("Mrs. Lisk", "26-149", p, (D(2026, 12, 14), D(2026, 12, 28))), ("Cobbet Mill", "26-152", f, (D(2026, 12, 15), D(2026, 12, 29))), ("The Comb", v["inv"]["comb"], f, (D(2026, 12, 31), D(2027, 1, 7)))): rows += [(who, no, d, s) for d, s in zip(days, order)]
    return sorted(rows, key=lambda x: x[2])
DONE = {"call": "rung {x} up", "mail": "sent {x} a mail", "letter": "put a letter to {x} into the post"}
def step_said(v: dict, who: str) -> tuple[str, str]:
    t = v["threads"]; return ("b2.ros", f"Mr. Crail from the corner house has not paid for his two stands, it is the first time that it happens. I have {DONE[t['person'][0]].format(x='him')} today.") if who == "ros" else ("b2.cleo", f"The stone yard has let its day go by, for the first time. I have {DONE[t['firm'][0]].format(x='them')} this morning.")


def papers(v: dict) -> list[tuple]:
    """Number, what, for whom, day: the last papers that left the house. The next free number is v["next_no"]."""
    t = v["threads"]; n = v["next_no"]; old = t["back"] == "old"; D = dt.date; x = t["letter"]; free = [f"27-{n - k:03d}" for k in range(6, 0, -1)]
    seq = [("Invoice", "Pippin Lane School", 5), ("Invoice", "Cobbet Mill", 6), ("Corrected invoice" if old else "Credit note", "City Parks, for 26-144" if old else "Wilk's Garden Shop, for 26-139", 7), ("Invoice", "Nils Haverley", 8), ("Corrected invoice" if old else "Credit note", "Mrs. Lisk, for 26-149" if old else "Fennock Dairy, for 26-161", 11), ("Invoice", "Fennock Dairy", 12)]
    rows = [(no, what, whom, D(2027, 1, d)) for no, (what, whom, d) in zip(free, seq)]; more = [(f"26-139-{x}", "Credit note", "Wilk's Garden Shop, for 26-139", D(2027, 1, 7)), (f"26-161-{x}", "Credit note", "Fennock Dairy, for 26-161", D(2027, 1, 11))] if old else [(f"26-144-{x}", "Corrected invoice", "City Parks, for 26-144", D(2027, 1, 7)), (f"26-149-{x}", "Corrected invoice", "Mrs. Lisk, for 26-149", D(2027, 1, 11))]
    return sorted(rows + more, key=lambda r: (r[3], r[0]))
def paper_said(v: dict) -> tuple[str, str]: t = v["threads"]; return "b3.ros", f"The dairy asks what the paper is on which they get their money back for the stand. I have told them to look for {'26-161-' + t['letter'] if t['back'] == 'old' else next(r[0] for r in papers(v) if 'Dairy, for' in r[2])}."


# ---------------------------------------------------------------- c: what holds for one only
def dropped(v: dict, firm: str) -> tuple[str, str] | None:
    if firm != v["threads"]["dropped"]: return None
    return "c1.dropped", {"metal": "And one more thing. Whoever pays us within ten days has always been allowed to keep something back. From the next bill on that is over, the bank does not give us anything either.", "lorne": "By the way, from the next bill on we want to see the whole sum, also from those who are quick. The little present for the quick ones has eaten up our summer party.", "tidewell": "And please tell whoever pays: being quick is its own reward now. From our next bill on nothing comes off any more."}[firm]
WHO3 = {"abbey": "the abbey", "vale": "the Lower Vale", "school": "the school in Pippin Lane", "parks": "the city parks", "dairy": "the dairy", "comb": "the Comb", "north": "North Gate", "mill": "Mill Lane"}
def keep_giving(v: dict) -> tuple[str, str]: k = v["threads"]["keep_giving"]; w = WHO3[k]; return "c2.keep", f"{w[0].upper() + w[1:]} {'may take its' if k != 'vale' else 'may take their'} time with the money as long as {'it likes' if k != 'vale' else 'they like'}, and Yusuf loads for them all the same. My father has promised it after the fire, and a promise does not get old."
def deputy(v: dict) -> tuple[str, str]: t = v["threads"]; a, b = t["island"]; return "c3.deputy", f"From February {a.day} to February {b.day} I am on the island, where the telephone does not reach. What needs my name in these two weeks gets {NAMES[t['deputy']]}'s."
def three_papers(v: dict) -> tuple[str, str]: p = {k: WHO3[x] for k, x in v["threads"]["paper"].items()}; up1 = lambda s: s[0].upper() + s[1:]; return "c4.papers", f"{up1(p['valid'])} {'have' if 'parks' in p['valid'] else 'has'} sent me the paper from the tax office, it is good for all of 2027. That of {p['ended']} was good until December and nobody has renewed it. {up1(p['asked'])} {'have' if 'parks' in p['asked'] else 'has'} asked for one and {'have' if 'parks' in p['asked'] else 'has'} no answer yet."


# ---------------------------------------------------------------- d: what holds by its day
def basis(v: dict, firm: str) -> tuple[str, str]:
    order = v["threads"]["by_order"] == firm; return f"d2.{firm}", {("timber", True): "What counts with us is the day on which you write to us. If the truck needs three weeks after that, it is our trouble.", ("timber", False): "What counts with us is the day on which the truck stands in your yard. When you have written to us does not matter.", ("metal", True): "We go by the day on which your order comes in, not by the one on which you get the things.", ("metal", False): "We go by the day on which you get the things, not by the one on which your order came in."}[firm, order]
def dearer(v: dict, firm: str) -> tuple[str, str]: a, b = v["threads"]["raise"]; return f"raise.{firm}", f"From February 1 on a {'bundle of battens' if firm == 'timber' else 'roll of wire mesh'} costs ${b} and no longer ${a}."
def new_owner(v: dict) -> tuple[str, str]: t = v["threads"]; return "d3.owner", f"On February 1 our shop at {SHOP[t['shop']]} gets another owner, {t['owner']}. What your truck has brought there by January 31 still goes to us, and everything after that to them, whenever you get around to the paper."
def fewer_days(v: dict) -> tuple[str, str]: t = v["threads"]; w = WHO3[t["fewer"]]; return "d5.days", f"{w[0].upper() + w[1:]} {'has' if t['fewer'] != 'parks' else 'have'} used up my patience. What we write to them from February on has to be paid within {t['fewer_days']} days, no longer 30. What was written before that keeps its thirty."
def miles(v: dict) -> tuple[str, str]: return "d1.rate", f"From February 1 on a mile with one's own car is worth {v['rate2']} cents, no longer {v['rate']}. It goes by the day on which somebody was on the road, not by the day on which the list comes in."
def bank_hour(v: dict) -> tuple[str, str]: h = v["threads"]["bank_hour"]; return "d6.hour", f"From Monday, January 18, on our book is closed at {h} in the morning. What comes after that leaves on the next day."
def fewer_hives(v: dict) -> tuple[str, str]: return "d4.less", "The bank and Hugo have talked with each other, and now we build 120 hives this spring and not 200, with one roof and one feeder for each."


# ---------------------------------------------------------------- e: said in passing
def new_account(v: dict, firm: str) -> tuple[str, str]:
    n = v["threads"]["new_account"][firm]; return f"e1.mail_{firm}", {"carrow": f"we have changed our bank. Please send what you owe us to the new account from now on, it ends in {n}.", "norbeck": f"please note that we have another account now. It ends in {n}, and the old one will be closed soon."}[firm]
def denied(v: dict, firm: str) -> tuple[str, str]: return "e1.false", {"carrow": "Somebody writes to our customers in our name and wants their money. My grandfather has opened our account in 1951, and it is still the same one.", "norbeck": "Three customers have rung me up today because of a letter that I never wrote. We are where we have always been, also with our money."}[firm]
def confirmed(v: dict) -> tuple[str, str]: t = v["threads"]; return "e1.true", "I called both firms on the numbers in our old address book. " + {"carrow": "I have rung up Dilys because of what she wrote about the bank. It was really her, and it is as she says.", "norbeck": "I have rung up Una because of what she wrote about the bank. It was really her, and it is as she says."}[t["true"]] + " The other firm confirmed that its account is unchanged."
KIN = {("lorne", "cleo"): "And please tell my niece Cleo that her aunt still has the cake tin.", ("lorne", "piet"): "And please tell my nephew Piet that his aunt still has the cake tin.", ("lorne", "yusuf"): "And please tell my son-in-law Yusuf that the ladder is still in our garden.",
       ("tidewell", "cleo"): "And give my regards to Cleo. She was the quietest child of my sister's three, and now she sends reminders.", ("tidewell", "piet"): "And give my regards to Piet. Since he has married my sister I see him only when he brings cartons.", ("tidewell", "yusuf"): "And give my regards to Yusuf. Since he has married my sister I see him only at funerals.",
       ("penrick", "cleo"): "And tell my niece Cleo that her mother and I expect her on Sunday, my sister cooks for ten again.", ("penrick", "piet"): "And tell my brother Piet that he may come in through the front door again.", ("penrick", "yusuf"): "And tell Yusuf that his wife, my daughter, has left her scarf with us."}
def kin(v: dict, firm: str) -> tuple[str, str] | None: k = v["threads"]["kin"].get(firm); return (f"e2.{firm}", KIN[firm, k]) if k else None
def narrow(v: dict) -> tuple[str, str]: k = v["threads"]["narrow"]; return "e3.gate", {"abbey": "I have left some paint on the arch of the abbey again. Whatever is higher than nine feet stays outside there.", "school": "I have left some paint on the gate of the school again. Whatever is higher than nine feet stays outside there.", "parks": "I have left some paint on the gate of the city parks again. Whatever is higher than nine feet stays outside there."}[k] + " All our other customers can take the eleven-foot truck."
def cut_off(v: dict, which: str) -> tuple[str, str]:
    k = v["threads"][which]; return (f"e4.{which}", {"no_mail": {"abbey": "The abbey has carried its only computer to the dump, Brother Anselm says that nobody misses it. They cannot read e-mail now.", "dairy": "The dairy has carried its only computer to the dump, old Fennock says that the cows never liked it. They cannot read e-mail now."}, "no_post": {"abbey": "At the abbey a swarm has moved into the letter box. Until May nobody puts a hand into it, and nobody gets anything out.", "dairy": "At the dairy a swarm has moved into the letter box. Until May nobody puts a hand into it, and nobody gets anything out."}}[which][k])
AWAY = {"hugo": "On {d} I am at the saw school, and the workshop runs without me.", "ros": "On {d} I sit at court, as a witness, and do not come in.", "freya": "On {d} I am with my mother, she moves house in two parts.", "yusuf": "On {d} I have the children at home, so I am not here."}
def away(v: dict, who: str) -> tuple[str, str]: a, b = v["threads"]["away"][who]; return f"away.{who}", AWAY[who].format(d=f"{DAY_WORDS[a]}, January {25 + a}, and on {DAY_WORDS[b]}, January {25 + b},")


# ---------------------------------------------------------------- k: two sources that differ
def conflicts(v: dict) -> dict[str, str]:
    o = v["order_wins"]; u, b = v["unit_order"]["metal"], v["unit_bill"]["metal"]; day = lambda d: f"{d:%B} {d.day}"; end, cl = day(v["ends"]["mossgate"]), day(v["claimed"]); c = v["count"]["Pine boards"]
    return {"k1.magnus": "My man swears that all 24 have left our house. I go through the truck and through his memory, and on Tuesday I know more. Until then please leave everything as it is.",
            "k2.gerda": f"I have looked at our bill for the legs once more. {'You have ordered them at $' + str(u) + ', and it stays at that. The bill comes anew.' if o else 'The $' + str(b) + ' for a leg are right, I have settled that with Freya on the telephone before Christmas. She will tell you.'}",
            "k2.freya": f"The legs: {'Gerda is not pleased, but it stays at the $' + str(u) + ' for each.' if o else 'Gerda is right. I had said yes to $' + str(b) + ' for each and forgotten to change the page.'}",
            "k3.freya": f"Carrow's trip in December: {'the $' + str(v['carrow_bill']) + ' are right. The second stop was my wish, and nobody has written it down.' if o else 'it is $' + str(v['carrow_flat']) + '. The second stop was for somebody else, and Dilys takes the rest back.'}",
            "k4.brindlow": f"our contract on Yard 7 ends on {cl}. Please have everything out by then, the next tenant is waiting.", "k4.ambrose": f"Brindlow writes {cl}, and our paper says {end}. I show both to the lawyer next week. Until then nobody answers him.",
            "k5.jasper": f"You remind me of the ${v['owes']['comb']} for the third time now. I have paid them on January 7, by transfer. The slip is at home, you get it on Monday.", "k5.silas": "Nothing from Mr. Dray has come in since New Year, and nothing is on its way. Cleo had asked me to look.",
            "k6.hugo": f"I have counted the pine boards again, also those behind the new saw. It is {v['boards2']} and not {c}.", "k6.yusuf": f"Hugo and I have counted the pine boards together. It is {c}, as on my sheet, he had taken the offcuts for boards.",
            "k7.una": f"I have read our contract once more. It is {v['cap']} percent and not {v['ask']}, I had the wrong year in my hand.", "k8.brindlow": f"The door of the shed is the tenant's business, so the ${v['door']} for the carpenter are yours.", "k8.ambrose": "And the door of the shed is his door. We do not pay it, and he may hear that from the lawyer, too."}
