"""Fix the recorded stream: write checksums, take away write permission, or check that nothing has changed.

  python -m bench.freeze            write stream/FRAMES.sha256 and stream/FILES.sha256
  python -m bench.freeze --check    compare the files on disk with them
"""
import hashlib, json, sys

from .batching import ticks
from .paths import DAYS, STREAM


def sha(p) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    frames, files = STREAM / "FRAMES.sha256", STREAM / "FILES.sha256"
    others = [*sorted(STREAM.glob("ticks_day_*.jsonl")), *sorted((STREAM / "batches").glob("*.json*")), STREAM / "ocr.jsonl", STREAM / "captured.json"]
    if "--check" in sys.argv:
        bad = 0; known: dict[int, str] = {}
        for line in frames.read_text().splitlines() + files.read_text().splitlines():
            want, name = line.split("  "); p = STREAM / name; node = p.stat().st_ino if p.exists() else -1
            if node not in known:
                known[node] = sha(p) if p.exists() else ""
            bad += known[node] != want
        print("all files are as recorded" if not bad else f"{bad} files differ"); sys.exit(bool(bad))
    lines, n = [], 0
    for d in DAYS:
        for r in ticks(d):
            p = STREAM / "frames" / r["frame"]
            if not p.exists():
                sys.exit(f"missing {p}")
            lines.append(f"{r['sha256']}  frames/{r['frame']}"); n += 1
    real = {}
    for line in lines:                                 # the recorder's hashes are checked against the files, once per file
        want, name = line.split("  "); real.setdefault((STREAM / name).stat().st_ino, (want, name))
    wrong = [name for want, name in real.values() if sha(STREAM / name) != want]
    if wrong:
        sys.exit(f"hash differs: {wrong[:5]}")
    frames.write_text("\n".join(lines) + "\n"); files.write_text("".join(f"{sha(p)}  {p.relative_to(STREAM)}\n" for p in others if p.exists()))
    for _, name in real.values():
        (STREAM / name).chmod(0o444)
    size = sum((STREAM / name).stat().st_size for _, name in real.values()); print(json.dumps({"frames": n, "files": len(real), "megabytes": round(size / 1e6, 1)}))


if __name__ == "__main__":
    main()
