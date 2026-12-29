"""MemPalace behind four HTTP calls, inside its published image. See systems/IMAGES.md for the settings.

SYS_PALACE_WAY=mine: every text becomes a file, and "mempalace mine" is run on the folder, as the README of MemPalace begins.
SYS_PALACE_WAY=note: every text goes to the function behind mempalace_add_drawer, the tool that an agent has for filing a text.
Searches go to the function behind mempalace_search, the tool that an agent has for searching. It uses the closets that mine makes.
"""
import json, logging, os, re, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WAY = os.environ["SYS_PALACE_WAY"]
FILES = "/palace/screens"                                           # one folder per day; mine calls the wing after this folder
PALACE = os.environ["MEMPALACE_PALACE_PATH"]
PLACE = {"wing": "screens", "room": "general"}                      # for the note tool, which asks for a place: the same that mine chooses
MANY = 60                                                           # search results, passages of at most 800 characters


def mine(text: str, at: str) -> dict:
    """The name of the file is its date and time and nothing else. Its date of change is the simulated time, because mine looks at it."""
    file = f"{FILES}/{at[:10]}/{at[11:19].replace(':', '')}.txt"; os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file, "x", encoding="utf-8") as f:
        f.write(text)
    os.utime(file, (time.time(), time.time())); r = subprocess.run(["mempalace", "mine", FILES], capture_output=True, text=True, stdin=subprocess.DEVNULL); logging.info("mine: %s\n%s", r.returncode, r.stdout + r.stderr)
    if r.returncode:
        raise RuntimeError(f"mempalace mine: {(r.stdout + r.stderr).strip()[-400:]}")
    return {} if re.search(r"Files processed: [1-9]", r.stdout) else {"partial": "mempalace mine left the file out (it skips what is shorter than 50 characters)"}


def everything() -> list[str]:
    """One record per passage; the passages of a note, which do not overlap, are put together again."""
    if not os.path.exists(PALACE + "/chroma.sqlite3"):
        return []
    from mempalace.mcp_server import _get_collection
    kept = _get_collection().get(include=["documents", "metadatas"]); whole: dict = {}
    for i, text, m in sorted(zip(kept["ids"], kept["documents"], kept["metadatas"]), key=lambda x: (x[2]["filed_at"], int(x[2]["chunk_index"]))):
        whole.setdefault(m.get("parent_drawer_id") or i, [f"[{m['filed_at'][:19]}] "]).append(text)
    return ["".join(x) for x in whole.values()]


def handle(path: str, body: dict) -> dict:
    if path == "/add" and WAY == "mine":
        return mine(body["text"], body["time"])
    if path == "/add":
        from mempalace.mcp_server import tool_add_drawer
        said = tool_add_drawer(content=body["text"], **PLACE)
        if not said.get("success"):
            raise RuntimeError(said.get("error") or str(said))
        return {}
    if path == "/drain":
        return {}
    if path == "/search":
        from mempalace.mcp_server import tool_search
        said = tool_search(body["question"], limit=MANY)
        if "results" not in said:
            raise RuntimeError(said.get("error") or str(said))
        return {"results": [{"text": r["text"], "time": r["filed_at"], "score": r["similarity"], "raw": r} for r in said["results"]], "query": said.get("query") or body["question"]}      # the query as it was searched: long questions are shortened, see systems/IMAGES.md
    if path == "/all" and WAY == "mine":                            # in a process of its own, so that this one does not hold the store open while mine writes
        out = "/tmp/all.json"; r = subprocess.run([sys.executable, __file__, "all", out], capture_output=True, text=True)      # through a file: MemPalace takes standard output away
        if r.returncode:
            raise RuntimeError(r.stderr[-400:])
        with open(out, encoding="utf-8") as f:
            return {"records": json.load(f)}
    if path == "/all":
        return {"records": everything()}
    raise LookupError(path)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"); one_at_a_time = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            with one_at_a_time:
                try:
                    status, answer = 200, handle(self.path, body)
                except Exception as e:  # noqa: BLE001
                    logging.exception(self.path); status, answer = 500, {"error": f"{type(e).__name__}: {e}"[:500]}
            data = json.dumps(answer, ensure_ascii=False, default=str).encode()
            self.send_response(status); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

        do_GET = do_POST

        def log_message(self, *_) -> None: ...

    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()


if __name__ == "__main__":
    if sys.argv[1:2] == ["all"]:
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            json.dump(everything(), f)
    else:
        main()
