# MIRIX for DeskDive

[简体中文](README.zh-CN.md)

From the repo root, after [Quick start](../../README.md#quick-start) server setup:

```bash
./run.sh deskdive "Remember that my project code is maple-42."
```

First use runs setup automatically and loads the root `.env`. The launcher generates a dry-run configuration unless you supply `DESKDIVE_CONFIG`. It labels requests beginning with “Remember” as `Task:` so they reach the planner instead of DeskDive's local notes command. Use `./run.sh deskdive --drain` to finish pending writes.

Give DeskDive a memory of earlier typed requests, actions and screens. This is an independent integration for **local, turn-based `deskdive run`**, tested with OpenAI-compatible Chat Completions on Linux/X11. It is off unless the bridge is explicitly enabled. The launcher enables it for one command, then waits for pending writes.

**Privacy:** This controls real input. Use a supervised, disposable desktop. The agent provider receives prompts, screenshots and recalled records. MIRIX and its configured writer receive requests, actions, results, final answers and up to six screenshots per completed task, potentially including unrelated private information. Records can contain sensitive vault fields and malicious text. They are labeled as data, not instructions; this is not a sandbox. Protect the local files and process environment, including from child applications. Use trusted servers, HTTPS outside a private test network, and a separate identity for each person.

## Manual setup

By default, setup clones the pinned source from the parent repository’s `upstream/DeskDive` submodule, falling back to GitHub if the commit is unavailable locally. Only the copy under `.local/` is patched. Dependencies may still require network access.

From this directory, use Bash, Git, a Rust 2024 toolchain (tested with Rust 1.100.1), a C linker, Python 3.11 with `venv`, a working X11 session and the usual DeskDive runtime tools (`gtk-launch`, `wmctrl`, `xdg-open`). No Docker, GPU, speech service or MIRIX Python SDK is required. Supply a running MIRIX server compatible with `df4dacd` and a vision-capable writer reachable **from the server**.

```bash
./setup.sh
cp deskdive.example.toml deskdive.toml
```

Setup checks out `e7af275473f7f1c527a179fd448a9b01c5bb7a51`, checks and applies [mirix.patch](mirix.patch) to a private checkout, creates `.local/venv`, and builds `.local/target/debug/deskdive` with the upstream lockfile. `DESKDIVE_SRC` can point to a trusted local Git repository containing the pin; `PYTHON` selects the Python executable. To reinstall, move `.local/deskdive` aside first. The original checkout is never patched.

Edit `endpoint` and `model` in the copied TOML for your image- and tool-capable Chat Completions endpoint. `DESKDIVE_CONFIG` selects another TOML. Stop any resident DeskDive daemon first: an attached prompt is not a local brain command. Keep the desktop available to confirm sensitive operations in the HUD.

### Configuration and use

Export these variables in the launching environment. Use a secret manager for credentials. Do **not** put keys in the TOML, scripts or shell history.

| Variable | Purpose |
| --- | --- |
| `OPENAI_API_KEY` | Agent credential named in the example TOML |
| `MIRIX_URL`, `MIRIX_API_KEY` | MIRIX API root and client credential |
| `MIRIX_USER` | Required. Use 1–128 ASCII letters, digits, `_` or `-` (e.g. `deskdive-alex`). No prefix is required. Use a separate ID for each agent and person, and reuse it across sessions. |
| `MIRIX_LLM_BASE_URL`, `MIRIX_LLM_MODEL`, `MIRIX_LLM_API_KEY` | Writer endpoint, model and credential sent to MIRIX during initialization (`update_agents=false`). Does not replace existing agents. |
| `MIRIX_ROUTER` | `cue` (English/Chinese), `always` or `never`. Only controls automatic reads; the model can still ask for recall. |
| `MIRIX_READ` | `fast` (default: keyword search plus cached profile/recent events) or `full` (also ask MIRIX to retrieve context in the foreground) |
| `DESKDIVE_MIRIX_HOME` | Default `~/.local/share/deskdive-mirix`; queues, cached briefs and metadata logs are partitioned by server URL and user ID. IDs are namespaces, not authentication. |
| `MIRIX_TIME_SHIFT_HOURS` | Optional test offset, default zero. Changes memory timestamps, not the desktop clock. |

```bash
./run.sh 'Our team project is named Blue Heron. Please acknowledge.'
./run.sh 'What did I call our team project last time?'
./run.sh --drain
.local/venv/bin/python -m pytest -q tests
```

## How it works

The patch touches one existing file (`src/models/exchange/bounded.rs`) and adds `mirix.rs`. It uses the HTTP brain's user-message, tool and completion paths, without rewriting `memory.md` or changing execution permissions. The launcher sets `DESKDIVE_MIRIX_BRIDGE` to the trusted `bridge.py` executable. Private stdio carries JSON; no extra listening service. Python reuses the reference `longterm.py` logic. The router can add a reference before the original request. An isolated `recall` tool can query earlier work twice per task. A search asks for the best passages for the query. If the server lacks the ranked search, BM25 searches the whole query and up to six terms separately and merges by repeated hits.

On completion, the bridge atomically queues the request, matched tool results, answer and up to six distinct frames from planner observations and the final X11 capture. Pending task summaries are available during recall. After the CLI exits, `run.sh` drains the queue in order, retries with exponential backoff, requires `success=true` and `status=processed` from `add_sync`, then refreshes the local brief. The queue survives interruptions. Check `longterm_log.jsonl` for `queued`, `write`, `write_failed` and `recall`. A drain can wait up to an hour after acquiring its lock. Run `--drain` again with the same settings before changing credentials. Delivery is at least once: ambiguous failures may duplicate a write. No remote deletion is performed.

## Limitations

- Only local typed HTTP brain tasks are in scope, not realtime voice, daemon/IPC, MCP, instant shortcuts or background screen watching. The Python helper uses POSIX locking. Other platforms/providers are unverified.
- Canceled or failed tasks may never reach a completion hook. Each bridge call has a 20-second deadline; unavailable memory warns and lets DeskDive continue. A failed enqueue has no durable copy. Long foreground retrieval may exceed that deadline.
- In a native Linux X11 session, both completion paths wait 500 ms for repaint and take a fresh virtual-desktop screenshot at the configured vision limit. This can include content the planner never saw. The bridge keeps this JPEG last, drops byte-identical duplicates and spreads the remaining selection across the task (six total). `completion_frame` in the log indicates capture, not successful indexing. No continuous recording.
- If capture fails or the session is unsupported (including `WAYLAND_DISPLAY` set), the bridge falls back to the planner frames. Slow reloads can still finish too late, and memory may preserve an older answer. Verify important changes on screen. Review sensitive actions yourself in the HUD; the launcher never approves them for you.
- A pause can end the original turn. After resuming, the completed memory may contain only a continuation and its screens. In a 40-run synthetic Linux/X11 test with a simulated calendar and a test user approving prompts, MIRIX passed 20/20 two-day runs and base 0/20. The test drained after each day; this launcher drains after each command. All five updated-notice runs recalled the new meeting the next day despite stale immediate answers. These results are not a general accuracy estimate.

## Credits and license

[DeskDive](https://github.com/lymvista/DeskDive) by lymvista and contributors is MIT OR Apache-2.0; this integration uses the Apache-2.0 option. See [LICENSE](LICENSE) and the unmodified upstream [NOTICE](NOTICE); setup retains the upstream third-party notices. Changes: optional typed-task recall, read-only tool and session capture, Python bridge, launcher and tests. The client and tests adapt [Memory for Skydive](https://github.com/HUST-AI-HYZ/memory-for-skydive)'s Apache-2.0 integration for [openskydive](https://github.com/wr-web/openskydive); see [its notice](NOTICE.memory-for-skydive). [MIRIX](https://github.com/Mirix-AI/MIRIX) is a separate service. No upstream endorsement is implied.
