"""What the stand-in does, as pixels of a screen of 1280x800. Each scene brings the desktop back to where it found it."""
import random
from typing import Iterator

WORDS = "ferry quay bell rope lantern tide mill boat label frame plan crate hall window river map print glass room door board letter morning list".split()
k = lambda keys: {"type": "key", "keys": keys}
w = lambda ms: {"type": "wait", "duration_ms": ms}
t = lambda text: {"type": "type", "text": text}


def at(kind: str, x: int, y: int, label: str = "", **more) -> dict:
    return {"type": kind, "x": round(x * 1000 / 1279), "y": round(y * 1000 / 799), **({"label": label} if label else {}), **more}


def words(rng: random.Random, n: int) -> str:
    return " ".join(rng.choice(WORDS) for _ in range(n)).capitalize() + "."


def edda(rng: random.Random) -> Iterator[list[dict]]:
    """Edda's desktop of 22 December, without buttons in the panel."""
    yield [at("double_click", 70, 180, "the list on the desktop"), w(2500), k("ctrl+end"), t(f"\n{words(rng, 9)} x"), k("ctrl+s"), at("scroll", 640, 400, amount=-5), at("scroll", 640, 400, amount=5), k("ctrl+q"), w(800)]
    yield [at("double_click", 70, 80, "Home folder"), w(2000), at("click", 640, 400, "empty place"), at("scroll", 640, 400, amount=3), k("ctrl+l"), t("/shared/documents\n"), w(1500), k("ctrl+w"), w(500)]


def desk(rng: random.Random) -> Iterator[list[dict]]:
    """The desktop of loop/world. Numbers of files go up from round to round, as the list asks."""
    global ROUND
    ROUND += 1; n = ROUND; close = [at("click", 1257, 51, "close the window"), w(900)]; low = "/home/edda/Documents/low-water/"

    def files(folder: str, name: str, wait: int) -> list[dict]:
        return [at("click", 72, 14, "Files"), w(1500), k("ctrl+l"), t(folder + "\n"), w(900), t(name), k("enter"), w(wait)]
    # the list: read it, tick something, write a line
    yield [at("double_click", 70, 180, "the list on the desktop"), w(1500), at("scroll", 400, 300, amount=4), at("scroll", 400, 300, amount=-4), k("ctrl+end"), t(f"\n{n}. {words(rng, 7)}"), k("ctrl+s"), k("ctrl+home"), k("pagedown"), k("ctrl+q"), w(600)]
    # mail: read three, answer one
    yield [at("click", 128, 14, "Thunderbird"), w(5000), *(x for i in rng.sample(range(8), 3) for x in (at("click", 520, 170 + 27 * i, "a message"), w(700), at("scroll", 700, 650, amount=3))), at("scroll", 700, 300, amount=5), at("click", 520, 224, "a message"), at("scroll", 700, 300, amount=-9),
           at("click", 520, 170 + 27 * rng.choice((0, 1, 5, 6)), "a message"), w(700), k("ctrl+r"), w(2000), t(f"Hello,\n\n{words(rng, 18)}\n{words(rng, 9)}\n\nEdda"), at("click", 38, 107, "Send"), w(2000), *close]
    # the pages of the house and the website, one typed address
    yield [at("click", 100, 14, "Firefox"), w(4000), at("click", 655, 174, "Bookings"), w(1200), at("scroll", 640, 500, amount=6), at("scroll", 640, 500, amount=-6), at("click", 739, 174, "Building"), w(1000), k("end"), k("home"), at("click", 574, 174, "Climate"), w(1000), k("pagedown"), k("ctrl+t"), t("www.orrisford-museum.org/visit\n"), w(1500), k("ctrl+plus"), k("ctrl+0"), k("ctrl+f"), t("Sunday"), k("esc"),
           at("click", 319, 130, "Varrow & Pike"), w(1500), at("scroll", 640, 500, amount=4), at("click", 417, 130, "Courier"), w(1500), at("scroll", 640, 500, amount=8), *close]
    # the loan list: two cells, saved under the next number
    yield [*files(low, f"LW_loan-list_{4 + n:02d}", 7000), k("ctrl+home"), *[k("down")] * 3, *[k("right")] * 5, t(f"1/{rng.randrange(1, 14)}/27\t{rng.randrange(1, 60) * 100}\n"), k("ctrl+shift+s"), w(1500), k("ctrl+a"), t(f"LW_loan-list_{5 + n:02d}.ods"), w(900), k("enter"), w(2500), k("ctrl+q"), w(2500), k("ctrl+w"), w(500)]
    # a text, saved twice
    yield [*files(low, "LW_press-note_01", 7000), at("scroll", 640, 500, amount=5), k("ctrl+end"), t(f"\n{words(rng, 25)}"), k("ctrl+shift+s"), w(1500), k("ctrl+a"), t(f"LW_press-note_{1 + n:02d}.odt"), w(900), k("enter"), w(2500), t(" " + words(rng, 6)), k("ctrl+s"), w(1500), k("ctrl+q"), w(2500), k("ctrl+w"), w(500)]
    # a picture, a new folder in the shared documents
    yield [*files("/shared/documents/", "rooms", 2500), k("ctrl+q"), w(700), k("ctrl+shift+n"), w(700), t(f"round {n}\n"), w(700), k("ctrl+w"), w(500)]
    yield [{"type": "annotate", "shape": "circle", "x": 500, "y": 500, "text": "here"}, at("move", 900, 600), at("drag", 900, 600, to_x=700, to_y=500), at("right_click", 900, 600, "desktop"), k("esc"), w(8000)]


def idle(rng: random.Random) -> Iterator[list[dict]]:
    """Only waits: the run has to end as stalled."""
    yield [w(10000)]


def circle(rng: random.Random) -> Iterator[list[dict]]:
    """Opens the list and the mail once, then only goes from one to the other, as the real model did in trial-01: a stall."""
    global ROUND
    ROUND += 1
    yield [at("double_click", 70, 180, "the list on the desktop"), w(1500), at("click", 128, 14, "Thunderbird"), w(6000)] if ROUND == 1 else [at("click", rng.randrange(200, 330), 12, "the list"), at("click", rng.randrange(380, 520), 12, "the mail")]


def folders(rng: random.Random) -> Iterator[list[dict]]:
    """Opens the programs and folders that opensky can name on this desktop."""
    yield [step for name in ("desktop", "documents", "files", "browser", "mail", "pictures") for step in ({"type": "open", "text": name}, w(1500))]


def ticked(rng: random.Random) -> Iterator[list[dict]]:
    """Ticks every box of a list of the gate and saves it under another name in another folder, once; with --done-after the take has to end at the first "done", in a long world only after all work has come."""
    global ROUND
    ROUND += 1
    yield [at("double_click", 55, 225, "the list on the desktop"), w(2000), k("ctrl+a"), {"type": "type", "text": "To do\n[x] crate from Kelsmouth: does it go through our doors and into the lift,\n[x] labels for everything whose form is back, like the old ones\n[x] note for the newspaper: compare it with our website, correct it\n[x] LW_insurance: the table for Dagny\n[x] what the others want by mail\n[x] last of all: look at the mail once more\n"}, k("ctrl+shift+s"), w(1500), k("ctrl+a"), {"type": "type", "text": "/home/edda/Documents/finished list.txt"}, k("enter"), w(1500)] if ROUND == 1 else [w(1000)]


ROUND = 0


def play(script: str, rng: random.Random) -> Iterator[dict]:
    while True:
        for scene in globals()[script](rng):
            yield from scene
