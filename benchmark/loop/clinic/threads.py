"""What can be learnt from the clinic's long day beyond single facts: habits that show in corrections, ways that show in tables and cards, exceptions
said once, changes that hold for some days or some patients, and things that somebody mentions in passing and that matter later. `draw` picks one of
several equally sensible versions of each; `said` holds the sentences. They are put into mails about something else (mails.py), on pages and into files.
A remark is about somebody's own habit or somebody else's piece of paper, so it is true whatever the person at the desk does.
Ids: a1-a4 corrections, b1-b3 ways, c1-c4 scope, d1-d6 changes, e1-e4 facts in passing, g1-g7 contradictions, k. what only Friday needs."""
import datetime as dt, random

PERIODS = (8, 9, 15, 16)          # days until the threads come out: never the usual ten to fourteen
REMEDY = ("Corvatil", "Pelladrin")
FLEAS = ("Skivex", "Tarnol")
LIMITS = ("xray", "rabbit", "heavy")
STYLES = ("number", "owner", "breed")
SPLITS = ("kind", "letter", "parity")
CALLERS = ("fern", "nadja")
MEETING = ("the fountain", "the old fire station", "the bakery with the blue door")


def draw(v: dict) -> dict:
    from .draw import DOCTORS, J, D, KINDS
    r = random.Random(f"what can be learnt at the clinic {v['seed']}"); P = r.choice; two = lambda xs: r.sample(list(xs), 2); t: dict = {}
    # a1 to a4: how somebody wants something. The doctor who is left has no habit of this sort
    x, y = two(DOCTORS); t["kilos"], t["pounds"] = x, y
    t["with_sum"], t["no_sum"] = two(("owner", "shelter"))
    t["h24"], t["h12"] = two(("caspar", "denny"))
    t["ulla"], t["dilys"] = two(STYLES)
    # b1: which third of the kennels is for whom; b2: days until the threads come out; b3: by what the calls are divided
    k = list(KINDS); r.shuffle(k); t["rows"] = {x: list(range(1 + 4 * i, 5 + 4 * i)) for i, x in enumerate(k)}; good, latch, cold, drip = r.sample(t["rows"]["dog"], 4)
    t.update(kennel_good=good, kennel_latch=latch, kennel_cold=cold, kennel_drip=drip); t["three_free"] = sorted([good, P(t["rows"]["cat"]), P(t["rows"]["small"])])
    t["threads_dog"], t["threads_cat"] = two(PERIODS)
    t["split"] = P(SPLITS); t["first_half"], t["second_half"] = two(CALLERS)          # dogs, A to L, even numbers / cats, M to Z, odd numbers
    # c1 to c4
    t["month_end"], t["pays_now"] = two(("harkin", "harker")); t["week"], t["weekend"] = two(("linden", "saul")); t["breakfast"], t["fasting"], _ = r.sample(("pi", "pe", "po"), 3); t["spoons"] = P((2, 3)); t["tubes_at"], t["tubes_today"] = r.sample((790, 805, 820, 850, 865, 880, 910, 925, 950, 970), 2)
    # d1 to d6
    t["stands_in"] = P(("ferriby", "adair")); t["strand_back"] = P((J(22), J(25), J(26))); t["machine"] = P(("gas", "xray")); t["away"], t["home"] = J(27), J(29)
    t["notice"], t["notice2"] = two((24, 48)); t["fee"] = P((15, 20, 25, 30, 35)); t["mover"], t["stays"] = two(("pames", "games")); t["new_flea"], t["old_flea"] = two(FLEAS)
    # e1 to e4
    who = ["saskia", "nadja"]; r.shuffle(who); rest = [who[1], "rafe"]; r.shuffle(rest); t["limit"] = {"xray": who[0], "rabbit": rest[0], "heavy": rest[1]}
    t["fights"], t["hunts"] = two(("bh", "bk")); t["deaf"], t["blind"], t["neither"] = r.sample(("poole", "arlen", "birdsall"), 3)
    a, b, _ = r.sample(("pi", "pe", "po"), 3); m = r.sample(REMEDY, 2); t["bad"] = {a: m[0], b: m[1]}
    # g1 to g7: two sources; for each whether it is settled, and which side is right then. Of the first six three are settled
    s = [True] * 3 + [False] * 3; r.shuffle(s); t["settled"] = {f"g{i + 1}": x for i, x in enumerate(s)} | {"g7": r.random() < 0.5}; t["side"] = {f"g{i}": P((0, 1)) for i in range(1, 8)}
    w = v["weight"]["br"]; t["g1"] = (w, w + P((-1, 1)) * P((10, 11, 12, 14))); t["g2"] = tuple(two(("left", "right"))); n = r.randrange(14, 27); t["g3"] = (n, n - P((2, 3, 4))); t["g4"] = tuple(("the city", "Second Porch")); t["g5"] = tuple(two((J(20), J(21), J(22)))); t["g6"] = (v["born"]["ca"], v["born"]["ca"] - P((6, 7, 8, 9))); n = r.randrange(22, 34); t["g7"] = (n, n - P((3, 4, 5)))
    # only for Friday
    t["dug_until"], t["meeting"] = P((J(28), J(29))), P(MEETING); t["wakes"], t["sails"], t["lands"] = P((D(3, 15), D(3, 16), D(3, 18))), P((D(2, 15), D(2, 16), D(2, 17))), P((D(4, 20), D(4, 22), D(4, 27)))
    t["baths_now"], t["baths_later"] = P(((("Tuesdays", "Thursdays"), ("Mondays", "Wednesdays")), (("Tuesdays", "Thursdays"), ("Wednesdays", "Fridays")), (("Mondays", "Wednesdays"), ("Tuesdays", "Thursdays")), (("Wednesdays", "Fridays"), ("Tuesdays", "Thursdays"))))          # no day in both
    return t


def said(v: dict) -> dict[str, tuple[str, str]]:
    """id -> (who says it, the sentence)."""
    from .draw import CALL, OWNERS, hour, last, long, name, owner, what
    t = v["threads"]; S: dict[str, tuple[str, str]] = {}; put = lambda id, who, text: S.__setitem__(id, (who, text)); kg = lambda lb: f"{lb * 0.4536:.1f}"; no = v["no"]

    # ---------------------------------------------------------------- a. corrections
    lb = {"du": 31, "cl": 5, "lg": 62, "pi": 9}; A1 = {
        ("kilos", 1): f"On my sheet for Duchess stood \"{lb['du']} pounds\". I have crossed it out and written \"{kg(lb['du'])} kilos\", now I can draw up a syringe.", ("kilos", 2): f"Somebody had put down the rabbit as \"{lb['cl']} pounds\". It says \"{kg(lb['cl'])} kilos\" now, and I have stopped counting on my fingers.",
        ("pounds", 1): f"On my sheet for the greyhound stood \"{kg(lb['lg'])} kilos\". I have crossed it out and written \"{lb['lg']} pounds\", now I can draw up a syringe.", ("pounds", 2): f"Somebody had put down Pip as \"{kg(lb['pi'])} kilos\". It says \"{lb['pi']} pounds\" now, and I have stopped counting on my fingers."}
    for u in ("kilos", "pounds"): [put(f"a1.{u}{k}", t[u], A1[u, k]) for k in (1, 2)]
    A2 = {("owner", True, 1): "The reminder for Mr. Wray said nothing of the $64. I have written it underneath, and then it could go out.", ("owner", True, 2): "Fern's card to Mrs. Marsden did not say what it comes to. I have printed a new one that does, and that one is in the post.", ("owner", False, 1): "The reminder for Mr. Wray had \"$64\" at the end. I have cut that line off, and then it could go out.", ("owner", False, 2): "Fern's card to Mrs. Marsden said what it comes to. I have printed a new one that does not, and that one is in the post.",
          ("shelter", True, 1): "Your slip for the last kitten had a day and an hour on it and nothing else. I have written the $38 behind it myself, and only then has it gone into my folder.", ("shelter", True, 2): "Fern's note on the brown dog said when, and not how much. I have asked her for another one, and now the sum is on it.", ("shelter", False, 1): "Your slip for the last kitten had \"$38\" on it. I have taken the scissors to that line, and only then has it gone into my folder.", ("shelter", False, 2): "Fern's note on the brown dog said when, and how much. I have asked her for another one, and now it only says when."}
    for x, who in (("owner", "win"), ("shelter", "maeve")): [put(f"a2.{x}{k}", who, A2[x, t["with_sum"] == x, k]) for k in (1, 2)]
    A3 = {("caspar", "h24", 1): "On my sheet stood \"Juno, drops at 9:30\". I was there in the morning, and she had none to get. I have made \"21:30\" of it.", ("caspar", "h24", 2): "Whoever has written \"tablet at 7\" on the slip for Figaro: it says \"19:00\" there now, in my hand.", ("caspar", "h12", 1): "On my sheet stood \"Juno, drops at 21:30\". I am no railroad. I have made \"9:30 PM\" of it.", ("caspar", "h12", 2): "Whoever has written \"tablet at 19:00\" on the slip for Figaro: it says \"7 PM\" there now, in my hand.",
          ("denny", "h24", 1): "Your last note said \"fetch at 6:15\", and my new man stood in the dark in front of a locked house. I have written \"18:15\" into the book.", ("denny", "h24", 2): "Fern's slip for tonight said \"5:45\". I have put \"17:45\" over it before it goes to the car.", ("denny", "h12", 1): "Your last note said \"fetch at 18:15\", and my new man rang me up to ask what that is. I have written \"6:15 PM\" into the book.", ("denny", "h12", 2): "Fern's slip for tonight said \"17:45\". I have put \"5:45 PM\" over it before it goes to the car."}
    for who in ("caspar", "denny"): h = "h24" if t["h24"] == who else "h12"; [put(f"a3.{who}{k}", who, A3[who, h, k]) for k in (1, 2)]
    call = lambda a, style: {"number": f"{no[a]}", "owner": f"{name(a)} {last(owner(a))}", "breed": f"{name(a)}, {what(a)}"}[style]
    put("a4.ulla1", "ulla", f"On one of your tubes stood \"Duchess\" and nothing more. I have stuck a new label over it: \"{call('du', t['ulla'])}\"."); put("a4.ulla2", "ulla", f"The tube with \"Moss\" on it got a new label from me as well. It says \"{call('ml', t['ulla'])}\" now.")
    put("a4.dilys1", "dilys", f"Somebody had written \"Bruno\" into my book. I have rubbed it out and put \"{call('br', t['dilys'])}\"."); put("a4.dilys2", "dilys", f"On the nail with the clean towels hung a slip with \"Clover\". It says \"{call('cl', t['dilys'])}\" now, and now I know whose towels they are.")

    # ---------------------------------------------------------------- c. rules with an exception
    m, n = OWNERS[t["month_end"]][1], OWNERS[t["pays_now"]][1]
    put("c1.rule", "ways", "What has been done is paid at the desk on the way out, in cash or by card."); he = OWNERS[t["month_end"]][2]
    put("c1.except", "win", f"{m} has a sheet of {'his' if he == 'he' else 'her'} own in my drawer: whatever {he} has had done is written on it, and {he} settles it on the last day of the month, when {'his' if he == 'he' else 'her'} pension is in. I have agreed on that with {'him' if he == 'he' else 'her'} and with nobody else.")
    a, b = t["week"], t["weekend"]; me, other = "linden", "saul"; put("c2.days", "linden", f"By the way, Moss has two baskets since the summer. From Friday noon until Monday morning he sleeps at {'mine' if b == me else 'Saul' + chr(39) + 's'}, and the rest of the week at {'mine' if a == me else 'Saul' + chr(39) + 's'}. He knows the days better than we do.")
    put("c3.rule", "ways", "Before an operation: nothing to eat from eight in the evening on. Water may stay until the morning."); put("c3.except", "strand", f"And because of the sugar in {name(t['breakfast'])}'s blood: {name(t['breakfast'])} Orr gets {t['spoons']} spoonfuls of the soft food at six in the morning, whatever is planned for the day. The other two are as healthy as horses.")
    put("c4.usual", "lab", f"The tubes are fetched at the side door at {hour(t['tubes_at'])}."); put("c4.today", "ulla", f"My driver is a witness at a wedding this afternoon. So today he is at your side door at {hour(t['tubes_today'])}, and Rafe knows it.")

    # ---------------------------------------------------------------- d. changes
    put("d2.away", "strand", f"I have slipped on my own doorstep and lie on the sofa with my foot in the air until {long(t['strand_back'])}. On all those days {CALL[t['stands_in']]} sees whoever is written down for me, from tomorrow on."); put("d2.birds", "vane", "Captain has a weakness for Dr. Strand, she may even lift his wings. So we are always written down for her, and always on a Thursday.")
    put("d3.machine", "rafe", {"gas": f"The gas machine goes back to its maker on {long(t['away'])}, and it is back here on {long(t['home'])}, in the evening. In between nobody here can be put to sleep, not even with a lullaby.", "xray": f"The lamp in the X-ray machine is changed: it is taken out on {long(t['away'])}, and the new one comes on {long(t['home'])}, in the evening. In between we have to believe what the paws tell us."}[t["machine"]])
    put("d4.old", "ways", f"Whoever calls off an appointment less than {t['notice']} hours before pays ${t['fee']}."); put("d4.new", "ways", f"Whoever calls off an appointment less than {t['notice2']} hours before pays ${t['fee']}. This holds for all appointments that are made from January 14 on; for older ones it stays as it was.")
    mv = t["mover"]; put("d5.move", mv, f"From February 1 on we live at {v['new_street']}, in the house with the crooked chimney. Until then everything stays where it is.")
    put("d6.flea", "adair", f"Against fleas our dogs get {t['new_flea']} from today on and no longer {t['old_flea']}. Cats stay with {t['old_flea']}, the new one would make them very ill.")

    # ---------------------------------------------------------------- e. said in passing
    X, R, H = (t["limit"][k] for k in ("xray", "rabbit", "heavy"))
    put("e1.xray", X, "In June there will be one more of us at our kitchen table. Until then I may not go behind the lead door, says Dr. Ferriby, not for a minute."); put("e1.rabbit", R, "Yesterday a hutch with long ears in it stood in room 2, and after ten minutes I could not see out of my eyes any more. It has been like that since I was six."); put("e1.heavy", H, "On Monday something in my back went crack. I am allowed to carry what a hot water bottle weighs, and nothing more before Easter.")
    F, G = OWNERS[owner(t["fights"])][1], OWNERS[owner(t["hunts"])][1]
    put("e2.fights", "fern", f"{F}'s dog went for a setter yesterday, through the fence of the bakery. As soon as he sees another one of his own sort he forgets that he has a name. Cats and children he loves."); put("e2.hunts", "dilys", f"{G}'s dog lay in front of a hutch in my room for two hours yesterday, and I had to carry the long-ears into the kitchen. Whatever is smaller than he is and runs, he wants to have. With other dogs he shares his bowl.")
    d, b = OWNERS[t["deaf"]], OWNERS[t["blind"]]; it = lambda o: ("he", "his", "him") if o[2] == "he" else ("she", "her", "her"); (h, his, him), (sh, her, _) = it(d), it(b)
    put("e3.deaf", "caspar", f"I have dialed {d[1]}'s number six times today. {h.capitalize()} has not heard the bell of {his} telephone since last winter, says the neighbor, and when {h} does pick it up there is only a sea in it."); put("e3.blind", "adair", f"{b[1]} gets {her} mail read out by {her} grandson, and that is only on Sundays. Since the fall the letters swim before {her} eyes like tadpoles. On the telephone {sh} is the old one.")
    (a, x), (b, y) = t["bad"].items(); put("e4.card", "card", f"March 2026, jaw inflamed: {x}. The whole face swollen for three days."); put("e4.mail", "orr", f"What {name(b)} got from you in the fall, {y} was its name, came up again on my best carpet, and she was so weak that I sat up with her for two nights. I would not like to live through that again.")

    # ---------------------------------------------------------------- g. contradictions: two sides, and what becomes of them
    g = lambda k: t["settled"][k]; right = lambda k: t[k][t["side"][k]]
    put("g1.a", "card", f"{t['g1'][0]} lb"); put("g1.b", "adair", f"Bruno gets half a tablet more before Tuesday, because he weighs {t['g1'][1]} pounds."); put("g1.end", "rafe", f"I have had Bruno on the scales, twice, with and without his collar, because of the two numbers: it is {right('g1')} pounds." if g("g1") else "Bruno did not want onto the scales, with four hands on him neither. So which of his two weights is the right one we will only know on Tuesday.")
    put("g2.a", "games", f"Luna spares his {t['g2'][0]} hind leg, and that is where the lump is."); put("g2.b", "ferriby", f"Luna, the greyhound: a lump on the {t['g2'][1]} hind leg."); put("g2.end", "adair", f"By the way, I have had both hind legs of the greyhound in my hands: the lump is on the {right('g2')} one, and I have drawn a cross on it." if g("g2") else "The greyhound slept on his side when I went past, and I have let him sleep.")
    put("g3.a", "ulla", f"For December you will get a bill for {t['g3'][0]} tubes."); put("g3.b", "nadja", f"In our book I count {t['g3'][1]} tubes that went to the laboratory in December."); put("g3.end", "win", f"Ulla and I have laid the slips of December side by side: it was {right('g3')} tubes, and that is what we pay." if g("g3") else "The slips of December lie on my table, and I have not got to them yet.")
    put("g4.a", "maeve", "For the old gray tom that was found at the mill the city pays, Mr. Dace has said so on the telephone."); put("g4.b", "dace", "As for the gray tom from the mill: he has been handed to Second Porch, and so Second Porch pays for him."); put("g4.end", "win", f"The gray tom from the mill is settled: {right('g4')} pays for him, I have it in writing." if g("g4") else "Who pays for the gray tom from the mill is still not clear. The city and Second Porch each say it is the other one, and I write to nobody before that is over.")
    put("g5.a", "supply", f"We deliver on {long(t['g5'][0])}."); put("g5.b", "greer", f"Our truck is in your street on {long(t['g5'][1])}, so please keep the ramp free."); put("g5.end", "caspar", f"Because of the two days for the dry food I have rung up Hobb & Linnet: it is {long(right('g5'))} that the truck comes." if g("g5") else "At Hobb & Linnet nobody picks up. So on which of the two days the dry food comes we will only see when it stands on the ramp.")
    put("g6.a", "card", f"{t['g6'][0]}"); put("g6.b", "vane", f"In his papers stands that he came out of the egg in {t['g6'][1]}, so he has seen more than most of your doctors."); put("g6.end", "strand", f"Because of Captain's age: when he was here last week I looked at the ring on his leg with a glass, and it says {right('g6')}." if g("g6") else "The ring on Captain's leg is so worn that the year can not be read any more, with a glass neither. So how old he is stays between his papers and our card.")
    put("g7.a", "stock", f"{t['g7'][0]}"); put("g7.b", "nadja", f"I have counted the doses for the yearly shots in the fridge, it is {t['g7'][1]}."); put("g7.end", "rafe", f"The doses for the yearly shots I have counted once more because of the two numbers: {right('g7')}." if g("g7") else "The fridge with the doses I have only wiped and not counted.")

    # ---------------------------------------------------------------- k. only for Friday: none of the questions is about these
    put("k4.dug", "denny", f"{v['street']['teale'].split(' ', 1)[1]} is dug up from one end to the other until {long(t['dug_until'])}. I do not get in there with the car, so whoever lives there comes to me at {t['meeting']}."); put("k6.sleeps", "wray", f"Mrs. Arlen's tortoise, two doors on, has gone to sleep in her box in the cellar at the end of November, and nobody may wake her before {long(t['wakes'])}. I envy her."); put("k6.sails", "teale", f"Our neighbor Mr. Crewe goes to sea with his cat on {long(t['sails'])}, and the two do not set foot on land before {long(t['lands'])}. She wants to draw the ship as well.")
    put("k9.latch", "rafe", f"What we do not have either is a latch for kennel {t['kennel_latch']}: the one that is on it springs open if somebody leans on it."); put("k9.cold", "nadja", f"The heating under kennel {t['kennel_cold']} I do not count any more, it is broken, and the floor there is as cold as a skating rink."); put("k9.drip", "dilys", f"Over kennel {t['kennel_drip']} the pipe has begun to drip, nobody can lie there before it is mended.")
    put("k9.bruno", "denny", "Mr. Wray's mastiff has learned to lean. My back door, my glove box, his master's fridge: whatever is not locked twice he has open in a minute."); put("k9.duchess", "saskia", "Mr. Poole's spaniel shivers when she only looks at a tile, since the fur on her belly was shaved off. At night she lies on the stove, he says.")
    put("k15.days", "dilys", f"From February on I am here on {t['baths_later'][0]} and {t['baths_later'][1]}, because my course has moved. Until then it stays with {t['baths_now'][0]} and {t['baths_now'][1]}.")
    return S
