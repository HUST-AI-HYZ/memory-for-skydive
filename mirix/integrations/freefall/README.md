# MIRIX for Freefall

[简体中文](README.zh-CN.md)

From the repo root, after [Quick start](../../README.md#quick-start) server setup:

```bash
./run.sh freefall "Remember that my project code is maple-42."
```

First use runs setup automatically and loads the root `.env`. This runs the typed planner in dry-run mode. On Linux the launcher uses X11 and `xdotool` for capture geometry and supports dry-run only. Pass options after the quoted task.

Optional long-term memory for Freefall's **typed Python planner**. Use `freefall run --mirix --text ...` for each task to remember or recall. Without `--mirix`, even with credentials present, the patch makes no MIRIX calls. It does not modify the packaged apps, `serve`, voice, MCP or Live audio.

**Platform boundary:** Freefall's Python CLI uses macOS or Windows display/input APIs. The Linux preview's headless Rust client refuses Drive. Our Linux measurements used a **test-only** X11 input backend, not included here. Setup and offline tests work on Linux; this is not a Linux Drive installer. Native macOS/Windows input was not tested here.

The two-day retest used disposable, isolated XFCE desktops with simulated calendar dates. A test user approved every Freefall confirmation and answered pauses with “Yes, continue.” The patch includes neither the clock simulation nor automatic approval. Keep confirmations enabled and review each action on a real desktop.

## Manual setup

By default, setup clones the pinned source from the parent repository’s `upstream/freefall` submodule, falling back to GitHub if the commit is unavailable locally. Only the copy under `.local/` is patched. Dependencies may still require network access.

From this directory use Bash, Git, Python 3.11 with `venv` and network access. Supply a trusted running [MIRIX](https://github.com/Mirix-AI/MIRIX) server supporting BM25 and synchronous writes (reference revision `df4dacd`). Setup does not deploy or reconfigure the server.

```bash
./setup.sh
.local/venv/bin/python -m pytest -q tests
.local/venv/bin/freefall run --help
```

Setup checks out [Freefall at `67d3757`](https://github.com/walidboulanouar/freefall/tree/67d375713405aab12cea4bc5eadab121d822af71) (2026-12-18) into `.local/freefall`, checks and applies `freefall-mirix.patch` including both new modules, and installs editable source, dev dependencies and `aiohttp` in `.local/venv`. After an interruption, run it again. Use `PYTHON` to choose an interpreter or pass another directory as the first argument. On Windows use Bash and the venv's `Scripts` instead of `bin`.

### Configuration and use

Supply secrets through the environment, never files, command arguments or task text. Close sensitive windows. Use HTTPS for remote endpoints. The MIRIX server receives **the writer credential** during initialization. Use a separate, least-privilege credential and a trusted server.

| Required variable | Purpose |
| --- | --- |
| `MIRIX_URL`, `MIRIX_API_KEY` | Server root and client key |
| `MIRIX_USER` | Stable, nonempty, unique user ID; a namespace, not access control |
| `MIRIX_LLM_BASE_URL`, `MIRIX_LLM_API_KEY`, `MIRIX_LLM_MODEL` | OpenAI-compatible vision writer endpoint, credential and model accessible to MIRIX |

Configure the planner separately. For example, set `FREEFALL_OPENAI_COMPATIBLE_BASE_URL` (including `/v1`), `OPENAI_COMPATIBLE_API_KEY` if required, and `MODEL` to a streaming, image-capable planner ID. With the same environment for both commands:

```bash
agent=.local/venv/bin/freefall
"$agent" run --provider "openai-compatible:$MODEL" --decider local --mirix --text 'Remember that my project is Blue Heron.'
"$agent" run --provider "openai-compatible:$MODEL" --decider local --mirix --text 'Do you remember my project name?'
```

Dry-run does not inject input, **but still captures and transmits the screen**. Add `--live` only on a supported, supervised desktop with screen/input permissions. Follow Freefall's platform instructions and keep confirmations enabled. The offline decider does not make the planner or memory service offline.

## How it works

- A bilingual router detects past work, habits and personal lists. On a hit it asks MIRIX for the best passages for the query and adds cached profile/recent events and pending outcomes. If the server lacks the ranked search, it searches the query and up to six terms with BM25 and ranks repeated hits first. A capped, fenced, untrusted record goes into Freefall's private hints for that task, not its logged planner context. No new command verb. Failed reads fall back to the ordinary task; recall deadline 20 seconds.
- **More screen content goes to the memory server, including windows the planner never saw.** Only during an enabled task, the integration samples Freefall's configured display about every two seconds, keeps planner frames too, and takes a fresh screenshot immediately when the planner returns. It removes identical JPEGs and selects up to six in order, spread across the distinct views and ending with the final screen when available. Close sensitive windows and notifications before starting. Sampling stops before the write queue drains. Brief changes between samples or views omitted by selection can still be missed.
- Each enabled task returning a result queues the request, command receipts, outcome and selected screenshots. A worker uses `/memory/add_sync`, retries failures with backoff and refreshes the local profile. Initialization uses `update_agents=false`. The root launcher updates the writer of the bundled server when `.env` changes; other existing agents keep theirs. The CLI waits up to ten minutes on exit. Pending writes resume on the next enabled task. Check `write` records and an empty queue before depending on a previous task.
- For embedding, use `memory = freefall.mirix.configured_memory(Path(data_dir))`, `await memory.run(brain, text, capturer)` with the task's running Freefall `Capturer` instead of `brain.run`, then `await memory.finish()` in `finally`. Use a fresh Brain per task, one writer per namespace and a shared event loop for that writer. Freefall's task store remains independent.

## Limitations and data

Under `FREEFALL_DATA_DIR` (default `~/.freefall`), `mirix/<server-and-user-hash>/` contains `longterm_spool/`, `longterm_brief.json` and `longterm_log.jsonl`. The queue and cache are **not encrypted**. Protect this folder, Freefall logs and server storage. Use separate data directories for different accounts or client keys. Do not run concurrent writers against one queue. Deleting local data does not delete server memories; removing unsent items loses them. `./forget.sh freefall` in the repo root deletes both.

There is no sensitive-window filtering. Recalled text can reappear in answers and action logs. Records can be stale, adversarial or incomplete. Cue routing can miss references or recall unnecessarily; there is no model-requested fallback search. Frame limits, extraction and search excerpt limits can lose details. Retries can duplicate writes; interruptions before queueing can lose the current task. Verify important facts against the current screen.

## Credits

[Freefall](https://github.com/walidboulanouar/freefall) is MIT-licensed; see [LICENSE-Freefall](LICENSE-Freefall). The client and tests adapt [Memory for Skydive](https://github.com/HUST-AI-HYZ/memory-for-skydive) for [openskydive](https://github.com/wr-web/openskydive), Apache-2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)). [MIRIX](https://github.com/Mirix-AI/MIRIX) is separate. This integration is independent, not an official upstream release.
