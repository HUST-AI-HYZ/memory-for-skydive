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


POLL_SECONDS = 2.0
FINAL_TIMEOUT = 1.0


async def _sample_screen(ring, observe, after):
    while True:
        await asyncio.sleep(POLL_SECONDS)
        frame = ring.newest()
        if frame is not None and frame.seq > after:
            observe(frame.jpeg)
            after = frame.seq


async def _recall(memory, brain, task):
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


async def run_with_memory(memory, brain, task):
    started = time.time()
    session = uuid.uuid4().hex
    ring = brain.ring
    initial = ring.seq
    observe = partial(memory.observe, session)
    brain.observe_image = observe
    try:
        sampler = asyncio.create_task(_sample_screen(ring, observe, initial))
        try:
            await _recall(memory, brain, task)
            result = await brain.run(task)
            finished = ring.seq
        finally:
            sampler.cancel()
            await asyncio.gather(sampler, return_exceptions=True)
        frame = await ring.wait_for(lambda candidate: candidate.seq > finished, FINAL_TIMEOUT)
        if frame is None:
            frame = ring.newest()
        if frame is not None and frame.seq > initial:
            observe(frame.jpeg, final=True)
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
