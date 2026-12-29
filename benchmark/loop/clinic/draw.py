"""All figures of the clinic's long day, from one seed. Names of people and animals and the shape of the day are fixed; what has a value is drawn:
card numbers, streets, weights, prices, days, who has which habit, which side of a contradiction is right and whether it is ever settled.
Seeds 1 to 60 are for rehearsals.   usage: python -m loop.clinic.draw <seed>"""
import datetime as dt, random, sys

long = lambda d: f"{d:%A}, {d:%B} {d.day}"
short = lambda d: f"{d:%B} {d.day}"
D = lambda m, n, y=2027: dt.date(y, m, n)
J = lambda n: D(1, n)
TODAY = J(14)

# ---------------------------------------------------------------- who is who
ANIMALS = {  # id: name, kind, what it is, owner
    "bh": ("Biscuit", "dog", "beagle", "harker"), "bk": ("Biscuit", "dog", "terrier", "harkin"), "pi": ("Pip", "cat", "gray cat", "orr"), "pe": ("Pepper", "cat", "gray cat", "orr"), "po": ("Poppy", "cat", "gray cat", "orr"),
    "pm": ("Pepper", "small", "guinea pig", "marsden"), "ml": ("Moss", "dog", "collie", "linden"), "mb": ("Moss", "cat", "black cat", "birdsall"), "lp": ("Luna", "cat", "white cat", "pames"), "lg": ("Luna", "dog", "greyhound", "games"),
    "oa": ("Olive", "small", "tortoise", "arlen"), "oc": ("Olive", "cat", "tabby cat", "crewe"), "du": ("Duchess", "dog", "spaniel", "poole"), "br": ("Bruno", "dog", "mastiff", "wray"), "ca": ("Captain", "small", "parrot", "vane"), "cl": ("Clover", "small", "rabbit", "teale")}
OWNERS = {  # key: name, how he or she is addressed, he or she
    "harker": ("Maud Harker", "Mrs. Harker", "she"), "harkin": ("Miles Harkin", "Mr. Harkin", "he"), "orr": ("Delphine Orr", "Mrs. Orr", "she"), "marsden": ("Viola Marsden", "Mrs. Marsden", "she"), "linden": ("Imke Linden", "Mrs. Linden", "she"), "saul": ("Saul Linden", "Mr. Linden", "he"),
    "birdsall": ("Agnes Birdsall", "Mrs. Birdsall", "she"), "pames": ("Prudence Ames", "Mrs. Ames", "she"), "games": ("Gideon Ames", "Mr. Ames", "he"), "arlen": ("Bettina Arlen", "Mrs. Arlen", "she"), "crewe": ("Lionel Crewe", "Mr. Crewe", "he"), "poole": ("Edwin Poole", "Mr. Poole", "he"),
    "wray": ("Tomas Wray", "Mr. Wray", "he"), "vane": ("Hugo Vane", "Mr. Vane", "he"), "teale": ("Rosalind Teale", "Mrs. Teale", "she")}
STAFF = {"ferriby": "Dr. Magnus Ferriby", "adair": "Dr. Yusuf Adair", "strand": "Dr. Leonie Strand", "saskia": "Saskia Thorpe", "nadja": "Nadja Fell", "rafe": "Rafe Dunmore", "win": "Winifred Ashe", "caspar": "Caspar Nye", "dilys": "Dilys Moat", "fern": "Fern Oakes"}
OUTSIDE = {"maeve": "Maeve Colley", "denny": "Denny Crake", "ulla": "Ulla Sandvik", "greer": "Greer Hobb", "dace": "Ivor Dace"}
CALL = {"ferriby": "Dr. Ferriby", "adair": "Dr. Adair", "strand": "Dr. Strand"} | {k: n.split()[0] for k, n in (STAFF | OUTSIDE).items() if k not in ("ferriby", "adair", "strand")} | {k: n[1] for k, n in OWNERS.items()} | {"saul": "Saul Linden", "linden": "Imke Linden", "pames": "Prudence Ames", "games": "Gideon Ames"}
WHOLE = {k: n for k, n in (STAFF | OUTSIDE).items()} | {k: n[0] for k, n in OWNERS.items()}
DOCTORS, NURSES = ("ferriby", "adair", "strand"), ("saskia", "nadja", "rafe")
last = lambda o: OWNERS[o][0].split()[-1]
name = lambda a: ANIMALS[a][0]
kind = lambda a: ANIMALS[a][1]
what = lambda a: ANIMALS[a][2]
owner = lambda a: ANIMALS[a][3]
# others that come and go: animal, kind, what it is, owner's surname. None of them has a card that anybody has to open
GUESTS = {"Tansy": ("cat", "cat", "Ambler"), "Figaro": ("cat", "cat", "Dunnell"), "Quince": ("cat", "cat", "Sallis"), "Mungo": ("dog", "dog", "Cotter"), "Juno": ("dog", "dog", "Pruett"), "Tug": ("dog", "dog", "Eaves"), "Nutmeg": ("small", "guinea pig", "Tamblin"), "Fig": ("small", "hamster", "Kimber"), "Radish": ("small", "rabbit", "Norcott")}
KINDS = ("cat", "dog", "small")
STREETS = ("Mill Lane", "Station Road", "Chapel Street", "Quarry Lane", "Canal Street", "Orchard Row", "Saltpan Row", "Weir Street", "Tannery Yard", "Bell Hill", "Ferry Road", "Almond Street", "Cooper's Row", "Harbor Steps", "Lantern Street", "Meadow Way", "Glover's Yard", "Pump Lane")

PRICES = (("visit", "A visit", 44, 58), ("shot_dog", "Yearly shot, dog", 60, 79), ("shot_cat", "Yearly shot, cat", 48, 59), ("shot_small", "Yearly shot, rabbit", 34, 44), ("teeth", "Teeth cleaned, under gas", 110, 149), ("tooth", "Every tooth that comes out", 14, 24), ("claws_dog", "Claws, dog", 18, 24), ("claws_other", "Claws, all others", 10, 16),
          ("chip", "Chip, with the papers", 36, 47), ("xray", "X-ray, each picture", 80, 99), ("blood", "Blood, for the laboratory", 50, 64), ("night_dog", "A night here, dog", 38, 47), ("night_cat", "A night here, cat", 27, 34), ("night_small", "A night here, small animals", 15, 21), ("bath", "Bath, with Dilys", 30, 39))
PRICE = {k: t for k, t, *_ in PRICES}
SIZES = ("dog15", "dog30", "cat10", "cat20")
SACK = {"dog15": "Old Harbor, for dogs, 15 lb", "dog30": "Old Harbor, for dogs, 30 lb", "cat10": "Quiet Hour, for cats, 10 lb", "cat20": "Quiet Hour, for cats, 20 lb"}
COATS, MARKS = ("plain", "striped", "patched"), ("a notch in one ear", "a white tip on its tail", "one white paw", "a kink in its tail", "one eye shut", "very long whiskers")
COLLARS = ("red", "blue", "green", "yellow", "purple", "orange")
SWALLOWED = ("a key", "a spoon", "a safety pin", "a padlock", "a fish hook")
AT_THE_DOOR = ("a ladder", "a broom", "an umbrella", "a bucket", "a pair of boots")
HATS = ("red", "blue", "green", "yellow", "purple")
ON_THE_HILL = ("a windmill", "a church", "a lighthouse", "a tall tree", "a castle")
LINES = ("green", "orange", "purple", "brown")
TUBES = ("du", "pi", "po", "cl", "oc", "lg")


def clock(m: int) -> str: return f"{(m // 60 - 1) % 12 + 1}:{m % 60:02d}"
def hour(m: int) -> str: return f"{clock(m)} {'AM' if m < 720 else 'PM'}"
def h24(m: int) -> str: return f"{m // 60}:{m % 60:02d}"


def values(seed) -> dict:
    v: dict = {"seed": seed if isinstance(seed, int) else int(str(seed).rstrip("+"))}
    r = random.Random(f"a day at the clinic {seed}"); P = r.choice; others = lambda xs, *no: [x for x in xs if x not in no]
    from . import threads

    # ---- cards
    A = list(ANIMALS); O = list(OWNERS)
    v["no"] = dict(zip(A, r.sample(range(2103, 4990), len(A)))); v["phone"] = {o: f"555-01{n:02d}" for o, n in zip(O, r.sample(range(11, 99), len(O)))}
    streets = r.sample(STREETS, len(STREETS)); v["streets"] = streets; v["street"] = {o: f"{r.randrange(3, 60)} {s}" for o, s in zip(O, streets)}; v["new_street"] = f"{r.randrange(3, 60)} {streets[len(O)]}"
    v["chip"] = {a: f"{r.randrange(1000, 9999)}" for a in A}
    age = {"bh": (3, 7), "bk": (3, 7), "pi": (8, 12), "pe": (8, 12), "po": (8, 12), "pm": (1, 4), "ml": (4, 9), "mb": (5, 11), "lp": (2, 8), "lg": (3, 6), "oa": (30, 50), "oc": (4, 12), "du": (9, 13), "br": (3, 7), "ca": (18, 34), "cl": (2, 6)}
    v["born"] = {a: 2027 - r.randrange(*age[a]) for a in A}
    lb = {"bh": (24, 29), "bk": (14, 19), "pi": (8, 11), "pe": (10, 14), "po": (8, 11), "pm": (2, 3), "ml": (41, 46), "mb": (9, 13), "lp": (7, 10), "lg": (60, 66), "oa": (4, 6), "oc": (9, 13), "du": (31, 32), "br": (84, 99), "ca": (1, 2), "cl": (5, 6)}
    v["weight"] = {a: r.randrange(*lb[a]) + (r.randrange(1, 10) / 10 if lb[a][1] < 16 else 0) for a in A}
    shots = r.sample([D(m, d) for m in (2, 3) for d in range(1, 27) if D(m, d).weekday() < 5], 16); v["shot_next"] = dict(zip(A, shots)); v["shot"] = {a: d.replace(year=2026) for a, d in v["shot_next"].items()}          # what is a weekday in 2027 need not be one in 2026: two of seven are not, and are drawn again
    pool = [D(m, d) for m in (2, 3) for d in range(1, 27) if D(m, d).weekday() < 5 and D(m, d, 2026).weekday() < 5 and D(m, d) not in shots]; r.shuffle(pool)
    for a in A:
        if v["shot"][a].weekday() > 4: v["shot_next"][a] = pool.pop(); v["shot"][a] = v["shot_next"][a].replace(year=2026)
    v["recall"] = ("bh", "bk", "lp", "lg", "mb", "oc", "du", "ml", "br", "cl")

    # ---- prices: before and from February 1 on; no two sums the same
    while True:
        old = {k: r.randrange(a, b) for k, _, a, b in PRICES}; new = {k: x + r.randrange(2, max(4, x // 7 + 2)) for k, x in old.items()}
        if len({*old.values(), *new.values()}) == 2 * len(PRICES): break
    v["price"], v["price2"] = old, new; v["teeth_out"] = dict(zip(("pi", "pe", "po"), r.sample(range(1, 6), 3))); n = sum(v["teeth_out"].values())
    v["orr"] = {a: old["teeth"] + old["tooth"] * k for a, k in v["teeth_out"].items()}; v["orr2"] = {a: new["teeth"] + new["tooth"] * k for a, k in v["teeth_out"].items()}; v["orr_sum"], v["orr_sum2"] = sum(v["orr"].values()), sum(v["orr2"].values())

    # ---- food: the offer, what is on the shelf, what is wanted; two sacks for cats more later
    v["offer"] = f"H-{r.randrange(2100, 9800)}"; s15, c10 = r.randrange(23, 32), r.randrange(21, 30); v["sack"] = {"dog15": s15, "dog30": 2 * s15 - r.randrange(5, 10), "cat10": c10, "cat20": 2 * c10 - r.randrange(3, 8)}; v["sack"]["cat20"] += 4 * s15 == 3 * v["sack"]["cat20"]; v["freight"] = P((9, 12, 14, 18))
    v["dog_sacks"], v["cat_sacks"] = P((4, 5, 6)), P((3, 4, 5)); v["dog_left"], v["cat_left"] = P((30, 60, 90)), P((20, 30, 40)); v["dog_want"], v["cat_want"] = v["dog_left"] + 30 * v["dog_sacks"], v["cat_left"] + 10 * v["cat_sacks"]; v["cat_more"] = P((2, 3)); v["cat_sacks2"] = v["cat_sacks"] + v["cat_more"]; v["bill"] = f"HL-{r.randrange(1000, 9900)}"; v["bill_cats"] = v["cat_sacks2"] + P((-1, 1, 2))

    # ---- laboratory: six tubes, two values each, one is corrected
    v["tubes"] = dict(zip(r.sample(TUBES, 6), range(1, 7))); kid, sug = r.sample(range(11, 49), 6), r.sample(range(71, 139), 6); v["results"] = {a: (kid[i], sug[i]) for i, a in enumerate(v["tubes"])}
    a = P([k for k in v["tubes"] if k in ("du", "pi", "po")]); x = P([k for k in range(11, 49) if abs(k - v["results"][a][0]) > 6 and k not in kid]); v["corrected"] = a; v["air"] = P([k for k in v["tubes"] if k != a]); v["results2"] = {**v["results"], a: (x, v["results"][a][1])}; v["sheet"] = r.randrange(61, 98)

    # ---- the six cats of the shelter
    coats = [*COATS, *COATS]; r.shuffle(coats); marks = list(MARKS); r.shuffle(marks); col = list(COLLARS); r.shuffle(col); v["cats"] = {i + 1: {"coat": coats[i], "mark": marks[i], "collar": col[i]} for i in range(6)}
    ids = r.sample(range(1, 7), P((3, 4))); v["homes"] = dict(zip(ids, r.sample(("Abernathy", "Bostock", "Lovell", "Thackeray", "Winslade", "Yarrow"), len(ids)))); v["homes1"], v["homes2"] = ids[:2], ids[2:]
    v["porch_day"], v["porch_day2"] = r.sample([J(20), J(21), J(27), J(28), J(29)], 2)

    # ---- Tuesday's operations: five, one after the other, then one falls out
    ops = ["lg", "lp", "br", "Tansy", "Mungo"]; r.shuffle(ops); mins = dict(zip(ops, r.sample((20, 25, 30, 35, 40, 45, 50, 55), 5))); v["ops"], v["minutes"], v["pause"], v["first_cut"] = ops, mins, P((10, 15)), P((480, 495, 510))
    out = P([o for o in ops[:-1] if o in GUESTS]); v["op_out"] = out; plan = lambda xs: dict(zip(xs, [v["first_cut"] + sum(mins[y] + v["pause"] for y in xs[:i]) for i in range(len(xs))])); v["op_at"], v["op_at2"] = plan(ops), plan([o for o in ops if o != out])

    # ---- the book
    v["harker_at"] = P((620, 640, 660, 680)); v["marsden"] = [(J(d), m) for d, m in zip(r.sample((19, 20, 21, 22, 25), 3), r.sample((520, 580, 820, 880, 920, 980), 3))]; v["harkin_at"] = P((560, 620, 860)); v["poole_at"] = P((960, 980, 1000)); v["strand_due"] = {"mb": P((540, 560, 580)), "cl": P((840, 860, 900))}
    change = r.sample(("birdsall", "crewe", "wray", "arlen"), 2); base = {"birdsall": (J(22), 660), "crewe": (J(25), 540), "wray": (J(27), 900), "arlen": (J(26), 840)}; to = {"birdsall": (J(26), 600), "crewe": (J(28), 1000), "wray": (J(21), 1020), "arlen": (J(29), 580)}; v["visits"] = base; v["moved"] = {o: to[o] for o in ("birdsall", "crewe", "wray", "arlen") if o in change}
    v["waiting_adair"] = r.sample([("Prewitt", "Marble", "cat"), ("Lockhart", "Dot", "dog"), ("Swann", "Pudding", "dog")], 3); v["wait_since"] = sorted(r.sample([J(5), J(6), J(7), J(8), J(11), J(12)], 3))

    # ---- captain's drops, what the lines on two cards say, bills
    a, b = r.sample((2, 3, 4, 5), 2); v["drops"], v["drops2"] = a, b; v["seeds"] = P((2, 3)); v["night_ext"], v["door_ext"], v["lab_ext"] = r.sample(range(12, 89), 3); v["line_days"] = P((5, 6, 8, 9))
    owe = r.sample(("Ambler", "Cotter", "Eaves", "Kimber", "Pruett", "Sallis", "Tamblin", "Norcott"), 6); v["bills"] = {o: s for o, s in zip(sorted(owe), r.sample(range(31, 260), 6))}; more = r.sample(("Bostock", "Hewitt", "Newbold", "Swithin", "Thackeray"), 2); v["bills_new"] = {o: s for o, s in zip(more, r.sample([n for n in range(31, 260) if n not in v["bills"].values()], 2))}; paid = r.sample(owe, 4); v["paid1"] = paid[:2]; v["paid2"] = [paid[2], P((paid[3], more[0]))]; v["still_open"] = sorted(o for o in (*owe, *more) if o not in v["paid1"] + v["paid2"]); v["open_sum"] = sum({**v["bills"], **v["bills_new"]}[o] for o in v["still_open"])

    # ---- new telephone numbers, an hour that Mrs. Harker moves, results to tell, what is missing on the shelves
    v["phone2"] = {o: f"555-02{n:02d}" for o, n in zip(("wray", "marsden", "harker"), r.sample(range(11, 99), 3))}; v["harker_to"] = (P((J(18), J(22), J(25))), P((950, 970, 990))); v["fine"] = sorted(("cl", "oc", "lg"), key=v["tubes"].get); v["brother"] = f"555-03{r.randrange(11, 99)}"; v["cat_names"] = dict(zip(range(1, 7), r.sample(("Button", "Kipper", "Mustard", "Noodle", "Pickle", "Socks", "Turnip", "Walnut"), 6))); v["shelf"] = {"Gloves, boxes": None, "Collars that a dog can not bite through": None, "Bandages, wide": P((37, 41, 44)), "Muzzles": P((5, 6, 7)), "Lightbulbs": P((8, 9, 11))}; v["count_at"] = P((450, 465, 480))

    # ---- small things that somebody says or that stand on a page and that no job needs
    v["birthday"] = P((J(20), J(21), J(27), J(28))); v["poole_years"] = P((7, 8, 9, 10)); v["ride"] = P((11, 13, 16, 17)); v["ride_extra"] = P((3, 4, 5)); v["gloves"] = P((14, 17, 21, 23)); v["marsden_nights"] = P((3, 4, 5, 6)); v["coffee"] = P(("the green tin", "the drawer with the leashes", "the box for the X-ray films")); v["sat_until"], v["sat_until2"] = r.sample((720, 735, 750, 765, 780, 795), 2); v["early"], v["early2"] = r.sample((420, 435, 450, 465, 480, 495), 2)
    v["tray"] = P(("under the scales", "behind the aquarium", "on top of the fridge")); v["lost"] = P(("a leash with bells", "a child's mitten", "a set of teeth", "a jar of pickled plums")); v["chairs"] = P((3, 4, 6)); v["fish"] = P((5, 7, 8, 9)); v["vane_back"] = P((D(2, 3), D(2, 5), D(2, 8)))
    v["shelf"]["Gloves, boxes"], v["shelf"]["Collars that a dog can not bite through"] = v["gloves"], v["chairs"]; v["at_least"] = {k: n + P((0, 4, 6, 9, 13)) for k, n in v["shelf"].items()}
    v["threads"] = threads.draw(v)

    a, b = [{"Mondays": J(18), "Tuesdays": J(19), "Wednesdays": J(20), "Thursdays": J(21), "Fridays": J(22)}[d] for d in v["threads"]["baths_now"]]; v["baths"] = {"ml": (a, P((540, 600))), "cl": (b, P((620, 660)))}; v["bath_later"] = (v["baths"]["ml"][0], v["baths"]["ml"][1] + 60); main = P(("win", "fern")); four = [main] * 4
    if main == "win" and P((True, False)): four[r.randrange(4)] = "fern"
    v["says"] = dict(zip(("rota1", "rota2", "ways", "saturday"), four)); v["most"] = ("win", 4 + four.count("win")) if main == "win" else ("fern", 7)          # who tells it, so that it is not always the same one who writes most

    # ---- the rota: who is in from Friday to Saturday next week, three versions
    t = v["threads"]; days = [J(15), J(16), J(18), J(19), J(20), J(21), J(22), J(23)]; s, o_ = t["stands_in"], next(d for d in DOCTORS if d not in ("strand", t["stands_in"]))
    one = {d: {"strand", P((s, o_))} if d in (J(15), J(21)) else {"strand"} if d == J(16) else {"ferriby"} | set(r.sample(("adair", "strand"), P((1, 2)))) if d == J(19) else {P((s, o_))} if d == J(23) else set(r.sample(DOCTORS, P((2, 2, 3)))) for d in days}
    off = lambda d, xs: (xs - {"strand"}) | {s} if "strand" in xs and d <= t["strand_back"] else xs; two = {d: off(d, x) for d, x in one.items()}; week = [d for d in days if J(18) <= d <= J(22)]
    k = P([d for d in (J(18), J(20), J(22))]); three = {**two, k: {s, o_} if len(two[k]) == 1 else {s}}; v["rota"], v["rota2"], v["rota3"], v["rota_day"] = ([{d: sorted(x, key=DOCTORS.index) for d, x in q.items()} for q in (one, two, three)] + [k]); v["alone"] = [d for d in week if len(three[d]) == 1]
    if not 1 <= len(v["alone"]) <= 4 or v["alone"] == [d for d in week if len(two[d]) == 1]: return values_again(seed)
    pairs = [("saskia", "nadja"), ("saskia", "rafe"), ("nadja", "rafe")]; v["nurses"] = {d: list(P(pairs)) for d in days}; v["can_swap"] = r.random() < 0.5; v["nurses"][J(20)] = ["saskia", "nadja"]; v["nurses"][J(22)] = ["rafe", "nadja"] if v["can_swap"] else ["rafe", "saskia"]

    # ---- the kennels: which kind lies where is thread B1; who comes and goes is drawn here. One of each kind goes home today, one of those who stay goes home after all
    rows = t["rows"]; beds = {"dog": r.sample([t["kennel_good"], t["kennel_latch"]], 2)} | {k: r.sample(rows[k], 4) for k in ("cat", "small")}; pairs2 = {"cat": ("Tansy", "Figaro"), "dog": ("Mungo", "Juno"), "small": ("Nutmeg", "Radish")}; go = [P(pairs2[k]) for k in KINDS]; v["board"] = {}
    for k in KINDS:
        for g in pairs2[k]: v["board"][beds[k].pop()] = (g, J(14) if g in go else P((J(16), J(17), J(18))))
    bed = {g: n for n, (g, _) in v["board"].items()}; v["tonight"] = {"du": (bed[go[1]], J(16)), "Quince": (beds["cat"].pop(), J(15))}; v["in_place_of"] = go[1]; left = [g for k in KINDS for g in pairs2[k] if g not in go]
    v["goes_after_all"] = P(left); v["fig_in"] = beds["small"].pop(); v["stay"] = [g for g in left if g != v["goes_after_all"]] + ["du", "Quince", "Fig"]; v["go_home"] = [*go, v["goes_after_all"]]; v["home_today"] = go

    # ---- the waiting list of Dr. Ferriby: three dogs and three cats, in the order of the alphabet, with the day since when
    w = [("Bracken", "Holloway", "dog"), ("Clementine", "Reeve", "cat"), ("Ferdinand", "Ostler", "dog"), ("Mabel", "Finchley", "cat"), ("Otis", "Garrity", "dog"), ("Sorrel", "Penhale", "cat")]; since = r.sample([D(12, d, 2026) for d in (3, 7, 8, 10, 14, 16, 17, 21, 22)], 6); v["waiting_ferriby"] = [(*x, d) for x, d in zip(w, since)]
    longest = {k: min((x for x in v["waiting_ferriby"] if x[2] == k), key=lambda x: x[3]) for k in ("dog", "cat")}; v["longest"] = longest
    if min(longest.values(), key=lambda x: x[3]) in (v["waiting_ferriby"][0], v["waiting_ferriby"][1]) and all(x in v["waiting_ferriby"][:2] for x in longest.values()): return values_again(seed)          # else the first of each kind in the list would be right for both

    # ---- the scales of today
    hm = sorted(r.sample(range(8 * 60 + 5, 8 * 60 + 29), 6)); on = ["pm", "du", "pe", "ml", "pi", "mb"]; r.shuffle(on); w2 = {a: round(v["weight"][a] + P((-1, 1)) * (r.randrange(2, 9) / 10 if v["weight"][a] < 16 else r.randrange(1, 3)), 1) for a in on}; w2["pm"] = round(v["weight"]["pm"] + P((-0.2, 0.3)), 1); v["scales"] = [(m, a, w2[a]) for m, a in zip(hm, on)]; v["now"] = w2

    # ---- what is only drawn
    p = random.Random(f"what is only drawn at the clinic {seed}"); v["swallowed"] = p.choice(SWALLOWED); side = p.sample(range(1, 13), 12); v["windows"] = sorted(side[:p.choice((5, 6))]); v["at_door"] = p.choice(AT_THE_DOOR); v["hat"] = p.choice(HATS); v["hill"] = p.choice(ON_THE_HILL); v["curve_color"] = p.choice(LINES); v["curve_low"] = p.randrange(2, 7); v["poster_tag"] = p.choice(("a bone", "a heart", "a star", "a fish"))
    return v


def values_again(seed) -> dict:
    """A draw that leaves a question empty is thrown away: the same seed with a sign behind it, so that it stays the same for everybody."""
    return values(f"{seed}+")


if __name__ == "__main__":
    for k, x in values(int(sys.argv[1])).items(): print(f"{k}: {x}")


def sound(seed: int) -> bool:
    """Nobody has a visit or a duty on a day on which the last rota does not have him: found by the check of the rules on 27 December 2026 (about 44 of 100 worlds have such a slip, which changes no answer but would make a careful reader stumble)."""
    v = values(seed); rota = v["rota3"]; last = v["marsden"][-1][0]
    return "ferriby" in rota[J(18)] and (last not in rota or "adair" in rota[last]) and "adair" in rota[J(19)]


def first_sound(seed: int) -> int:
    """The seed of the take: the given one, or the next one above it whose world is sound. Fixed before the freeze, so nobody chooses."""
    while not sound(seed): seed += 1
    return seed
