"""Omni-SimpleMem (simplemem/multimodal of SimpleMem 0.3.0) behind the same HTTP calls as the other libraries. Defaults, but for what has to be named: the writer as its model for everything
(set_unified_model), and all-MiniLM-L6-v2 for texts, as in its quick start. Its filter for pictures, its sentence and the 150 tokens for it are as shipped.
With OMNI_FIND=1 (row omni_simplemem_repaired) a picture is stored with the makers' own add_image_on_demand_caption_only() instead of add_image(), see add(); systems/IMAGES.md says why."""
import json, logging, os, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timezone

E = os.environ; logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"); [logging.getLogger(n).setLevel(logging.WARNING) for n in ("httpx", "sentence_transformers")]
from simplemem.multimodal import OmniMemoryConfig, OmniMemoryOrchestrator  # noqa: E402

config = OmniMemoryConfig(); config.embedding.model_name = "all-MiniLM-L6-v2"; config.embedding.embedding_dim = 384; config.set_unified_model(E["SYS_LLM_MODEL"]); config.llm.api_base_url = E["SYS_LLM_URL"]; config.llm.api_key = E["SYS_LLM_KEY"]
memory = OmniMemoryOrchestrator(config=config, data_dir=E["SYS_STORE"] + "/omni"); one_at_a_time = threading.Lock()

if E.get("OMNI_FIND"):
    # second part of the repair (24 December 2026): a question with a word such as "picture", "show" or "see" is looked for only among records of the type "visual", but the makers' caption function files a picture as "text",
    # so it found nothing at all. In this row every record is a picture, so "visual" means any of them. The filters for "text", sound and film stay as shipped
    plan = memory.query_processor.determine_retrieval_strategy

    def every_record_is_a_picture(parsed):
        out = plan(parsed); kind = out.get("modality_filter"); return {**out, "modality_filter": None} if getattr(kind, "name", "") == "VISUAL" else out
    memory.query_processor.determine_retrieval_strategy = every_record_is_a_picture


def add(picture, tags):
    """As released: add_image(). Repaired: its filter and its sentence once, as in add_image(), then the makers' function that stores this sentence where a question looks for it, with a pointer to the picture. That
    function looks at the picture again; force, because its filter has decided already and would now take it for a repetition, and the sentence is handed to it, so that it is not written and paid for twice."""
    if not E.get("OMNI_FIND"):
        return memory.add_image(picture, tags=tags)
    eye = memory.image_processor; first = eye.process(picture, session_id=memory.session_id)
    if first.skipped or not first.success or not first.mau:
        return first
    write = eye.generate_summary; eye.generate_summary = lambda *a, **k: first.mau.summary
    try:
        r = memory.add_image_on_demand_caption_only(picture, first.mau.summary, tags=tags, force=True)
    finally:
        eye.generate_summary = write
    r.trigger_result = r.trigger_result or first.trigger_result; return r


def handle(path, body):
    if path == "/add":                                             # tags as in the examples of its README; there is no field for the window
        r = add(body["picture"], [f"session_id:{body['time'][:10]}", f"timestamp:{body['time']}", f"window:{body['title']}"]); t = r.trigger_result
        if r.skipped:
            return {"not_looked_at": True, "why": str(getattr(t, "reason", ""))[:200], "score": float(getattr(t, "score", 0) or 0)}
        if not r.success:
            raise RuntimeError(r.error or "not stored")
        return {"sentence": len(r.mau.summary), **({"partial": "no sentence came back, stored as \"Image captured\""} if r.mau.summary in ("", "Image captured", "[Image: Image captured]") else {})}
    if path == "/drain":                                           # its vector index is only in memory until its own save(); without it a copy of the folder could not be searched
        memory.save(); return {}
    if path == "/search":
        found = memory.query(body["question"], top_k=60); return {"results": [{"text": i["summary"], "time": datetime.fromtimestamp(i["timestamp"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "score": i.get("score"), "raw": {k: v for k, v in i.items() if k != "embedding"}} for i in found.items]}
    if path == "/all":
        return {"records": [f"[{datetime.fromtimestamp(m.timestamp, timezone.utc):%Y-%m-%dT%H:%M:%S}] {m.summary}" for m in memory.mau_store.iter_all()]}
    raise LookupError(path)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        with one_at_a_time:
            try:
                status, answer = 200, handle(self.path, body)
            except Exception as e:  # noqa: BLE001
                logging.exception(self.path); status, answer = 500, {"error": f"{type(e).__name__}: {e}"[:500]}
        out = json.dumps(answer, ensure_ascii=False, default=str).encode(); self.send_response(status); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)

    do_GET = do_POST

    def log_message(self, *_): ...


ThreadingHTTPServer(("127.0.0.1", int(E["SYS_PORT"])), Handler).serve_forever()
