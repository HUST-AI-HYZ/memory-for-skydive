"""What is only drawn in the clinic's day: Caspar's plan of the kennels, Maeve's six cats, the curve of a weight, a picture of what a dog has swallowed,
the way to Denny's garage, a rabbit by a child, the laboratory's sheet, the supplier's bill. What a drawing shows stands in no text, and some of it
nobody has to write down (draw.py, "what is only drawn"). Runs inside the desktop image."""
import math, random

from PIL import Image, ImageDraw, ImageFilter

from loop.school.pictures import board, ellipse, pdf
from loop.world.pictures import F, SERIF, png

from .draw import CALL, SACK, short, J

INK = "#33383d"
PAINT = {"red": "#cc3b33", "blue": "#2f62b8", "green": "#3b9150", "yellow": "#e7c12b", "purple": "#8043a8", "orange": "#e98324", "brown": "#7a4a22"}


# ---------------------------------------------------------------- the house with the kennels
def kennel_house(v: dict) -> bytes:
    S, im, d, q, done = board(1120, 700); d.text(q(40, 20), "The kennels from above. Drawn by Caspar, not to scale", font=F(21 * S, True), fill="#444"); d.rectangle(q(60, 70, 1060, 650), fill="#ffffff", outline="#3c3f44", width=8 * S)
    for n in range(1, 13):
        i, j = (n - 1) // 4, (n - 1) % 4; x, y = 110 + j * 175, 120 + i * 165; d.rounded_rectangle(q(x, y, x + 140, y + 112), 8 * S, fill="#eef3ee", outline="#6b7178", width=2 * S); t = str(n); w = d.textlength(t, font=F(40 * S, True)); d.text((q(x + 70)[0] - w / 2, q(y + 34)[0]), t, font=F(40 * S, True), fill="#39443d")
        if n in v["windows"]: d.rectangle(q(x + 30, y - 10, x + 110, y + 8), fill="#bfe0f1", outline="#44708c", width=2 * S); d.line(q(x + 70, y - 10, x + 70, y + 8), fill="#44708c", width=2 * S)
    d.rectangle(q(110, 604, 190, 622), fill="#bfe0f1", outline="#44708c", width=2 * S); d.text(q(200, 600), "is a window", font=F(17 * S), fill="#6d8ea3"); d.rectangle(q(1054, 470, 1068, 580), fill="#fbfaf4"); d.text(q(985, 590), "Door", font=F(18 * S), fill="#777")
    beside(d, S, q, v["at_door"], 930, 500); return done()


def beside(d, S, q, what: str, x: int, y: int) -> None:
    """What stands on the floor beside the door."""
    w = 4 * S; line = lambda ps, t=w, c=INK: d.line([q(x + a, y + b) for a, b in ps], fill=c, width=t, joint="curve")
    if what == "a ladder": line([(-22, 50), (-10, -60)]); line([(22, 50), (10, -60)]); [line([(-21 + k * 1.1, 40 - k * 10), (21 - k * 1.1, 40 - k * 10)]) for k in (0, 2, 4, 6, 8)]
    if what == "a broom": line([(14, -66), (-6, 20)], 6 * S, "#8a5a2b"); d.polygon([q(x + a, y + b) for a, b in ((-20, 18), (8, 22), (14, 56), (-34, 50))], fill="#d9b25f", outline=INK); [line([(-14 + k * 6, 24), (-26 + k * 10, 50)], 2 * S) for k in range(4)]
    if what == "an umbrella": d.pieslice(q(x - 52, y - 60, x + 52, y + 44), 180, 360, fill="#c9483e", outline=INK, width=w); line([(0, -8), (0, 40)]); d.arc(q(x - 20, y + 28, x, y + 54), 0, 180, fill=INK, width=w); line([(0, -70), (0, -60)])
    if what == "a bucket": d.polygon([q(x + a, y + b) for a, b in ((-34, -8), (34, -8), (24, 52), (-24, 52))], fill="#a9bcc7", outline=INK); d.ellipse(q(x - 34, y - 18, x + 34, y + 2), fill="#dfeaf0", outline=INK, width=w); d.arc(q(x - 34, y - 62, x + 34, y + 30), 190, 350, fill=INK, width=w)
    if what == "a pair of boots": [d.polygon([q(x + k + a, y + b) for a, b in ((0, -46), (24, -46), (24, 18), (50, 30), (50, 50), (0, 50))], fill="#3f7d4b", outline=INK) for k in (-60, 2)]


# ---------------------------------------------------------------- the six cats
def cat(v: dict, n: int) -> bytes:
    """A cat that sits and looks at you: coat, collar, and one thing that only this one has."""
    c = v["cats"][n]; S, im, d, q, done = board(640, 620, "#fffdf6"); r = random.Random(f"cat {v['seed']} {n}"); base, dark = r.choice((("#c9a06a", "#8a6233"), ("#a9adb3", "#64696f"), ("#d9c3a0", "#a07c4d"), ("#8f8378", "#574c43"))); line = lambda ps, w=4, f=INK: d.line([q(*p) for p in ps], fill=f, width=w * S, joint="curve"); d.text(q(28, 20), f"No. {n}", font=F(30 * S, True), fill="#444")
    # the tail goes up on the right
    tail = [(430, 540), (500, 520), (530, 460), (520, 390), (535, 330)] if c["mark"] != "a kink in its tail" else [(430, 540), (500, 520), (525, 455), (575, 440), (520, 405), (535, 335)]; line(tail, 30, base); d.ellipse(q(520, 315, 550, 345), fill=base)
    if c["mark"] == "a white tip on its tail": line([tail[-2], tail[-1]], 32, "#ffffff"); d.ellipse(q(518, 312, 552, 346), fill="#ffffff"); line([(505, 392), (520, 330)], 2); line([(536, 388), (552, 330)], 2); d.arc(q(518, 312, 552, 346), 180, 360, fill=INK, width=2 * S)
    d.ellipse(q(190, 300, 450, 590), fill=base, outline=INK, width=4 * S)          # body
    if c["coat"] == "striped": [d.arc(q(196 + k * 8, 330 + k * 44, 444 - k * 8, 400 + k * 44), 20, 160, fill=dark, width=10 * S) for k in range(5)]
    if c["coat"] == "patched": [d.ellipse(q(*b), fill=f) for b, f in (((210, 350, 300, 440), dark), ((340, 440, 430, 540), dark), ((330, 330, 390, 385), "#f4efe4"), ((225, 480, 290, 550), "#f4efe4"))]
    for i, x in enumerate((230, 360)): d.ellipse(q(x, 545, x + 62, 592), fill="#ffffff" if c["mark"] == "one white paw" and i == 0 else dark, outline=INK, width=4 * S)
    # ears, one of them with a notch
    left = [(222, 200), (214, 92), (292, 150)]; right = [(418, 200), (426, 92), (348, 150)]
    d.polygon([q(*p) for p in left], fill=base, outline=INK); line([left[0], left[1], left[2]]); d.polygon([q(*p) for p in right], fill=base, outline=INK); line([right[0], right[1], right[2]])
    if c["mark"] == "a notch in one ear": d.polygon([q(*p) for p in ((428, 118), (396, 138), (424, 156))], fill="#fffdf6"); line([(427, 112), (394, 138), (424, 160)])
    d.ellipse(q(205, 135, 435, 335), fill=base, outline=INK, width=4 * S)          # head
    if c["coat"] == "striped": [line([(320 + k * 26, 146), (320 + k * 18, 186)], 9, dark) for k in (-1, 0, 1)]
    if c["coat"] == "patched": d.pieslice(q(209, 139, 431, 331), 190, 260, fill=dark)
    for i, x in enumerate((268, 372)):
        if c["mark"] == "one eye shut" and i: line([(x - 22, 232), (x, 240), (x + 22, 232)], 5)
        else: d.ellipse(q(x - 22, 212, x + 22, 250), fill="#e5e04a", outline=INK, width=3 * S); d.ellipse(q(x - 6, 214, x + 6, 248), fill="#1c1c1c")
    d.polygon([q(*p) for p in ((308, 262), (332, 262), (320, 276))], fill="#d98585", outline=INK); line([(320, 276), (320, 288), (304, 298)], 3); line([(320, 288), (336, 298)], 3); far = 190 if c["mark"] == "very long whiskers" else 70
    for k in (-1, 0, 1): line([(290, 276 + k * 7), (290 - far, 276 + k * (16 if far < 100 else 34))], 2); line([(350, 276 + k * 7), (350 + far, 276 + k * (16 if far < 100 else 34))], 2)
    d.arc(q(232, 250, 408, 352), 25, 155, fill=PAINT[c["collar"]], width=16 * S); return done()


# ---------------------------------------------------------------- pictures in mails
MONTHS = ("Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan")
def curve(v: dict) -> bytes:
    """What Pepper weighed on seven days: down, and up again. The lowest point lies over one of the months in the middle."""
    S, im, d, q, done = board(800, 450, "#fdfcf6"); r = random.Random(f"curve {v['seed']}"); low = v["curve_low"] - 1; X, Y = lambda i: 96 + i * 100, lambda y: 390 - y * 62; ys = [1.0 + abs(i - low) * (0.75 if i < low else 0.62) + r.uniform(-0.12, 0.12) for i in range(7)]; ys[low] = 0.45
    for i, m in enumerate(MONTHS): d.line(q(X(i), 40, X(i), 390), fill="#d5e0ea", width=S); w = d.textlength(m, font=F(18 * S)); d.text((q(X(i))[0] - w / 2, q(398)[0]), m, font=F(18 * S), fill="#444")
    for y in range(6): d.line(q(70, Y(y), 730, Y(y)), fill="#d5e0ea", width=S)
    d.line(q(70, 36, 70, 390), fill="#333", width=2 * S); d.line(q(70, 390, 740, 390), fill="#333", width=2 * S); d.text(q(82, 20), "what she weighs", font=F(17 * S), fill="#333"); pts = [q(X(i), Y(y)) for i, y in enumerate(ys)]; d.line(pts, fill=PAINT[v["curve_color"]], width=5 * S, joint="curve"); [d.ellipse((a - 7 * S, b - 7 * S, a + 7 * S, b + 7 * S), fill=PAINT[v["curve_color"]]) for a, b in pts]; return done()


def xray(v: dict) -> bytes:
    """A dog from the side, bones in light gray, and something bright in the belly that is no bone."""
    S, im, d, q, done = board(780, 494, "#10151a"); soft, bone, hard = "#27313a", "#8d9aa3", "#f7fbfd"; line = lambda ps, w=6, f=bone: d.line([q(*p) for p in ps], fill=f, width=w * S, joint="curve"); d.ellipse(q(130, 110, 640, 380), fill=soft); d.ellipse(q(560, 60, 740, 200), fill=soft)
    line([(120, 190), (220, 158), (360, 150), (500, 156), (600, 130)], 12); [d.arc(q(300 + k * 30, 150, 350 + k * 30, 320), 270 if k % 2 else 265, 95, fill=bone, width=5 * S) for k in range(7)]; [d.rectangle(q(150 + k * 26, 172 - k * 2, 164 + k * 26, 192 - k * 2), fill=bone) for k in range(16)]
    line([(190, 200), (170, 300), (200, 380), (190, 450)], 13); line([(540, 210), (560, 310), (540, 390), (552, 450)], 13); d.ellipse(q(600, 76, 716, 166), outline=bone, width=7 * S); x, y = 262, 292; L = lambda ps, w=7: d.line([q(x + a, y + b) for a, b in ps], fill=hard, width=w * S, joint="curve"); o = lambda a, b, c, e, w=7, **k: d.ellipse(q(x + a, y + b, x + c, y + e), outline=hard, width=w * S, **k); k = v["swallowed"]
    if k == "a key": o(-58, -22, -14, 22, 9); L([(-14, 0), (60, 0)], 9); L([(40, 0), (40, 20)], 9); L([(56, 0), (56, 16)], 9)
    if k == "a spoon": o(-64, -18, -12, 18, 4, fill=hard); L([(-14, 0), (66, 6)], 9)
    if k == "a safety pin": L([(-56, 10), (44, 12)], 5); L([(-52, 4), (44, -14)], 5); o(-68, -8, -46, 16, 5); d.rounded_rectangle(q(x + 40, y - 20, x + 62, y + 18), 5 * S, fill=hard)
    if k == "a padlock": d.arc(q(x - 22, y - 52, x + 22, y + 10), 180, 360, fill=hard, width=8 * S); L([(-18, -22), (-18, 2)], 8); L([(18, -22), (18, 2)], 8); d.rounded_rectangle(q(x - 32, y - 2, x + 32, y + 46), 6 * S, fill=hard); d.ellipse(q(x - 7, y + 10, x + 7, y + 24), fill=soft); d.rectangle(q(x - 3, y + 18, x + 3, y + 36), fill=soft)
    if k == "a fish hook": L([(24, -52), (24, 14)], 6); d.arc(q(x - 26, y - 14, x + 27, y + 40), 0, 185, fill=hard, width=6 * S); L([(-24, 14), (-12, 2)], 6); o(16, -66, 32, -50, 5)
    d.text(q(24, 454), "Duchess, January 13", font=F(18 * S), fill="#c8d2d8"); return done()


def way(v: dict) -> bytes:
    """The way from the clinic to the garage, past a hill with something on it."""
    S, im, d, q, done = board(780, 503, "#f3f0e2"); line = lambda ps, w, f: d.line([q(*p) for p in ps], fill=f, width=w * S, joint="curve"); d.polygon([q(*p) for p in ((250, 300), (330, 200), (430, 170), (520, 210), (600, 300))], fill="#a9c08a"); line([(0, 440), (180, 420), (300, 460), (520, 440), (780, 470)], 26, "#9cc4dc"); road = [(90, 400), (150, 330), (260, 320), (420, 330), (620, 320), (690, 230), (690, 130)]; line(road, 18, "#ffffff"); line(road, 3, "#b59a5a")
    d.rectangle(q(50, 390, 130, 440), fill="#cfe3d6", outline=INK, width=3 * S); d.text(q(54, 444), "Clinic", font=F(19 * S), fill="#444"); d.rectangle(q(640, 70, 740, 128), fill="#e6c9b4", outline=INK, width=3 * S); d.text(q(640, 40), "Garage", font=F(19 * S), fill="#444"); d.text(q(330, 465), "River", font=F(17 * S), fill="#5d8aa5"); on_hill(d, S, q, v["hill"], 425, 172); return done()


def on_hill(d, S, q, what: str, x: int, y: int) -> None:
    w = 3 * S; box = lambda a, b, c, e, f: d.rectangle(q(x + a, y + b, x + c, y + e), fill=f, outline=INK, width=w); poly = lambda ps, f: d.polygon([q(x + a, y + b) for a, b in ps], fill=f, outline=INK)
    if what == "a windmill": poly([(-18, -70), (18, -70), (28, 4), (-28, 4)], "#e9dcc3"); d.pieslice(q(x - 20, y - 92, x + 20, y - 52), 180, 360, fill="#6d4c34", outline=INK, width=w); [d.line(q(x, y - 72, x + 56 * math.cos(a), y - 72 + 56 * math.sin(a)), fill=INK, width=6 * S) for a in (0.5, 0.5 + math.pi / 2, 0.5 + math.pi, 0.5 + 1.5 * math.pi)]
    if what == "a church": box(-34, -40, 30, 4, "#efe7d6"); poly([(-40, -40), (36, -40), (-2, -66)], "#a4533c"); box(-60, -70, -34, 4, "#efe7d6"); poly([(-64, -70), (-30, -70), (-47, -118)], "#a4533c"); d.line(q(x - 47, y - 136, x - 47, y - 118), fill=INK, width=w); d.line(q(x - 54, y - 130, x - 40, y - 130), fill=INK, width=w)
    if what == "a lighthouse": poly([(-14, -100), (14, -100), (24, 4), (-24, 4)], "#f4f0ea"); [poly([(-15 - k, -80 + b), (15 + k, -80 + b), (17 + k, -62 + b), (-17 - k, -62 + b)], "#b63a2f") for k, b in ((0, 0), (4, 40))]; box(-11, -120, 11, -100, "#ffe9a3"); poly([(-15, -120), (15, -120), (0, -136)], "#39424d")
    if what == "a tall tree": box(-8, -40, 8, 4, "#7a5230"); [poly([(-44 + k * 9, -34 - k * 28), (44 - k * 9, -34 - k * 28), (0, -84 - k * 28)], "#3d7a47") for k in range(3)]
    if what == "a castle": box(-50, -50, 50, 4, "#c9c3b6"); box(-66, -84, -40, 4, "#c9c3b6"); box(40, -84, 66, 4, "#c9c3b6"); [box(a, b - 10, a + 7, b, "#c9c3b6") for b, xs in ((-84, (-66, -54, -47, 40, 50, 59)), (-50, (-30, -14, 2, 18))) for a in xs]; d.pieslice(q(x - 14, y - 26, x + 14, y + 30), 180, 360, fill="#5b4a3a"); d.rectangle(q(x - 14, y - 2, x + 14, y + 4), fill="#5b4a3a")


def child(v: dict) -> bytes:
    """A rabbit with a hat, by somebody of seven, with crayons."""
    S, im, d, q, done = board(660, 508, "#ffffff"); r = random.Random(3); wob = lambda ps, w, f: d.line([q(a + r.uniform(-4, 4), b + r.uniform(-4, 4)) for a, b in ps], fill=f, width=w * S, joint="curve"); ring = lambda cx, cy, a, b, w, f: wob([(cx + a * math.cos(t / 14 * math.pi), cy + b * math.sin(t / 14 * math.pi)) for t in range(30)], w, f)
    [wob([(20 + k * 22, 440), (28 + k * 22, 480)], 5, "#4aa35a") for k in range(29)]; ring(560, 90, 44, 44, 6, "#f0b323"); [wob([(560 + 56 * math.cos(a), 90 + 56 * math.sin(a)), (560 + 84 * math.cos(a), 90 + 84 * math.sin(a))], 5, "#f0b323") for a in (0.2, 1, 1.8, 2.6, 3.4, 4.2, 5, 5.8)]
    ring(300, 360, 96, 84, 6, "#7b7f85"); ring(300, 220, 66, 58, 6, "#7b7f85"); wob([(330, 170), (352, 90), (374, 96), (356, 186)], 6, "#7b7f85"); wob([(262, 176), (210, 170), (180, 230), (204, 240), (240, 204)], 6, "#7b7f85"); [d.ellipse(q(a - 6, 206, a + 6, 220), fill="#333") for a in (278, 324)]; wob([(290, 240), (300, 250), (312, 240)], 5, "#d86a7a"); [wob([(300 + s * 14, 244), (300 + s * 78, 236 + k)], 3, "#7b7f85") for s in (-1, 1) for k in (0, 18)]
    hat = PAINT[v["hat"]]; d.polygon([q(*p) for p in ((236, 172), (340, 160), (300, 74))], fill=hat); wob([(230, 176), (346, 162)], 14, hat); ring(300, 70, 12, 12, 8, hat); wob([(440, 440), (440, 380)], 5, "#4aa35a"); ring(440, 366, 14, 14, 10, "#e05c9a"); d.text(q(40, 30), "CLOVER", font=F(34 * S, True), fill="#3557a8"); return done()


# ---------------------------------------------------------------- papers
def results(v: dict) -> bytes:
    """The laboratory's sheet: numbers of tubes and two numbers for each, a scan."""
    im = Image.new("RGB", (1240, 1754), "#fdfdfb"); d = ImageDraw.Draw(im); d.text((110, 110), "Sallowmere Laboratory", font=SERIF(46), fill="#222"); d.text((110, 182), "Ulla Sandvik, blood and other things", font=F(26), fill="#666"); d.text((110, 290), f"Results, sheet {v['sheet']}", font=F(38, True), fill="#222"); d.text((110, 350), "For: Ollerfen Animal Clinic", font=F(26), fill="#444"); y = 450
    for x, t in ((110, "Tube"), (460, "First number"), (820, "Second number")): d.text((x, y), t, font=F(26, True), fill="#555")
    y += 50; d.line((110, y, 1130, y), fill="#888", width=2); r = random.Random(f"sheet {v['seed']}")
    for a, n in sorted(v["tubes"].items(), key=lambda x: x[1]):
        for x, t in ((130, n), (520, v["results"][a][0]), (890, v["results"][a][1])): d.text((x + r.uniform(-5, 5), y + 18 + r.uniform(-3, 3)), str(t), font=F(36), fill="#1f3a8a")
        y += 84; d.line((110, y, 1130, y), fill="#ddd", width=2)
    d.text((110, y + 50), "Two numbers, both without a comma.", font=F(24), fill="#666"); return pdf(im.rotate(0.3, fillcolor="#fdfdfb", resample=Image.BICUBIC), "Results")


def bill(v: dict) -> bytes:
    """The supplier's bill: the sacks for cats are not as many as were ordered."""
    im = Image.new("RGB", (1240, 1754), "#ffffff"); d = ImageDraw.Draw(im); right = lambda x, y, t, f: d.text((x - d.textlength(t, font=f), y), t, font=f, fill="#222"); d.text((110, 110), "Hobb & Linnet", font=SERIF(46), fill="#222"); d.text((110, 182), "Food and dressings, since the first dog", font=F(26), fill="#666"); d.text((110, 300), f"Bill {v['bill']}", font=F(38, True), fill="#222"); d.text((110, 366), f"Order {v['offer']}, for the Ollerfen Animal Clinic", font=F(26), fill="#444"); y = 480
    d.text((110, y), "What", font=F(24, True), fill="#555"); right(1130, y, "Sacks", F(24, True)); y += 46; d.line((110, y, 1130, y), fill="#888", width=2)
    for k, n in (("dog30", v["dog_sacks"]), ("cat10", v["bill_cats"])): d.text((110, y + 18), SACK[k], font=F(30), fill="#222"); right(1130, y + 18, str(n), F(30)); y += 78; d.line((110, y, 1130, y), fill="#ddd", width=2)
    d.text((110, y + 40), "The sum follows when the truck has been with you.", font=F(26), fill="#444"); d.text((110, y + 90), "Please tell us if something is not as you wanted it.", font=F(26), fill="#444"); return pdf(im, "Bill")


def attachment(v: dict, name: str) -> bytes: return {"results_sallowmere.pdf": results, "bill_hobb.pdf": bill}[name](v)
PICTURES = {"curve": curve, "xray": xray, "map": way, "child": child}
