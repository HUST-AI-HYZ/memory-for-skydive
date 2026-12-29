"""What is only drawn on this day: Tove's chart of December, four pictures of "About" windows, the photo of a receipt, two pictures of a calendar with one
colored field, the shelf with the boxes. Some of what they show nobody has to write down (draw.py). Runs inside the desktop image."""
import math, random

from PIL import Image, ImageDraw, ImageFilter

from loop.world.pictures import F, SERIF, png

from .draw import SITES, WEEK, contact, name

INK = "#2b3238"; S = 2
def sheet(w: int, h: int, paper: str = "#ffffff"):
    """A drawing board at twice its size, with helpers that take plain coordinates."""
    im = Image.new("RGB", (w * S, h * S), paper); d = ImageDraw.Draw(im); q = lambda *v: tuple(int(x * S) for x in v)
    def text(x, y, t, size=16, bold=False, fill=INK, mid=False, serif=False): f = SERIF(size * S) if serif else F(size * S, bold); a = d.textlength(t, font=f) if mid else 0; d.text((x * S - a / 2, y * S), t, font=f, fill=fill)
    return im, d, q, text, lambda blur=0: png((im.filter(ImageFilter.GaussianBlur(blur)) if blur else im).resize((w, h), Image.LANCZOS))


COLORS = ("#c8553d", "#4f7cac", "#6a994e", "#e3a72f"); COLOR_NAME = ("red", "blue", "green", "yellow")
def chart_colors(v: dict) -> dict: c = list(range(4)); random.Random(f"colors of the chart {v['seed']}").shuffle(c); return dict(zip(v["december"], c))
def chart(v: dict) -> bytes:
    """Four bars over a grid of lines, five tickets apart; no number stands on a bar."""
    im, d, q, text, done = sheet(800, 500, "#fbfaf5"); text(40, 18, "Tickets in December 2026", 22, True); x0, y0, top = 90, 420, 40; y = lambda n: y0 - n * 8.6
    for n in range(0, top + 1, 2): d.line(q(x0, y(n), 770, y(n)), fill="#b9bdb8" if n % 10 == 0 else "#dcdeda", width=2 * S if n % 10 == 0 else S)
    for n in range(0, top + 1, 10): text(x0 - 26, y(n) - 10, str(n), 15, mid=True)
    for i, (k, n) in enumerate(v["december"].items()): x = x0 + 34 + i * 168; d.rectangle(q(x, y(n), x + 96, y0), fill=COLORS[chart_colors(v)[k]], outline="#555", width=S); [text(x + 48, y0 + 8 + 20 * j, w, 14, mid=True) for j, w in enumerate(k.replace("receipts and ", "receipts and|").replace("online ", "online|").replace("everything ", "everything|").split("|"))]
    text(560, 470, "One thin line is two tickets", 13, fill="#777"); return done()


# ---------------------------------------------------------------- things in the background, simple shapes
def thing(d, q, what: str, x: float, y: float, k: float = 1.0) -> None:
    P = lambda *ps: [q(x + a * k, y + b * k) for a, b in ps]; O = lambda a, b, c, e, **o: d.ellipse(q(x + a * k, y + b * k, x + c * k, y + e * k), **{"outline": INK, "width": 3 * S, **o}); R = lambda a, b, c, e, **o: d.rectangle(q(x + a * k, y + b * k, x + c * k, y + e * k), **{"outline": INK, "width": 3 * S, **o}); L = lambda *ps, w=4, fill=INK: d.line(P(*ps), fill=fill, width=int(w * S), joint="curve")
    if what == "a cat": O(-34, 0, 34, 66, fill="#6d6258"); O(-22, -36, 22, 6, fill="#6d6258"); d.polygon(P((-20, -26), (-16, -52), (-4, -34)), fill="#6d6258", outline=INK); d.polygon(P((20, -26), (16, -52), (4, -34)), fill="#6d6258", outline=INK); O(-12, -22, -5, -14, fill="#e9d66b", width=S); O(5, -22, 12, -14, fill="#e9d66b", width=S); d.arc(q(x + 20 * k, y + 20 * k, x + 70 * k, y + 74 * k), 250, 70, fill="#6d6258", width=int(9 * S * k))
    if what == "a teapot": O(-44, -10, 40, 58, fill="#7fa7c9"); d.arc(q(x + 26 * k, y - 2 * k, x + 72 * k, y + 46 * k), 270, 90, fill=INK, width=5 * S); d.polygon(P((-40, 14), (-78, -12), (-66, -18), (-34, 0)), fill="#7fa7c9", outline=INK); R(-14, -20, 12, -8, fill="#7fa7c9"); O(-6, -32, 6, -20, fill="#c8553d")
    if what == "a pair of boots": [(R(a, -44, a + 26, 34, fill="#8a5a33"), R(a, 24, a + 48, 48, fill="#8a5a33"), R(a, 46, a + 50, 54, fill="#2d2d2d")) for a in (-58, 6)]
    if what == "a cactus": R(-13, -56, 13, 40, fill="#5f8f4e"); R(-42, -16, -13, -2, fill="#5f8f4e"); R(-42, -40, -30, -2, fill="#5f8f4e"); R(13, 2, 42, 16, fill="#5f8f4e"); R(30, -26, 42, 16, fill="#5f8f4e"); d.polygon(P((-30, 40), (30, 40), (22, 74), (-22, 74)), fill="#c1693c", outline=INK)
    if what == "a guitar": O(-32, 10, 32, 72, fill="#c98b45"); O(-24, -20, 24, 26, fill="#c98b45"); O(-10, 14, 10, 34, fill="#3a2a1c"); R(-5, -92, 5, 16, fill="#5b3d22"); R(-10, -108, 10, -92, fill="#3a2a1c")
    if what == "a canoe": d.polygon(P((-70, -6), (70, -6), (48, 26), (-48, 26)), fill="#c8553d", outline=INK); d.arc(q(x - 76 * k, y - 20 * k, x + 76 * k, y + 8 * k), 0, 180, fill=INK, width=3 * S); L((-20, -40), (22, 10), w=4)
    if what == "an anchor": L((0, -34), (0, 44), w=6); L((-22, -16), (22, -16), w=6); O(-9, -52, 9, -34); d.arc(q(x - 40 * k, y - 6 * k, x + 40 * k, y + 48 * k), 10, 170, fill=INK, width=6 * S)
    if what == "a lantern": R(-22, -20, 22, 36, fill="#ffe08a"); d.polygon(P((-28, -20), (28, -20), (0, -46)), fill="#444", outline=INK); R(-26, 36, 26, 46, fill="#444"); d.arc(q(x - 16 * k, y - 66 * k, x + 16 * k, y - 34 * k), 180, 360, fill=INK, width=4 * S)
    if what == "a kite": d.polygon(P((0, -50), (34, -6), (0, 40), (-34, -6)), fill="#6a994e", outline=INK); L((0, -50), (0, 40), w=2); L((-34, -6), (34, -6), w=2); L((0, 40), (14, 54), (0, 66), (16, 80), w=3)
    if what == "a fish": O(-48, -20, 30, 24, fill="#4f7cac"); d.polygon(P((24, 2), (58, -22), (58, 26)), fill="#4f7cac", outline=INK); O(-34, -8, -26, 0, fill="#fff", width=S)
    if what == "a watering can": R(-34, -22, 26, 44, fill="#6a994e"); d.polygon(P((26, 28), (70, -26), (78, -18), (26, 42)), fill="#6a994e", outline=INK); O(66, -36, 88, -12, fill="#6a994e"); d.arc(q(x - 62 * k, y - 24 * k, x - 12 * k, y + 36 * k), 90, 270, fill=INK, width=6 * S)
    if what == "a trophy": d.polygon(P((-34, -44), (34, -44), (22, 6), (-22, 6)), fill="#e3b23c", outline=INK); d.arc(q(x - 56 * k, y - 40 * k, x - 18 * k, y), 90, 270, fill=INK, width=5 * S); d.arc(q(x + 18 * k, y - 40 * k, x + 56 * k, y), 270, 90, fill=INK, width=5 * S); R(-6, 6, 6, 30, fill="#e3b23c"); R(-26, 30, 26, 44, fill="#5b3d22")
    if what == "a globe": O(-36, -48, 36, 24, fill="#7fb4d8"); d.polygon(P((-14, -38), (12, -34), (6, -10), (-20, -14)), fill="#6a994e"); d.polygon(P((4, -4), (24, -8), (14, 14)), fill="#6a994e"); d.arc(q(x - 46 * k, y - 58 * k, x + 46 * k, y + 34 * k), 300, 120, fill=INK, width=4 * S); R(-4, 28, 4, 38); R(-24, 36, 24, 46, fill="#5b3d22")
    if what == "a radio": R(-52, -24, 52, 44, fill="#a9663a"); O(-42, -14, 2, 32, fill="#e8dcc0"); R(14, -12, 42, 4, fill="#ffe9a3"); O(16, 14, 26, 24, fill="#ddd"); O(32, 14, 42, 24, fill="#ddd"); L((36, -24), (62, -72), w=3)
    if what == "a teddy bear": O(-30, -2, 30, 58, fill="#b98a53"); O(-24, -44, 24, 4, fill="#b98a53"); O(-32, -54, -12, -34, fill="#b98a53"); O(12, -54, 32, -34, fill="#b98a53"); O(-11, -28, -5, -22, fill="#222"); O(5, -28, 11, -22, fill="#222"); O(-6, -18, 6, -8, fill="#222"); O(-52, 8, -22, 28, fill="#b98a53"); O(22, 8, 52, 28, fill="#b98a53")


LAMPS = {"red": "#d0342c", "green": "#3c9a4b", "blue": "#2f6fc1", "orange": "#ee8a1d"}
def about(v: dict, k: str) -> bytes:
    """A photographed screen: the window "About Swardbook", a lamp beside its title, and behind it what stands on the desk of the site."""
    a = v["about"][k]; im, d, q, text, done = sheet(900, 560, "#aebfae"); d.rectangle(q(0, 430, 900, 560), fill="#b08a5f"); thing(d, q, a["behind"], 770, 370, 1.45); d.rounded_rectangle(q(70, 60, 620, 420), 8 * S, fill="#f6f6f2", outline="#555", width=2 * S); d.rectangle(q(72, 62, 618, 104), fill="#3c5f22"); text(92, 71, "About Swardbook", 20, True, "#ffffff"); d.ellipse(q(576, 70, 602, 96), fill=LAMPS[a["lamp"]], outline="#ffffff", width=2 * S)
    for i, (x, y) in enumerate((("Site", name(k)), ("Version", v["first_version"][k]), ("Licence", a["licence"]), ("Room left on the disk", f"{a['room']} GB"), ("Language", "English"))): text(100, 136 + i * 48, x, 19, fill="#666"); text(350, 134 + i * 48, y, 22, True)
    return done(0.6)


def receipt(v: dict) -> bytes:
    """The photo of a receipt on grass. The last line that is left is the one on what the guest took besides; the sum below it is cut off."""
    r = v["receipt"]; im, d, q, text, done = sheet(560, 700, "#7c9a5a"); g = random.Random(5); [d.line(q(x, y, x + g.uniform(-5, 5), y - g.uniform(9, 24)), fill=g.choice(("#6b8a4b", "#8fae6a", "#5f7d42")), width=2 * S) for x, y in ((g.uniform(0, 560), g.uniform(0, 700)) for _ in range(900))]; d.polygon([q(*p) for p in ((110, 40), (450, 40), (450, 640), (400, 628), (352, 644), (300, 626), (246, 642), (190, 628), (150, 642), (110, 630))], fill="#fbfaf2", outline="#bdbbb0")
    thing(d, q, r["shape"], 280, 128, 0.95); text(280, 206, "Thank you for staying with us", 16, mid=True, fill="#555"); text(280, 236, f"Receipt {r['number']}", 21, True, mid=True); y = 290; d.line(q(136, y - 8, 424, y - 8), fill="#999", width=S)
    for a, b in ((f"Pitch {r['pitch']}", ""), (f"{r['nights']} nights", f"${r['nights'] * r['rate']}"), ("Two persons", "$0"), (r["extra"][0].upper() + r["extra"][1:], f"${r['extra_sum']}")): text(140, y, a, 19); text(380, y, b, 19); y += 50
    y += 60
    if r["stain"] == "a coffee ring": d.ellipse(q(318, 480, 428, 590), outline="#a9794a", width=7 * S); d.ellipse(q(323, 485, 423, 585), outline="#c9a172", width=2 * S)
    if r["stain"] == "a paper clip": d.rounded_rectangle(q(400, 26, 424, 104), 11 * S, outline="#5d6a75", width=4 * S); d.rounded_rectangle(q(406, 44, 418, 96), 6 * S, outline="#5d6a75", width=4 * S)
    if r["stain"] == "a thumbprint": [d.ellipse(q(360 - i * 5, 520 - i * 7, 372 + i * 5, 536 + i * 7), outline="#6d5a8a", width=2 * S) for i in range(1, 8)]
    if r["stain"] == "a leaf": pts = [q(372 + 62 * math.cos(a / 20 * math.pi) * (1 - 0.35 * math.sin(a / 20 * math.pi) ** 8) , 540 + 30 * math.sin(a / 20 * math.pi)) for a in range(40)]; m = Image.new("L", im.size); ImageDraw.Draw(m).polygon(pts, fill=255); m = m.rotate(38, center=q(372, 540)); im.paste("#b5682a", (0, 0), m); d.line(q(322, 579, 424, 499), fill="#7c4218", width=3 * S); [d.line(q(x, y, x + a, y + b), fill="#7c4218", width=2 * S) for x, y in ((345, 561), (366, 544), (388, 527)) for a, b in ((4, -20), (20, 4))]
    return done(0.5)


GRID = {"red": "#d8362b", "purple": "#8a4fb0", "yellow": "#f2cc3d", "gray": "#b9bec2", "green": "#a9d08e"}
def calendar(v: dict, site: str) -> bytes:
    """A week of the calendar: pitches 2 to 10, Monday to Sunday, with one field of the color that the site asks about."""
    f = v["field"][site]; r = random.Random(f"calendar {site} {v['seed']}"); im, d, q, text, done = sheet(840, 520, "#ffffff"); d.rectangle(q(0, 0, 840, 34), fill="#3c5f22"); text(14, 6, f"Swardbook {v['first_version'][site]}, {name(site)}", 16, True, "#fff"); x0, y0, w, h = 86, 78, 104, 46
    for c, day in enumerate(WEEK): text(x0 + c * w + w / 2, 50, day[:3], 16, True, mid=True)
    others = r.sample(("Abel", "Birk", "Corso", "Dahl", "Eder", "Foss", "Grieg", "Harlan", "Ives", "Jonas", "Kern", "Lund", "Moll", "Nash"), 14); i = 0
    for row in range(9):
        text(44, y0 + row * h + 13, f"Pitch {row + 2}", 14, mid=True)
        for c in range(7):
            here = (row + 2, c) == (f["row"], f["col"]); color = f["color"] if here else r.choices(("green", "yellow", "gray", "white"), (5, 1, 1, 5))[0]; box = q(x0 + c * w, y0 + row * h, x0 + c * w + w - 3, y0 + row * h + h - 3); d.rectangle(box, fill=GRID.get(color, "#f4f5f3"), outline="#8e9499", width=S)
            if here: text(x0 + c * w + w / 2, y0 + row * h + 12, f["guest"], 15, True, "#ffffff", mid=True)
            elif color == "yellow" and i < 14: text(x0 + c * w + w / 2, y0 + row * h + 12, others[i], 14, mid=True); i += 1
    return done()


TAPE = {"yellow": "#f0c419", "blue": "#2f6fc1", "green": "#3c9a4b"}
def shelf(v: dict) -> bytes:
    """Tove's shelf from the front: a thing on the left, three boxes with their tape, a thing on the right."""
    im, d, q, text, done = sheet(900, 330, "#e9e3d6"); d.rectangle(q(20, 270, 880, 292), fill="#8a5a33", outline=INK, width=2 * S); d.rectangle(q(60, 292, 84, 330), fill="#6d4526"); d.rectangle(q(816, 292, 840, 330), fill="#6d4526"); a, b = v["shelf"]; thing(d, q, a, 110, 205, 1.05); thing(d, q, b, 790, 205, 1.05)
    for i, c in enumerate(("yellow", "blue", "green")): x = 212 + i * 162; h = (120, 96, 134)[i]; d.rectangle(q(x, 270 - h, x + 146, 270), fill="#c9a16b", outline=INK, width=2 * S); d.rectangle(q(x + 58, 270 - h, x + 88, 270), fill=TAPE[c]); d.rectangle(q(x, 270 - h * 0.62, x + 146, 270 - h * 0.62 + 16), fill=TAPE[c])
    return done()
