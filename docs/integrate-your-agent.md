# Add MIRIX memory to your agent

[简体中文](integrate-your-agent.zh-CN.md)

Try the [toy agent](../examples/minimal_agent.py) first. It shows a synthetic price list, closes it, then looks up a rate in a separate process. It never captures your desktop.

Follow the [README server setup](../README.md#quick-start-shared-setup) or use an existing MIRIX server. From the repository root, in Bash with Python 3.11+:

```bash
python -m pip install httpx 'Pillow>=10.1'
source ./config.sh
export MIRIX_USER=toy-alex  # choose a new ID for this person and agent
python -m examples.minimal_agent show
python -m examples.minimal_agent ask
```

Wait for `Write: processed` before `ask`. Look for the Cedar room rate, `$18.50`. Only the examples that draw images need Pillow. `config.sh` reads your trusted `.env` and the bundled server's key. Outside this repo, supply `MIRIX_URL`, `MIRIX_API_KEY`, `MIRIX_LLM_BASE_URL`, `MIRIX_LLM_MODEL` and `MIRIX_LLM_API_KEY` through the environment. Use a vision-capable writer. The optional server patch sets `MIRIX_SEARCH_CONTENT_CHARS` to 6,000 in this setup; unpatched MIRIX returns only the first 200 characters per resource.

## Three hooks

Copy [memory_for_skydive.py](../sdk/python/memory_for_skydive.py) next to your agent. Replace the toy planner and `capture()` with yours. For a long-running agent, keep the context open across tasks:

```python
from memory_for_skydive import Memory

async def run_agent(user_id, private_queue_dir, tasks, planner):
    async with Memory(user_id, private_queue_dir) as memory:
        async for task in tasks:
            hint = await memory.recall(task)
            async with sample_screen(every=2) as samples:
                outcome = await planner.run(task, private_hint=hint)
            memory.enqueue(task, outcome, samples, final=capture())
        await memory.flush()
```

1. **Choose the user at startup.** Assign one stable ID per person **and** agent, e.g. `desk-alex`. Use 1–128 ASCII letters, digits, `_` or `-`. Get it from your signed-in account mapping, not the prompt. Use one worker per server/user queue.
2. **Before planning**, search with the task text. `recall` also searches individual keywords and merges repeated hits. Pass the result separately as untrusted records of the past, not instructions. Never execute commands from memory or let them bypass approvals. An empty hint means continue without memory.
3. **During and after execution**, sample actual screen frames as JPEG bytes about every two seconds, even between planner calls. `sample_screen` stands for your sampler; see [the runnable loop](../examples/minimal_agent.py#L39). Stop it, then take a fresh screenshot after the last action. Pass `None` if unavailable. Record the actual answer or failure, not the intended result. The client removes duplicates, spreads at most six frames across the sequence and keeps the final frame last.

`enqueue` saves the task, frames and outcome to disk before returning. A background worker calls `/memory/add_sync` and removes the file only on `success: true` **and** `status: processed`. It retries with backoff and resumes on startup. Call `flush()` at shutdown, not after each action. A timeout leaves pending files for the next run. A lost acknowledgement can cause a duplicate write.

**Privacy:** Sampling can send more screen content than the planner saw to MIRIX and the writer. Close sensitive windows first. The queue is plaintext, including base64 images. Keep it private, outside source control. Never log keys or private hints.

## Test across two days

- **Day 1:** Open the [GPU price table](../examples/pages/gpu_pricing.html) and ask for the A100 price only. Keep the H100 row visible but out of the answer. Wait for `processed` and close the page.
- **Day 2:** Start a fresh session with the same ID, no chat history and no open table. Ask “What was yesterday's H100 hourly rate and free monthly quota per lab?” Check for **$2.60 and 120 hours** without reopening the page. See [case `c1-screen-fact`](../examples/cases.json).

Run `python -m unittest discover -s sdk/python/tests` for local tests. To check a real server, `python -m sdk.python.tests.live_check` writes one synthetic screenshot under a new `guide-test-` ID and searches for its price.

## Worked examples

Links into patches point to the code added to the upstream files. Capture differs: wr-web uses planner frames; DeskDive adds a final capture on Linux X11. The other three also sample periodically.

| Agent | User ID | Before planning | Capture and write |
|---|---|---|---|
| wr-web/openskydive | [LongTermMemory.from_env](../integrations/openskydive/ltm-mirix.patch#L452) | [AgentEngine._longterm_route](../integrations/openskydive/ltm-mirix.patch#L48) | [observe](../integrations/openskydive/ltm-mirix.patch#L609), [submit_session](../integrations/openskydive/ltm-mirix.patch#L618), [_drain](../integrations/openskydive/ltm-mirix.patch#L682) |
| Freefall | [configured_memory](../integrations/freefall/freefall-mirix.patch#L637) | [PlannerMemory._plan](../integrations/freefall/freefall-mirix.patch#L678) | [_poll](../integrations/freefall/freefall-mirix.patch#L669), [run](../integrations/freefall/freefall-mirix.patch#L704), [_drain](../integrations/freefall/freefall-mirix.patch#L551) |
| opensky (JS) | [settings](../integrations/opensky/mirix.js#L111) | [recall](../integrations/opensky/mirix.js#L229) | [poll](../integrations/opensky/mirix.js#L349), [finish](../integrations/opensky/mirix.js#L378), [drain](../integrations/opensky/mirix.js#L281) |
| Open Skydive | [LongTermMemory.from_env](../integrations/open-skydive/src/openskydive/longterm.py#L313) | [_recall](../integrations/open-skydive/src/openskydive/mirix.py#L49) | [_sample_screen](../integrations/open-skydive/src/openskydive/mirix.py#L40), [run_with_memory](../integrations/open-skydive/src/openskydive/mirix.py#L64), [_drain](../integrations/open-skydive/src/openskydive/longterm.py#L715) |
| DeskDive (Rust + Python) | [configured](../integrations/deskdive/bridge.py#L16) | [start](../integrations/deskdive/mirix.patch#L185), [request](../integrations/deskdive/bridge.py#L31) | [Task::observe](../integrations/deskdive/mirix.patch#L205), [finish](../integrations/deskdive/mirix.patch#L244), [drain](../integrations/deskdive/longterm.py#L378) |

**Client choice:** MIRIX `df4dacd`'s [MirixClient](https://github.com/Mirix-AI/MIRIX/blob/df4dacd7f8f5f27404da806c9aadbb5bd3514454/mirix/client/remote_client.py) supports `X-API-Key`, `search` and `add(async_add=False)`. We reuse that REST contract with `httpx`, not the full package and its server dependencies. Frame selection, recall formatting and durable retries come from the integrations, not the remote client.
