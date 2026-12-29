"""Looks for things that must never be published: keys, tokens, real names of this machine, its paths and addresses.

  python -m bench.scan <folder> [<allowed.txt> ...]

Every file is read, also inside .gz, and pictures and films as raw bytes. A picture must have its recognised text in an
ocr.jsonl of the folder ({"sha256", "text"} per line), otherwise nobody has looked at it and that is a finding too.
Findings are shown shortened. The exit code is 1 if there is any.

An allowed list has one regular expression per line and, after "  # ", why it is allowed: homes and addresses of the invented
people, for example. It must match the whole finding. More words that must not appear (names of accounts and organisations)
are read from the file in BENCH_PRIVATE_WORDS, one per line; that file itself stays private.
"""
from __future__ import annotations

import gzip, hashlib, json, os, re, sys
from collections import Counter
from pathlib import Path
from typing import Iterator

from .trace import SECRETS, own_names

PLACES = {
    "home path": r"/(?:nethome|home|Users|usr/scratch)/[A-Za-z0-9._-]+|\b[A-Z]:\\+Users\\+[A-Za-z0-9._-]+",
    "internal address": r"\b(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(?::\d+)?\b|\b(?:127\.0\.0\.1|localhost|host\.docker\.internal):\d{2,5}\b",
}
PRIVATE_FILES = re.compile(r"(?:^|/)(?:secret(?:/.*)?|access(?:\.json)?|api[-_]key|env|\.env[^/]*|[^/]*\.(?:key|pem)|id_(?:rsa|ed25519)|\.git/.*)$")
PICTURES = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def private_words() -> list[str]:
    file = os.environ.get("BENCH_PRIVATE_WORDS"); more = [w.strip() for w in Path(file).read_text().splitlines()] if file else []
    return [w for w in [*own_names(), *more] if len(w) >= 3]


def rules(words: list[str]) -> dict[str, re.Pattern]:
    out = {k: re.compile(v) for k, v in {**SECRETS, **PLACES}.items()}
    if words:
        out["private word"] = re.compile("|".join(re.escape(w) for w in sorted(words, key=len, reverse=True)), re.I)
    return out


def allowed(files: list[Path]) -> list[re.Pattern]:
    return [re.compile(line.split("  # ")[0].strip()) for f in files for line in f.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]


def findings(folder: Path, words: list[str] | None = None, fine: list[re.Pattern] = ()) -> Iterator[tuple[str, str, int, str]]:
    """(rule, file, line, what was found)"""
    look = rules(private_words() if words is None else words); files = sorted(p for p in folder.rglob("*") if p.is_file()); known: set[str] = set()
    for f in files:
        if f.name in ("ocr.jsonl", "ocr.jsonl.gz"):
            known.update(json.loads(line)["sha256"] for line in (gzip.open if f.suffix == ".gz" else open)(f, "rt", encoding="utf-8"))
    ok = lambda text: any(p.fullmatch(text) for p in fine)
    for f in files:
        name = str(f.relative_to(folder)); hits: list[tuple[str, int, str]] = [(rule, 0, m[0]) for rule, p in look.items() for m in p.finditer(name)]
        if PRIVATE_FILES.search(name):
            hits.append(("private file", 0, name))
        if f.suffix.lower() in PICTURES and hashlib.sha256(f.read_bytes()).hexdigest() not in known:
            hits.append(("picture without recognised text", 0, name))
        with (gzip.open if f.suffix == ".gz" else open)(f, "rb") as src:
            text = src.read().decode("utf-8", "replace")
        text = text.replace("\\/", "/")                       # a slash may be escaped in JSON
        for rule, p in look.items():
            hits += [(rule, 0 if f.suffix.lower() in PICTURES else text.count("\n", 0, m.start()) + 1, m[0]) for m in p.finditer(text)]
        yield from ((rule, name, line, found) for rule, line, found in hits if not ok(found))


def shorten(found: str) -> str:
    return found if len(found) <= 12 else f"{found[:6]}... ({len(found)} characters)"


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1]); count: Counter = Counter(); first: dict[tuple, int] = {}
    if not folder.is_dir():
        sys.exit(f"{folder} is not a folder")
    for rule, name, line, found in findings(folder, None, allowed([Path(p) for p in sys.argv[2:]])):
        count[rule, name, shorten(found)] += 1; first.setdefault((rule, name, shorten(found)), line)
    for (rule, name, found), n in sorted(count.items()):
        print(f"{rule}: {name}, line {first[rule, name, found]}: {found}" + (f" and {n - 1} more" if n > 1 else ""))
    print(f"{sum(count.values())} findings in {len({k[1] for k in count})} files" if count else "clean" + ("" if os.environ.get("BENCH_PRIVATE_WORDS") else " (no list of private words was given, see BENCH_PRIVATE_WORDS)")); sys.exit(bool(count))


if __name__ == "__main__":
    main()
