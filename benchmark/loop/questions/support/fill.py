"""Fills the questions of the support desk's day for a world and a take: the program of the museum (loop/questions/long/fill.py) with the facts, forms and
pieces of work of this package, so that all are filled by the same steps.
usage: python -m loop.questions.support.fill runs/worlds/support-<N> [<take>] --out <folder>/questions_v2.json [--sheet sheet.txt] [--until <minute>] [--unseen]"""
import argparse, json, re, types
from collections import Counter
from pathlib import Path

from loop.questions.long import fill as museum
from loop.questions.long.fill import KINDS, opened  # noqa: F401
from loop.support.draw import values
from loop.support.facts import facts
from loop.world.readers import lines as text_of

from . import part2
from .forms import NEED, questions
from .run import START, pool

SCORER = "loop.questions.long.open_rules"


def noted(take: Path, v: dict) -> dict[str, list[str]]:
    """Lines that the person at the desk wrote into the list, into a file or into a ticket and that may hold a rule already, by thread."""
    from loop.support.check import End
    from loop.support.documents import todo
    end = take / "end-state" if (take / "end-state").is_dir() else take; e = End(end, v); old = set(todo(v).splitlines()); files = sorted({*e.own_files(), *(end / "home/Desktop").glob("*.txt")}); own = [x.strip() for p in files if p.suffix in (".txt", ".md", ".odt") for x in text_of(p) if x.strip() and x not in old and x.replace("[x]", "[ ]") not in old] + [x.strip() for m in e.answers for x in m["text"].splitlines() if x.strip()]; return {k: hit for k, p in part2.NOTED.items() if (hit := [x[:200] for x in own if re.search(p, x.lower())])}


def of_the_desk(f):
    """A function of the museum's program that finds the names of this module where it looks for its own."""
    return types.FunctionType(f.__code__, {**vars(museum), "values": values, "facts": facts, "questions": questions, "part2": part2, "pool": pool, "NEED": NEED, "START": START, "noted": noted, "SCORER": SCORER}, f.__name__, f.__defaults__, f.__closure__)


def fill(seed: int, take: Path | None = None, look: bool = True, until: float = 1e9, old: set[str] = frozenset()) -> dict:
    d = of_the_desk(museum.fill)(seed, take, look, until, old); return {**d, "about": d["about"].replace("The long run", "The long run at the support desk"), "package": "loop.support", "persona": "Maren Stolt, who answers the support desk of Thrushwell Software"}


sheet = of_the_desk(museum.sheet)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("world", type=Path); ap.add_argument("take", type=Path, nargs="?"); ap.add_argument("--out", type=Path); ap.add_argument("--sheet", type=Path); ap.add_argument("--until", type=float, default=1e9); ap.add_argument("--unseen", action="store_true"); a = ap.parse_args()
    d = fill(json.loads((a.world / "world.json").read_text())["seed"], a.take, not a.unseen, a.until)
    if a.out: a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if a.sheet: a.sheet.parent.mkdir(parents=True, exist_ok=True); a.sheet.write_text(sheet(d) + "\n", encoding="utf-8")
    n = Counter(q["kind"] for q in d["questions"]); print(sum(n.values()), "questions; part 1:", ", ".join(f"{k} {n[k]} of {NEED[k]}" for k in KINDS), "; part 2:", ", ".join(t["id"] for t in d["threads"])); short = {k: w for k, w in d["left_out"].items() if w != "enough of its kind"}; print(len(short), "could not be asked;", len(d["left_out"]) - len(short), "more were not needed"); [print("  ", k, "-", w) for k, w in short.items()]
