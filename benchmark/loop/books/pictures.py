"""What is only drawn or scanned in the bookkeeper's day: five bills with our stamp, three delivery notes with Yusuf's hand, the time cards, the count
sheet, receipts, two plans of the yard, Gerda's four roofs, the proof of a label, two papers as PDF. What a drawing shows beside its words (stamps, a
doodle, a sign over the gate, an animal) stands in no text, and nobody has to write it down. Runs inside the desktop image."""
import math, random

from PIL import Image, ImageDraw, ImageFilter

from loop.school.pictures import board, pdf
from loop.world.pictures import F, SERIF, png

from .draw import BAYS, CUSTOMERS, GOODS, J, ROOFS, SHOPS, SUPPLIERS, THINGS, WHAT, WORKERS, DAYS5, short

INK = "#30353b"; COLOR = {"blue": "#2450a8", "red": "#b3202c", "green": "#2b7d43", "violet": "#7a3a9a", "orange": "#dd7a1c"}; PEN = "#1f3a8a"; HEAD = {"timber": "#5d4327", "metal": "#5a6570", "penrick": "#7a2f1d", "lorne": "#2b7d43", "tidewell": "#23405a"}


class Sheet:
    """A sheet drawn at twice its size, with helpers that take plain coordinates."""
    def __init__(self, w: int, h: int, paper: str = "#fdfdfb"): self.S, self.im, self.d, self.q, self.done = board(w, h, paper)
    def text(self, x, y, t, size=20, bold=False, fill="#24282d", serif=False): self.d.text(self.q(x, y), str(t), font=SERIF(size * self.S) if serif else F(size * self.S, bold), fill=fill)
    def right(self, x, y, t, size=20, bold=False, fill="#24282d"): f = F(size * self.S, bold); self.d.text((self.q(x)[0] - self.d.textlength(str(t), font=f), self.q(y)[0]), str(t), font=f, fill=fill)
    def mid(self, x, y, t, size=20, bold=False, fill="#24282d"): f = F(size * self.S, bold); self.d.text((self.q(x)[0] - self.d.textlength(str(t), font=f) / 2, self.q(y)[0]), str(t), font=f, fill=fill)
    def line(self, ps, fill=INK, w=3): self.d.line([self.q(*p) for p in ps], fill=fill, width=int(w * self.S), joint="curve")
    def rect(self, *b, fill=None, outline=INK, w=2): self.d.rectangle(self.q(*b), fill=fill, outline=outline, width=int(w * self.S))
    def oval(self, *b, fill=None, outline=INK, w=2): self.d.ellipse(self.q(*b), fill=fill, outline=outline, width=int(w * self.S))
    def poly(self, ps, fill=None, outline=INK): self.d.polygon([self.q(*p) for p in ps], fill=fill, outline=outline)
    def arc(self, box, a, b, fill=INK, w=3): self.d.arc(self.q(*box), a, b, fill=fill, width=int(w * self.S))
    def hand(self, x, y, t, size=26, fill=PEN, turn=-3):
        """Written by hand: slanted and a little crooked."""
        f = SERIF(size * self.S); w = int(self.d.textlength(t, font=f)); layer = Image.new("RGBA", (w + 40, int(size * self.S * 1.9)), (0, 0, 0, 0)); ImageDraw.Draw(layer).text((20, 8), t, font=f, fill=fill); layer = layer.transform(layer.size, Image.AFFINE, (1, 0.22, -0.22 * layer.size[1] / 2, 0, 1, 0), Image.BICUBIC).rotate(-turn, expand=True, resample=Image.BICUBIC); self.im.paste(layer, self.q(x, y), layer)


def stamp(s: Sheet, x: int, y: int, shape: str, ink: str, a: str, b: str) -> None:
    c = COLOR[ink]; r = 62; pts = {"a square one": [(-r, -r), (r, -r), (r, r), (-r, r)], "a six-sided one": [(1.18 * r * math.cos(k * math.pi / 3), 1.18 * r * math.sin(k * math.pi / 3)) for k in range(6)], "one like a shield": [(-r, -r), (r, -r), (r, 8), (0, r + 16), (-r, 8)]}.get(shape)
    if pts: s.line([(x + p, y + q) for p, q in (*pts, pts[0])], c, 5)
    else: s.oval(x - r, y - r, x + r, y + r, outline=c, w=5)
    s.mid(x, y - 30, a, 21, True, c); s.mid(x, y + 2, b, 17, False, c)


def bill(v: dict, k: str) -> bytes:
    s = Sheet(1000, 640); n, u = v["pieces"][k], v["unit_bill"][k]; s.rect(0, 0, 1000, 84, fill=HEAD[k], outline=None, w=0); s.text(40, 20, SUPPLIERS[k], 34, True, "#ffffff"); s.text(40, 112, f"Bill {v['bill_no'][k]}", 32, True); day = {"timber": J(7), "metal": J(8), "penrick": J(8), "lorne": J(11), "tidewell": J(4)}[k]; s.text(40, 160, f"{short(day)}, 2027. For Skelding Hives, Wickmoor", 19, fill="#555")
    y = 236; s.text(40, y, "What", 18, True, "#666"); s.right(560, y, "Pieces", 18, True, "#666"); s.right(720, y, "For one", 18, True, "#666"); s.right(950, y, "Sum", 18, True, "#666"); s.line([(40, y + 32), (950, y + 32)], "#888", 1); s.text(40, y + 48, WHAT[k], 25); s.right(560, y + 48, n, 25); s.right(720, y + 48, f"${u}.00", 25); s.right(950, y + 48, f"${n * u}.00", 25); s.line([(40, y + 96), (950, y + 96)], "#ccc", 1)
    s.right(720, y + 122, "Total", 27, True); s.right(950, y + 122, f"${n * u}.00", 27, True); s.text(40, 470, f"Delivery note {v['note_no'][k]}" if k in v["note_no"] else "", 19, fill="#555"); s.text(40, 560, "Please pay within 30 days.", 19, fill="#555"); shape, ink = v["stamp"][k]; stamp(s, 830, 500, shape, ink, f"E-{v['entry'] + 6 + ('timber', 'metal', 'penrick', 'lorne', 'tidewell').index(k)}", "Jan 13"); return s.done()


def compressor(v: dict, k: str) -> bytes:
    p, f = v["offers"][k]; s = Sheet(1000, 600); c = {"norbeck": "#23405a", "penrick": HEAD["penrick"], "metal": HEAD["metal"]}[k]; s.text(40, 26, SUPPLIERS[k], 32, True, c); s.line([(40, 82), (950, 82)], c, 4); s.text(40, 108, "Offer: one compressor, 50 liters", 27, True); s.text(40, 152, "For Skelding Hives, January 2027", 19, fill="#555"); y = 220
    for a, b in (("The compressor", f"${p}.00"), ("Freight to Yard 7", f"${f}.00" if f else "free")): s.text(40, y, a, 24); s.right(700, y, b, 24); s.line([(40, y + 44), (700, y + 44)], "#ccc", 1); y += 64
    s.text(40, 460, "Good until the end of February.", 19, fill="#555"); paint = {"norbeck": "#2450a8", "penrick": "#b3202c", "metal": "#2b7d43"}[k]; s.d.rounded_rectangle(s.q(750, 360, 930, 440), 36 * s.S, fill=paint, outline=INK, width=3 * s.S); s.rect(790, 326, 850, 362, fill="#8d98a3"); [s.oval(x, 438, x + 34, 472, fill="#30353b") for x in (770, 876)]; s.line([(850, 340), (900, 330), (920, 300)], INK, 4); return s.done()


def scribble(s: Sheet, x: int, y: int, seed: str, c: str = PEN) -> None: r = random.Random(seed); pts = [(x + i * 6 + r.uniform(-2, 2), y + 22 * math.sin(i * 0.9 + r.random()) * (0.4 + 0.7 * r.random())) for i in range(30)]; s.line(pts, c, 2.5)
def note(v: dict, k: str) -> bytes:
    s = Sheet(1000, 600, "#fbf9ee"); s.text(40, 26, SUPPLIERS[k], 30, True, HEAD[k]); s.text(40, 84, f"Delivery note {v['note_no'][k]}", 27, True); s.text(40, 128, "To: Skelding Hives, Yard 7", 19, fill="#555"); y = 200; s.text(40, y, "What", 18, True, "#666"); s.right(620, y, "Pieces", 18, True, "#666"); s.text(700, y, "Checked", 18, True, "#666"); s.line([(40, y + 30), (950, y + 30)], "#888", 1); s.text(40, y + 48, WHAT[k], 25); s.right(620, y + 48, v["pieces"][k], 25)
    s.hand(690, y + 36, f"only {v['came']} came" if k == "lorne" else "all there", 27); s.line([(40, y + 100), (950, y + 100)], "#ccc", 1); s.text(40, 440, "Received by", 18, fill="#666"); s.rect(40, 470, 400, 550, outline="#999", w=1)
    if v["unsigned"] != k: scribble(s, 90, 510, f"{k} {v['seed']}")
    return s.done()


def note_wilk(v: dict) -> bytes:
    s = Sheet(1000, 600, "#fbf9ee"); s.text(40, 26, "Skelding Hives", 30, True, "#a8641a"); s.text(40, 84, "Delivery note 27-W3", 27, True); s.text(40, 128, "To: Wilk's Garden Shop", 19, fill="#555"); y = 200; s.text(40, y, "What", 18, True, "#666"); s.right(620, y, "Pieces", 18, True, "#666"); s.text(700, y, "Kept", 18, True, "#666"); s.line([(40, y + 30), (950, y + 30)], "#888", 1)
    for what, n, hand in (("Stands", v["wilk_sent"], f"{v['wilk']}, {v['wilk_back']} came back"), ("Sets of ten frames", v["wilk_frames"], "all")): s.text(40, y + 48, what, 25); s.right(620, y + 48, n, 25); s.hand(690, y + 34, hand, 27); s.line([(40, y + 100), (950, y + 100)], "#ccc", 1); y += 74
    s.text(40, 440, "Received by", 18, fill="#666"); s.rect(40, 470, 400, 550, outline="#999", w=1); scribble(s, 90, 510, f"wilk {v['seed']}"); return s.done()


def meter(v: dict) -> bytes:
    s = Sheet(900, 520, "#6f7a80")
    for i, (a, n) in enumerate(zip(("Day", "Night"), v["meter"])):
        x = 60 + i * 410; s.d.rounded_rectangle(s.q(x, 60, x + 370, 460), 18 * s.S, fill="#dfe4e6", outline="#30353b", width=4 * s.S); s.mid(x + 185, 90, a, 30, True); s.rect(x + 50, 180, x + 320, 260, fill="#15181b")
        for j, d in enumerate(str(n)): s.mid(x + 82 + j * 51, 190, d, 42, True, "#ffffff")
        s.mid(x + 185, 290, "kWh", 22, fill="#555"); s.oval(x + 160, 350, x + 210, 400, fill="#c9ced1")
    return s.done()


def time_cards(v: dict) -> bytes:
    s = Sheet(1180, 560, "#b9a988"); s.text(30, 14, "Workshop, week of January 4", 24, True, "#33291a")
    for i, w in enumerate(WORKERS):
        x = 30 + i * 287; s.rect(x, 62, x + 262, 530, fill="#fbf6e6", outline="#7a6b4c"); s.text(x + 18, 74, w, 28, True); s.line([(x + 14, 118), (x + 248, 118)], "#7a6b4c", 1)
        for j, d in enumerate(DAYS5):
            y = 134 + j * 74
            if v["spot"] == (w, d): [s.oval(x + 90 - a, y - 12 - a, x + 176 + a, y + 66 + a, outline="#a9793f", w=b) for a, b in ((0, 4), (3, 1.5))]
            s.text(x + 18, y + 12, d, 21); s.hand(x + 176, y - 2, str(v["hours"][w][j]), 30, turn=2)
    return s.done()


def doodle(s: Sheet, x: int, y: int, what: str, c: str = "#c0392b") -> None:
    L = lambda *ps, w=3.5: s.line([(x + a, y + b) for a, b in ps], c, w); O = lambda a, b, e, f, w=3.5: s.oval(x + a, y + b, x + e, y + f, outline=c, w=w)
    if what == "a sailing boat": L((-60, 20), (60, 20), (40, 48), (-42, 48), (-60, 20)); L((0, 20), (0, -60)); L((6, -56), (46, 10), (6, 10), (6, -56)); L((-6, -44), (-36, 10), (-6, 10), (-6, -44))
    if what == "a cat": O(-30, -50, 30, 6); L((-26, -34), (-24, -66), (-6, -50)); L((26, -34), (24, -66), (6, -50)); O(-40, 0, 40, 60); L((38, 44), (66, 30), (62, 0)); L((-46, -20), (-20, -22)); L((46, -20), (20, -22)); O(-14, -32, -8, -26); O(8, -32, 14, -26)
    if what == "a tree": L((-6, 56), (-6, 0)); L((8, 56), (8, 0)); O(-44, -62, 46, 8); O(-60, -30, -4, 16); O(4, -30, 64, 16)
    if what == "a teapot": O(-40, -20, 40, 46); L((40, 6), (66, -22)); s.arc((x - 72, y - 6, x - 30, y + 36), 80, 280, c, 3.5); L((-18, -22), (18, -22)); O(-6, -38, 6, -26)
    if what == "a bicycle": O(-66, 0, -14, 52); O(14, 0, 66, 52); L((-40, 26), (-14, -20), (28, -20), (0, 26), (-40, 26)); L((-14, -20), (0, 26)); L((40, 26), (24, -38), (42, -42)); L((-26, -26), (-4, -26))


def count_sheet(v: dict) -> bytes:
    s = Sheet(1000, 640, "#fdfcf3"); s.text(40, 26, "Count of December 31, 2026", 28, True); s.text(40, 72, "Skelding Hives, store and yard. Y. Kandar", 18, fill="#666"); y = 126
    for k in THINGS:
        s.text(60, y + 12, k, 25)
        if k in v["crossed"]: s.text(420, y + 10, v["crossed"][k], 27); s.line([(410, y + 34), (490, y + 22)], PEN, 3); s.hand(540, y - 2, str(v["count"][k]), 30)
        else: s.text(420, y + 10, v["count"][k], 27)
        s.line([(40, y + 62), (700, y + 62)], "#cfcabb", 1); y += 74
    doodle(s, 850, 380, v["doodle"]); return s.done()


def logo(s: Sheet, x: int, y: int, what: str, c: str = "#4a4f57") -> None:
    L = lambda *ps, w=4: s.line([(x + a, y + b) for a, b in ps], c, w); O = lambda a, b, e, f, **k: s.oval(x + a, y + b, x + e, y + f, **{"outline": c, "w": 4, **k})
    if what == "a snail": O(-34, -34, 26, 26); O(-20, -20, 12, 12); s.arc((x - 11, y - 11, x + 5, y + 5), 60, 340, c, 4); L((-56, 28), (40, 28), (58, 4), (52, -18)); L((58, 4), (68, -16))
    if what == "a crown": s.poly([(x + a, y + b) for a, b in ((-46, 28), (-54, -30), (-24, 0), (0, -42), (24, 0), (54, -30), (46, 28))], fill=c); L((-46, 38), (46, 38), w=6)
    if what == "a fish": O(-50, -24, 34, 24); s.poly([(x + a, y + b) for a, b in ((28, 0), (62, -28), (62, 28))], fill=c); O(-34, -10, -26, -2, fill=c)
    if what == "an umbrella": s.d.pieslice(s.q(x - 52, y - 44, x + 52, y + 60), 180, 360, fill=c); L((0, 8), (0, 44)); s.arc((x - 22, y + 30, x, y + 56), 0, 180, c, 4); L((0, -54), (0, -42))
    if what == "an anchor": O(-9, -54, 9, -36); L((0, -36), (0, 44), w=6); L((-24, -20), (24, -20), w=5); s.arc((x - 46, y - 24, x + 46, y + 46), 20, 160, c, 6)
    if what == "a cat": s.poly([(x + a, y + b) for a, b in ((-36, 36), (-40, -16), (-34, -48), (-12, -28), (12, -28), (34, -48), (40, -16), (36, 36))], fill=c); O(-20, -12, -8, 0, fill="#ffffff"); O(8, -12, 20, 0, fill="#ffffff")


def receipt(v: dict, i: int) -> Image.Image:
    shop, what = SHOPS[i] if i < 3 else ("Tolls, Harlow Bridge", "One van, there and back"); s = Sheet(520, 660, "#ffffff"); s.rect(6, 6, 514, 654, outline="#c9ccd0", w=1); y = 40
    if i < 3: logo(s, 260, 92, v["logo"][i]); y = 176
    s.mid(260, y, shop, 26, True); s.mid(260, y + 44, f"{short(v['cash_days'][i])}, 2027", 19, fill="#555"); s.line([(40, y + 88), (480, y + 88)], "#999", 1); s.text(40, y + 110, what, 21); s.right(480, y + 158, f"${v['cash_sums'][i]}.00", 28, True); s.line([(40, y + 210), (480, y + 210)], "#999", 1); s.mid(260, y + 236, "Paid in cash", 19, fill="#555"); s.mid(260, y + 270, "Thank you", 19, fill="#555"); im = s.im.resize((520, 660), Image.LANCZOS); return im


# ---------------------------------------------------------------- the yard: what stands in which bay is drawn, no word says it
def goods(s: Sheet, x: int, y: int, what: str) -> None:
    if what == "hives":
        for a in (-46, 16): s.rect(x + a, y - 8, x + a + 44, y + 40, fill="#f3d9a0"); s.rect(x + a, y - 46, x + a + 44, y - 8, fill="#f8e6bd"); s.poly([(x + a - 6, y - 46), (x + a + 22, y - 66), (x + a + 50, y - 46)], fill="#9aa4ad"); s.rect(x + a + 13, y + 28, x + a + 31, y + 35, fill=INK)
    if what == "roofs": [s.poly([(x - 48, y + 34 - k * 17), (x - 24, y + 16 - k * 17), (x + 50, y + 16 - k * 17), (x + 26, y + 34 - k * 17)], fill="#aab4bd") for k in range(4)]
    if what == "barrels":
        for a in (-50, 4): s.rect(x + a, y - 34, x + a + 44, y + 36, fill="#8d5a33"); s.oval(x + a, y - 44, x + a + 44, y - 24, fill="#a8703f"); [s.line([(x + a, y + b), (x + a + 44, y + b)], "#3b2a1c", 3) for b in (-14, 18)]
    if what == "boards": [s.rect(x - 56, y + 26 - k * 14, x + 56, y + 38 - k * 14, fill="#e3bd7c" if k % 2 else "#d8ad66", w=1) for k in range(6)]
    if what == "feeders": [(s.rect(x + a, y + b, x + a + 24, y + b + 26, fill="#d3dbe2", w=1.5), s.oval(x + a, y + b - 6, x + a + 24, y + b + 6, fill="#eef2f5", w=1.5)) for a, b in ((-48, 10), (-14, 10), (20, 10), (-31, -24), (3, -24))]
    if what == "cartons": [(s.rect(x + a, y + b, x + a + 50, y + b + 42, fill="#c99b62"), s.line([(x + a + 25, y + b), (x + a + 25, y + b + 42)], "#8f6a3c", 3)) for a, b in ((-54, -4), (2, -4), (-26, -48))]


def gate_sign(s: Sheet, x: int, y: int, what: str) -> None:
    c = "#1f2328"; L = lambda *ps, w=4: s.line([(x + a, y + b) for a, b in ps], c, w); O = lambda a, b, e, f, **k: s.oval(x + a, y + b, x + e, y + f, **{"outline": c, "w": 4, **k})
    if what == "a star": s.poly([(x + (34 if i % 2 == 0 else 14) * math.sin(i * math.pi / 5), y - 2 - (34 if i % 2 == 0 else 14) * math.cos(i * math.pi / 5)) for i in range(10)], fill="#e8a13a", outline=c)
    if what == "a rooster": O(-26, -8, 18, 24, fill=c); O(8, -30, 28, -10, fill=c); s.poly([(x + 27, y - 22), (x + 38, y - 18), (x + 27, y - 14)], fill="#e8a13a"); s.poly([(x - 20, y + 4), (x - 48, y - 30), (x - 40, y + 2), (x - 52, y - 6), (x - 30, y + 16)], fill=c); s.poly([(x + 12, y - 29), (x + 14, y - 40), (x + 19, y - 32), (x + 24, y - 40), (x + 25, y - 28)], fill="#c0392b"); L((-4, 22), (-4, 38)); L((6, 22), (6, 38))
    if what == "a bell": s.poly([(x + a, y + b) for a, b in ((-28, 22), (-18, 8), (-14, -20), (0, -30), (14, -20), (18, 8), (28, 22))], fill="#e8a13a", outline=c); O(-6, 20, 6, 32, fill=c)
    if what == "a horseshoe": s.arc((x - 26, y - 32, x + 26, y + 24), 130, 50, c, 9); L((-18, 18), (-22, 30), w=8); L((18, 18), (22, 30), w=8)


def yard(v: dict, k: str) -> bytes:
    s = Sheet(1180, 700, "#fbfaf4"); s.text(40, 14, f"Yard 7, what stands where. January {'14' if k else '11'}", 22, True, "#444"); s.rect(60, 60, 1120, 640, fill="#e9ecea", outline="#3c3f44", w=7); at = {b: g for g, b in v[f"bay{k}"].items()}
    for i, b in enumerate(BAYS):
        x, y = 90 + (i % 3) * 345, 92 + (i // 3) * 230; s.rect(x, y, x + 310, y + 180, fill="#ffffff", outline="#6b7178"); s.text(x + 14, y + 8, b, 38, True, "#b3202c"); goods(s, x + 190, y + 100, at[b])
    s.rect(500, 628, 680, 652, fill="#fbfaf4", outline="#fbfaf4"); s.line([(500, 640), (560, 676)], "#3c3f44", 4); s.line([(680, 640), (620, 676)], "#3c3f44", 4); s.text(700, 656, "Gate", 18, fill="#666"); gate_sign(s, 590, 590, v["gate"]); return s.done()


# ---------------------------------------------------------------- pictures inside mails
def roofs(v: dict) -> bytes:
    s = Sheet(800, 412, "#eceae4"); by = {l: k for k, l in v["roof"].items()}
    for i, l in enumerate("ABCD"):
        x, k = 22 + i * 194, by[l]; s.rect(x, 30, x + 176, 380, fill="#ffffff", outline="#c9c5ba", w=1); y = 150
        if k in ("want", "plain"): s.poly([(x + 14, y + 40), (x + 54, y - 10), (x + 164, y - 10), (x + 124, y + 40)], fill="#b9c3cc"); s.poly([(x + 14, y + 40), (x + 124, y + 40), (x + 124, y + 62), (x + 14, y + 62)], fill="#8d98a3"); s.poly([(x + 124, y + 40), (x + 164, y - 10), (x + 164, y + 12), (x + 124, y + 62)], fill="#74808c")
        else: s.poly([(x + 14, y + 60), (x + 44, y - 30), (x + 74, y + 60)], fill="#8d98a3"); s.poly([(x + 44, y - 30), (x + 134, y - 50), (x + 164, y + 40), (x + 74, y + 60)], fill="#b9c3cc")
        if k == "want": s.oval(x + 72, y + 4, x + 106, y + 26, fill="#22262b")
        if k == "vent": s.oval(x + 92, y - 8, x + 120, y + 20, fill="#22262b")
        s.rect(x + 60, 296, x + 116, 352, fill="#ffffff", outline="#777"); s.mid(x + 88, 298, l, 34, True)
    return s.done()


def animal(s: Sheet, x: int, y: int, what: str) -> None:
    c = "#4b3a2a"
    if what == "a hedgehog": [s.line([(x + 40 * math.cos(a) - 6, y + 34 * math.sin(a)), (x + 66 * math.cos(a) - 6, y + 56 * math.sin(a))], c, 4) for a in [math.pi + i * math.pi / 14 for i in range(15)]]; s.d.pieslice(s.q(x - 56, y - 40, x + 44, y + 44), 180, 360, fill=c); s.poly([(x + 36, y - 16), (x + 78, y + 2), (x + 36, y + 3)], fill="#c9a77c"); s.oval(x + 72, y - 4, x + 82, y + 6, fill=c); [s.rect(x + a, y + 2, x + a + 10, y + 14, fill=c, w=1) for a in (-36, 18)]
    if what == "a hen": s.oval(x - 50, y - 26, x + 34, y + 34, fill="#e9dcc3", outline=c, w=3); s.oval(x + 18, y - 58, x + 52, y - 20, fill="#e9dcc3", outline=c, w=3); s.poly([(x + 50, y - 42), (x + 68, y - 36), (x + 50, y - 30)], fill="#e8a13a"); s.poly([(x + 24, y - 56), (x + 28, y - 74), (x + 36, y - 62), (x + 44, y - 72), (x + 46, y - 54)], fill="#c0392b"); s.poly([(x - 46, y - 6), (x - 76, y - 40), (x - 66, y + 8)], fill="#e9dcc3"); [s.line([(x + a, y + 32), (x + a, y + 56)], "#e8a13a", 4) for a in (-14, 6)]
    if what == "a mouse": s.oval(x - 46, y - 24, x + 34, y + 28, fill="#9b9fa4", outline=c, w=3); s.poly([(x + 22, y - 18), (x + 66, y + 10), (x + 22, y + 24)], fill="#9b9fa4"); s.oval(x + 6, y - 48, x + 36, y - 16, fill="#d9b7b0", outline=c, w=3); s.oval(x + 60, y + 5, x + 70, y + 15, fill=c); s.arc((x - 110, y - 20, x - 40, y + 40), 0, 170, c, 4); s.oval(x + 38, y - 6, x + 44, y, fill=c)
    if what == "a snail": s.oval(x - 40, y - 44, x + 28, y + 24, fill="#d9a05b", outline=c, w=3); s.oval(x - 24, y - 28, x + 12, y + 8, outline=c, w=3); s.arc((x - 14, y - 18, x + 4, y), 40, 330, c, 3); s.line([(x - 62, y + 28), (x + 46, y + 28), (x + 66, y + 2), (x + 62, y - 20)], c, 9); s.line([(x + 64, y - 6), (x + 78, y - 26)], c, 4)
    if what == "a fox": s.poly([(x - 50, y - 46), (x - 22, y - 26), (x + 22, y - 26), (x + 50, y - 46), (x + 42, y + 4), (x, y + 48), (x - 42, y + 4)], fill="#d9702a"); s.poly([(x - 40, y + 4), (x - 8, y + 10), (x, y + 46)], fill="#ffffff"); s.poly([(x + 40, y + 4), (x + 8, y + 10), (x, y + 46)], fill="#ffffff"); [s.oval(x + a, y - 10, x + a + 9, y, fill=c) for a in (-22, 13)]; s.oval(x - 6, y + 36, x + 6, y + 48, fill=c)


def label(v: dict) -> bytes:
    s = Sheet(800, 500, "#d8d2c4"); c = COLOR[v["border"]]; s.rect(40, 30, 760, 470, fill="#fffdf5", outline=c, w=16); s.text(90, 74, "The Cottage", 46, True, serif=True); s.text(92, 142, "A house for bees", 24, fill="#555"); s.text(92, 220, f"Weight: {v['weight_label']} lb", 28); s.text(92, 266, "Pine wood, zinc roof", 24); s.text(92, 306, "For ten frames", 24); s.text(92, 396, "Skelding Hives, Wickmoor. Since 1921", 22, fill="#555"); animal(s, 600, 240, v["animal"]); return s.done()


# ---------------------------------------------------------------- papers that hang on mails
def attachment(v: dict, name: str) -> bytes:
    if name == "statement_halloway.pdf":
        s = Sheet(1000, 760, "#ffffff"); s.text(40, 26, "Halloway Timber", 34, True, HEAD["timber"]); s.line([(40, 84), (950, 84)], HEAD["timber"], 4); s.text(40, 110, "Still open on January 14, 2027", 30, True); s.text(40, 158, "Skelding Hives, Wickmoor", 20, fill="#555"); y = 230; s.text(40, y, "Bill", 18, True, "#666"); s.text(320, y, "What", 18, True, "#666"); s.right(950, y, "Sum", 18, True, "#666"); s.line([(40, y + 30), (950, y + 30)], "#888", 1); rows = [(v["paid_old_no"], "Beams, November", v["paid_said"]), (v["timber_old_no"], "Boards, December", v["timber_old"]), (v["bill_no"]["timber"], "Boards, January", v["bill"]["timber"])]
        for a, b, n in rows: s.text(40, y + 46, a, 24); s.text(320, y + 46, b, 24); s.right(950, y + 46, f"${n}.00", 24); s.line([(40, y + 90), (950, y + 90)], "#ccc", 1); y += 62
        s.right(760, y + 70, "Together", 26, True); s.right(950, y + 70, f"${sum(r[2] for r in rows):,}.00", 26, True); return pdf(s.im.resize((1000, 760), Image.LANCZOS), "Statement")
    if name == "receipt_4.pdf": im = Image.new("RGB", (900, 900), "#eceff2"); im.paste(receipt(v, 3).resize((640, 812), Image.LANCZOS), (130, 44)); return pdf(im, "Receipt")
    s = Sheet(1000, 760, "#ffffff"); p = v["trucks"][v["truck"]] + v["truck_more"]; s.line([(0, 78), (1000, 78)], "#b3202c", 6); s.text(40, 20, "Carrow Freight", 34, True); s.text(40, 110, f"Bill {v['truck_bill_no']}", 32, True); s.text(40, 158, f"Order {v['offer']}, for Skelding Hives, Dorte Winslade", 20, fill="#555"); y = 240; s.text(40, y, "What", 18, True, "#666"); s.right(950, y, "Sum", 18, True, "#666"); s.line([(40, y + 32), (950, y + 32)], "#888", 1)
    s.text(40, y + 50, f"Middle truck to {CUSTOMERS['north']}", 23); s.right(950, y + 50, f"${p}.00", 25); s.line([(40, y + 96), (950, y + 96)], "#ccc", 1); s.right(760, y + 122, "Total", 27, True); s.right(950, y + 122, f"${p}.00", 27, True); s.text(40, 640, "Please pay within 14 days.", 20, fill="#555"); return pdf(s.im.resize((1000, 760), Image.LANCZOS), "Bill")
def receipt_png(v: dict, i: int) -> bytes: return png(receipt(v, i).filter(ImageFilter.GaussianBlur(0.3)))
