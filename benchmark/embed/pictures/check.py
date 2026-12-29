"""Is the picture model installed as its makers mean it, and does the search find a screen by a question? No question and no picture of the benchmark.

  python embed/pictures/check.py [http://127.0.0.1:18421]      needs numpy and pillow; prints and ends with 1 if something is off

1. The example in the model card: four texts against a text, a picture and both, with the scores printed there (it fetches that one picture).
2. Forty invented screens of a bakery and a boat yard, 1280 x 800, drawn here, and a question for ten of them. For each the place of the right one.
"""
import base64, io, json, sys, time, urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFont

URL = (sys.argv[1:] or ["http://127.0.0.1:18421"])[0]; OPEN = urllib.request.build_opener(urllib.request.ProxyHandler({})).open
CARD_PICTURE = "https://qianwen-res.oss-cn-beijing.aliyuncs.com/Qwen-VL/assets/demo.jpeg"
CARD = np.array([[0.8160, 0.7155, 0.7054], [0.5173, 0.3295, 0.4446], [0.3863, 0.2987, 0.3312], [0.1061, 0.0433, 0.0839]])
DOC = "A woman shares a joyful moment with her golden retriever on a sun-drenched beach at sunset, as the dog offers its paw in a heartwarming display of companionship and trust."
ASKED = ["A woman playing with her dog on a beach at sunset.", "Pet owner training dog outdoors near water.", "Woman surfing on waves during a sunny day.", "City skyline view from a high-rise building at night."]


def vectors(**what) -> np.ndarray:
    with OPEN(urllib.request.Request(URL + "/vectors", json.dumps(what).encode(), {"Content-Type": "application/json"}), timeout=300) as r:
        return np.array([np.frombuffer(base64.b64decode(v), "<f4") for v in json.loads(r.read())["vectors"]])


def screen(app: str, title: str, lines: list[str], ground: str) -> Image.Image:
    im = Image.new("RGB", (1280, 800), "#d8dce2"); d = ImageDraw.Draw(im); font = ImageFont.load_default; d.rectangle((60, 40, 1220, 760), fill=ground, outline="#888"); d.rectangle((60, 40, 1220, 76), fill="#3b4252"); d.text((76, 48), f"{title} - {app}", fill="white", font=font(18))
    for i, x in enumerate(lines):
        d.text((90, 110 + 34 * i), x, fill="#222", font=font(20))
    return im


THINGS = ["rye flour", "oak planks", "sea salt", "brass screws", "poppy seeds", "epoxy resin", "butter", "sail cloth", "yeast", "copper nails"]; PEOPLE = ["Ruben", "Ilse", "Tomas", "Greta", "Anselm", "Freya", "Hugo", "Nils", "Petra", "Lotte"]
SCREENS = [("Spreadsheet", f"Stock of {t}", [f"Item: {t}", f"In the store: {17 + 3 * i} kg", f"Ordered by {PEOPLE[i]}", f"Price per kg: {2.15 + i * 0.4:.2f}"], "white") for i, t in enumerate(THINGS)]
SCREENS += [("Mail", f"Message from {p}", [f"From: {p}", "To: the yard office", f"The delivery of {THINGS[(i + 3) % 10]} comes on day {3 + i} of the month.", "Please have the gate open at seven."], "#fbfbf5") for i, p in enumerate(PEOPLE)]
SCREENS += [("Calendar", f"Week {20 + i}", [f"Monday: oven service with {PEOPLE[i]}", f"Wednesday: launch of boat number {40 + i}", "Friday: closed"], "#eef6ff") for i in range(10)]
SCREENS += [("Notes", f"Recipe {i + 1}", [f"{THINGS[(2 * i) % 10]} and {THINGS[(2 * i + 4) % 10]}", f"Bake for {31 + i} minutes at {180 + 5 * i} degrees", "Let it rest."], "#fff8e6") for i in range(10)]
QUESTIONS = [("How many kilograms of poppy seeds are in the store?", 4), ("Who ordered the sail cloth?", 7), ("What does a kilogram of yeast cost?", 8), ("On which day does Greta say the delivery comes?", 13), ("What did Lotte write about the gate?", 19), ("When is the launch of boat number 46?", 26), ("Which day is the oven service with Tomas?", 22), ("How long does recipe 5 bake?", 34), ("At what temperature is recipe 9 baked?", 38), ("What is the price of brass screws?", 3)]


def jpeg(im: Image.Image) -> str:
    b = io.BytesIO(); im.save(b, "JPEG", quality=90); return base64.b64encode(b.getvalue()).decode()


def main() -> int:
    about = json.loads(OPEN(URL + "/about", timeout=30).read()); print(json.dumps(about)); bad = 0
    raw = [{"text": t} for t in ASKED] + [{"text": DOC}, {"image": CARD_PICTURE}, {"text": DOC, "image": CARD_PICTURE}]; v = vectors(raw=raw); got = v[:4] @ v[4:].T; off = float(np.abs(got - CARD).max()); print("model card: largest difference", round(off, 4), "\n", got.round(4)); bad += off > 0.02
    pictures = [jpeg(screen(*s)) for s in SCREENS]; t = time.time(); P = np.concatenate([vectors(pictures=[p]) for p in pictures]); each = (time.time() - t) / len(pictures); again = vectors(pictures=pictures[:3]); print(f"{len(pictures)} screens, {each:.2f} s each; the same picture twice differs by at most {np.abs(P[:3] - again).max():.1e}; dimensions {P.shape[1]}")
    t = time.time(); Q = np.concatenate([vectors(questions=[q]) for q, _ in QUESTIONS]); print(f"{(time.time() - t) / len(QUESTIONS):.2f} s for a question"); places = [int((-(P @ Q[k])).argsort().tolist().index(i)) + 1 for k, (_, i) in enumerate(QUESTIONS)]; print("place of the right screen for the ten questions:", places, "| among the first three:", sum(p <= 3 for p in places)); bad += sum(p <= 3 for p in places) < 8
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
