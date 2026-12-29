"""Mem0 with pictures: everything is systems/mem0/serve.py, but for two things. enable_vision is on, with vision_details at its default "auto". And a screenshot comes as in the first example of
Mem0's documentation (open-source/features/multimodal-support): a message with the text, then a message with the picture alone. So Mem0 asks for its own "high level description"."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("text_version", Path(__file__).resolve().parent.parent / "mem0" / "serve.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.CONFIG["llm"]["config"]["enable_vision"] = True; as_before = m.handle


def handle(memory, path, body):
    if path == "/add" and body.get("picture"):
        return {"added": len(memory.add([{"role": "user", "content": body["text"]}, {"role": "user", "content": {"type": "image_url", "image_url": {"url": body["picture"]}}}], **m.USER)["results"])}
    return as_before(memory, path, body)


m.handle = handle
if __name__ == "__main__":
    m.main()
