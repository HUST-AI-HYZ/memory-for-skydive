"""All figures and versions of the support desk's day, from one seed. Names, faults and the shape of the day are fixed; who of two look-alike sites has
which contract, wish or exception, every sum, hour and day is drawn. Seeds 1 to 60 are for rehearsals.   usage: python -m loop.support.draw <seed>"""
import datetime as dt, random, sys

J = lambda n: dt.date(2027, 1, n); D = lambda m, n: dt.date(2027, m, n); TODAY = J(14)
long = lambda d: f"{d:%A}, {d:%B} {d.day}"; short = lambda d: f"{d:%B} {d.day}"
WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
SITES = {  # key: (name, contact, he or she)
    "tford": ("Tansy Ford", "Ruth Abery", "she"), "tweir": ("Tansy Weir", "Martin Colley", "he"), "sbay": ("Skerrit Bay", "Clara Dowe", "she"), "shill": ("Skerrit Hill", "Ruth Frane", "she"),
    "opoint": ("Oxlip Point", "Paul Gantley", "he"), "omeadow": ("Oxlip Meadow", "Clara Hesk", "she"), "fshore": ("Fennel Shore", "Hugo Imber", "he"), "flock": ("Fennel Lock", "Martin Jessop", "he"),
    "kittle": ("Kittle Island", "Olaf Kemble", "he"), "larkspit": ("Larkspit", "Anna Lorne", "she"), "dunnock": ("Dunnock Wood", "Peter Maddern", "he"), "wickerby": ("Wickerby Dunes", "Tilda Nettle", "she"),
    "bramling": ("Linnet Cross", "Iris Osgood", "she"), "peddler": ("Peddler's Elbow", "Jonah Parrish", "he"), "mallow": ("Mallow Green", "Paula Quennell", "she"), "hobnail": ("Hobnail Cove", "Hugo Rendle", "he")}
name = lambda k: SITES[k][0]; contact = lambda k: SITES[k][1]; first = lambda k: SITES[k][1].split()[0]
he = lambda k: ("he", "his", "him") if SITES[k][2] == "he" else ("she", "her", "her")
FAMILIES = {"tansy": ("tford", "tweir"), "skerrit": ("sbay", "shill"), "oxlip": ("opoint", "omeadow"), "fennel": ("fshore", "flock")}
CONTRACTS = ("Full", "Season", "Basic"); CLOSINGS = ("ring", "help", "monday"); WAYS_TO_TELL = ("phone", "ticket", "text"); FIRSTS = ("version", "click", "hour"); PER = ("month", "year", "pitch")
ORDERS = (("site", "version", "day"), ("day", "site", "version"), ("version", "site", "day"), ("site", "day", "version"), ("version", "day", "site"))
TAPES = ("yellow", "blue", "green"); SHAPES = ("a canoe", "an anchor", "a lantern", "a kite", "a fish"); STAINS = ("a coffee ring", "a paper clip", "a thumbprint", "a leaf"); BEHIND = ("a cat", "a teapot", "a pair of boots", "a cactus", "a guitar")


def clock(m: int) -> str: return f"{(m // 60 - 1) % 12 + 1}:{m % 60:02d}"
def workday(d: dt.date, n: int) -> dt.date:
    while n:
        d += dt.timedelta(1); n -= d.weekday() < 5
    return d


def values(seed) -> dict:
    v: dict = {"seed": seed}; r = random.Random(f"a day at the support desk {seed}"); P = r.choice; two = lambda xs: r.sample(list(xs), 2)

    # ---- contracts: who of a pair has which; rates for one pitch and month; how many pitches; since when
    a, b = two(FAMILIES["skerrit"]); c, d = two(FAMILIES["tansy"]); e, f = two(("mallow", "hobnail"))
    v["contract"] = {a: "Full", b: "Basic", c: "Full", d: "Season", e: "Full", f: "Basic", "opoint": "Season", "omeadow": "Season", "fshore": "Full", "flock": "Full", "kittle": "Basic", "larkspit": "Basic",
                     "dunnock": "Season", "wickerby": "Season", "bramling": "Season", "peddler": "Season"}
    v["contract"] = {k: v["contract"][k] for k in SITES}; v["full"], v["season"], v["basic"] = ([k for k in SITES if v["contract"][k] == c_] for c_ in CONTRACTS)
    v["rate"] = {"Basic": P((0.5, 1.0)), "Season": P((1.5, 2.0)), "Full": P((3.0, 3.5))}; v["season2"] = v["rate"]["Season"] + P((0.5, 1.0))          # dollars for a pitch and month; the new one from February on
    v["pitches"] = dict(zip(SITES, r.sample(range(24, 98, 2), 16)))
    v["first_version"] = {k: "8.2" if v["contract"][k] == "Basic" else "8.3" for k in SITES}

    # ---- faults: their numbers on the page
    v["fault"] = dict(zip(("import", "names", "tax", "backup", "codes", "paper", "reminders"), sorted(r.sample(range(203, 298), 7))))

    # ---- the threads
    t: dict = {}; v["threads"] = t
    t["first"] = dict(zip(("jarek", "dilys"), two(FIRSTS)))                                                      # A1
    t["tell"] = dict(zip(("mallow", "hobnail"), two(WAYS_TO_TELL)))                                              # A2
    t["per"] = dict(zip(("rosalind", "tove"), two(PER)))                                                         # A3
    t["closed"] = P(("money", "technical"))                                                                      # A4: what is closed with the answer; the other kind stays open until the site has written back
    t["names"] = dict(zip(("data", "pictures"), two(ORDERS)))                                                    # B1
    t["back"] = dict(zip(("receipts", "invoices", "calendar"), r.sample((1, 2, 3), 3)))                          # B2: working days until the call-back
    t["closing"] = dict(zip(CONTRACTS, r.sample(CLOSINGS, 3)))                                                   # B3
    t["alone"], t["usual"] = two(FAMILIES["fennel"]); t["until"] = D(2, P((8, 9, 10, 11, 12)))                   # C1
    t["free"], t["pays"] = two(("mallow", "hobnail")); t["import"] = P((40, 45, 55, 60, 65, 70, 80, 90))         # C2: dollars for every year of old bookings
    t["books"], t["other_books"] = two(FAMILIES["oxlip"]); t["books_way"] = P(("until", "from")); t["books_until"] = P((2, 3))          # C3: until the end of this month, or from the first of the next one
    t["gates"], t["one_gate"] = two(FAMILIES["oxlip"]); t["gate_way"] = P(("phone", "sheet"))                    # C4
    t["counts"] = P(("signed", "begins"))                                                                        # D2
    t["trained"], t["not_trained"] = next(k for k in ("mallow", "hobnail") if v["contract"][k] == "Full"), P(("bramling", "peddler"))          # D3
    who = r.sample(("Anton", "Suki", "Tove", "Wim"), 4); t["evening"] = who; t["evening_old"], t["evening_new"] = who[0], who[1]               # D4: the page, and who has taken it over
    t["keeps"] = P(("old", "new")); t["cut"] = P((2024, 2025)); ks = [k for k in SITES if k not in ("larkspit", "peddler")]; since = {k: P([y for y in range(2019, 2027)]) for k in ks}
    x, y = two(("larkspit", "peddler")); since[x], since[y] = P(range(2019, t["cut"])), P(range(t["cut"], 2027)); t["since_old"], t["since_new"] = x, y; v["since"] = {k: since[k] for k in SITES}          # D5
    t["limit"], t["limit2"] = two((50, 100)); t["asked_back"] = P((65, 70, 75, 80, 85))                          # D6
    t["generator"], t["tractor"] = two(("kittle", "larkspit"))                                                   # E1: reached late in the day, and only early
    t["small"], t["roomy"] = two(("bramling", "peddler")); t["left"], t["needs"] = P((2, 3)), P((5, 6)); t["much"] = P((180, 220, 300))        # E2
    t["busy"] = dict(zip(two(("dunnock", "wickerby")), (J(23), J(30))))                                          # E3
    q = r.sample(list(FAMILIES), 4); t["quarrel"], t["friends"], t["neither"] = q[0], q[1], tuple(q[2:])         # E4

    # ---- what is said once by one of the colleagues: who is away when
    six = ["dilys", "jarek", "rosalind", "gideon", "tove", "suki"]; r.shuffle(six); v["away"] = dict(zip(six, (J(19), J(19), J(19), J(18), J(22), D(1, 26))))

    # ---- the status page: when what failed (minutes of the day)
    v["online_down"] = 7 * 60 + P((41, 44, 47, 52, 56)); v["online_up"] = 540 + P((1, 2, 3)); v["online_site"] = 600 + P((5, 10, 20, 25)) - 25
    v["texts_down"] = 8 * 60 + P((4, 7, 9, 12)); v["texts_up"] = 8 * 60 + P((43, 46, 49, 53)); v["cards_down"] = 8 * 60 + P((55, 56, 58, 59)); v["cards_up"] = 9 * 60 + P((27, 31, 34, 38))

    # ---- money given back; two sites with the same first sum
    v["back_first"] = P((25, 30, 35)); v["back_second"] = v["back_first"] + P((10, 15, 20)); v["back_threat"] = v["back_second"] + P((15, 20, 25)); v["back_changed"], v["back_stays"] = two(FAMILIES["skerrit"]); v["back_third"] = P((12, 15, 18, 22)); v["back_all"] = v["back_second"] + v["back_first"] + v["back_third"]

    # ---- conflicts
    v["tax_holds"] = P(("site", "notes")); v["tax_site"] = a; v["backup_site"] = t["usual"]                      # G1, G2
    p, o = r.sample((J(20), J(21), J(22), J(26), J(27)), 2) if False else two((J(22), J(28))); v["day_page"], v["day_anton"], v["day_holds"] = p, o, P(("page", "anton")); v["day"] = p if v["day_holds"] == "page" else o          # G3
    v["second_page"], v["second_told"] = two((12, 15, 18, 20, 24)); v["second_site"] = P(("bramling", "dunnock"))          # G4: dollars a month for a second computer
    v["count_site"] = P(("kittle", "larkspit")); n = v["pitches"][v["count_site"]]; v["count_page"], v["count_said"] = n, n + P((-1, 1)) * P((6, 8, 10)); v["count_holds"] = P(("page", "site")); v["count"] = n if v["count_holds"] == "page" else v["count_said"]          # G5
    v["repair_page"], v["repair_suki"] = two((D(3, 31), D(4, 30), D(6, 30))); v["repair_holds"] = P(("page", "suki"))          # G7

    # ---- sets of sites: who has said what in passing
    from .threads import slots
    v["said"] = slots(v, random.Random(f"who said what in passing {seed}"))

    # ---- one Season site gets 8.4 by hand; which site sent which printer; which printer runs in the end
    v["early"], v["waits"] = two(("dunnock", "wickerby")); boxes = ["larkspit", c, "bramling"]; r.shuffle(boxes); faults = list(range(3)); r.shuffle(faults); v["box"] = {k: (TAPES[i], faults[i]) for i, k in enumerate(boxes)}; v["box_apart"] = random.Random(f"the box that is left {seed}").choice(TAPES)
    v["runs_after_all"], v["runs_not"] = two(("Trellmar", "Obelin"))
    v["has_84"] = [k for k in SITES if v["contract"][k] == "Full" and k != t["alone"] or k == v["early"]]

    # ---- small jobs: offers, the chart, About windows, the receipt, call-backs, the number for the evening
    v["offers"] = {"cobble": ("Cobble Reach", "Edwin Tarse", P(("Season", "Full")), P(range(30, 62, 4))), "marl": ("Marl Pit Lane", "Lotte Umber", "Basic", P(range(64, 98, 2)))}
    v["december"] = dict(zip(("calendar", "receipts and invoices", "online bookings", "everything else"), r.sample(range(4, 38, 2), 4)))
    four = r.sample(("tweir", "omeadow", "kittle", "hobnail", "dunnock"), 4); v["about"] = {k: {"licence": f"SB-{r.randrange(1000, 9900)}", "room": P(range(11, 96)), "behind": b, "lamp": l} for k, b, l in zip(four, r.sample(BEHIND, 4), r.sample(("red", "green", "blue", "orange"), 4))}
    v["receipt"] = {"number": f"{r.randrange(2100, 9800)}", "pitch": r.randrange(3, 24), "nights": P((2, 3, 4, 5)), "rate": P((18, 21, 24, 27)), "extra": P(("firewood", "canoe", "washing machine", "hot shower")), "extra_sum": P((6, 8, 9, 12)), "shape": P(SHAPES), "stain": P(STAINS)}
    v["saved"] = {"site": P(("tweir", "peddler", "hobnail")), "day": J(P((5, 6, 7)))}
    v["more_training"] = P((75, 85, 95, 110)); v["cobble"] = {"begins": D(2, P((1, 8, 15))), "phone": f"555-03{r.randrange(11, 99)}"}; v["november"] = P((20, 28, 40)); v["november"] += 2 * (v["november"] in (v["back_first"], v["back_second"], v["back_third"]))
    v["evening_phone"], v["evening_phone2"] = (f"555-01{n:02d}" for n in r.sample(range(11, 99), 2)); v["number_from"], v["number_from2"] = J(18), J(25)
    x, y = r.sample(("tford", "omeadow", "wickerby", "peddler", "shill"), 2); ds = r.sample((J(18), J(20), J(21)), 2); hs = r.sample(("9:15 AM", "11:00 AM", "1:30 PM", "2:45 PM", "4:00 PM"), 2); v["callbacks"] = [(x, ds[0], hs[0], "receipts"), (y, ds[1], hs[1], "the calendar")]
    fields = [(row, col) for row in range(2, 11) for col in range(7)]; a_, b_ = r.sample(fields, 2)
    while a_[0] == b_[0] or a_[1] == b_[1]: a_, b_ = r.sample(fields, 2)
    v["field"] = {"wickerby": {"row": a_[0], "col": a_[1], "color": "red", "guest": P(("Ostler", "Brandt", "Quist"))}, "peddler": {"row": b_[0], "col": b_[1], "color": "purple", "guest": P(("Fenner", "Holt", "Marsh"))}}          # sn3: pitch 2 to 10, Monday to Sunday
    v["shelf"] = r.sample(("a watering can", "a trophy", "a globe", "a radio", "a teddy bear"), 2)          # drawn on Tove's shelf, left and right of the boxes
    v["phone"] = {k: f"555-02{n:02d}" for k, n in zip(SITES, r.sample(range(11, 99), 16))}; numbers = sorted(r.sample(range(4061, 4240), 34)); v["tickets"] = numbers
    v["invoice"] = {k: f"B-{n}" for k, n in zip(SITES, r.sample(range(7100, 7990), 16))}; v["unpaid"] = ["opoint", *r.sample([k for k in SITES if k not in ("opoint", "omeadow")], 2)]; v["paid_twice"] = P((True, False))
    v["opening"] = (P((7, 8, 9)), P((8, 9, 10))); v["lunch"] = r.sample(["lentil soup", "fried rice", "cheese pie", "turnip stew", "fish cakes", "stuffed peppers"], 2); v["raccoons"] = P((3, 4, 5, 6)); v["ferry"] = P((11, 13, 16)); v["pie"] = P((42, 57, 63)); v["founded"] = P((2009, 2011, 2012)); v["dog"] = P(("Bolt", "Pickle", "Waffle"))
    clash = v["away"].get(who[3].lower()) == D(1, 26)          # a question asks who has the evening phone in the week in which somebody is away
    ok = not clash and v["online_site"] - v["online_up"] >= 30 and len({v["day_page"], v["day_anton"]}) == 2 and len({v["back_all"], v["back_first"] + v["back_second"], v["back_threat"], v["back_first"] * 2 + v["back_third"]}) == 4 and v["back_third"] not in (v["back_first"], v["back_second"])
    if not ok: return again(seed)
    return v


def again(seed) -> dict:
    """A draw that leaves a question empty is thrown away: the same seed with a sign behind it, so that it stays the same for everybody."""
    v = values(f"{seed}+"); v["seed"] = int(str(seed).rstrip("+")); return v


def version_on(v: dict, k: str, d: dt.date) -> str:
    """Which version a site works with on a day, by all that is true at the end of the morning."""
    if k == v["threads"]["alone"] and d < v["threads"]["until"]: return "8.3"
    if v["contract"][k] == "Full" or k == v["early"]: return "8.4" if d >= TODAY else "8.3"
    return ("8.4" if d >= J(25) else "8.3") if v["contract"][k] == "Season" else "8.4" if d >= D(2, 1) else "8.2"


if __name__ == "__main__":
    for k, x in values(int(sys.argv[1])).items(): print(f"{k}: {x}")


def sound(v: dict) -> bool:
    """Nobody has to do something on a day on which he is away, and what the pages say fits the versions: from the check of the rules on 27 December 2026 (its test of the version for PB1 falls away with the new wording of that question)."""
    from loop.support.pages import evening, trainings
    from loop.support.threads import who_said
    t = v["threads"]; plan = evening(v)
    if plan[1] != t["evening_old"]: return False
    for day in range(18, 32):
        duty = t["evening_new"] if day <= 22 else t["evening_old"] if day <= 24 else plan[2]
        if v["away"].get(duty.lower()) == J(day): return False
    if set(v["has_84"]) != {k for k in SITES if version_on(v, k, J(14)) == "8.4"}: return False
    ready = {k for date, hour, k, topic in trainings(v) if "calendar" in topic and version_on(v, k, date) == "8.4"}
    return ready == {t["trained"]} and all(len(set(who_said(v, topic))) == size for topic, size in [("receipts", 4), ("contract", 3), ("french", 3)])


def first_sound(seed: int) -> int:
    """The seed of the take: the given one, or the next one above it whose world is sound. Fixed before the freeze, so nobody chooses."""
    while not sound(values(seed)): seed += 1
    return seed
