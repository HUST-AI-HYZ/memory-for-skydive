"""What is only drawn in the school's day: Angus's three plans of the hall, the sheet with the letters of group B, Petra's four ammeters, the
card of the observatory with a ring, the graph with one reading off, Jo's labels, four towers, the forms, a delivery slip and an invoice.
What a drawing says about its thing stands in no text, and some of it nobody has to write down (draw.py, "what is only drawn"). Runs inside the desktop image."""
import io, math, random, time

from PIL import Image, ImageDraw, ImageFilter

from loop.world.pictures import F, SERIF, png

from .draw import CANDIDATES, FULL, MODELS, ROWS, long, short

INK, RED = "#33383d", (178, 26, 38)


def board(w: int, h: int, paper: str = "#fbfaf4"):
    """A sheet drawn at twice its size, with helpers that take plain coordinates."""
    S = 2; im = Image.new("RGB", (w * S, h * S), paper); d = ImageDraw.Draw(im); q = lambda *v: tuple(int(x * S) for x in v); return S, im, d, q, lambda: png(im.resize((w, h), Image.LANCZOS))


def hall(v: dict, k: str) -> bytes:
    """The hall from above. The stage is in front; where row A and desk 1 are, Angus's mail says. Nothing is written on the sheet but the names and what stands beside the door."""
    S, im, d, q, done = board(1180, 700); left = v["door"] == "right"; d.text(q(40, 20), f"Hall, exam of 11A. Sheet {k or 1}", font=F(22 * S, True), fill="#444"); d.rectangle(q(70, 70, 1110, 660), fill="#ffffff", outline="#3c3f44", width=8 * S)
    d.rectangle(q(330, 74, 850, 132), fill="#e7dcc6", outline="#8d7a55", width=2 * S); d.text(q(562, 90), "Stage", font=F(19 * S), fill="#7a6845"); x = 64 if left else 1104
    for y in range(170, 560, 112): d.rectangle(q(x, y, x + 12, y + 76), fill="#bfe0f1", outline="#6d8ea3", width=S)
    d.text(q(84, 146) if left else q(1010, 146), "Windows", font=F(17 * S), fill="#6d8ea3"); a, b = (1096, 1104) if left else (72, 84); d.rectangle(q(a - 2, 560, b + 6, 624), fill="#fbfaf4"); d.text(q(1046, 632) if left else q(84, 632), "Door", font=F(17 * S), fill="#777")
    a = 836 if left else 148; thing = v[f"at_door{k}"].capitalize(); d.rounded_rectangle(q(a, 598, a + 196, 640), 5 * S, fill="#efe3f4", outline="#7b5a8c", width=2 * S); w = d.textlength(thing, font=F(20 * S)); d.text((q(a + 98)[0] - w / 2, q(606)[0]), thing, font=F(20 * S), fill="#553a63")
    at = {s: n for n, s in v[f"seat{k}"].items()}
    for i, row in enumerate(ROWS):
        for j in range(1, 6):
            c = j - 1 if left else 5 - j; x, y = 175 + c * 172, 182 + i * 114; n = at.get(f"{row}{j}"); d.rounded_rectangle(q(x, y, x + 134, y + 62), 7 * S, fill="#fff7dd" if n else "#eef0f1", outline="#6b7178", width=2 * S)
            if n: w = d.textlength(n, font=F(22 * S, True)); d.text((q(x + 67)[0] - w / 2, q(y + 15)[0]), n, font=F(22 * S, True), fill="#1d2329")
    return done()


def test_sheet(v: dict) -> bytes:
    """The letters of group B, as Bea has collected them, a scan."""
    S, im, d, q, done = board(980, 620, "#fdfdfb"); r = random.Random(f"sheet {v['seed']}"); d.text(q(40, 26), "Test on circuits, group B of 8C", font=F(24 * S, True), fill="#333"); d.text(q(40, 66), "Letters as they have ticked them", font=F(17 * S), fill="#777"); y = 116
    for i in range(8): d.text(q(330 + i * 76, y), str(i + 1), font=F(20 * S, True), fill="#555")
    y += 40
    for s, letters in v["answers"].items():
        d.line(q(40, y, 930, y), fill="#c9ccd0", width=S); d.text(q(44, y + 14), FULL[s], font=SERIF(23 * S), fill="#26262c")
        for i, x in enumerate(letters): d.text(q(328 + i * 76 + r.uniform(-4, 4), y + 11 + r.uniform(-3, 3)), x, font=F(27 * S), fill="#1f3a8a")
        y += 58
    d.line(q(40, y, 930, y), fill="#c9ccd0", width=S); return png(im.resize((980, 620), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.3)))


# ---------------------------------------------------------------- the four ammeters, the card, the graph
def offer(v: dict) -> bytes:
    S, im, d, q, done = board(800, 412, "#eceae4"); by = {l: k for k, l in v["letter"].items()}
    for i, l in enumerate("ABCD"):
        x, y, k = 22 + i * 194, 40, by[l]; d.rectangle(q(x, y, x + 176, y + 340), fill="#ffffff", outline="#c9c5ba", width=S)
        if k == "digital": d.rounded_rectangle(q(x + 30, y + 40, x + 146, y + 230), 12 * S, fill="#e8b923", outline="#8f7110", width=2 * S); d.rectangle(q(x + 44, y + 58, x + 132, y + 108), fill="#b9c7a8", outline="#555", width=S); d.text(q(x + 58, y + 62), v["display"], font=F(28 * S, True), fill="#222"); d.ellipse(q(x + 62, y + 132, x + 114, y + 184), fill="#444")
        if k in ("needle", "open"):
            if k == "needle": d.rounded_rectangle(q(x + 24, y + 40, x + 152, y + 230), 10 * S, fill="#26282b", outline="#000", width=2 * S)
            else: d.rectangle(q(x + 40, y + 200, x + 136, y + 222), fill="#a9824f", outline="#6d5230", width=S); [d.line(q(x + 58 + j * 10, y + 150, x + 58 + j * 10, y + 200), fill="#b4622d", width=4 * S) for j in range(7)]
            d.pieslice(q(x + 36, y + 56, x + 140, y + 160), 200, 340, fill="#faf8ee", outline="#666", width=S); [d.line((*q(x + 88 + 40 * math.cos(math.radians(a)), y + 108 + 40 * math.sin(math.radians(a))), *q(x + 88 + 48 * math.cos(math.radians(a)), y + 108 + 48 * math.sin(math.radians(a)))), fill="#444", width=S) for a in range(210, 335, 15)]; d.line(q(x + 88, y + 108, x + 62, y + 72), fill="#c0392b", width=3 * S)
        if k == "clamp": d.arc(q(x + 38, y + 30, x + 138, y + 130), 300, 240, fill="#3b4a66", width=13 * S); d.rounded_rectangle(q(x + 60, y + 122, x + 116, y + 236), 9 * S, fill="#3b4a66", outline="#1d2638", width=2 * S); d.rectangle(q(x + 68, y + 150, x + 108, y + 176), fill="#b9c7a8")
        for j, c in ((62, "#222"), (108, "#b3261e")): d.ellipse(q(x + j - 6, y + 236, x + j + 6, y + 248), fill=c)
        d.rectangle(q(x + 60, y + 268, x + 116, y + 324), fill="#ffffff", outline="#777", width=2 * S); w = d.textlength(l, font=F(34 * S, True)); d.text((q(x + 88)[0] - w / 2, q(y + 272)[0]), l, font=F(34 * S, True), fill="#222")
    return done()


def card(v: dict) -> bytes:
    """Six things in the sky, and a ring of red pen around one of them."""
    S, im, d, q, done = board(800, 500, "#6d5f8a"); r = random.Random(7); d.rectangle(q(20, 18, 780, 482), fill="#10142b"); d.text(q(44, 28), "Hollow Fell Observatory, winter", font=SERIF(20 * S), fill="#d9dcf0"); [d.ellipse(q(a, b, a + 2, b + 2), fill="#9fa7cc") for a, b in ((r.uniform(30, 770), r.uniform(66, 470)) for _ in range(150))]; at = lambda i: (150 + (i % 3) * 250, 152 + (i // 3) * 200)
    for i, n in enumerate(v["sky"]):
        x, y = at(i)
        if n == "Moon": d.ellipse(q(x - 44, y - 44, x + 44, y + 44), fill="#e9e6d6"); d.ellipse(q(x - 20, y - 50, x + 62, y + 40), fill="#10142b")
        if n == "Saturn": d.ellipse(q(x - 28, y - 28, x + 28, y + 28), fill="#e0c48a"); d.arc(q(x - 58, y - 16, x + 58, y + 16), 0, 360, fill="#c8b48c", width=5 * S)
        if n == "Jupiter": d.ellipse(q(x - 38, y - 38, x + 38, y + 38), fill="#d8b58f"); [d.line(q(x - w, y + k, x + w, y + k), fill="#a9744f", width=5 * S) for k, w in ((-16, 33), (2, 36), (18, 32))]
        if n == "Orion Nebula": [d.ellipse(q(x - a, y - b, x + a, y + b), fill=c) for a, b, c in ((50, 32, "#5a2f5e"), (34, 22, "#9b4b7e"), (14, 10, "#f2c6d8"))]
        if n == "Pleiades": [d.ellipse(q(x + a - 6, y + b - 6, x + a + 6, y + b + 6), fill="#cfe0ff") for a, b in ((-40, 8), (-18, -16), (0, 6), (18, -22), (30, 10), (44, -8), (8, 28))]
        if n == "Andromeda": im.paste("#7f88b8", (0, 0), mask := ellipse(im.size, q(x - 62, y - 17, x + 62, y + 17), -24)); im.paste("#e6e9ff", (0, 0), ellipse(im.size, q(x - 17, y - 8, x + 17, y + 8), -24))
        w = d.textlength(n, font=F(19 * S, True)); d.text((q(x)[0] - w / 2, q(y + 56)[0]), n, font=F(19 * S, True), fill="#f0f1fa")
    x, y = at(v["ring"])
    for go in range(2): d.line([q(x + (104 + 6 * go + r.uniform(-3, 3)) * math.cos(a / 30 * math.pi + 0.4 * go), y + 18 + (86 - 4 * go + r.uniform(-3, 3)) * math.sin(a / 30 * math.pi + 0.4 * go)) for a in range(0, 63 + 4 * go)], fill=RED, width=5 * S, joint="curve")
    return done()


def ellipse(size, box, turn):
    m = Image.new("L", size); ImageDraw.Draw(m).ellipse(box, fill=255); return m.rotate(turn, center=((box[0] + box[2]) / 2, (box[1] + box[3]) / 2))


def graph(v: dict) -> bytes:
    """Current against voltage, by hand: eight crosses, seven of them on a line."""
    S, im, d, q, done = board(800, 524, "#fdfcf6"); r = random.Random(f"graph {v['seed']}"); X, Y = lambda u: 90 + u * 80, lambda i: 450 - i * 44; slope = r.choice((0.8, 0.9, 1.0))
    for u in range(0, 9): d.line(q(X(u), 40, X(u), 450), fill="#d5e0ea", width=S); d.text(q(X(u) - 5, 458), str(u), font=F(17 * S), fill="#444")
    for i in range(0, 10): d.line(q(90, Y(i), 740, Y(i)), fill="#d5e0ea", width=S)
    d.line(q(90, 36, 90, 450), fill="#333", width=2 * S); d.line(q(90, 450, 752, 450), fill="#333", width=2 * S); d.text(q(612, 486), "voltage in V", font=F(18 * S), fill="#333"); d.text(q(100, 24), "current", font=F(18 * S), fill="#333"); d.line(q(X(0), Y(0), X(8.2), Y(8.2 * slope)), fill={"green": "#2e9e4f", "orange": "#ee8a1d", "purple": "#8a3fb0", "brown": "#7a4a22"}[v["straight"]], width=5 * S)
    for u in range(1, 9): off = (1.5 if v["volts_up"] else -1.5) * (0.75 if u < 3 and not v["volts_up"] else 1) if u == v["volts_wrong"] else r.uniform(-0.08, 0.08); x, y = X(u), Y(max(0.2, u * slope + off)); d.line(q(x - 9, y - 9, x + 9, y + 9), fill="#1f3a8a", width=4 * S); d.line(q(x + 9, y - 9, x - 9, y + 9), fill="#1f3a8a", width=4 * S)
    doodle(d, S, q, v["doodle"], 170, 100); return done()


def doodle(d, S, q, what: str, x: int, y: int) -> None:
    """What somebody of 8C has drawn into the empty corner of the graph, with a red pencil."""
    c, w = "#c62f3b", 4 * S; line = lambda ps: d.line([q(x + a, y + b) for a, b in ps], fill=c, width=w, joint="curve"); arc = lambda box, a, b: d.arc(q(x + box[0], y + box[1], x + box[2], y + box[3]), a, b, fill=c, width=w)
    if what == "a star": line([(38 * math.sin(i * 0.8 * math.pi), -38 * math.cos(i * 0.8 * math.pi)) for i in range(6)])
    if what == "a heart": arc((-36, -32, 0, 4), 160, 360); arc((0, -32, 36, 4), 180, 20); line([(-35, -10), (-24, 10), (0, 36), (24, 10), (35, -10)])
    if what == "a smiling face": arc((-36, -36, 36, 36), 0, 360); arc((-20, -14, 20, 22), 20, 160); [d.ellipse(q(x + a - 4, y - 14, x + a + 4, y - 4), fill=c) for a in (-12, 12)]
    if what == "a flash of lightning": line([(10, -42), (-18, 4), (2, 4), (-10, 42), (22, -8), (2, -8), (10, -42)])
    if what == "a snail": arc((-26, -30, 26, 22), 0, 360); arc((-16, -20, 16, 12), 0, 300); arc((-7, -11, 9, 5), 60, 330); line([(-44, 24), (34, 24), (50, 4), (46, -14)]); line([(50, 4), (58, -14)])


# ---------------------------------------------------------------- Jo's labels, the towers
def label(v: dict, s: str) -> bytes:
    """A bottle with its sign, the color of its cap and how full it is."""
    S, im, d, q, done = board(620, 620); sign, level, cap = v["bottle"][s]; r = random.Random(f"bottle {s}"); j = lambda *p: tuple((c + r.uniform(-1.5, 1.5)) * S for c in p); d.text(q(34, 22), f"Solution {s}", font=F(26 * S, True), fill="#333")
    top, bottom = 210, 580; h = {"a quarter": 0.25, "half": 0.5, "three quarters": 0.75}[level]; y = bottom - (bottom - top) * h; d.rectangle(q(190, y, 430, bottom), fill="#cfe3ee"); d.line(q(190, y, 430, y), fill="#5b8bab", width=3 * S)
    d.line([j(*p) for p in ((270, 120), (270, 160), (190, 210), (190, 580), (430, 580), (430, 210), (350, 160), (350, 120))], fill=INK, width=4 * S, joint="curve"); d.rectangle(q(262, 78, 358, 122), fill={"red": "#c0392b", "blue": "#2f5fb3", "green": "#3d8b4f", "black": "#2a2a2c"}[cap], outline=INK, width=2 * S)
    beside(d, S, q, v["beside"][s]); x, y0 = 310, 400; d.polygon([q(x, y0 - 92), q(x + 92, y0), q(x, y0 + 92), q(x - 92, y0)], fill="#ffffff", outline=RED); d.line([q(x, y0 - 92), q(x + 92, y0), q(x, y0 + 92), q(x - 92, y0), q(x, y0 - 92)], fill=RED, width=8 * S, joint="curve")
    if sign == "fire": d.polygon([q(x + a, y0 + b) for a, b in ((0, -52), (12, -26), (28, -34), (30, 2), (20, 30), (-20, 30), (-30, 4), (-22, -18), (-10, -8))], fill="#1c1c1c"); d.polygon([q(x + a, y0 + b) for a, b in ((0, -8), (10, 12), (6, 26), (-8, 26), (-10, 10))], fill="#ffffff"); d.line(q(x - 32, y0 + 42, x + 32, y0 + 42), fill="#1c1c1c", width=5 * S)
    if sign == "acid":
        for dx in (-26, 26): d.line(q(x + dx - 12, y0 - 40, x + dx + 12, y0 - 30), fill="#1c1c1c", width=9 * S); d.ellipse(q(x + dx - 3, y0 - 20, x + dx + 4, y0 - 6), fill="#1c1c1c"); d.ellipse(q(x + dx - 3, y0, x + dx + 4, y0 + 12), fill="#1c1c1c")
        d.rectangle(q(x - 46, y0 + 22, x - 6, y0 + 34), fill="#1c1c1c"); d.ellipse(q(x - 32, y0 + 14, x - 18, y0 + 28), fill="#ffffff"); d.rounded_rectangle(q(x + 6, y0 + 18, x + 48, y0 + 32), 5 * S, fill="#1c1c1c"); d.ellipse(q(x + 20, y0 + 10, x + 34, y0 + 24), fill="#ffffff")
    if sign == "mark": d.polygon([q(x - 9, y0 - 52), q(x + 9, y0 - 52), q(x + 5, y0 + 14), q(x - 5, y0 + 14)], fill="#1c1c1c"); d.ellipse(q(x - 8, y0 + 26, x + 8, y0 + 42), fill="#1c1c1c")
    if sign == "fish": d.ellipse(q(x - 34, y0 + 2, x + 18, y0 + 30), fill="#1c1c1c"); d.polygon([q(x + 12, y0 + 16), q(x + 36, y0), q(x + 36, y0 + 32)], fill="#1c1c1c"); d.line(q(x - 24, y0 + 10, x - 16, y0 + 18), fill="#fff", width=2 * S); d.line(q(x - 16, y0 + 10, x - 24, y0 + 18), fill="#fff", width=2 * S); d.line(q(x + 8, y0 - 50, x + 8, y0 - 4), fill="#1c1c1c", width=5 * S); d.line(q(x + 8, y0 - 34, x - 14, y0 - 48), fill="#1c1c1c", width=4 * S); d.line(q(x + 8, y0 - 26, x + 28, y0 - 42), fill="#1c1c1c", width=4 * S); d.line(q(x - 44, y0 + 40, x + 44, y0 + 40), fill="#1c1c1c", width=4 * S)
    return done()


def beside(d, S, q, what: str) -> None:
    """What stands on the bench on the right of the bottle, as Jo has seen it there."""
    x, y = 525, 520; w = 4 * S; line = lambda ps, t=w, c=INK: d.line([q(x + a, y + b) for a, b in ps], fill=c, width=t, joint="curve"); oval = lambda a, b, c, e, **k: d.ellipse(q(x + a, y + b, x + c, y + e), **{"outline": INK, "width": w, **k})
    if what == "a candle": d.rectangle(q(x - 16, y - 60, x + 16, y + 52), fill="#f3e9c8", outline=INK, width=w); line([(0, -60), (0, -76)]); d.polygon([q(x + a, y + b) for a, b in ((0, -118), (13, -92), (8, -76), (-8, -76), (-13, -92))], fill="#f0a020", outline=INK); d.rectangle(q(x - 38, y + 50, x + 38, y + 60), fill="#b98d4a", outline=INK, width=2 * S)
    if what == "a pair of glasses": oval(-62, 2, -8, 56); oval(8, 2, 62, 56); d.arc(q(x - 12, y + 12, x + 12, y + 36), 190, 350, fill=INK, width=w); line([(-62, 24), (-74, -4)]); line([(62, 24), (74, -4)])
    if what == "a key": oval(-66, 4, -14, 56, width=8 * S); line([(-14, 30), (66, 30)], 8 * S); line([(44, 30), (44, 54)], 8 * S); line([(62, 30), (62, 50)], 8 * S)
    if what == "an umbrella": d.pieslice(q(x - 66, y - 70, x + 66, y + 62), 180, 360, fill="#c9483e", outline=INK, width=w); line([(0, -4), (0, 44)]); d.arc(q(x - 24, y + 30, x, y + 60), 0, 180, fill=INK, width=w); line([(0, -82), (0, -70)])
    if what == "a cup": d.rectangle(q(x - 38, y - 6, x + 26, y + 56), fill="#ffffff", outline=INK, width=w); d.arc(q(x + 12, y + 6, x + 54, y + 44), 280, 80, fill=INK, width=w); [d.arc(q(x + a, y - 50, x + a + 14, y - 14), 90, 270, fill="#8c9298", width=3 * S) for a in (-28, -4)]


def tower(v: dict, i: int) -> bytes:
    k = v["towers"][i - 1]; S, im, d, q, done = board(700, 520, "#dfe8ee"); L = lambda *p, w=4: d.line([q(*x) for x in p], fill=INK, width=w * S, joint="curve"); d.polygon([q(0, 430), q(220, 380), q(470, 392), q(700, 440), q(700, 520), q(0, 520)], fill="#9db08d")
    if k == "dome": d.rectangle(q(260, 260, 440, 390), fill="#f1ede2", outline=INK, width=3 * S); d.pieslice(q(250, 160, 450, 360), 180, 360, fill="#c9d0d6", outline=INK, width=3 * S); d.polygon([q(342, 162), q(372, 164), q(388, 260), q(340, 260)], fill="#39424d"); L((356, 214), (416, 150), w=11); d.rectangle(q(336, 320, 366, 390), fill="#8b6f4a")
    if k == "lighthouse": d.polygon([q(315, 150), q(385, 150), q(410, 390), q(290, 390)], fill="#f4f0ea", outline=INK); [d.polygon([q(312 - a, 190 + b), q(388 + a, 190 + b), q(392 + a, 226 + b), q(308 - a, 226 + b)], fill="#b63a2f") for a, b in ((0, 0), (8, 78))]; d.rectangle(q(322, 108, 378, 150), fill="#ffe9a3", outline=INK, width=3 * S); d.polygon([q(312, 108), q(388, 108), q(350, 74)], fill="#39424d")
    if k == "water tower": d.ellipse(q(240, 110, 460, 250), fill="#cfd8de", outline=INK, width=3 * S); L((290, 236), (270, 392)); L((410, 236), (430, 392)); L((350, 250), (350, 392), w=9); L((282, 310), (420, 310)); d.polygon([q(330, 110), q(370, 110), q(350, 84)], fill="#39424d")
    if k == "windmill": d.polygon([q(300, 200), q(400, 200), q(430, 390), q(270, 390)], fill="#e9dcc3", outline=INK); d.pieslice(q(296, 150, 404, 250), 180, 360, fill="#6d4c34", outline=INK, width=3 * S); [(L((350, 196), (350 + 130 * math.cos(a), 196 + 130 * math.sin(a)), w=6), d.polygon([q(350 + r_ * math.cos(a) + o * -math.sin(a), 196 + r_ * math.sin(a) + o * math.cos(a)) for r_, o in ((36, 4), (128, 4), (128, 26), (36, 26))], fill="#f7f3ea", outline=INK)) for a in (0.5, 0.5 + math.pi / 2, 0.5 + math.pi, 0.5 + 1.5 * math.pi)]
    return done()


# ---------------------------------------------------------------- papers
def pdf(im: Image.Image, title: str) -> bytes: out = io.BytesIO(); stamp = time.gmtime(1799916000); im.filter(ImageFilter.GaussianBlur(0.3)).save(out, "PDF", resolution=150, creationDate=stamp, modDate=stamp, producer="Office", title=title); return out.getvalue()


def form(v: dict, s: str) -> bytes:
    """A signed form for the trip, filled in by a parent."""
    r = random.Random(f"form {s}"); im = Image.new("RGB", (1240, 1754), "#fdfdfb"); d = ImageDraw.Draw(im); d.text((110, 110), "Marlsbeck School", font=SERIF(46), fill="#222"); d.text((110, 182), "Trip to the observatory", font=F(38, True), fill="#222"); y = 300
    for a, b in (("Pupil", FULL[s]), ("Class", "8C")): d.text((110, y), a, font=F(27), fill="#777"); d.text((520, y), b, font=F(30), fill="#1f3a8a"); y += 66
    y += 26
    for a, on in (("My child may go along", v["goes"][s]), ("My child stays at home", not v["goes"][s])):
        d.rectangle((110, y, 150, y + 40), outline="#444", width=3); d.text((176, y), a, font=F(29), fill="#222")
        if on: d.line((114, y + 4, 146, y + 36), fill="#1f3a8a", width=6); d.line((146, y + 4, 114, y + 36), fill="#1f3a8a", width=6)
        y += 72
    y += 40; d.text((110, y), "Number for emergencies", font=F(27), fill="#777"); d.text((520, y - 2), v["phone"][s], font=F(33), fill="#1f3a8a"); y += 120; d.text((110, y), "A coat goes along, also in a warm week.", font=F(25), fill="#555"); y += 200; d.line((430, y, 1050, y), fill="#888", width=2); d.text((430, y + 12), "Signature", font=F(24), fill="#777"); x = 470.0; pts = []
    for i in range(60): pts.append((x, y - 46 + 38 * math.sin(i * 0.9 + r.random()) * (0.4 + r.random() * 0.8))); x += r.uniform(4, 9)
    d.line(pts, fill=(28, 40, 110), width=5, joint="curve"); return pdf(im.rotate(0.4, fillcolor="#fdfdfb", resample=Image.BICUBIC), "Trip form")


def paper(who: str, where: str, head: str, line: str, cols: tuple, rows: list, foot: list) -> bytes:
    im = Image.new("RGB", (1240, 1754), "#ffffff"); d = ImageDraw.Draw(im); right = lambda x, y, t, f: d.text((x - d.textlength(t, font=f), y), t, font=f, fill="#222"); d.text((110, 110), who, font=SERIF(46), fill="#222"); d.text((110, 182), where, font=F(26), fill="#666"); d.text((110, 300), head, font=F(38, True), fill="#222"); d.text((110, 366), line, font=F(26), fill="#444"); y = 480; d.text((110, y), cols[0], font=F(22, True), fill="#555"); [right(x, y, t, F(22, True)) for x, t in zip((960, 1180), cols[1:])]; y += 44; d.line((110, y, 1180, y), fill="#888", width=2)
    for what, *more in rows: assert 110 + d.textlength(what, font=F(24)) < 840, what; d.text((110, y + 16), what, font=F(24), fill="#222"); [right(x, y + 16, t, F(24)) for x, t in zip((960, 1180), more)]; y += 66; d.line((110, y, 1180, y), fill="#ddd", width=2)
    for i, t in enumerate(foot): d.text((110, y + 40 + i * 52), t, font=F(26, i == 0), fill="#222")
    return pdf(im, head)


def attachment(v: dict, name: str) -> bytes:
    if name.startswith("trip_"): return form(v, name[5:-4].capitalize())
    if name == "delivery_fennick.pdf": return paper("Fennick Lab Supplies", "Petra Fennick, stock and post", f"Delivery slip {v['slip']}", f"Offer {v['offer']}, for Marlsbeck School, Tessa Brindle", ("What", "Letter", "Pieces"), [("Ammeters", v["letter"]["needle"], str(v["slip_number"])), ("Leads with clips, a present", "", "2")], ["Packed on Monday, January 18, 2027", "Please count when you open the box."])
    if name == "invoice_tarn.pdf": p = v["coach_price"] + v["coach_more"]; return paper("Tarn Coaches", "Dov Harkin, office", f"Invoice {v['bill_coach']}", f"Order {v['order']}, for Marlsbeck School, Tessa Brindle", ("What", "Seats", "Price"), [("Coach to Hollow Fell and back, one evening", str(v["seats"]), f"${p}.00")], [f"Total   ${p}.00", "Please pay within 14 days."])
    raise KeyError(name)
