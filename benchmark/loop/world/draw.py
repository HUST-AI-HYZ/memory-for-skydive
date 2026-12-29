"""All figures of the world, drawn from one seed. Seeds 1 to 60, 101, 202 and 303 have been looked at and are not for a real take. Values that common sense suggests (50 lux, 24 hours, 30 days) are not in the
lists. What has to hold between figures (money, doors, free days) holds for every seed; tests/test_loop_world.py tries many.
usage: python -m loop.world.draw <seed>"""
import datetime as dt, random, sys

LETTERS = "ABCD"
LOOKS = {"gold": "dark brown with a thin gold line", "black": "plain black", "oak": "light wood", "red": "red with a gold line"}
HOLDERS = {"milo": "Milo", "noor": "Noor", "sunniva": "Sunniva"}
SPOTS = {  # where the big glass case can stand on Milo's plan: (room, words, x, y) of its upper left corner; it is 130 x 86
    "4a": (4, "room 4, in the corner at the river, at the outer wall", 70, 120), "4b": (4, "room 4, against the wall to room 5", 262, 226), "5a": (5, "room 5, in the middle of the room", 512, 262),
    "5b": (5, "room 5, in the corner at the river, next to room 6", 620, 120), "6a": (6, "room 6, right beside the door from room 5", 772, 402), "6b": (6, "room 6, in the corner at the river, at the outer wall", 980, 120)}
OBJECTS = [  # number, object, lender, years to draw from (None: tied to the story), materials to draw from, insured value from, to, step, can visitors touch it at all
    ("LW-01", "Ferry bell", "kelsmouth", range(1861, 1890), ("cast bronze", "brass, iron clapper", "bell metal, oak yoke"), 3800, 7900, 100, True), ("LW-02", "Model of the ferry Constance", "kelsmouth", None, ("pine, brass and linen", "limewood and copper", "pear wood, silk thread"), 14200, 19800, 100, False),
    ("LW-03", "Two watercolors of the quay", "kelsmouth", range(1871, 1896), ("watercolor on laid paper", "watercolor and pencil on card", "watercolor on Whatman paper"), 7300, 11900, 100, False), ("LW-04", "Pilot's lantern", "kelsmouth", range(1882, 1899), ("tinplate, green glass", "copper, green glass", "brass, green glass"), 1250, 2950, 50, True),
    ("LW-05", "Pair of racing blades", "hollin", range(1924, 1939), ("spruce, painted", "ash, varnished", "spruce and leather"), 900, 1950, 50, True), ("LW-06", "Club pennant", "hollin", range(1912, 1932), ("wool bunting", "silk, hand-sewn", "cotton, printed"), 450, 1150, 50, False),
    ("LW-07", "Votive ship", "orwen", range(1796, 1834), ("limewood, painted", "oak, tarred", "walnut, gilded"), 20300, 27900, 100, False), ("LW-08", "Portrait of a river pilot", "finch", range(1838, 1857), ("oil on canvas",), 0, 0, 1, False), ("LW-09", "Pilot's logbook", "finch", range(1839, 1855), ("ink on paper",), 0, 0, 1, False),
    ("LW-10", "Flood marker", "archive", None, ("cast iron",), 550, 1450, 50, True), ("LW-11", "Harbor map of Orrisford", "archive", range(1858, 1879), ("ink on linen-backed paper",), 4100, 6900, 100, False),
    ("LW-12", "Enamel sign of the ferry", "brewery", range(1919, 1937), ("enamel on steel",), 0, 0, 1, False), ("LW-13", "Beer cask", "brewery", range(1897, 1921), ("oak, iron hoops",), 0, 0, 1, False), ("LW-14", "Ticket punch", "marchetti", range(1903, 1926), ("nickel-plated steel",), 150, 390, 10, True)]
LENDERS = {"kelsmouth": "Kelsmouth Harbor Museum", "hollin": "Hollin Reach Rowing Club", "orwen": "St. Orwen's Parish", "finch": "Adela Finch", "archive": "City Archive", "brewery": "Weir Lane Brewery", "marchetti": "Marchetti family"}
BACK = {"archive": dt.date(2026, 12, 18), "marchetti": dt.date(2027, 1, 5), "kelsmouth": dt.date(2027, 1, 13), "hollin": dt.date(2027, 1, 13), "orwen": dt.date(2027, 1, 14)}      # when the signed forms came
SENT = {"archive": dt.date(2026, 12, 9), "marchetti": dt.date(2026, 12, 21), "kelsmouth": dt.date(2026, 12, 14), "hollin": dt.date(2026, 12, 15), "orwen": dt.date(2026, 12, 15), "finch": dt.date(2026, 12, 16), "brewery": dt.date(2026, 12, 17)}
INSURED = ("LW-01", "LW-02", "LW-03", "LW-04", "LW-06")                       # the five loans Dagny wants in her table


def J(d: int) -> dt.date:
    return dt.date(2027, 1, d)


def long(d: dt.date) -> str:
    return f"{d:%A}, {d:%B} {d.day}"


def values(seed: int) -> dict:
    r = random.Random(f"low water {seed}"); P = r.choice; v: dict = {"seed": seed}

    # ---- frames, truck and the money: with the first sum the gold ones are possible, with the second only the black ones
    v["frames"] = P([8, 9, 11, 12, 14]); looks = list(LOOKS); r.shuffle(looks); v["look"] = dict(zip(LETTERS, looks)); v["letter"] = {k: a for a, k in v["look"].items()}
    black = r.randrange(53, 80); price = {"black": black, "gold": black + r.randrange(18, 30)}; price["oak"] = black - r.randrange(4, 12); price["red"] = price["gold"] + r.randrange(7, 21); v["each"] = {a: price[k] for a, k in v["look"].items()}
    v["truck_lines"] = [r.randrange(76, 118) * 5, r.randrange(236, 338) * 5, r.randrange(48, 76) * 5, r.randrange(32, 52) * 5]; v["truck"] = sum(v["truck_lines"]); v["order"] = f"VP-{r.randrange(2000, 9999)}"; v["due"] = P([10, 18, 21, 25, 45])
    gold, blk = (v["truck"] + v["frames"] * price[k] for k in ("gold", "black"))
    v["money"] = -(-(gold + r.randrange(20, 160)) // 50) * 50; options = [m for m in range(-(-blk // 10) * 10, gold, 10) if m >= blk + 10 and m <= gold - 20]; v["money2"] = P([m for m in options if m % 50 == 0] or options)

    # ---- the crate, the doors, the days
    v["crate"] = (r.randrange(78, 97), r.randrange(29, 39), r.randrange(56, 70)); v["pounds"] = r.randrange(310, 590); L, W, H = v["crate"]
    v["lift_door"] = (W + r.randrange(6, 16), H + r.randrange(11, 22)); v["lift_deep"] = L + r.randrange(5, 15); v["lift_pounds"] = -(-(v["pounds"] + r.randrange(90, 420)) // 50) * 50 - 10; v["goods_door"] = (r.randrange(58, 72), r.randrange(91, 100)); v["gate"] = r.randrange(101, 128)
    offered = sorted(r.sample([19, 20, 21, 22], 3)); v["days"] = [J(d) for d in offered]; free = P(offered); v["day"] = J(free); v["window"] = P(["9:00 to 11:00 AM", "10:00 AM to noon"])
    taken = [J(d) for d in offered if d != free]; r.shuffle(taken); v["lift_check"], v["chairs"] = taken
    v["day2"] = J(P([26, 27, 28])); v["window2"] = P(["11:00 AM to 1:00 PM", "1:00 to 3:00 PM", "2:00 to 4:00 PM"]); v["key"] = P(list(HOLDERS)); v["closed"] = P([16, 20, 28, 36, 40, 44, 60]); v["lux"] = P([30, 35, 40, 45, 60, 65, 70, 80])

    # ---- the workshop in the courtyard is moved to the second day of the crate
    v["kites"] = (J(P([23, 29, 30])), r.randrange(17, 32)); v["kites_time"] = P(["10:30 AM to 12:15 PM", "1:30 to 3:15 PM"]); v["kites_time2"] = {"11:00 AM to 1:00 PM": "10:30 AM to 12:15 PM", "1:00 to 3:00 PM": "1:30 to 3:15 PM", "2:00 to 4:00 PM": "2:30 to 4:15 PM"}[v["window2"]]

    # ---- who is in rooms 4 to 6: in the week from February 1 two days are empty in Milo's table, on one of them the volunteers come
    week = [dt.date(2027, 2, d) for d in range(1, 6)]; a, b = sorted(r.sample(range(5), 2)); free2 = [week[a], week[b]]; r.shuffle(free2); v["hang"], v["volunteers"] = free2
    days = [d for d in (J(14) + dt.timedelta(n) for n in range(30)) if d.weekday() < 5]; before = [d for d in days if d < week[0]]; cuts = sorted(r.sample(range(2, len(before) - 1), 2))
    while cuts[1] - cuts[0] < 2: cuts = sorted(r.sample(range(2, len(before) - 1), 2))
    bars = [("Painter", before[: cuts[0]]), ("Electrician", before[cuts[0] : cuts[1]]), ("Floor", before[cuts[1] :])]; rest = [d for d in days if d >= week[0]]; ia, ib = a, b
    for name, part in (("Glass cases", rest[:ia]), ("Mounts", rest[ia + 1 : ib]), ("Lamps", rest[ib + 1 : 7]), ("Cleaning", rest[7:])): bars.append((name, part))
    v["bars"] = [(n, d[0], d[-1]) for n, d in bars if d]; v["free_in_table"] = sorted(free2)

    # ---- pictures: the case on the plan, the ring on the paint card, the animal among the four photos
    one, two = r.sample(list(SPOTS), 2)
    while SPOTS[one][0] == SPOTS[two][0]: one, two = r.sample(list(SPOTS), 2)
    v["case"], v["case2"] = one, two; names = ["Straw", "Slate", "Clay", "Fog", "Moss", "Indigo"]; r.shuffle(names); v["paint"] = [f"{n} {k:02d}" for n, k in zip(names, r.sample(range(3, 98), 6))]; v["ring"] = r.randrange(6)
    photos = ["bridge", "rope", "beach", "heron"]; r.shuffle(photos); v["photos"] = photos; v["poster"] = photos.index("heron") + 1

    # ---- the loans
    v["years"] = {n: P(list(y)) for n, _, _, y, *_ in OBJECTS if y}; v["built"] = r.randrange(1895, 1911); v["ended"] = r.randrange(1951, 1963); v["flood"] = P([1897, 1899, 1901, 1903, 1906, 1908]); v["years"] |= {"LW-02": v["built"], "LW-10": v["flood"]}
    v["material"] = {n: P(m) for n, _, _, _, m, *_ in OBJECTS}; v["insured"] = {n: r.randrange(lo, hi + 1, st) for n, _, _, _, _, lo, hi, st, _ in OBJECTS if hi}
    yes = [P(["LW-01", "LW-04"])] + [n for n in ("LW-05", "LW-10", "LW-14") if r.random() < 0.6]; v["touch"] = yes if len(yes) > 1 else yes + [P(["LW-05", "LW-10", "LW-14"])]
    until = r.sample([dt.date(2027, 6, 11), dt.date(2027, 6, 18), dt.date(2027, 6, 25), dt.date(2027, 6, 30), dt.date(2027, 7, 2), dt.date(2027, 7, 9)], 5); v["until"] = dict(zip(("kelsmouth", "hollin", "orwen", "archive", "marchetti"), until))

    # ---- hours, prices, the printer, the insurance, the opening
    v["thursday_note"], v["thursday"], v["thursday2"] = r.sample(["5:30", "6:30", "7:00", "7:30", "8:00", "8:30", "9:00"], 3); v["adults_note"], v["adults"] = r.sample([6, 7, 8, 9, 11, 12], 2)
    v["booklets"] = r.randrange(17, 58) * 50; v["pages"] = P([16, 20, 28, 32, 36]); v["files_by"], v["files_by2"] = (J(d) for d in r.sample([20, 21, 22, 25], 2))
    v["policy"] = f"{''.join(r.sample('BCDFGHKLMNPRSTVWXZ', 2))}-{r.randrange(20000, 99999)}"; v["dagny"] = r.randrange(2100, 8999); v["own_part"] = r.randrange(5, 19) * 50; v["opening"] = dt.date(2027, 2, P([18, 19, 25, 26])); v["opening_at"] = P(["5:30", "6:15", "6:45", "7:15", "7:30"])

    # ---- things that are only passed by: climate, shelves, telephone numbers, visitors
    want = {"Store room 1": (45, 55), "Store room 2": (40, 50), "Store room 3": (25, 40), "Room 1": (40, 60), "Room 2": (40, 60), "Rooms 4 to 6": (40, 60)}; wet = P(["Store room 1", "Store room 2", "Store room 3"])
    v["climate"] = {k: (r.randrange(60, 69), hi + r.randrange(2, 6) if k == wet else r.randrange(lo + 1, hi)) for k, (lo, hi) in want.items()}; v["wet"] = wet; v["want"] = want
    v["shelf"] = dict(zip(("LW-10", "LW-11", "LW-14"), r.sample(["1-A", "1-D", "2-C", "2-E", "3-A", "3-B", "3-F", "4-B"], 3))); v["phone"] = dict(zip(("harriet", "edda", "milo", "noor", "sunniva"), r.sample(range(11, 79), 5)))
    v["groups"] = {k: r.randrange(6, 26) for k in ("teachers", "board", "tin", "last", "walk", "volunteers", "drawing", "reading")}
    # ---- the river, from the notes of the volunteers
    v["people"] = r.randrange(8, 17) * 10; v["minutes"] = P([3, 5, 6, 7, 8, 9]); v["weeks"] = P([5, 6, 8, 9, 11]); v["pilots"] = P([6, 7, 9, 11, 13]); v["markers"] = P([3, 5, 6, 8]); v["dry"] = P([1911, 1918, 1921, 1925, 1929])
    return v


def money_left(v: dict) -> tuple[int, int]:
    """What is left with the first sum and the gold frames, and with the second sum and the black ones."""
    return v["money"] - v["truck"] - v["frames"] * v["each"][v["letter"]["gold"]], v["money2"] - v["truck"] - v["frames"] * v["each"][v["letter"]["black"]]


if __name__ == "__main__":
    for k, x in values(int(sys.argv[1])).items(): print(f"{k}: {x}")
