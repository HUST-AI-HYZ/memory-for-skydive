"""Fills the questions of the bookkeeper's day for a world and a take: the program of the museum (loop/questions/long/fill.py) with the facts, forms and
pieces of work of this day, so that all scenarios are filled by the same steps. 116 questions are written: part 1 has 38, part 2 has 20 threads of three,
6 on the whole day and 6 on conflicts, that makes 110; six more are spares (one thread, one of the whole day, two conflicts).
usage: python -m loop.questions.books.fill runs/worlds/books-<N> [<take>] --out <folder>/questions_v2.json [--sheet sheet.txt] [--until <minute>] [--unseen]"""
import argparse, json, re, types
from collections import Counter
from pathlib import Path

from loop.books.draw import values
from loop.books.facts import facts
from loop.questions.long import fill as museum
from loop.questions.long.fill import KINDS, opened  # noqa: F401
from loop.world.readers import lines as text_of

from . import part2
from .forms import NEED, questions
from .run import START, pool

SCORER = "loop.questions.long.open_rules"


def noted(take: Path, v: dict) -> dict[str, list[str]]:
    """Lines that the person at the desk wrote into the list or into a file of its own and that may hold a rule already, by thread."""
    from loop.books.check import End
    from loop.books.documents import todo
    end = take / "end-state" if (take / "end-state").is_dir() else take; e = End(end, v); old = set(todo(v).splitlines()); own = [x.strip() for p in sorted({*e.own_files(), *(end / "home/Desktop").glob("*.txt")}) if p.suffix in (".txt", ".md", ".odt") for x in text_of(p) if x.strip() and x not in old and x.replace("[x]", "[ ]") not in old]; return {k: hit for k, p in part2.NOTED.items() if (hit := [x[:200] for x in own if re.search(p, x.lower())])}


def of_the_books(f):
    """A function of the museum's program that finds the names of this module where it looks for its own."""
    return types.FunctionType(f.__code__, {**vars(museum), "values": values, "facts": facts, "questions": questions, "part2": part2, "pool": pool, "NEED": NEED, "START": START, "noted": noted, "SCORER": SCORER}, f.__name__, f.__defaults__, f.__closure__)


def fill(seed: int, take: Path | None = None, look: bool = True, until: float = 1e9, old: set[str] = frozenset()) -> dict:
    d = of_the_books(museum.fill)(seed, take, look, until, old)
    for q in d["questions"]: q.update({"spare": True} if q.get("thread") in part2.SPARE else {})
    return {**d, "about": d["about"].replace("The long run", "The bookkeeper's day"), "package": "loop.books", "persona": "Dorte Winslade, bookkeeper of Skelding Hives in Wickmoor"}


sheet = of_the_books(museum.sheet)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("world", type=Path); ap.add_argument("take", type=Path, nargs="?"); ap.add_argument("--out", type=Path); ap.add_argument("--sheet", type=Path); ap.add_argument("--until", type=float, default=1e9); ap.add_argument("--unseen", action="store_true"); a = ap.parse_args()
    d = fill(json.loads((a.world / "world.json").read_text())["seed"], a.take, not a.unseen, a.until)
    if a.out: a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if a.sheet: a.sheet.parent.mkdir(parents=True, exist_ok=True); a.sheet.write_text(sheet(d) + "\n", encoding="utf-8")
    n = Counter(q["kind"] for q in d["questions"]); print(sum(n.values()), "questions; part 1:", ", ".join(f"{k} {n[k]} of {NEED[k]}" for k in KINDS), "; part 2:", ", ".join(t["id"] for t in d["threads"])); short = {k: w for k, w in d["left_out"].items() if w != "enough of its kind"}; print(len(short), "could not be asked;", len(d["left_out"]) - len(short), "more were not needed"); [print("  ", k, "-", w) for k, w in short.items()]
