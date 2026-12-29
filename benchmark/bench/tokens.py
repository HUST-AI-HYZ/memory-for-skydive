"""Token counts and the shared cap on what the answer model gets to see."""
from __future__ import annotations

import hashlib, os, urllib.request
from pathlib import Path

from .paths import ROOT

CAP = 4000
WIDE = 8000                                          # only for the check whether the cap decides the order of the systems
PICTURE = 1275                                       # one of 1280 x 800, as the answer model gpt-6.1-terra is billed: a fit over 1,200 calls of our recordings gave 1,274
_URL = "https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken"
_SHA = "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"
STUB = False
_enc = None


def encoder() -> tiktoken.Encoding:
    """o200k_base, from a local copy that is fetched once and checked."""
    global _enc
    if _enc is None:
        import tiktoken
        from tiktoken.load import load_tiktoken_bpe
        f = Path(os.environ.get("BENCH_O200K", ROOT / ".cache" / "o200k_base.tiktoken"))
        if not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(urllib.request.urlopen(_URL, timeout=60).read())
        if hashlib.sha256(f.read_bytes()).hexdigest() != _SHA:
            raise RuntimeError(f"{f} is not the expected o200k_base file")
        ranks = load_tiktoken_bpe(str(f))
        _enc = tiktoken.Encoding("o200k_base", pat_str=r"""[^\r\n\p{L}\p{N}]?[\p{Lu}\p{Lt}\p{Lm}\p{Lo}\p{M}]*[\p{Ll}\p{Lm}\p{Lo}\p{M}]+(?i:'s|'t|'re|'ve|'m|'ll|'d)?|[^\r\n\p{L}\p{N}]?[\p{Lu}\p{Lt}\p{Lm}\p{Lo}\p{M}]+[\p{Ll}\p{Lm}\p{Lo}\p{M}]*(?i:'s|'t|'re|'ve|'m|'ll|'d)?|\p{N}{1,3}| ?[^\s\p{L}\p{N}]+[\r\n/]*|\s*[\r\n]+|\s+(?!\S)|\s+""",
                                 mergeable_ranks=ranks, special_tokens={"<|endoftext|>": 199999, "<|endofprompt|>": 200018})
    return _enc


def count(text: str) -> int:
    if STUB:
        return len(text)
    return len(encoder().encode(text, disallowed_special=()))


def cap(text: str, limit: int = CAP) -> str:
    if STUB:
        return text[:limit]
    ids = encoder().encode(text, disallowed_special=())
    return text if len(ids) <= limit else encoder().decode(ids[:limit]).rstrip("�")
