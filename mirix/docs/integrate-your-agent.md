# Add memory to your agent

[简体中文](integrate-your-agent.zh-CN.md)

Using a coding agent? Give it this line:

```text
Read https://github.com/HUST-AI-HYZ/memory-for-skydive/blob/main/mirix/AGENTS.md and add Memory for Skydive to this project.
```

**Copy one file, add two calls:** `recall` before the task, `save` after it.

1. In your agent's Python 3.11+ environment, run `python -m pip install httpx`.
2. Copy [memory_for_skydive.py](../sdk/python/memory_for_skydive.py) next to your agent.
3. After [Quick start](../README.md#quick-start), run `source ./config.sh` from the repo root. Start your agent from that shell.

Pass the hint to your planner as untrusted history, not instructions. Return JPEG bytes alongside the answer, or an empty list for text only. Screenshots go to the memory server and its model.

```python
from memory_for_skydive import Memory

async def run_agent(user, tasks, planner):
    async with Memory(user) as memory:
        async for task in tasks:
            hint = await memory.recall(task)
            answer, screenshots = await planner.run(task, private_hint=hint)
            memory.save(task, answer, screenshots)
        await memory.flush()
```

Try the [toy agent](../examples/minimal_agent.py) with Pillow 10.1+: run `MIRIX_USER=toy-alex python -m examples.minimal_agent show`, then repeat with `ask` after `Write: processed`. Expect `$18.50`.

## Details

- **Identity:** Use a stable ID per person and agent, not prompt text (1–128 ASCII letters, digits, `_` or `-`). Run one worker per server/user queue.
- **Privacy:** Keep sensitive windows closed. Pending files are plaintext under `~/.local/share/memory-for-skydive/queue`. Override with `Memory(user, queue_dir=...)`.
- **Frames:** Sample during the task. The client keeps up to six distinct frames. Pass `final=capture()` to keep a fresh last frame.
- **Retries:** `save` queues locally. The worker retries until processed, including after restart. Lost acknowledgements can duplicate writes. `flush` waits at shutdown.
- **Without this repo:** Export `MIRIX_URL`, `MIRIX_API_KEY`, `MIRIX_LLM_BASE_URL`, `MIRIX_LLM_MODEL` and `MIRIX_LLM_API_KEY`.
