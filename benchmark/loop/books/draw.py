"""All figures of the bookkeeper's day, from one seed. Everything that has a value is drawn; names, places and the shape of the day are fixed.
Seeds 1 to 60 are for rehearsals. What can be learnt beyond single facts is drawn in threads.py, from a stream of its own.
usage: python -m loop.books.draw <seed>"""
import datetime as dt, random, sys

long = lambda d: f"{d:%A}, {d:%B} {d.day}"; short = lambda d: f"{d:%B} {d.day}"; D = lambda m, n, y=2027: dt.date(y, m, n); J = lambda n: D(1, n); TODAY = J(14)
WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
CUSTOMERS = {"comb": "The Comb", "abbey": "St. Osmere's Abbey", "north": "Greenfold Gardens, North Gate", "mill": "Greenfold Gardens, Mill Lane", "vale": "Beekeepers of the Lower Vale",
             "school": "Pippin Lane School", "parks": "City Parks of Wickmoor", "dairy": "Fennock Dairy", "nils": "Nils Haverley", "nora": "Nora Haverley"}
SUPPLIERS = {"timber": "Halloway Timber", "metal": "Halloway Metal", "penrick": "Penrick Hardware", "lorne": "Lorne Paints", "tidewell": "Tidewell Print", "carrow": "Carrow Freight",
             "norbeck": "Norbeck Machines", "mossgate": "Mossgate Yards", "power": "Umber Power"}
OPEN = ("comb", "abbey", "north", "mill", "vale", "school", "parks", "dairy")          # whose invoices of December are open in the morning, in the order of their numbers
BILLS = ("timber", "metal", "penrick", "lorne", "tidewell"); WHAT = {"timber": "Pine boards", "metal": "Legs for hives", "penrick": "Hinges, pairs", "lorne": "Cans of linseed oil", "tidewell": "Cartons"}
ROOFS = {"want": "flat, with a hole in the middle", "plain": "flat, without a hole", "gable": "pointed, without a hole", "vent": "pointed, with a hole"}
WORKERS = ("Lasse", "Ruben", "Mirela", "Tam"); DAYS5 = WEEK[:5]
THINGS = ("Pine boards", "Flat roofs", "Hinges, pairs", "Cans of oil", "Zinc feeders", "Cartons")
BAYS = "BCDEFG"; GOODS = ("hives", "roofs", "barrels", "boards", "feeders", "cartons")
SHOPS = (("Wick Street Garage", "Petrol for the van"), ("Corner Bakery", "Rolls for the visitors"), ("Post Office", "Stamps")); LOGOS = ("a crown", "a fish", "an umbrella", "an anchor", "a cat")
ANIMALS = ("a hedgehog", "a hen", "a snail", "a fox"); FRAMES = ("red", "green", "blue", "orange"); STAMPS = ("a round one", "a square one", "a six-sided one", "one like a shield"); INKS = ("blue", "red", "green", "violet")
DOODLES = ("a sailing boat", "a tree", "a teapot", "a bicycle"); GATES = ("a star", "a rooster", "a bell", "a horseshoe")
PLACES3 = ("Harlow Bridge", "Cobbet Mill Road", "the fair at Old Wickmoor", "the coast", "Dunley Cross")


def up(n: float) -> int: return -int(-n // 1)
def turned(r, hundreds, lo=2, hi=8) -> tuple[int, int]:
    """Two numbers in which the last two digits have changed places."""
    b, c = r.sample(range(lo, hi + 1), 2); return hundreds * 100 + b * 10 + c, hundreds * 100 + c * 10 + b


def values(seed: int) -> dict:
    v: dict = {"seed": seed}; r = random.Random(f"a day with the books {seed}"); P = r.choice
    from . import threads

    # ---- the house: tax, prices, miles, rules in figures
    v["tax"] = P((5, 6, 8)); v["cottage"] = P((160, 170, 180, 190)); v["orchard"] = v["cottage"] + P((30, 40, 50)); v["long"] = v["orchard"] + P((30, 50)); v["stand"] = P((24, 28, 36)); v["frames"] = P((15, 16, 18)); v["smoker"], v["smoker2"] = r.sample((28, 30, 32, 34, 35, 38), 2)
    v["weight"], v["weight_label"] = turned(r, 0, 2, 4); v["weight_orchard"] = v["weight"] + P((5, 7)); v["sign_from"] = 1000; v["parts_from"] = (500, 1000)

    # ---- five new bills; the numbers of the two Halloways differ by two digits
    a, b = turned(r, 24, 1, 9); n_t, u_t = P((40, 50, 60)), P((7, 8, 9)); n_m, o_m = P((30, 40, 50)), P((5, 6, 8)); u_m = o_m + P((1, 2)); n_p, u_p = P((20, 30, 40)), P((3, 4, 6)); u_l = P((11, 13, 15)); v["came"] = 24 - P((2, 3, 5)); s_w = P((96, 108, 126, 144))
    v["bill_no"] = {"timber": f"HT-{a}", "metal": f"HM-{b}", "penrick": f"P-{r.randrange(7800, 7899)}", "lorne": f"L-{r.randrange(310, 390)}", "tidewell": f"T-{r.randrange(5100, 5190)}"}
    v["pieces"] = {"timber": n_t, "metal": n_m, "penrick": n_p, "lorne": 24, "tidewell": s_w // 6 if s_w % 6 == 0 else 24}; v["unit_order"] = {"timber": u_t, "metal": o_m, "penrick": u_p, "lorne": u_l, "tidewell": 6}; v["unit_bill"] = {**v["unit_order"], "metal": u_m}
    v["bill"] = {k: v["pieces"][k] * v["unit_bill"][k] for k in BILLS}; v["metal_order"], v["metal_bill"] = n_m * o_m, n_m * u_m; v["order_wins"] = P((True, False)); v["metal_last"] = v["metal_order"] if v["order_wins"] else v["metal_bill"]
    v["entry"] = r.randrange(210, 240); v["note_no"] = {"metal": f"D-{r.randrange(600, 690)}", "lorne": f"D-{r.randrange(700, 790)}", "timber": f"D-{r.randrange(800, 890)}"}

    # ---- what is owed: three things due by January 20, two sums that look alike
    v["rent"] = P((1350, 1450, 1550)); h = P((3, 4, 5, 6)); v["timber_old"], v["power"] = turned(r, h); v["today_sum"] = v["rent"] + v["timber_old"] + v["power"]; v["timber_old_no"] = f"HT-{r.randrange(2300, 2390)}"; v["power_no"] = f"U-{r.randrange(4000, 4900)}"
    v["norbeck_due"] = P((180, 210, 240)); v["carrow_flat"] = P((80, 85, 90)); v["carrow_bill"] = v["carrow_flat"] + P((25, 30, 35)); v["carrow_last"] = v["carrow_bill"] if v["order_wins"] else v["carrow_flat"]; v["carrow_old_no"] = f"C-{r.randrange(3100, 3190)}"
    v["pen_no"], v["pen"] = f"P-{r.randrange(7700, 7790)}", P((276, 312, 354, 388))

    # ---- what customers owe us, and the two lists of the bank
    n0 = r.randrange(172, 180); step = [0, *(P((1, 2, 3)) for _ in OPEN[1:])]; nums = [n0 + sum(step[: i + 1]) for i in range(len(OPEN))]; v["inv"] = {k: f"26-{n}" for k, n in zip(OPEN, nums)}
    x, y = r.sample(range(4, 9), 1)[0], P((2, 3, 5, 6, 7)); y = y if y != x else 9; v["owes"] = {"north": 100 * x + 10 * y, "mill": 100 * x + y}; rest = r.sample([n for n in range(215, 595, 5) if n % 100 and n not in v["owes"].values()], 6); v["owes"].update(zip(("comb", "abbey", "vale", "school", "parks", "dairy"), rest))
    v["short"] = P((30, 40, 50)); v["pays"], v["late3"] = r.sample(("vale", "school"), 2); days = r.sample((D(12, 28, 2026), D(12, 30, 2026), J(4), J(5), J(6), J(7), J(8), J(11)), 7); v["due"] = {**dict(zip(OPEN[:7], sorted(days))), "dairy": J(29)}
    v["ahead"] = dict(zip(("nils", "nora"), r.sample((120, 130, 140, 160, 170, 190), 2))); v["still"] = ["comb", "abbey", v["late3"]]

    # ---- the truck: hives on a pallet, three trucks, one free day
    per = v["per"] = P((8, 9, 10)); a4 = P((90, 95, 100)); a6 = a4 + P((25, 30, 35)); v["trucks"] = {4: a4, 6: a6, 10: a6 + P((35, 40, 45))}; v["hives_north"] = per * P((4, 5)) + r.randrange(2, per - 1); v["pallets"] = up(v["hives_north"] / per); v["truck"] = 6
    days = [J(19), J(20), J(21)]; r.shuffle(days); v["truck_day"], v["road_day"], v["count_day"] = days; v["offer"] = f"C-{r.randrange(3400, 3490)}"; v["truck_more"] = P((15, 20, 25)); v["truck_bill_no"] = f"C-{r.randrange(3500, 3590)}"
    v["hives_few"] = per * P((2, 3)) + r.randrange(2, per - 1); v["hives_many"] = per * P((6, 7, 8)) + r.randrange(2, per - 1)          # for Friday

    # ---- roofs and feeders: cheaper from so many pieces on; then the number falls to 120
    letters = list("ABCD"); r.shuffle(letters); v["roof"] = dict(zip(ROOFS, letters)); v["cheap"], v["dear"] = P(((12, 14), (11, 14), (9, 12))); v["from_roofs"], v["from_feeders"] = r.sample((100, 150), 2); v["falls"], v["holds"] = ("roofs", "feeders") if v["from_roofs"] == 150 else ("feeders", "roofs"); v["roof_offer"] = f"G-{r.randrange(1000, 1900)}"

    # ---- contracts, the lease, the raise
    v["ends"] = {"carrow": D(12, 31), "norbeck": P((D(3, 31, 2028), D(5, 31, 2028), D(9, 30, 2028))), "mossgate": P((D(6, 30), D(7, 31), D(8, 31)))}; v["notice"] = dict(zip(("carrow", "norbeck", "mossgate"), r.sample((1, 2, 3, 4, 6), 3))); v["claimed"] = P((D(3, 31), D(4, 30))); v["cap"], v["ask"] = P((2, 3)), P((5, 6, 7)); v["door"] = P((230, 260, 290, 320))

    # ---- hours, count, cash, sales, miles
    v["hours"] = {w: [P((6, 7, 8, 8, 9)) for _ in DAYS5] for w in WORKERS}; v["hours"]["Lasse"][2] = 8; v["wednesday"] = P((3, 4, 5)); a, b = turned(r, P((2, 3)), 1, 8); others = r.sample(range(31, 99), 5); v["count"] = dict(zip(THINGS, [a, *others])); v["boards2"] = b; v["crossed"] = dict(zip(r.sample(THINGS[1:], 2), r.sample(range(101, 190), 2)))
    v["cash_sums"] = r.sample((9, 11, 13, 17, 19, 21, 23, 26, 38, 42), 4); v["cash_days"] = (J(11), J(12), J(13), J(12)); v["cash_start"] = P((150, 180, 210, 240)); v["cash_dec"] = P((62, 74, 85, 93)); v["cash_count"] = v["cash_start"] - sum(v["cash_sums"][:3])
    v["sales"] = r.randrange(161, 229) * 100; v["sales2"] = v["sales"] - P((320, 360, 480, 540)); v["dec_invoices"] = r.randrange(21, 39); v["sales_nov"] = r.randrange(121, 159) * 100
    v["trips"] = list(zip((J(5), J(7), J(12)), r.sample(PLACES3, 3), r.sample((50, 100, 150, 200, 250), 3))); v["rate"], v["rate2"] = r.sample((58, 60, 62, 64, 66, 68), 2)

    # ---- the invoice, the offer for the school, somebody who wants to pay in parts, the order number of the parks
    while True:
        n, m = r.randrange(3, 9), r.randrange(4, 12); net = n * v["cottage"] + m * v["frames"]
        if net * v["tax"] % 100 == 0: break
    v["vale_hives"], v["vale_frames"], v["vale_net"], v["vale_tax"] = n, m, net, net * v["tax"] // 100; v["vale_total"] = v["vale_net"] + v["vale_tax"]; v["school_hives"], v["school_smokers"] = r.randrange(3, 8), r.randrange(2, 6); v["school_sum"], v["school_sum2"] = (v["school_hives"] * v["cottage"] + v["school_smokers"] * v[k] for k in ("smoker", "smoker2"))
    v["wish"] = P((640, 760, 880, 1140, 1260, 1380)); v["parts"] = 3 if v["wish"] >= 1000 else 2; a, b = turned(r, 44, 1, 9); v["parks_order"], v["parks_benches"] = f"PK-{a}", f"PK-{b}"; v["next_no"] = r.randrange(16, 22); v["scratch"] = v["cottage"] - P((25, 35, 45))

    # ---- who wants something by which day
    who = ["gerda", "verena", "nadine", "bruno", "una", "walt", "imke"]; early = sorted(r.sample(who, 3)); a = r.sample((J(15), J(18), J(19), J(20)), 3); b = r.sample((J(22), J(25), J(26), J(27), J(28)), 4); v["by"] = {**dict(zip(early, a)), **dict(zip([w for w in who if w not in early], b))}; v["early"] = early

    # ---- more work: a statement, three offers, prices for the fair, a second invoice, a meter, a third list
    while True:
        a, b = turned(r, P((2, 3, 5))); O = {k: (P(range(410, 560, 10)), P((0, 15, 25, 35, 45, 60, 75))) for k in ("norbeck", "penrick", "metal")}; tot = {k: sum(x) for k, x in O.items()}; best = min(tot, key=tot.get); low = min(O, key=lambda k: O[k][0])
        if len(set(tot.values())) == 3 and len({x[0] for x in O.values()}) == 3 and best != low and sorted(tot.values())[1] - tot[best] >= 5: break
    v["paid_old"], v["paid_said"] = a, b; v["paid_old_no"] = f"HT-{r.randrange(2210, 2290)}"; v["offers"], v["offer_best"], v["offer_low"] = O, best, low; v["wilk_sent"], v["wilk_back"], v["wilk_frames"] = r.randrange(9, 16), P((1, 2, 3)), r.randrange(3, 9); v["wilk"] = v["wilk_sent"] - v["wilk_back"]; v["wilk_net"] = v["wilk"] * v["stand"] + v["wilk_frames"] * v["frames"]; v["wilk_total"] = round(v["wilk_net"] * (100 + v["tax"]) / 100, 2)
    v["meter"] = tuple(r.sample(range(20140, 89990), 2)); v["trips2"] = list(zip((J(6), J(11)), r.sample([p for p in PLACES3 if p not in [t[1] for t in v["trips"]]], 2), r.sample((50, 100, 150, 200, 250), 2)))

    # ---- the yard: six bays, two plans; the plan is drawn and never written
    p1 = r.sample(BAYS, 6); one = dict(zip(GOODS, p1)); x, y = r.sample([g for g in GOODS if g not in ("roofs", "barrels")], 2); two = {**one, "roofs": one[x], x: one["roofs"], "barrels": one[y], y: one["barrels"]}; v["bay"], v["bay2"] = one, two; v["moved"] = sorted({one[g] for g in GOODS if one[g] != two[g]}); v["stayed"] = sorted(set(BAYS) - set(v["moved"]))

    # ---- what is only drawn, and nobody has to write it down
    v["logo"] = r.sample(LOGOS, 3); v["animal"] = P(ANIMALS); v["border"] = P(FRAMES); v["stamp"] = dict(zip(("timber", "metal", "penrick", "lorne", "tidewell"), zip([*r.sample(STAMPS, 4), P(STAMPS)], [*r.sample(INKS, 4), P(INKS)]))); v["doodle"] = P(DOODLES); v["gate"] = P(GATES); v["spot"] = (P(WORKERS), P(DAYS5)); v["unsigned"] = P(("metal", "lorne", "timber"))
    q = random.Random(f"said in passing {seed}"); days = [D(2, n) for n in (2, 3, 4, 9, 10, 11, 12, 16, 17, 18)]; d = next(d for d in iter(lambda: q.sample(days, 5), None) if 2 in [sum(m <= x.day <= m + 4 for x in d) for m in (1, 8, 15)]); v["x"] = {"move": d[0], "garage": d[1], "electric": d[2], "insurance": d[3], "lantern": d[4], "cake": J(q.choice((22, 23, 24, 30))), "fitter": J(q.choice((21, 22, 29))), "treasurer": q.choice(("Etta Lorimer", "Hob Tanswell", "Ada Quarles")), "roof": q.choice((9, 11, 12, 14)), "jar": q.choice((7, 8, 12, 15)), "queen": q.choice(("Margaret", "Philomena", "Constance")), "driver": q.choice(("Ned", "Osbert", "Wim")), "first_lot": q.choice((35, 45, 55))}
    # ---- days of people, and the rest that can be learnt
    v["threads"] = threads.draw(v)
    sums = [*v["bill"].values(), v["metal_order"], v["rent"], v["timber_old"], v["power"], v["pen"], v["norbeck_due"], *v["owes"].values(), *v["ahead"].values(), v["owes"]["parks"] - v["short"], v["paid_old"], v["paid_said"], v["wilk_net"]]
    if len(set(sums)) < len(sums) or v["weight"] == v["weight_label"] or v["wish"] in sums or v["scratch"] in (120, 130, 140, 160, 170, 190) or len({n[2:] for n in v["bill_no"].values()}) < 5: return again(seed)          # two sums that are the same by chance would make a wrong answer right
    away = v["threads"]["away"]
    if 3 in away["freya"]:
        away["freya"], away["yusuf"] = away["yusuf"], away["freya"]
    if v["x"]["fitter"] == v["count_day"]:
        v["x"]["fitter"] = q.choice((J(22), J(29)))
    return v


def again(seed) -> dict:
    """Such a draw is thrown away: the same seed with a sign behind it, so that it stays the same for everybody."""
    v = values(f"{seed}+"); v["seed"] = int(str(seed).rstrip("+")); return v


if __name__ == "__main__":
    for k, x in values(int(sys.argv[1])).items(): print(f"{k}: {x}")
