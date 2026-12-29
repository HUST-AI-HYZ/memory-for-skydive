"""Natural questions from a take, with the rules named by its author."""
from __future__ import annotations

import importlib, json, re, sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import pairs, prompts, scorer, scorer_v2
from .paths import QUESTIONS, ROOT, SCENARIO, STREAM


@dataclass(frozen=True)
class QuestionSet:
    name: str
    file: Path
    captured: Path                                        # which facts reached a batch
    load: Callable[[], dict[str, dict]]
    score: Callable[[dict, str], dict]
    wordings: dict[str, str]                              # name -> field of the question; the first one is the result
    group: str                                            # field that sorts the questions into kinds
    average_over_groups: bool
    answer_prompt: str

    @property
    def main(self) -> str:
        return next(iter(self.wordings))

    def result(self, rows: list[dict]) -> float:
        """Share correct in percent: the plain average over the kinds, or over the questions for v1."""
        groups = defaultdict(list)
        for r in rows:
            groups[r["group"] if self.average_over_groups else ""].append(bool(r["correct"]))
        return 100 * sum(sum(g) / len(g) for g in groups.values()) / len(groups) if groups else 0.0

def rules_of(file: Path) -> Callable[[dict, str], dict]:
    """score(question, answer) of the module that the question file names, or the rules of the gate. Only modules of loop.questions, because the file
    decides here what is run. It is looked up at the first answer, since there may be no file yet when this is imported."""
    found: list[Callable[[dict, str], dict]] = []

    def score(q: dict, answer: str) -> dict:
        if not found:
            name = json.loads(file.read_text(encoding="utf-8")).get("scorer")
            if name and not re.fullmatch(r"loop\.questions(\.[a-z_]\w*)+", name):
                raise SystemExit(f"{file.name} names {name!r} as its scorer, which is no module of loop.questions")
            if name and str(ROOT) not in sys.path:
                sys.path.insert(0, str(ROOT))
            found.append(importlib.import_module(name).score if name else scorer_v2.score)
        return found[0](q, answer)
    return score


def long_run(file: Path) -> bool:
    """Whether these are the questions of the long run, which have a prompt that lets the model conclude."""
    return file.exists() and str(json.loads(file.read_text(encoding="utf-8")).get("scorer") or "").startswith("loop.questions.long.")


def loop(folder: Path) -> QuestionSet:
    """Questions about a recording of an agent at work (loop/): the form of the second set, without those that evidence.py found
    void. The pass marks are those of gate.py."""
    file, void = folder / "questions_v2.json", folder / "void.json"

    def load() -> dict[str, dict]:
        out = json.loads(void.read_text(encoding="utf-8")) if void.exists() else {}
        return {i: q for i, q in pairs.marked(json.loads(file.read_text(encoding="utf-8"))).items() if i not in out}
    return QuestionSet("loop", file, folder / "captured_v2.json", load, rules_of(file), {"natural": "question", "direct": "question_direct"}, "kind", False, prompts.ANSWER_LONG if long_run(file) else prompts.ANSWER_LOOP)


DEFAULT = "loop"
SETS = {DEFAULT: loop(QUESTIONS)}


def of(cfg: dict, folder: Path | None = None) -> QuestionSet:
    return loop(folder) if folder and (folder / "questions_v2.json").exists() else SETS[DEFAULT]
