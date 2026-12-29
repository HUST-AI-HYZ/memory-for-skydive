"""Mem0 (open-source Python library) behind four HTTP calls; bench/systems/mem0.py starts it. See systems/IMAGES.md for the settings.

add() of the library works in the foreground: when it returns, the memories are searchable. It answers with an empty list
both when there was nothing to remember and when the reply of the model could not be read; the second case is only visible
in its log, so an ERROR line during a call is passed on as an error of that call.
"""
import json, logging, os, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

E = os.environ; STORE = E["SYS_STORE"]
E.update(MEM0_TELEMETRY="False", MEM0_DIR=f"{STORE}/mem0")          # both are read when mem0 is imported

from mem0 import Memory  # noqa: E402

USER = {"user_id": "user"}
MANY = 200                                                          # search results; 4,000 tokens hold 60 to 120 of them
CONFIG = {
    "llm": {"provider": "openai", "config": {"model": E["SYS_LLM_MODEL"], "openai_base_url": E["SYS_LLM_URL"], "api_key": E["SYS_LLM_KEY"], "is_reasoning_model": True}},
    "embedder": {"provider": "openai", "config": {"model": E["SYS_EMBED_MODEL"], "openai_base_url": E["SYS_EMBED_URL"], "api_key": E["SYS_EMBED_KEY"], "embedding_dims": int(E["SYS_EMBED_DIM"])}},
    "vector_store": {"provider": "qdrant", "config": {"path": f"{STORE}/qdrant", "embedding_model_dims": int(E["SYS_EMBED_DIM"])}},
    "history_db_path": f"{STORE}/history.db",
    **({"custom_instructions": E["SYS_ABOUT"]} if E.get("SYS_PERSON") else {}),      # one sentence with the name of the person; with the first table's settings nothing
}


class Errors(logging.Handler):
    """What the library reports as an error and then ignores."""
    def __init__(self):
        super().__init__(logging.ERROR); self.seen: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.seen.append(record.getMessage())


def when(m: dict) -> str:
    return (m.get("created_at") or "")[:19]


def handle(memory: Memory, path: str, body: dict) -> dict:
    if path == "/add":
        return {"added": len(memory.add(body["text"], **USER)["results"])}
    if path == "/drain":
        return {}
    if path == "/search":
        return {"results": [{"text": m["memory"], "time": when(m), "score": m["score"], "raw": m} for m in memory.search(body["question"], top_k=MANY, filters=USER)["results"]]}
    if path == "/all":
        return {"records": [f"[{when(m)}] {m['memory']}" for m in sorted(memory.get_all(filters=USER, top_k=10**6)["results"], key=when)]}
    raise LookupError(path)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"); [logging.getLogger(n).setLevel(logging.WARNING) for n in ("httpx", "httpx2")]
    errors = Errors(); logging.getLogger("mem0").addHandler(errors); memory = Memory.from_config(CONFIG); one_at_a_time = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            with one_at_a_time:
                errors.seen.clear()
                try:
                    status, answer = 200, handle(memory, self.path, body)
                    if errors.seen:
                        status, answer = 500, {"error": "; ".join(errors.seen)[:500]}
                except Exception as e:  # noqa: BLE001
                    logging.exception(self.path); status, answer = 500, {"error": f"{type(e).__name__}: {e}"[:500]}
            data = json.dumps(answer, ensure_ascii=False).encode()
            self.send_response(status); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

        do_GET = do_POST

        def log_message(self, *_) -> None: ...

    ThreadingHTTPServer(("127.0.0.1", int(E["SYS_PORT"])), Handler).serve_forever()


if __name__ == "__main__":
    main()
