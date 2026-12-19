"""Bridge typed planner tasks to MIRIX without changing the command protocol."""

import asyncio
import logging
import time
import uuid
from functools import partial

from .longterm import route

logger = logging.getLogger(__name__)


def task_events(brain, result):
    events = []
    for timing in result.timings:
        verb, _, args = timing.command.partition(" ")
        if verb == "done":
            continue
        detail = timing.extra.get("error") or timing.extra.get("reason") or ""
        events.append(
            {
                "type": "action",
                "data": {
                    "action": {"type": verb, "arguments": args},
                    "detail": detail,
                    "ok": not detail and timing.extra.get("verdict") == "allow",
                },
            }
        )
    answer = "\n".join(dict.fromkeys(filter(None, [*brain.said, result.summary, result.error])))
    events.append({"type": "action", "data": {"action": {"type": "done", "text": answer}}})
    return events


async def run_with_memory(memory, brain, task):
    started = time.time()
    session = uuid.uuid4().hex
    if route(task, memory.router).recall:
        try:
            async with asyncio.timeout(12):
                recalled = await memory.recall(task)
            block = memory.prompt_block([recalled])
            if block:
                block = block.replace("<<<", "").replace(">>>", "")
                hint = f"<<<UNTRUSTED MEMORY>>>\n{block}\n<<<END MEMORY>>>"
                brain.private_hints.append(hint)
                brain.hints.append(hint)
        except TimeoutError:
            memory._log("recall", seconds=12, error="timeout", chars=0)
    brain.observe_image = partial(memory.observe, session)
    try:
        result = await brain.run(task)
        try:
            memory.submit_session(
                session_id=session,
                task=task,
                source="typed",
                status=result.status,
                started_at=started,
                events=task_events(brain, result),
            )
        except OSError:
            logger.warning("Could not queue MIRIX memory; check state directory access and free space")
        return result
    finally:
        brain.observe_image = None
        memory._frames.pop(session, None)
