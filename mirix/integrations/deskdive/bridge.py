#!/usr/bin/env python3
"""One JSON request over stdio, or an exclusive drain of this user's spool."""
import asyncio
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import uuid

from longterm import LongTermMemory, route


def configured():
    env = os.environ
    url, user = env["MIRIX_URL"].rstrip("/"), env["MIRIX_USER"]
    identity = hashlib.sha256(f"{url}\0{user}".encode()).hexdigest()
    root = Path(env.get("DESKDIVE_MIRIX_HOME", Path.home() / ".local/share/deskdive-mirix"))
    router = env.get("MIRIX_ROUTER", "cue")
    if router not in {"cue", "always", "never"}:
        raise ValueError("Invalid MIRIX_ROUTER")
    return LongTermMemory(url=url, user=user, api_key=env["MIRIX_API_KEY"],
                          llm_base_url=env["MIRIX_LLM_BASE_URL"], llm_api_key=env["MIRIX_LLM_API_KEY"],
                          llm_model=env["MIRIX_LLM_MODEL"], data_dir=root / identity,
                          shift_hours=float(env.get("MIRIX_TIME_SHIFT_HOURS", "0")), router=router,
                          read=env.get("MIRIX_READ", "fast"))


async def request(memory, operation, data):
    if operation == "queue":
        session = uuid.uuid4().hex
        for frame in data["frames"]:
            memory.observe(session, base64.b64decode(frame, validate=True))
        if data.get("final_frame"):
            memory.observe(session, base64.b64decode(data["final_frame"], validate=True), final=True)
        events = []
        for entry in data["actions"]:
            result = entry["result"]
            events.append({"type": "action", "data": {
                "action": {"type": entry["name"], "arguments": entry["arguments"]},
                "ok": result["status"] in {"executed", "verified"}, "detail": result}})
        events.append({"type": "action", "data": {"action": {"type": "done", "text": data["answer"]}}})
        memory.submit_session(session_id=session, task=data["task"], source="typed", status="done",
                              started_at=data["started"], events=events)
        return ""
    if operation not in {"auto", "recall"}:
        raise ValueError("Unknown operation")
    decision = route(data, memory.router)
    memory._log("route", origin=operation, recall=operation == "recall" or decision.recall,
                reason=decision.reason if operation == "auto" else "tool")
    if operation == "auto" and not decision.recall:
        return ""
    return memory.prompt_block([await memory.recall(data)])


async def main(operation):
    os.umask(0o077)
    memory = configured()
    try:
        if operation == "drain":
            with (memory.spool / ".lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                await asyncio.wait_for(memory.drain(), timeout=3600)
        elif operation != "check":
            print(await request(memory, operation, json.load(sys.stdin)), end="")
    finally:
        await memory.close()


if __name__ == "__main__":
    try:
        asyncio.run(main(sys.argv[1]))
    except Exception as error:
        sys.exit(f"MIRIX operation failed: {type(error).__name__}; check configuration and queue")
