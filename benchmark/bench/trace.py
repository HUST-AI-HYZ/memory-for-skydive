"""Complete records of every model call, for local audit. Review and scrub before publishing. Used by the billing proxy; needs nothing else of this package.

One line per call in <folder>/<condition>-r<rep>.jsonl, packed into .gz bit by bit: id (the same as in the ledger), start,
seconds, who, phase, item, endpoint, models, the whole request, the whole reply, usage as reported, status, error, dollars. "repeat" counts how often
the same caller had sent the same request before, since the proxy was started. "corrected" is there if the proxy changed
the request, with the reason and the part as it was; "request" is what was sent on.

  pictures     are replaced by the SHA-256 of their decoded bytes, with size and media type, in the place where they were.
               If that is a recorded frame, its name is added.
  embeddings   only the number of texts, a hash of the input and the usage are kept, not the vectors
  streams      are put together again to one reply
  cleaning     keys, tokens of a run, the address of the gateway, and user, home and host names of this machine are replaced
               when the record is written. What is replaced is not known to the reader, only that something was there.
               bench/scan.py looks again over everything before publication.
"""
from __future__ import annotations

import base64, binascii, getpass, gzip, hashlib, io, json, re, shutil, socket
from collections import Counter
from pathlib import Path
from typing import Any, Iterator

# what no trace may hold, wherever it comes from; scan.py uses the same list
SECRETS = {
    "run token": r"bench-[0-9a-f]{4,}-[a-z0-9_]+-r\d+",
    "key": r"\b(?:sk|pk|rk)-[A-Za-z0-9_-]{16,}|\bAIza[A-Za-z0-9_-]{30,}|\bAKIA[A-Z0-9]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}|\bhf_[A-Za-z0-9]{30,}|\bxox[abprs]-[A-Za-z0-9-]{10,}",
    "signed token": r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    "bearer": r"(?i)\bbearer +[A-Za-z0-9._~+/-]{16,}=*",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)",
}
PART = 8_000_000                                           # bytes of records that lie open at most, for each repetition
HEAD = r"data:([\w.+-]+/[\w.+-]+)?(?:;[\w=.+-]+)*;base64,"
WHOLE, INSIDE = re.compile(HEAD + r"([A-Za-z0-9+/=\s]*)"), re.compile(HEAD + r"([A-Za-z0-9+/]*=*)")      # line breaks only where nothing else follows


def own_names() -> dict[str, str]:
    """User, home and host names of this machine, with what is put in their place. Longer ones first."""
    host = socket.gethostname(); full = socket.getfqdn(); names = {str(Path.home()): "[home]", str(Path.home().resolve()): "[home]", full: "[host]", host: "[host]", host.split(".")[0]: "[host]", getpass.getuser(): "[user]"}
    domain = full.partition(".")[2]
    if domain.count(".") >= 1 and not domain.startswith("localdomain"):
        names[domain] = "[domain]"; names[".".join(domain.split(".")[-2:])] = "[domain]"
    return {k: v for k, v in sorted(names.items(), key=lambda x: -len(x[0])) if len(k) >= 4 and k not in ("localhost", "root", "/root")}


class Cleaner:
    """Replaces what must not be published, in every text of a record."""
    def __init__(self, secrets: dict[str, str] | None = None):
        words = {k: v for k, v in {**(secrets or {}), **own_names()}.items() if k and len(k) >= 4}
        self.words = words; self.known = re.compile("|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))) if words else None
        self.patterns = [(re.compile(p), f"[{name}]") for name, p in SECRETS.items()]

    def text(self, s: str) -> str:
        if self.known:
            s = self.known.sub(lambda m: self.words[m[0]], s)
        for p, put in self.patterns:
            s = p.sub(put, s)
        return s


def picture(kind: str, data: bytes, frames: dict[str, str]) -> dict:
    out: dict[str, Any] = {"sha256": hashlib.sha256(data).hexdigest(), "type": kind, "bytes": len(data)}
    try:
        from PIL import Image
        out["width"], out["height"] = Image.open(io.BytesIO(data)).size
    except Exception:  # noqa: BLE001 - not a picture, or one that cannot be read
        pass
    if out["sha256"] in frames:
        out["frame"] = frames[out["sha256"]]
    return out


def tidy(node: Any, cleaner: Cleaner, frames: dict[str, str]) -> Any:
    """A copy with pictures and known secret patterns removed. The form stays the same."""
    if isinstance(node, dict):
        return {cleaner.text(str(k)): f"[{len(v)} characters]" if k in ("encrypted_content", "thought_signature") and isinstance(v, str) else tidy(v, cleaner, frames) for k, v in node.items()}
    if isinstance(node, (list, tuple)):
        return [tidy(v, cleaner, frames) for v in node]
    if not isinstance(node, str):
        return node

    def one(m: re.Match) -> dict:
        try:
            return picture(m[1] or "", base64.b64decode(re.sub(r"\s", "", m[2])), frames)
        except (ValueError, binascii.Error):
            return {"type": m[1] or "", "unreadable": len(m[2])}
    if "base64," in node:
        whole = WHOLE.fullmatch(node)
        if whole:
            return {"picture": one(whole)}
        node = INSIDE.sub(lambda m: "[picture " + json.dumps(one(m)) + "]", node)
    return cleaner.text(node)


def known_frames(file: Path) -> dict[str, str]:
    """hash -> name from FRAMES.sha256. The same picture can be recorded several times; the first name is kept."""
    out: dict[str, str] = {}
    for line in file.read_text().splitlines() if file.exists() else []:
        sha, name = line.split("  ", 1); out.setdefault(sha, name)
    return out


def usage_of(data: dict) -> dict | None:
    """The token counts of a reply or of one event, as reported."""
    return data.get("usage") or (data.get("response") or {}).get("usage") or None


class Stream:
    """Puts a stream of server-sent events, fed in any pieces, together to the reply it stands for."""
    def __init__(self):
        self.rest = b""; self.usage: dict | None = None; self.model = ""; self.error: Any = None; self.choices: dict[int, dict] = {}; self.items: list[dict] = []; self.final: dict | None = None

    def feed(self, piece: bytes) -> None:
        *whole, self.rest = (self.rest + piece).split(b"\n")
        for line in whole:
            if line.startswith(b"data:") and line[5:].strip() != b"[DONE]":
                try:
                    self.event(json.loads(line[5:]))
                except ValueError:
                    pass

    def event(self, d: dict) -> None:
        inner = d.get("response") or {}; self.usage = usage_of(d) or self.usage; self.model = d.get("model") or inner.get("model") or self.model; self.error = d.get("error") or inner.get("error") or self.error
        if d.get("type") == "response.output_item.done":
            self.items.append(d["item"])
        elif d.get("type") in ("response.completed", "response.incomplete", "response.failed"):
            self.final = inner
        for c in d.get("choices") or []:
            have = self.choices.setdefault(c.get("index", 0), {"index": c.get("index", 0), "message": {"role": "assistant"}, "finish_reason": None}); have["finish_reason"] = c.get("finish_reason") or have["finish_reason"]
            for k, v in (c.get("delta") or {}).items():
                if k == "tool_calls":
                    for t in v or []:
                        calls = have["message"].setdefault("tool_calls", {}); call = calls.setdefault(t.get("index", len(calls)), {"function": {"name": "", "arguments": ""}})
                        call.update({x: t[x] for x in ("id", "type") if t.get(x)})
                        for x, part in (t.get("function") or {}).items():
                            call["function"][x] = call["function"].get(x, "") + (part or "")
                elif isinstance(v, str) and k != "role":
                    have["message"][k] = (have["message"].get(k) or "") + v

    def reply(self) -> dict:
        """The same form as an answer that was not streamed."""
        if self.final is not None or self.items:
            return {**(self.final or {}), "output": (self.final or {}).get("output") or self.items}
        for c in self.choices.values():
            if isinstance(c["message"].get("tool_calls"), dict):
                c["message"]["tool_calls"] = [v for _, v in sorted(c["message"]["tool_calls"].items())]
        return {"choices": [c for _, c in sorted(self.choices.items())], **({"error": self.error} if self.error else {})}


SCRIPTS = (("latin", 0x41, 0x24F), ("greek", 0x370, 0x3FF), ("cyrillic", 0x400, 0x52F), ("hebrew", 0x590, 0x5FF), ("arabic", 0x600, 0x6FF), ("indic", 0x900, 0xDFF), ("thai", 0xE00, 0xE7F), ("latin", 0x1E00, 0x1EFF), ("kana", 0x3040, 0x30FF), ("han", 0x3400, 0x9FFF), ("hangul", 0xAC00, 0xD7AF))


def letters(text: str) -> Counter:
    """How many letters of which script."""
    return Counter(next((name for name, a, b in SCRIPTS if a <= ord(c) <= b), "other") for c in text if c.isalpha())


def values(node: Any) -> Iterator[str]:
    """The texts in a reply. Where a text is JSON itself, only its values count, not its keys."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k not in ("type", "role", "id", "call_id", "name", "status", "finish_reason", "native_finish_reason"):
                yield from values(v)
    elif isinstance(node, list):
        for v in node:
            yield from values(v)
    elif isinstance(node, str):
        try:
            inner = json.loads(node) if node.lstrip()[:1] in ("{", "[") else None
        except ValueError:
            inner = None
        if isinstance(inner, (dict, list)):
            yield from values(inner)
        else:
            yield node


COMMON = {k: set(v.split()) for k, v in {
    "en": "the of and to in is for on with that was are it as by from at this be or not", "es": "el la los las de que y en para con una por se del es al su como más",
    "fr": "le la les de des et en un une pour dans est que qui sur avec du au par ce", "de": "der die das und zu den mit von für auf ist im ein eine nicht des dem wird als",
    "pt": "o os as de que e em para com uma por da do não na no se mais dos", "it": "il lo gli di che e per una con del della nel sono è dei alla non da"}.items()}


def language(text: str) -> str:
    """A script if it is not Latin, else a language if there are at least three of its commonest words and they clearly
    outnumber the English ones, else "en"."""
    script, n = max(letters(text).items(), key=lambda x: x[1], default=("latin", 0))
    if script != "latin":
        return script
    words = re.findall(r"[^\W\d_]+", text.lower()); share = {k: sum(w in v for w in words) / max(1, len(words)) for k, v in COMMON.items()}; best = max(share, key=share.get)
    return best if share[best] >= max(0.08, 3 / max(1, len(words))) and share[best] > 1.5 * share["en"] else "en"


def foreign_lines(text: str, wanted: str = "en") -> tuple[int, int, str]:
    """(lines of 40 letters and more in another language, all such lines, the commonest other language)"""
    found = Counter(language(x) for x in text.splitlines() if len(x) >= 40); total = found.total(); found.pop(wanted, 0)
    return found.total(), total, found.most_common(1)[0][0] if found else ""


def other_language(request: Any, reply: Any) -> str:
    """The language of a reply if it is another one than that of the request, otherwise "". The model sometimes answers an
    English request in Russian or Spanish. At least half of the longer lines must be in the other language; a reply in
    another script is found when it is short, too."""
    if not isinstance(request, dict):
        return ""
    wanted = language(" ".join(v for v in values(request.get("messages") or request.get("input") or "") if not v.startswith("data:"))); said = "\n".join(values(reply)); n, total, which = foreign_lines(said, wanted); marks = letters(said)
    if n and 2 * n >= total:
        return which
    script, most = max(((k, v) for k, v in marks.items() if k != "latin"), key=lambda x: x[1], default=("", 0))
    return script if wanted in COMMON and marks.total() >= 20 and most > 0.3 * marks.total() else ""


def kept_reply(data: Any) -> Any:
    """What the model said and why it stopped. Other fields say something about the account, not about the answer."""
    if not isinstance(data, dict):
        return data
    return {k: data[k] for k in ("choices", "output", "status", "incomplete_details", "error", "data") if data.get(k) is not None}


class Calls:
    """The writer. The line of a call is complete when record() comes back."""
    def __init__(self, folder: Path, secrets: dict[str, str] | None = None, frames: Path | None = None):
        self.folder = folder; self.cleaner = Cleaner(secrets); self.frames = known_frames(frames) if frames else {}; self.seen: dict[str, int] = {}
        folder.mkdir(parents=True, exist_ok=True)

    def record(self, *, condition: str, rep: int, request: Any, reply: Any = None, corrected: dict | None = None, **about: Any) -> None:
        raw = json.dumps(request, sort_keys=True, ensure_ascii=False).encode("utf-8", "replace"); same = f"{condition}-r{rep} {about.get('endpoint')} {hashlib.sha256(raw).hexdigest()}"; before = self.seen.get(same, 0); self.seen[same] = before + 1
        if str(about.get("endpoint", "")).endswith("/embeddings") and isinstance(request, dict):
            given = request.get("input"); texts = given if isinstance(given, list) else [given]; reply = kept_reply(reply); reply = {"error": reply["error"]} if isinstance(reply, dict) and reply.get("error") else None
            request = {**{k: v for k, v in request.items() if k != "input"}, "texts": len(texts), "input_sha256": hashlib.sha256(json.dumps(given, ensure_ascii=False).encode("utf-8", "replace")).hexdigest()}
        row = {**{k: v for k, v in about.items() if v is not None}, "condition": condition, "rep": rep, "repeat": before, **({"corrected": corrected} if corrected else {}), "request": request, "reply": kept_reply(reply)}
        line = json.dumps(tidy(row, self.cleaner, self.frames), ensure_ascii=False)
        file = self.folder / f"{condition}-r{rep}.jsonl"
        with file.open("a", encoding="utf-8", errors="replace") as f:
            f.write(line + "\n"); size = f.tell()
        if size > PART:
            pack(file)


def pack(file: Path) -> None:
    """Adds the open part to <file>.gz, which stays readable as one file. Only for the program that writes the records."""
    with file.open("rb") as src, gzip.open(f"{file}.gz", "ab", 6) as dst:
        shutil.copyfileobj(src, dst)
    file.unlink()


def compress(folder: Path) -> None:
    """At the end of a run."""
    for file in sorted(folder.glob("*.jsonl")):
        pack(file)


def read(file: Path) -> Iterator[dict]:
    """The records of <name>.jsonl, from the compressed part and the open part together."""
    for part in (Path(f"{file}.gz"), file):
        if part.exists():
            with (gzip.open if part.suffix == ".gz" else open)(part, "rt", encoding="utf-8") as f:
                for line in f:
                    yield json.loads(line)


def names(folder: Path) -> list[Path]:
    return sorted({Path(str(p).removesuffix(".gz")) for p in folder.glob("*.jsonl*")})


def check(folder: Path, ledger: Path) -> list[str]:
    """Does every line of the ledger have its record, with the same dollars? Gives back what does not fit."""
    booked = {}; wrong = []
    for r in map(json.loads, ledger.read_text().splitlines()):
        if "id" in r:
            booked[r["id"]] = r
        else:
            wrong.append(f"the ledger has a call without a record: {r['ts']} {r['condition']}-r{r['rep']}")
    found: dict[str, dict] = {}
    for file in names(folder):
        for r in read(file):
            if r["id"] in found:
                wrong.append(f"{r['id']} is recorded twice")
            found[r["id"]] = {k: r.get(k) for k in ("condition", "rep", "phase", "cost_usd", "status")}
    wrong += [f"{i} has no record" for i in booked if i not in found] + [f"{i} is not in the ledger" for i in found if i not in booked]
    wrong += [f"{i} differs from the ledger in {k}" for i, r in found.items() if i in booked for k in r if r[k] != booked[i].get(k)]
    return wrong


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3:
        sys.exit("usage: python -m bench.trace <calls folder> <ledger.jsonl>     checks that both tell the same")
    problems = check(Path(sys.argv[1]), Path(sys.argv[2])); print("\n".join(problems) or "every call in the ledger has its record, the dollars agree"); sys.exit(bool(problems))
