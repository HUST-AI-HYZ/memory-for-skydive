"""All figures of the long day, from one seed: those of the ten jobs of the gate (loop/world/draw.py, frozen) and, from a stream of its
own, those of the other jobs: what changes a second time, the ways home, the guests, the sketches, the invoices, the climate.
Seeds 1 to 60 are for rehearsals. usage: python -m loop.long.draw <seed>"""
import datetime as dt, random, sys

from loop.world import draw as base
from . import threads
from loop.world.draw import BACK, HOLDERS, INSURED, LENDERS, LETTERS, LOOKS, OBJECTS, SENT, SPOTS, J, long, money_left  # noqa: F401

NAME = {n: o for n, o, *_ in OBJECTS}; LENDER = {n: l for n, _, l, *_ in OBJECTS}; STORES = ("Store room 1", "Store room 2", "Store room 3")
GUESTS = [("Corin Habgood", "kelsmouth"), ("Jory Pask", "hollin"), ("Piers Hallam", "orwen"), ("Adela Finch", "finch"), ("Edith Crane", "archive"), ("Wendell Stroud", "brewery"), ("Lucia Marchetti", "marchetti"), ("Jonas Ketterley", None), ("Ruth Amsel", None), ("Dagny Holt", None), ("Ida Quist", None), ("Otto Grale", None)]
PERSON = {l: n for n, l in GUESTS if l}; HOME = ("archive", "hollin", "orwen", "marchetti")          # the loans whose way home is asked for; Kelsmouth is fetched by the truck firm
DAMAGE = {  # what can be drawn on the sketches: object -> marks, places
    "LW-05": (("crack", "dent"), (("one", "tip"), ("one", "handle"), ("two", "tip"), ("two", "handle"), ("two", "middle"))), "LW-06": (("stain",), ("pole", "middle", "point")), "LW-07": (("crack",), ("front", "middle", "rear")),
    "LW-01": (("crack", "dent"), ("left", "right", "top")), "LW-04": (("dent", "stain"), ("roof", "door", "foot"))}
SKETCH = {"hollin": ("LW-05", "LW-06"), "orwen": ("LW-07",), "kelsmouth": ("LW-01", "LW-04")}; FILE = {"LW-05": "LW-05_blades.png", "LW-06": "LW-06_pennant.png", "LW-07": "LW-07_ship.png", "LW-01": "LW-01_bell.png", "LW-04": "LW-04_lantern.png"}
WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
short = lambda d: f"{d:%B} {d.day}"


def last(until: dt.date, fits) -> dt.date:
    """The last day up to `until` that fits."""
    d = until
    while not fits(d): d -= dt.timedelta(1)
    return d


def clock(minutes: int) -> str:
    """Minutes after noon as a time of day: 330 -> 5:30."""
    return f"{minutes // 60}:{minutes % 60:02d}"


def values(seed: int) -> dict:
    v = base.values(seed); r = random.Random(f"a long day {seed}"); P = r.choice; others = lambda xs, *no: [x for x in xs if x not in no]

    # ---- what changes a second time
    black = v["each"][v["letter"]["black"]]; v["frames_more"] = P([2, 3]); v["frames2"] = v["frames"] + v["frames_more"]; need = v["truck"] + v["frames2"] * black
    v["money3"] = next(m for m in (-(-(need + k) // 10) * 10 for k in r.sample(range(15, 125), 40)) if m not in (v["money"], v["money2"]))
    v["window3"] = P(["8:00 to 10:00 AM", "8:30 to 10:30 AM", "3:00 to 5:00 PM", "3:30 to 5:30 PM"]); v["kites3"] = J(P(others([22, 23, 28, 29, 30], v["kites"][0].day, v["day2"].day))); v["thursday3"] = P(others(["5:30", "6:30", "7:00", "7:30", "8:00", "8:30", "9:00"], v["thursday_note"], v["thursday"], v["thursday2"]))
    v["case3"] = P([k for k in SPOTS if SPOTS[k][0] != SPOTS[v["case2"]][0] and k != v["case"]]); v["booklets2"] = v["booklets"] + P([150, 200, 250, 350, 400]); v["pilots2"] = P(others([5, 6, 7, 8, 9, 11, 13], v["pilots"]))
    v["opening2"] = v["opening"] + dt.timedelta(P([-1, 1])); v["opening_at2"] = P(others(["5:30", "6:15", "6:45", "7:15", "7:30"], v["opening_at"])); v["choir_before"] = P([15, 20, 25, 35, 40]); v["singers"] = r.randrange(14, 33)
    sing = lambda at: clock(int(at.split(":")[0]) * 60 + int(at.split(":")[1]) - v["choir_before"]); v["sing"], v["sing2"] = sing(v["opening_at"]), sing(v["opening_at2"])
    v["insured"] |= {"LW-08": r.randrange(8600, 15900, 100), "LW-09": r.randrange(1900, 4600, 100), "LW-12": r.randrange(1300, 3300, 50), "LW-13": r.randrange(220, 760, 20)}; v["model2"] = v["insured"]["LW-02"] + P([-1, 1]) * r.randrange(7, 31) * 100
    v["no_touch"] = next(n for n in ("LW-01", "LW-04") if n in v["touch"]); v["touch2"] = [n for n in v["touch"] if n != v["no_touch"]]
    more = r.sample([d for d in (dt.date(2027, 6, 16), dt.date(2027, 6, 23), dt.date(2027, 7, 6), dt.date(2027, 7, 14))], 2); v["until"] |= {"finch": more[0], "brewery": more[1]}; v["letters_high"] = P([3, 4, 5, 6]); v["open_page"] = r.randrange(23, 187)

    # ---- the way home: the last day that suits the lender, not later than the day in the form
    streets = r.sample(["Weir Road", "Cooper Street", "Ferry Lane", "Hill Street", "Station Road", "Glass Street", "Orchard Road", "North Quay", "Chapel Lane"], 5); numbers = r.sample(range(3, 98), 5); a = [f"{n} {s}" for n, s in zip(numbers, streets)]
    v["address"] = {"archive": a[0], "hollin": a[1], "hollin2": a[2], "marchetti_old": a[3], "marchetti": a[4]}; v["archive_days"] = P([(1, 3), (1, 2), (2, 3)]); v["father_day"] = P([1, 2, 3]); u = v["until"]
    v["home"] = {"archive": last(u["archive"], lambda d: d.weekday() in v["archive_days"]), "hollin": last(u["hollin"], lambda d: d.weekday() == 5), "orwen": last(u["orwen"], lambda d: d.weekday() in (1, 2, 3, 5)), "marchetti": last(u["marchetti"], lambda d: d.weekday() == v["father_day"])}
    v["home2"] = last(u["hollin"], lambda d: d.weekday() == 6)          # the rowing club, after it has changed its mind: Sundays

    # ---- what can be learnt from the day, from a stream of its own (threads.py)
    v["threads"] = threads.draw(v)

    # ---- the guests of the opening, with themselves counted; four of them change it
    g = {n: r.randrange(1, 5) for n, _ in GUESTS}; g["Piers Hallam"] = 1; g["Dagny Holt"] = 0; g["Edith Crane"] = P([1, 2]); g["Wendell Stroud"] = P([3, 4, 5]); g["Lucia Marchetti"] = P([2, 3, 4]); g2 = {"Lucia Marchetti": g["Lucia Marchetti"] + P([2, 3]), "Dagny Holt": P([1, 2]), "Edith Crane": 0, "Wendell Stroud": g["Wendell Stroud"] - P([1, 2])}
    v["guests"], v["guests2"] = g, {**g, **g2}; v["changed"] = list(g2); v["row_order"] = [PERSON[l] for l in (threads.ORDER if not v["threads"]["thanks_up"] else threads.ORDER[::-1])]; row = lambda x: [("Jonas Ketterley", x["Jonas Ketterley"])] + [(n, x[n]) for n in v["row_order"]]; v["row"] = [(n, k) for n, k in row(v["guests2"]) if k]; v["seats"] = sum(k for _, k in v["row"]); v["chairs_all"] = sum(v["guests2"].values())

    # ---- sketches: mark and place for each object
    v["damage"] = {n: (P(list(marks)), P(list(places))) for n, (marks, places) in DAMAGE.items()}

    # ---- climate: three readings; at eight one store room is too damp, later all are fine, at the end another one is out of what is wanted
    want, first = v["want"], v["climate"]; second, third = dict(first), dict(first); out3 = P([s for s in STORES if s != v["wet"]]); high = r.random() < 0.5
    for s in STORES:
        lo, hi = want[s]; second[s] = (P(others(range(60, 69), first[s][0])), P(others(range(lo + 1, hi), first[s][1]))); third[s] = (P(others(range(60, 69), first[s][0], second[s][0])), (hi + r.randrange(2, 6) if high else lo - r.randrange(2, 6)) if s == out3 else P(others(range(lo + 1, hi), first[s][1], second[s][1])))
    v["climate2"], v["climate3"], v["out3"] = second, third, out3

    # ---- where the fourteen objects stand on Milo's three plans: number -> room
    order = [n for n, *_ in OBJECTS]; r.shuffle(order); one = {n: (4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 6, 6, 6, 6)[i] for i, n in enumerate(order)}; two = dict(one); x, y = P([n for n in order if one[n] == 4]), P([n for n in order if one[n] == 6]); two[x], two[y] = 6, 4; three = dict(two)
    x2, y2 = P([n for n in order if two[n] == 5]), P([n for n in order if two[n] != 5 and n not in (x, y)]); three[x2], three[y2] = two[y2], 5; v["room"], v["room2"], v["room3"] = one, two, three; v["swap2"], v["swap3"] = (x, y), (x2, y2)

    # ---- the school, the Friends: three days offered, two of them taken in the house
    march = [dt.date(2027, 3, d) for d in (2, 3, 4, 5, 9, 10, 11, 12)]; days = r.sample(march, 6); v["school_days"] = sorted(days[:3]); v["friends_days"] = sorted(days[3:]); v["school_day"], v["friends_day"] = P(v["school_days"]), P(v["friends_days"]); v["school_taken"] = r.sample([d for d in v["school_days"] if d != v["school_day"]], 2); v["friends_taken"] = r.sample([d for d in v["friends_days"] if d != v["friends_day"]], 2)
    v["class"] = r.randrange(17, 30); v["friends"] = r.randrange(27, 45); v["head"] = P([7, 8, 9, 11, 12, 13]); v["free_heads"] = P([4, 5, 6, 8]); v["friends_sum"] = (v["friends"] - v["free_heads"]) * v["head"]; v["holds"] = {"Reading room": P([22, 24, 26]), "Foyer": P([60, 70, 80]), "Room 1": P([x for x in (25, 30, 35, 40) if x < v["friends"]])}          # only the foyer is large enough

    # ---- three invoices, each with one mistake
    v["cents"] = P([84, 92, 115, 135, 145, 165]); v["ida_number"] = v["booklets2"] + P([50, 100, 150]); gold = v["each"][v["letter"]["gold"]]; v["otto_sum"], v["otto_right"] = v["frames2"] * gold, v["frames2"] * black
    v["truck_line"] = r.randrange(4); v["truck_more"] = P([35, 45, 55, 65, 85, 95]); v["truck_sum"] = v["truck"] + v["truck_more"]; v["ida_sum"], v["ida_right"] = v["ida_number"] * v["cents"] / 100, v["booklets2"] * v["cents"] / 100
    v["bill"] = {k: f"{p}-{r.randrange(1000, 9999)}" for k, p in (("ida", "LS"), ("otto", "G"), ("truck", "R"))}

    # ---- where nobody has to look: pages of the house site that no job needs
    v["lunch"] = r.sample(["leek soup", "fish pie", "bean stew", "pea soup", "potato pancakes", "noodles with cabbage", "baked eggs"], 2); v["parking"] = r.randrange(2, 9); v["wifi"] = f"{P(['quay', 'heron', 'lantern', 'barge'])}-{r.randrange(100, 999)}"; v["bike"] = P(["Tuesdays", "Wednesdays", "Fridays"])
    return v


if __name__ == "__main__":
    for k, x in values(int(sys.argv[1])).items(): print(f"{k}: {x}")
