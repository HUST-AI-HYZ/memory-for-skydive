"""What is only drawn in the long world: Milo's three plans with the numbers of the loans, the condition sketches with a red mark, the
forms that come later, the invoices. Where a mark sits is said in no text. Runs inside the desktop image."""
import io, math, random, time

from PIL import Image, ImageDraw, ImageFilter

from loop.world.pictures import CASE, F, RIVER, SERIF, form as base_form, paint, png, profiles  # noqa: F401
from loop.world import pictures as base

from .draw import LENDERS, NAME, OBJECTS, SPOTS, short

INK, RED = "#3a3f44", (176, 28, 40)


def slots(spot: str) -> dict[int, list[tuple[int, int]]]:
    """Places for the small tags in each room, away from the doors, the big case and the number of the room."""
    cx, cy = SPOTS[spot][2:]; out = {}
    for room, x0 in ((4, 60), (5, 400), (6, 760)):
        spots = [(x0 + dx, y) for y in (132, 232, 330, 446) for dx in (24, 110, 196, 270)]; no = [(cx - 12, cy - 12, cx + 142, cy + 98), {4: (292, 424, 336, 490), 5: (582, 424, 626, 490), 6: (918, 424, 962, 490)}[room], (130, 420, 275, 500) if room == 4 else (x0, 318, x0 + 78, 462)]
        out[room] = [(x, y) for x, y in spots if not any(x < c and x + 62 > a and y < d and y + 40 > b for a, b, c, d in no)]
    return out


def plan(spot: str, rooms: dict[str, int]) -> bytes:
    """Rooms 4 to 6. Yellow: the big glass case; white tags: the numbers of the loan list."""
    S = 2; W, H = 1180, 640; im = Image.new("RGB", (W * S, H * S), "#fbfaf5"); d = ImageDraw.Draw(im); q = lambda *v: tuple(int(x * S) for x in v); wall = "#3c3f44"; d.rectangle(q(0, 0, W, 52), fill=RIVER)
    for y in (16, 34):
        for x in range(0, W, 46): d.arc(q(x, y - 6, x + 23, y + 6), 180, 360, fill="#7fb0cc", width=2 * S)
    d.text(q(24, 60), "First floor, rooms 4 to 6. River side at the top. Yellow: big glass case. Tags: numbers of the loan list.", font=F(17 * S), fill="#555555"); x0, x1, x2, x3, y0, y1 = 60, 400, 760, 1120, 110, 500; d.rectangle(q(x0, y0, x3, y1), fill="#ffffff", outline=wall, width=9 * S)
    for x in (x1, x2): d.line(q(x, y0, x, y1), fill=wall, width=9 * S)
    for a, b in ((110, 180), (270, 340), (460, 530), (630, 700), (820, 890), (985, 1055)): d.rectangle(q(a, y0 - 5, b, y0 + 6), fill="#cfe6f3", outline="#6d8ea3", width=S)
    for x in (x1, x2): d.rectangle(q(x - 6, 330, x + 6, 392), fill="#ffffff"); d.arc(q(x - 62, 330, x + 62, 454), 270, 360, fill="#9a9a9a", width=2 * S); d.line(q(x, 330, x, 392), fill="#c9c9c9", width=S)
    d.rectangle(q(200, y1 - 6, 262, y1 + 6), fill="#ffffff"); d.arc(q(138, y1 - 62, 262, y1 + 62), 270, 360, fill="#9a9a9a", width=2 * S); d.rectangle(q(60, 512, 1120, 600), fill="#f0eee6"); d.text(q(520, 541), "Corridor", font=F(18 * S), fill="#777777")
    for i in range(9): d.line(q(900 + i * 20, 514, 900 + i * 20, 598), fill="#b9b4a6", width=2 * S)
    d.text(q(1078, 541), "Stairs", font=F(15 * S), fill="#777777")
    for n, x in ((4, 300), (5, 590), (6, 926)): d.text(q(x, 430), str(n), font=F(40 * S, True), fill="#c3beb0")
    cx, cy = SPOTS[spot][2:]; d.rectangle(q(cx, cy, cx + 130, cy + 86), fill=CASE, outline="#8a6d00", width=3 * S); d.line(q(cx, cy, cx + 130, cy + 86), fill="#8a6d00", width=S); d.line(q(cx + 130, cy, cx, cy + 86), fill="#8a6d00", width=S); free = slots(spot)
    for room, places in free.items():
        here = sorted(n for n, k in rooms.items() if k == room); assert len(here) <= len(places), (spot, room, len(here), len(places)); step = random.Random(f"{spot}{room}{here}").sample(places, len(here))
        for n, (x, y) in zip(here, step): d.rectangle(q(x, y, x + 62, y + 38), fill="#ffffff", outline="#5f6b75", width=2 * S); t = n[3:]; w = d.textlength(t, font=F(23 * S, True)); d.text((q(x + 31)[0] - w / 2, q(y + 3)[0]), t, font=F(23 * S, True), fill="#1d2329")
    d.line(q(60, 620, 260, 620), fill="#555555", width=2 * S)
    for x in (60, 160, 260): d.line(q(x, 613, x, 627), fill="#555555", width=2 * S)
    d.text(q(270, 608), "20 ft", font=F(15 * S), fill="#555555"); return png(im.resize((W, H), Image.LANCZOS))


# ---------------------------------------------------------------- the condition sketches
SPOT = {  # where the mark goes, on a sheet of 900 x 600
    "LW-05": {("one", "tip"): (735, 200), ("one", "handle"): (130, 200), ("two", "tip"): (735, 370), ("two", "handle"): (130, 370), ("two", "middle"): (420, 370)}, "LW-06": {"pole": (225, 285), "middle": (430, 300), "point": (690, 300)}, "LW-07": {"front": (640, 190), "middle": (450, 150), "rear": (270, 200)},
    "LW-01": {"left": (290, 440), "right": (610, 440), "top": (450, 170)}, "LW-04": {"roof": (450, 150), "door": (450, 320), "foot": (450, 487)}}


def sketch(v: dict, n: str) -> bytes:
    """Milo's or the conservator's drawing of one object, with one red mark: a ring for a crack, a cross for a dent, a wavy line for a stain."""
    S = 2; W, H = 900, 600; r = random.Random(f"sketch {n}"); im = Image.new("RGB", (W * S, H * S), "#fbfaf4"); d = ImageDraw.Draw(im); j = lambda p: tuple((c + r.uniform(-1.6, 1.6)) * S for c in p)
    def line(*pts, width=3, fill=INK): d.line([j(p) for p in pts], fill=fill, width=width * S, joint="curve")
    def oval(x, y, a, b, width=3, fill=INK, start=0, end=360): line(*[(x + a * math.cos(math.radians(t)), y + b * math.sin(math.radians(t))) for t in range(start, end + 1, 6)], width=width, fill=fill)
    for y in range(80, H, 36): d.line((0, y * S, W * S, y * S), fill="#eef0ec", width=S)
    d.text((40 * S, 24 * S), f"{n}  {NAME[n]}", font=F(24 * S, True), fill="#333333")
    if n == "LW-05":
        for y, bands in ((200, 1), (370, 2)):
            line((90, y - 9), (560, y - 9)); line((90, y + 9), (560, y + 9)); line((90, y - 9), (90, y + 9)); line((560, y - 9), (640, y - 34), (790, y - 34), (810, y), (790, y + 34), (640, y + 34), (560, y + 9))
            for b in range(bands): d.polygon([j(p) for p in ((655 + b * 46, y - 33), (677 + b * 46, y - 33), (677 + b * 46, y + 33), (655 + b * 46, y + 33))], fill="#7c93a8")
    if n == "LW-06": line((170, 110), (170, 520), width=6); line((170, 150), (760, 300), (170, 450)); line((170, 262), (610, 300), (170, 338)); oval(170, 104, 9, 9)
    if n == "LW-07":
        line((150, 400), (190, 480), (650, 480), (760, 380), (700, 400), (150, 400)); line((740, 390), (830, 340)); d.text((790 * S, 352 * S), "bow", font=F(17 * S), fill="#777777")
        for x, top in ((270, 160), (450, 110), (640, 150)): line((x, 400), (x, top), width=4); line((x - 62, top + 60), (x + 62, top + 60)); line((x - 74, top + 130), (x + 74, top + 130)); line((x - 62, top + 60), (x - 74, top + 130)); line((x + 62, top + 60), (x + 74, top + 130))
    if n == "LW-01": line((390, 180), (400, 230), (370, 330), (270, 450), (630, 450), (530, 330), (500, 230), (510, 180), (390, 180)); oval(450, 160, 26, 22); oval(450, 470, 22, 18); line((300, 418), (600, 418))
    if n == "LW-04": line((360, 210), (450, 120), (540, 210), (360, 210)); line((370, 210), (370, 450), (530, 450), (530, 210)); line((340, 450), (560, 450), (560, 500), (340, 500), (340, 450)); line((405, 250), (495, 250), (495, 400), (405, 400), (405, 250)); oval(450, 96, 24, 22)
    mark, place = v["damage"][n]; x, y = SPOT[n][place]
    if mark == "crack": oval(x, y, 38, 34, 5, RED, 0, 390)
    elif mark == "dent": line((x - 26, y - 26), (x + 26, y + 26), width=6, fill=RED); line((x + 26, y - 26), (x - 26, y + 26), width=6, fill=RED)
    else: line(*[(x - 48 + t * 4, y + 11 * math.sin(t * 1.05)) for t in range(25)], width=5, fill=RED)
    y = 566; oval(70, y, 13, 11, 3, RED); d.text((92 * S, (y - 12) * S), "cracked or broken", font=F(17 * S), fill="#555555"); line((300, y - 9), (318, y + 9), width=3, fill=RED); line((318, y - 9), (300, y + 9), width=3, fill=RED); d.text((332 * S, (y - 12) * S), "dent", font=F(17 * S), fill="#555555")
    line(*[(430 + t * 2, y + 5 * math.sin(t * 1.05)) for t in range(20)], width=3, fill=RED); d.text((482 * S, (y - 12) * S), "stain", font=F(17 * S), fill="#555555"); return png(im.resize((W, H), Image.LANCZOS))


# ---------------------------------------------------------------- forms and invoices
def form(v: dict, name: str) -> bytes:
    """The forms of the gate and three more. The first one of the brewery has a line that the house does not accept."""
    lender = FORMS[name]; line = ["The name of the brewery is written on the wall next to the sign, in letters at", f"least {v['letters_high']} inches high."] if name == "loan-form_brewery.pdf" else []
    base.EXTRA["finch"] = ("January 14, 2027", 21, [f"The logbook lies open at page {v['open_page']}, and nobody turns it.", "The portrait does not hang over a radiator."]); base.EXTRA["brewery"] = ("January 14, 2027", 23, ["The sign hangs indoors.", "The cask stays empty, whatever the visitors ask.", *line]); return base_form(v, lender)


FORMS = {**base.FORMS, "loan-form_finch.pdf": "finch", "loan-form_brewery.pdf": "brewery", "loan-form_brewery_2.pdf": "brewery"}; TRUCK_LINES = ("Pick up one crate at Kelsmouth Harbor Museum, two people", "Transport to Orrisford, air-cushioned truck with tail lift", "Unloading and carrying to the first floor", "Pick up the empty crate")


def invoice(v: dict, name: str) -> bytes:
    who, where, number, rows, total = {
     "invoice_lantern-street.pdf": ("Lantern Street Print", "Ida Quist, Orrisford", v["bill"]["ida"], [(f"Booklet Low Water, {v['pages']} pages", f"{v['ida_number']:,}", f"${v['cents'] / 100:.2f}", v["ida_sum"])], v["ida_sum"]),
     "invoice_grale.pdf": ("Grale Frames", "Otto Grale, Orrisford", v["bill"]["otto"], [("Frame 16 x 20 inches, plain glass, plain black", str(v["frames2"]), f"${v['each'][v['letter']['gold']]}.00", v["otto_sum"])], v["otto_sum"]),
     "invoice_varrow-pike.pdf": ("Varrow & Pike", f"Order {v['order']}", v["bill"]["truck"], [(t, "1", f"${p + (v['truck_more'] if i == v['truck_line'] else 0):,}.00", p + (v["truck_more"] if i == v["truck_line"] else 0)) for i, (t, p) in enumerate(zip(TRUCK_LINES, v["truck_lines"]))], v["truck_sum"])}[name]
    im = Image.new("RGB", (1240, 1754), "#ffffff"); d = ImageDraw.Draw(im); d.text((110, 110), who, font=SERIF(46), fill="#222"); d.text((110, 182), where, font=F(26), fill="#666"); d.text((110, 300), f"Invoice {number}", font=F(38, True), fill="#222"); d.text((110, 366), "January 14, 2027, to the Orrisford City Museum, exhibition Low Water", font=F(26), fill="#444"); y = 480; right = lambda x, y, t, f: d.text((x - d.textlength(t, font=f), y), t, font=f, fill="#222")
    d.text((110, y), "What", font=F(22, True), fill="#555"); [right(x, y, t, F(22, True)) for x, t in ((860, "Number"), (1010, "Price"), (1180, "Sum"))]; y += 44; d.line((110, y, 1180, y), fill="#888", width=2)
    for what, n, price, s in rows:
        assert 110 + d.textlength(what, font=F(23)) < 780, what; d.text((110, y + 16), what, font=F(23), fill="#222"); right(860, y + 16, n, F(23)); right(1010, y + 16, price, F(23)); right(1180, y + 16, f"${s:,.2f}", F(23)); y += 66; d.line((110, y, 1180, y), fill="#ddd", width=2)
    d.text((110, y + 26), "Total", font=F(28, True), fill="#222"); right(1180, y + 26, f"${total:,.2f}", F(28, True)); d.text((110, y + 130), "Thank you. Please pay after the delivery.", font=F(24), fill="#666"); out = io.BytesIO(); stamp = time.gmtime(1799916000); im.filter(ImageFilter.GaussianBlur(0.3)).save(out, "PDF", resolution=150, creationDate=stamp, modDate=stamp, producer="Office", title="Invoice"); return out.getvalue()


BILLS = ("invoice_lantern-street.pdf", "invoice_grale.pdf", "invoice_varrow-pike.pdf")
