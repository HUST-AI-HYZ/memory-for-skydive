"""What is only drawn or photographed: Milo's plan before and after, Harriet's paint card with the ring of her pen, Otto's four
corners, the signed forms. No text on the desktop says where the big case stands, which color is ringed, or which letter is
which kind of frame. Runs inside the desktop image (Pillow, Noto fonts)."""
import io, math, random, time

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .draw import LENDERS, OBJECTS, SPOTS, long

FONTS = "/usr/share/fonts/truetype/noto/"; F = lambda size, bold=False: ImageFont.truetype(f"{FONTS}NotoSans-{'Bold' if bold else 'Regular'}.ttf", size); SERIF = lambda size: ImageFont.truetype(f"{FONTS}NotoSerif-Regular.ttf", size)
CASE, RIVER = (250, 204, 21), (147, 197, 222); PAINTS = {"Straw": (183, 164, 110), "Slate": (92, 107, 120), "Clay": (165, 82, 52), "Fog": (201, 205, 203), "Moss": (108, 122, 78), "Indigo": (38, 52, 74)}
RINGS = {"gold": [("#4a3222", 34), ("#6b4a31", 9), ("#c9a24a", 5)], "black": [("#1f1f21", 22), ("#3a3a3e", 6)], "oak": [("#c8a878", 40), ("#b08e5e", 6), ("#e4cfa8", 4)], "red": [("#9b2f27", 26), ("#c9a24a", 10), ("#7d231d", 6)]}


def png(im: Image.Image) -> bytes:
    out = io.BytesIO(); im.save(out, "PNG", optimize=True); return out.getvalue()


def plan(spot: str) -> bytes:
    """Rooms 4, 5 and 6 on the first floor. Yellow: the big glass case."""
    S = 2; W, H = 1180, 640; im = Image.new("RGB", (W * S, H * S), "#fbfaf5"); d = ImageDraw.Draw(im); q = lambda *v: tuple(int(x * S) for x in v); wall = "#3c3f44"
    d.rectangle(q(0, 0, W, 52), fill=RIVER)
    for y in (16, 34):
        for x in range(0, W, 46): d.arc(q(x, y - 6, x + 23, y + 6), 180, 360, fill="#7fb0cc", width=2 * S)
    d.text(q(24, 60), "First floor, rooms 4 to 6. River side at the top.", font=F(17 * S), fill="#555555"); x0, x1, x2, x3, y0, y1 = 60, 400, 760, 1120, 110, 500
    d.rectangle(q(x0, y0, x3, y1), fill="#ffffff", outline=wall, width=9 * S)
    for x in (x1, x2): d.line(q(x, y0, x, y1), fill=wall, width=9 * S)
    for a, b in ((110, 180), (270, 340), (460, 530), (630, 700), (820, 890), (985, 1055)): d.rectangle(q(a, y0 - 5, b, y0 + 6), fill="#cfe6f3", outline="#6d8ea3", width=S)
    for x in (x1, x2): d.rectangle(q(x - 6, 330, x + 6, 392), fill="#ffffff"); d.arc(q(x - 62, 330, x + 62, 454), 270, 360, fill="#9a9a9a", width=2 * S); d.line(q(x, 330, x, 392), fill="#c9c9c9", width=S)
    d.rectangle(q(200, y1 - 6, 262, y1 + 6), fill="#ffffff"); d.arc(q(138, y1 - 62, 262, y1 + 62), 270, 360, fill="#9a9a9a", width=2 * S)
    d.rectangle(q(60, 512, 1120, 600), fill="#f0eee6"); d.text(q(520, 541), "Corridor", font=F(18 * S), fill="#777777")
    for i in range(9): d.line(q(900 + i * 20, 514, 900 + i * 20, 598), fill="#b9b4a6", width=2 * S)
    d.text(q(1078, 541), "Stairs", font=F(15 * S), fill="#777777")
    for n, x in ((4, 300), (5, 590), (6, 926)): d.text(q(x, 430), str(n), font=F(40 * S, True), fill="#c3beb0")
    _, _, cx, cy = SPOTS[spot]; free = lambda a, b, c, e: c < cx - 14 or a > cx + 144 or e < cy - 14 or b > cy + 100; grey = dict(fill="#e3e6e9", outline="#7d858d", width=2 * S)
    for box in ((100, 420, 170, 470), (290, 150, 350, 210), (640, 190, 700, 250), (440, 150, 500, 200), (1000, 390, 1090, 450), (870, 190, 930, 240), (990, 150, 1060, 200)):      # small cases
        if free(*box): d.rectangle(q(*box), **grey)
    if free(110, 260, 172, 322): d.ellipse(q(110, 260, 172, 322), **grey)
    if free(450, 440, 610, 480): d.rectangle(q(450, 440, 550, 470), fill="#d9c7a5", outline="#8d7a55", width=2 * S)                                                              # the bench
    d.rectangle(q(cx, cy, cx + 130, cy + 86), fill=CASE, outline="#8a6d00", width=3 * S); d.line(q(cx, cy, cx + 130, cy + 86), fill="#8a6d00", width=S); d.line(q(cx + 130, cy, cx, cy + 86), fill="#8a6d00", width=S)
    d.line(q(60, 620, 260, 620), fill="#555555", width=2 * S)
    for x in (60, 160, 260): d.line(q(x, 613, x, 627), fill="#555555", width=2 * S)
    d.text(q(270, 608), "20 ft", font=F(15 * S), fill="#555555"); return png(im.resize((W, H), Image.LANCZOS))


def paint(v: dict) -> bytes:
    """A photographed paint card: six fields with names; a wobbly ring of red pen around one of them."""
    S = 2; W, H = 760, 460; r = random.Random(5); im = Image.new("RGB", (W * S, H * S), "#8c7a63"); d = ImageDraw.Draw(im); q = lambda *v: tuple(int(x * S) for x in v)
    for i in range(0, W * S, 3): k = r.randint(-9, 9); d.line((i, 0, i + r.randint(-20, 20), H * S), fill=(140 + k, 122 + k, 99 + k), width=3)
    d.rectangle(q(44, 32, 730, 440), fill="#6f604d"); d.rectangle(q(36, 24, 722, 432), fill="#f7f5ef"); d.text(q(60, 38), "Lime paint, matt. For walls inside.", font=SERIF(17 * S), fill="#666666")
    for i, name in enumerate(v["paint"]): x, y = 62 + (i % 3) * 218, 76 + (i // 3) * 176; d.rectangle(q(x, y, x + 196, y + 112), fill=PAINTS[name.split()[0]]); d.text(q(x + 8, y + 118), name, font=F(18 * S, True), fill="#333333")
    x, y = 62 + (v["ring"] % 3) * 218, 76 + (v["ring"] // 3) * 176
    for go in range(2):
        pts = [(x + 98 + (112 + 6 * go + r.uniform(-3, 3)) * math.cos(a / 30 * math.pi + 0.4 * go), y + 70 + (92 - 4 * go + r.uniform(-3, 3)) * math.sin(a / 30 * math.pi + 0.4 * go)) for a in range(0, 63 + 4 * go)]
        d.line([(px * S, py * S) for px, py in pts], fill=(150, 20, 40), width=5 * S, joint="curve")
    im = im.resize((W, H), Image.LANCZOS); shade = Image.new("L", (W, H)); s = ImageDraw.Draw(shade)
    for i in range(W): s.line((i, 0, i, H), fill=int(24 * i / W))
    return png(Image.composite(Image.new("RGB", (W, H), "#000000"), im, shade))


def profiles(v: dict) -> bytes:
    """Four corners of frames with paper tags A to D."""
    S = 2; W, H = 760, 356; im = Image.new("RGB", (W * S, H * S), "#e9e6df"); d = ImageDraw.Draw(im); q = lambda *v: tuple(int(x * S) for x in v)
    for i, (k, look) in enumerate(v["look"].items()):
        x, y = 26 + i * 184, 46; o = 0; d.rectangle(q(x + 6, y + 8, x + 168, y + 268), fill="#cfcbc2")
        for c, w in RINGS[look]: d.polygon([tuple(z * S for z in p) for p in ((x + o, y + o), (x + 164, y + o), (x + 164, y + o + w), (x + o + w, y + o + w), (x + o + w, y + 262), (x + o, y + 262))], fill=c); o += w
        d.polygon([tuple(z * S for z in p) for p in ((x + o, y + o), (x + 164, y + o), (x + 164, y + 262), (x + o, y + 262))], fill="#f6f4ee"); d.line(q(x, y, x + o, y + o), fill="#2a2018", width=S)
        d.rectangle(q(x + 92, y + 188, x + 150, y + 246), fill="#ffffff", outline="#999999", width=S); d.text(q(x + 109, y + 192), k, font=F(32 * S, True), fill="#222222")
    return png(im.resize((W, H), Image.LANCZOS))


EXTRA = {  # what the lenders have written under their forms; {..} are drawn figures
 "kelsmouth": ("January 12, 2027", 3, ["The two watercolors may be lit with no more than {lux} lux, and never with a flash.", "Our conservator closes the crate with a seal. It stays closed for {closed} hours in the room", "where it will be opened, so that the objects can get used to the air.", "The model is lifted at the wooden base, never at the hull. Two people, cotton gloves, no rings."]),
 "hollin": ("January 12, 2027", 8, ["The blades hang flat, on two padded brackets each. Please do not clean them.", "The pennant stays behind glass and is not mended."]), "orwen": ("January 13, 2027", 5, ["The ship hangs from the ceiling, never on a table. The deacon hangs it up himself."]),
 "archive": ("December 16, 2026", 11, ["The map stays flat and behind glass. The marker weighs more than it looks."]), "marchetti": ("January 5, 2027", 14, ["Please do not oil the punch."])}


def form(v: dict, lender: str) -> bytes:
    """A scanned loan form with a signature, as PDF."""
    day, seed, notes = EXTRA[lender]; r = random.Random(seed); im = Image.new("RGB", (1240, 1754), "#fdfdfb"); d = ImageDraw.Draw(im); d.text((110, 110), "Orrisford City Museum", font=SERIF(46), fill="#222"); d.text((110, 182), "Loan form", font=F(38, True), fill="#222"); y = 290
    for a, b in (("Exhibition", "Low Water. Living with the Orris"), ("Lender", LENDERS[lender]), ("With the museum until", f"{v['until'][lender]:%B} {v['until'][lender].day}, 2027"), ("Date of the form", day)): d.text((110, y), a, font=F(27), fill="#777"); d.text((470, y), b, font=F(30), fill="#222"); y += 62
    y += 40; cols = ((110, "No."), (212, "Object"), (556, "Material"), (922, "Value"), (1036, "May be touched")); ends = [x for x, _ in cols[1:]] + [1240]
    for x, t in cols: d.text((x, y), t, font=F(21, True), fill="#555")
    y += 44; d.line((110, y, 1200, y), fill="#888", width=2)
    for n, o, l, *_ in OBJECTS:
        if l != lender: continue
        for (x, _), end, t in zip(cols, ends, (n, o, v["material"][n], f"${v['insured'][n]:,}", "yes" if n in v["touch"] else "no")):
            assert x + d.textlength(t, font=F(23)) < end - 10, f"{t!r} runs into the next column"
            d.text((x, y + 14), t, font=F(23), fill="#222")
        y += 62; d.line((110, y, 1200, y), fill="#ddd", width=2)
    y += 60; d.text((110, y), "Conditions", font=F(27, True), fill="#222"); y += 52
    for t in notes: d.text((110, y), t.format(lux=v["lux"], closed=v["closed"]), font=F(24), fill="#222"); y += 42
    y = max(y + 150, 1330); d.line((430, y, 1050, y), fill="#888", width=2); d.text((430, y + 12), "Signature of the lender", font=F(24), fill="#777"); x = 470.0; pts = []
    for i in range(70): pts.append((x, y - 46 + 38 * math.sin(i * 0.9 + r.random()) * (0.4 + r.random() * 0.8))); x += r.uniform(4, 9)
    d.line(pts, fill=(28, 40, 110), width=5, joint="curve"); im = im.rotate(0.5, fillcolor="#fdfdfb", resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.5)); out = io.BytesIO(); im.save(out, "PDF", resolution=150, creationDate=time.gmtime(1799625600), modDate=time.gmtime(1799625600), producer="Office scanner", title="Loan form"); return out.getvalue()


FORMS = {"loan-form_kelsmouth.pdf": "kelsmouth", "loan-form_hollin-reach.pdf": "hollin", "loan-form_st-orwen.pdf": "orwen", "loan-form_city-archive.pdf": "archive", "loan-form_marchetti.pdf": "marchetti"}
