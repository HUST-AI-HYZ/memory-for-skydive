"""Where things are. Everything can be moved with environment variables; nothing personal is stored in the files."""
import os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STREAM = Path(os.environ.get("BENCH_STREAM", ROOT / "stream"))
RUNS = Path(os.environ.get("BENCH_RUNS", ROOT / "runs"))
SCENARIO = ROOT / "scenario"
QUESTIONS = Path(os.environ.get("BENCH_SCENARIO", STREAM / "questions"))
# the folder mirix/ of this repository: its watch-along and recall code are imported, not copied
RELEASE = Path(os.environ.get("BENCH_RELEASE", ROOT.parent / "mirix"))
DAYS = tuple(int(d) for d in os.environ.get("BENCH_DAYS", "1").split(","))      # a recording in real time is one stretch


def watch():
    """The released mirix/native/mirix_watch.py as a module, with its state kept in a throwaway folder."""
    if "mirix_watch" not in sys.modules:
        import tempfile
        os.environ.setdefault("WATCH_DIR", tempfile.mkdtemp(prefix="mini1222-watch-"))
        sys.path.insert(0, str(RELEASE / "native")); sys.dont_write_bytecode = True
    import mirix_watch
    return mirix_watch


def sdk():
    """The released mirix/sdk/python/memory_for_skydive.py as a module."""
    if "memory_for_skydive" not in sys.modules:
        sys.path.insert(0, str(RELEASE / "sdk" / "python")); sys.dont_write_bytecode = True
    import memory_for_skydive
    return memory_for_skydive
