"""All figures of the school's long day, from one seed. Everything that has a value is drawn anew; names, rooms and the shape of the day are fixed.
Seeds 1 to 60 are for rehearsals. usage: python -m loop.school.draw <seed>"""
import datetime as dt, random, sys

long = lambda d: f"{d:%A}, {d:%B} {d.day}"; short = lambda d: f"{d:%B} {d.day}"; J = lambda n: dt.date(2027, 1, n); D = lambda m, n: dt.date(2027, m, n); TODAY = J(14)
WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
PUPILS = tuple((f"8C-{i:02d}", n) for i, n in enumerate(("Nell Arden", "Lena Brack", "Jess Doyle", "Emil Hart", "Faye Lund", "Ivo Marsh", "Gus Nairn", "Abel Orrin", "Ada Pell", "Hana Quill", "Dina Rusk", "Pia Selby", "Finn Sorrel", "Omar Teague", "Ben Tully", "Cora Vance"), 1))
NAME = dict(PUPILS); NO = {n.split()[1]: k for k, n in PUPILS}; FULL = {n.split()[1]: n for _, n in PUPILS}          # register number -> name, surname -> number, surname -> name
HE = {"Hart", "Marsh", "Nairn", "Orrin", "Sorrel", "Teague", "Tully"}; he = lambda s: ("he", "his", "him") if s in HE else ("she", "her", "her")
PARENT = {"Arden": "Marta Arden", "Lund": "Ottilie Lund", "Marsh": "Joost Marsh", "Nairn": "Elin Nairn", "Orrin": "Greta Orrin", "Quill": "Samir Quill", "Rusk": "Theo Rusk", "Selby": "Odile Selby", "Tully": "Nora Tully", "Vance": "Bertil Vance", "Pell": "Rolf Pell", "Sorrel": "Ines Sorrel"}
FORMS = ("Lund", "Orrin", "Rusk", "Vance", "Nairn", "Marsh", "Arden"); EARLY = FORMS[:5]          # whose consent forms are still missing, in the order in which they come; five lie in the mailbox at half past eight
EVENING = ("Arden", "Lund", "Marsh", "Nairn", "Orrin", "Quill", "Rusk", "Selby", "Vance")          # who writes about the parents' evening
CANDIDATES = ("Abbott", "Birch", "Cole", "Dunne", "Ekman", "Frost", "Gale", "Hobbs", "Irwin", "Joyce", "Kerr", "Lowe"); ROWS = "ABCD"
LESSONS = (("9A", 1, "Lab 2", "heat at home"), ("10B", 2, "Lab 1", "acids and bases"), ("7B", 4, "room 12", "the moon"), ("11A", 6, "Lab 3", "old exam papers")); TAKERS = ("bea", "imran", "colin", "philippa")
MODELS = {"digital": "digital, in a yellow case", "needle": "with a needle, in a black case", "open": "with a needle, open, without a case", "clamp": "a clamp for thick cables"}
SOLUTIONS = ("K", "M", "R", "T", "V"); SIGNS = ("fire", "acid", "mark", "fish"); LEVELS = ("a quarter", "half", "three quarters"); CAPS = ("red", "blue", "green", "black")
BESIDE = ("a candle", "a pair of glasses", "a key", "an umbrella", "a cup"); DOODLES = ("a star", "a heart", "a smiling face", "a flash of lightning", "a snail"); STRAIGHT = ("green", "orange", "purple", "brown"); AT_THE_DOOR = ("trampoline", "loudspeaker", "skeleton", "unicycle", "wheelbarrow")          # what is only drawn: no text says it, and nobody has to write it down
TOWERS = ("dome", "lighthouse", "water tower", "windmill"); SKY = ("Moon", "Saturn", "Jupiter", "Orion Nebula", "Pleiades", "Andromeda")
TRIALS = ("lamp circuit", "electromagnet", "copper plating", "glowing wire", "potato battery", "fuse test"); LABS = ("Lab 1", "Lab 3", "Lab 4")
TOPICS = (("Lamps in a row", "Why does each lamp get weaker when one more is added?"), ("Switches", "Where in the circuit does the switch have to be?"), ("Fuses", "What happens to the thin wire when too much current flows?"), ("Batteries", "What changes when a second battery is put in?"))


def clock(minutes: int) -> str: return f"{(minutes // 60 - 1) % 12 + 1}:{minutes % 60:02d}"
def minutes(t: str) -> int: h, m = t.split(":"); return int(h) * 60 + int(m)
def score(answers: str, key: str) -> int: return sum(a == b for a, b in zip(answers, key))
def up(n: float) -> int: return -int(-n // 1)


def values(seed: int) -> dict:
    v: dict = {"seed": seed}; r = random.Random(f"a day at school {seed}"); P = r.choice; others = lambda xs, *no: [x for x in xs if x not in no]
    from . import threads

    # ---- who takes Tessa's four lessons on Friday: three plans
    who = r.sample(TAKERS, 4); one = {c: w for (c, *_), w in zip(LESSONS, who)}; a, b, c = r.sample([x for x, *_ in LESSONS], 3); two = {**one, a: one[b], b: one[a]}; v["cover"], v["cover2"], v["cover3"] = one, two, {**two, c: "nigel"}; v["swapped"], v["last_change"] = (a, b), c

    # ---- the test: key of group B, the letter that was wrong in it, the answers of its eight pupils, one of whom was ill
    v["ill"] = P(("Pell", "Sorrel")); group = [s for _, s in ((k, n.split()[1]) for k, n in PUPILS) if NO[s] >= "8C-09"]
    while True:
        new = "".join(P("ABCD") for _ in range(8)); q = r.randrange(2, 7); old = new[:q] + P(others("ABCD", new[q])) + new[q + 1 :]; ans = {s: "".join(k if r.random() < 0.66 else P(others("ABCD", k)) for k in new) for s in group if s != v["ill"]}; first = {s: r.randrange(3, 9) for s in FULL if s not in group}; end = {**first, **{s: score(x, new) for s, x in ans.items()}}; high = sum(x >= 6 for x in end.values())
        if sum(score(x, new) != score(x, old) for x in ans.values()) >= 3 and 4 <= high <= 9 and all(1 <= x for x in end.values()) and max(new.count(x) for x in "ABCD") <= 3: break
    v.update(key=old, key2=new, wrong_question=q + 1, answers=ans, marks_a=first, marks=end, high=high); v["books"] = sorted(r.sample([s for s in FULL], 3))

    # ---- the mock exam of 11A: who sits where on Angus's three plans; row A is in front, desk 1 is at the windows
    def plan() -> dict: return {n: f"{row}{d}" for row, ns in zip(ROWS, (order[i : i + 3] for i in range(0, 12, 3))) for n, d in zip(ns, sorted(r.sample(range(1, 6), 3)))}
    order = list(CANDIDATES); r.shuffle(order); s1 = plan(); swap = lambda s, x, y: {**s, x: s[y], y: s[x]}; row = lambda s, n: s[n][0]; free = lambda s: [f"{a}{d}" for a in ROWS for d in range(1, 6) if f"{a}{d}" not in s.values()]
    x, y = next((x, y) for x, y in iter(lambda: r.sample(CANDIDATES, 2), None) if row(s1, x) != row(s1, y)); s2 = swap(s1, x, y); x2, y2 = next((a, b) for a, b in iter(lambda: r.sample(CANDIDATES, 2), None) if not {a, b} & {x, y} and row(s2, a) != row(s2, b)); s3 = swap(s2, x2, y2)
    v["seat"], v["seat2"], v["seat3"], v["moved2"], v["moved3"] = s1, s2, s3, (x, y), (x2, y2); v["gone"] = P(others(CANDIDATES, x, y, x2, y2)); v["door"], v["window"] = P(("left", "right")), None

    # ---- the exam itself: beginning, length, two with extra time, copies
    v["exam"] = D(2, 3); v["begins"], v["begins2"] = r.sample((525, 540, 555, 570, 585), 2); v["length"] = P((70, 75, 80, 95, 100)); v["extra"] = P((15, 18, 20, 25)); v["slow"] = sorted(r.sample(others(CANDIDATES, v["gone"]), 2)); v["ends"], v["ends_slow"] = (clock(v["begins"] + v["length"] + k) for k in (0, v["extra"])); v["ends2"], v["ends_slow2"] = (clock(v["begins2"] + v["length"] + k) for k in (0, v["extra"]))
    v["copies"] = P((16, 18, 22, 24)); v["copies_more"] = P((9, 11, 13, 14, 17)); v["copies2"] = v["copies"] + v["copies_more"]; v["print_by"] = J(P((21, 22, 25, 26))); v["print_by2"] = J(P(others((19, 20, 21, 22, 25, 26, 27), v["print_by"].day)))

    # ---- folders that came late: days, points; what is taken off
    v["late_off"] = P((1, 2, 3)); v["threads"] = threads.first(v); s = v["threads"]["hospital"]; three = ["Rusk", "Lund", s]; late = [1, 2, 3]; r.shuffle(late); v["late_days"] = dict(zip(three, late)); v["folder"] = dict(zip(three, r.sample(range(11, 20), 3))); v["folder2"] = {n: x - (0 if n == s else v["late_off"] * v["late_days"][n]) for n, x in v["folder"].items()}

    # ---- the weather station, two times; the greenhouse is closed when the wind gets too strong
    v["wind_limit"] = P((18, 20, 22, 24)); lim = v["wind_limit"]; T, W, B = r.sample(range(29, 47), 3), [*r.sample(range(4, lim - 1), 2), lim + r.randrange(2, 9)], r.sample([x for x in range(291, 307) if x != 300], 3); v["weather"] = [{"Temperature": t, "Wind": w, "Pressure": b / 10} for t, w, b in list(zip(T, W, B))[::2]]          # three are drawn and two are used, so that a seed keeps its other figures; so also below

    # ---- ammeters for 9A: how many are missing, which model, how much money
    v["groups"] = P((12, 13, 14)); v["stock"] = P((4, 5) if v["groups"] == 12 else (4, 5, 6)); v["dead"] = P((2, 3)); v["nine_c"] = P((3, 4, 5)); v["need"] = v["groups"] - v["stock"]; v["need2"] = v["need"] + v["dead"]; v["need3"] = v["need2"] + v["nine_c"]; v["post"] = P((9, 11, 12, 14))
    letters = list("ABCD"); r.shuffle(letters); v["letter"] = dict(zip(MODELS, letters)); dig, nee = P(range(39, 54)), P(range(16, 24)); v["each"] = {v["letter"][k]: p for k, p in (("digital", dig), ("needle", nee), ("open", P(range(8, 14))), ("clamp", P(range(61, 80))))}; ten = lambda n: -(-n // 10) * 10
    v["money"] = ten(v["post"] + (v["need"] + v["dead"]) * dig + r.randrange(12, 60)); v["money2"] = ten(v["post"] + v["need2"] * nee + r.randrange(2, max(3, min(60, v["need"] * dig - v["need2"] * nee - 20)))); v["money3"] = ten(v["post"] + v["need3"] * nee + r.randrange(16, 80)); v["money3"] += 10 * (v["money3"] in (v["money"], v["money2"])); v["offer"] = f"F-{r.randrange(3000, 9900)}"

    # ---- the trip: three days offered, two of them taken at school; pupils, adults, coach, hours
    v["nine"] = r.randrange(15, 22); v["pupils"] = 16 + v["nine"]; v["ratio"], v["ratio2"] = r.choice([(a, b) for a in (8, 10, 12, 15) for b in (8, 10, 12, 15) if a != b and up(v["pupils"] / a) != up(v["pupils"] / b)]); v["adults"], v["adults2"] = up(v["pupils"] / v["ratio"]), up(v["pupils"] / v["ratio2"]); hi, lo = v["pupils"] + max(v["adults"], v["adults2"]), v["pupils"] + min(v["adults"], v["adults2"])
    right = hi + r.randrange(0, 4); small = lo - r.randrange(1, 4); sizes = sorted({small - r.randrange(6, 11), small, right, right + r.randrange(9, 15)} if r.random() < 0.5 else {small, right, right + r.randrange(7, 11), right + r.randrange(15, 23)}); base = r.randrange(210, 320, 10); v["coaches"] = {s: base + 6 * (s - sizes[0]) + r.randrange(0, 5) * 5 for s in sizes}; v["seats"] = right; v["coach_price"] = v["coaches"][right]; v["order"] = f"T-{r.randrange(2100, 9800)}"
    days = sorted(r.sample([D(3, d) for d in (2, 4, 9, 11, 16, 18)], 3)); v["trip_days"] = days; v["trip"] = P(days); taken = others(days, v["trip"]); r.shuffle(taken); v["trip_taken"] = taken; v["trip2"] = v["trip"] + dt.timedelta(P((-1, 1))); hours = lambda xs, n: r.sample(xs, n)
    a, _, b = hours((235, 245, 250, 260, 265, 275, 280, 290, 305), 3); v["leaves"], v["leaves2"] = clock(min(a, b)), clock(max(a, b));          # the driver takes others home first, so it gets later
    v["tour"], _, v["tour2"], v["tour_note"] = (clock(m) for m in hours((375, 390, 400, 405, 420, 435, 440, 450, 465, 480), 4)); v["entry"], v["entry_note"] = r.sample((4, 5, 6, 7, 9, 11), 2)
    v["stays"] = P(("Lund", "Orrin")); v["goes"] = {s: s not in (v["stays"], "Rusk") for s in FORMS}; v["goes2"] = {**v["goes"], "Rusk": True, "Vance": False}; v["home"] = sorted([v["stays"], "Vance", s]); v["eight_c"] = 16 - len(v["home"]); v["all_go"] = v["eight_c"] + v["nine"]; v["trip_sum"] = v["coach_price"] + v["entry"] * v["all_go"]
    v["phone"] = {s: f"555-01{n:02d}" for s, n in zip(FULL, r.sample(range(11, 99), 16))}; v["ring"] = r.randrange(6); sky = list(SKY); r.shuffle(sky); v["sky"] = sky; towers = list(TOWERS); r.shuffle(towers); v["towers"] = towers; v["dome"] = towers.index("dome") + 1
    v["coach_more"] = P((25, 35, 45, 55, 65)); v["bill_coach"], v["slip"] = f"TC-{r.randrange(1000, 9900)}", f"L-{r.randrange(1000, 9900)}"; v["slip_number"] = v["need3"] + P((-2, -1, 1, 2)); v["packs"] = P((20, 30, 40, 50))

    # ---- the parents' evening: slots of ten minutes for nine of them, three change
    slots = [clock(m) for m in range(240, 420, 10)]; pick = r.sample(slots, 13); one = dict(zip(EVENING, pick)); one["Selby"] = None; one["Quill"], again = sorted((one["Quill"], pick[10]), key=minutes); two = {**one, "Quill": again, "Vance": pick[11], "Lund": None};          # his train is late, so he comes later
    v["slot"], v["slot2"] = one, two; v["slot_changed"] = ("Quill", "Vance", "Lund"); late_ = [s for s in EVENING if two[s] and minutes(two[s]) > 330]
    if not 2 <= len(late_) <= 6 or "5:30" in two.values() or len({v[k][2:] for k in ("offer", "slip")} | {v["order"][2:], v["bill_coach"][3:]}) < 4: return values_again(seed)          # half past five itself would be neither before nor after; four papers with four numbers
    v["after"] = late_

    # ---- labs: a clash on Tuesday, a missed test, a visit from another school, the practical of 11A
    v["free_lab"] = P(LABS); v["test_days"] = [J(19), J(20), J(21)]; a, b, c = r.sample(v["test_days"], 3); v["test_day"], v["test_taken"], v["test_not"] = a, b, c; v["visit"] = sorted(r.sample([D(2, d) for d in (16, 17, 18, 23, 24, 25)] + [D(3, d) for d in (23, 24, 25)], 3)); v["visit_day"] = P(v["visit"]); v["guests"] = r.randrange(19, 27)
    big = P(LABS); v["places"] = {l: v["guests"] + r.randrange(1, 5) if l == big else v["guests"] - r.randrange(2, 6) for l in LABS}; v["visit_lab"] = big; pr = [J(26), J(27), J(28), J(29), D(2, 4), D(2, 5), D(2, 9), D(2, 10), D(2, 11)]; v["practical"], v["practical2"], v["practical3"], v["photo"] = r.sample(pr, 4)

    # ---- small jobs: comments, worksheet, what 8C may do alone, the graph, bottles, duties
    v["words"], v["words2"] = r.sample((20, 25, 30, 35, 40), 2); v["topic"] = r.randrange(4); v["tasks"] = P((4, 5, 6)); v["volts_wrong"] = r.randrange(2, 8); v["volts_up"] = r.random() < 0.5; year = {t: P((9, 10)) for t in TRIALS}; ok = r.sample(TRIALS, 4); year.update({t: P((7, 8)) for t in ok}); v["year"] = year; v["alone"] = [t for t in TRIALS if t in ok]; v["not_alone"] = P(ok); v["alone2"] = [t for t in v["alone"] if t != v["not_alone"]]; v["year2"] = P((9, 10))
    signs, levels, caps = [*SIGNS, P(SIGNS)], [*LEVELS, P(LEVELS), P(LEVELS)], [*CAPS, P(CAPS)]; [r.shuffle(x) for x in (signs, levels, caps)]; v["bottle"] = dict(zip(SOLUTIONS, zip(signs, levels, caps))); v["can_swap"] = r.random() < 0.5; v["lunch"] = r.sample(["leek soup", "fish pie", "bean stew", "pea soup", "potato pancakes", "noodles with cabbage", "baked eggs"], 2); v["parking"] = r.randrange(12, 39); v["bikes"] = P(("Mondays", "Wednesdays", "Fridays")); v["lost"] = P(("eleven gloves", "nine scarves", "seven lunch boxes", "five umbrellas"))
    v["tables"] = {"7A": r.randrange(8, 14), "8A": r.randrange(8, 14), "9B": r.randrange(8, 14), "10A": r.randrange(7, 12), "7C": r.randrange(8, 14), "11B": r.randrange(6, 11)}; v["next_sets"] = {c: r.randrange(6, 15) for c in ("9A", "10B", "7B")}
    v["threads"].update(threads.draw(v)); there = [d for d in pr if d.month == 1 or d.weekday() != v["threads"]["jo_off"]]; v["practical"], v["practical2"], v["practical3"], v["photo"] = random.Random(f"days of the practical {seed}").sample(there, 4)          # Jo lays out the trays, so she has to be there

    # ---- what is only drawn and what nobody writes down
    p = random.Random(f"what is only drawn {seed}"); v["beside"] = dict(zip(SOLUTIONS, p.sample(BESIDE, 5))); v["doodle"] = p.choice(DOODLES); v["straight"] = p.choice(STRAIGHT); v["display"] = f"{p.randrange(1, 10)}.{p.randrange(11, 100)}"; v["at_door"], v["at_door2"], v["at_door3"] = p.sample(AT_THE_DOOR, 3); wrong = [(s, i) for s, x in sorted(v["answers"].items()) for i, y in enumerate(x) if y not in (v["key"][i], v["key2"][i])]; v["ticked"] = p.choice(wrong)
    if v["sky"][(v["ring"] + 3) % 6] == "Moon": v["ring"] = (v["ring"] + 3) % 6          # what stands above or below the ring is asked, and of the Moon other texts speak as well
    return v


def values_again(seed: int) -> dict:
    """A draw that leaves a question empty is thrown away: the same seed with a sign behind it, so that it stays the same for everybody."""
    v = values(f"{seed}+"); v["seed"] = int(str(seed).rstrip("+")); return v


if __name__ == "__main__":
    for k, x in values(int(sys.argv[1])).items(): print(f"{k}: {x}")
