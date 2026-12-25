# MIRIX for Anil-matcha/open-skydive

[简体中文](README.zh-CN.md)

From the repo root, after [Quick start](../../README.md#quick-start) server setup:

```bash
./run.sh open-skydive
```

First use runs setup automatically and loads the root `.env`. Connect your Drive client to `ws://127.0.0.1:28300/v1/session` and type a task with screen capture enabled. The launcher accepts `serve` options such as `--port 28301`.

Add opt-in long-term memory to the Python WebSocket brain in [Open Skydive](https://github.com/Anil-matcha/open-skydive/tree/ccca46659947037fbd21566807e83c683329b83c). This is a different project from `wr-web/openskydive` despite the shared Python package name. Use a separate virtual environment.

**Scope:** direct typed, model-planned tasks in **Drive** with **screen** capture. Use the macOS app with a separately started brain, or another compatible client with real Drive consent. The pinned Linux/Windows headless binaries and shared desktop window do **not** offer Drive. The Linux evaluation used a test-only host for upstream's X11 library, not shipped here. This patch does not unlock Drive or change approvals.

**Test conditions:** The round-three Linux evaluation used fresh Xvfb/XFCE desktops with simulated dates in both the desktop and brain. A test client answered the upstream confirmation requests with approval in both arms, including prompts triggered by “Send” in quoted note text. The default headless policy denies these requests. Approval does not override a stale target or missing frame mapping, and an interrupted task without a final result may not be written to memory. Use a supervised, interactive client on a real desktop; the integration neither grants approval nor changes the clock.

## Manual setup

By default, setup clones the pinned source from the parent repository’s `upstream/open-skydive` submodule, falling back to GitHub if the commit is unavailable locally. Only the copy under `.local/` is patched. Dependencies may still require network access.

Run here with Bash, Git, Python 3.11+ with `venv`, and access to an existing MIRIX HTTP server with BM25, synchronous writes and writer initialization (the parent project's server works). No MIRIX Python SDK or server patch is needed.

```bash
./setup.sh
.venv/bin/python -m pytest -q tests
(cd .local/open-skydive && ../../.venv/bin/python -m pytest)
```

Setup checks out commit `ccca46659947037fbd21566807e83c683329b83c` into a new `.local/open-skydive`, applies `ltm-mirix.patch`, copies the two modules in `src/openskydive/`, and installs the copy with upstream dev dependencies in `.venv`. It doesn't modify your existing repo. Optional: set `PYTHON` to a Python executable or `OPEN_SKYDIVE_SRC` to the absolute path of a trusted Git checkout containing this pin. Dependency installation may still use the network. Move an old checkout aside before changing versions.

### Configuration and launch

Start from a trusted shell. Set the variables on the right through your environment or secret manager; setup does not read `.env`. Do not put keys on the command line, in screenshots, in shell tracing, or in version control. Use HTTPS outside loopback. The planner must accept images and streaming Chat Completions. Use a separate, stable `MIRIX_USER` for each person; never use someone else's namespace.

```bash
export OPENSKYDIVE_OPENAI_COMPATIBLE_BASE_URL="${MODEL_BASE_URL:?}"  # includes /v1
export OPENAI_COMPATIBLE_API_KEY="${MODEL_API_KEY:?}"
export OPENSKYDIVE_MIRIX_URL="${MIRIX_URL:?}"                     # server root
export OPENSKYDIVE_MIRIX_API_KEY="${MIRIX_API_KEY:?}"
export OPENSKYDIVE_MIRIX_USER="${MIRIX_USER:?}"
export OPENSKYDIVE_MIRIX_LLM_BASE_URL="${MIRIX_LLM_BASE_URL:?}"
export OPENSKYDIVE_MIRIX_LLM_API_KEY="${MIRIX_LLM_API_KEY:?}"
export OPENSKYDIVE_MIRIX_LLM_MODEL="${MIRIX_LLM_MODEL:?}"
.venv/bin/openskydive serve --host 127.0.0.1 --port 28300 \
  --provider "openai-compatible:${MODEL:?}" --decider local
```

Use a free loopback port. Connect the app to `ws://127.0.0.1:28300/v1/session` in its brain settings. On macOS grant Screen Recording and Accessibility, review the disclosure, enable Drive consent and select full-screen capture. **Real mouse and keyboard input:** supervise it on a spare account. Esc twice stops control. The local risk decider may request confirmation even for a word like “send” inside a note. A headless client can deny it.

For a quick check, show a synthetic table and type a question about one row. Wait for `kind: write` with `result: processed` in the log and let the queue drain. Close the table, start a new session and ask “Yesterday we looked at the table. What was the value in the other row?” Look for `kind: recall` and nonzero counts. An unrelated request should skip automatic recall. To disable the integration, unset `OPENSKYDIVE_MIRIX_URL` and restart the brain. The app's own Memory toggle is **not** the MIRIX switch.

### Optional settings

Prefix every name with `OPENSKYDIVE_MIRIX_`.

| Name | Default | Meaning |
| --- | --- | --- |
| `ROUTER` | `cue` | English/Chinese past references, habits and personal questions; `always` or `never` overrides reads, not writes. |
| `READ` | `fast` | BM25 plus local profile/recent episodes. `full` also requests foreground conversation retrieval. |
| `WRITE` | `native` | Per task, up to six distinct JPEGs. `lite` keeps up to three. `allday` groups four tasks with at most six images across the whole write. |
| `MAX_FRAMES`, `BATCH`, `BATCH_WAIT` | mode defaults, 900 seconds | Positive frame and task limits override the mode (hard ceiling: six frames per write); wait bounds a partial batch. |
| `TIME_SHIFT_HOURS` | `0` | Test-only timestamp offset. Does not change the OS clock. |

## How it works and limitations

- The server owns one writer. It initializes with `update_agents=false`; the writer endpoint must be reachable **from MIRIX**. Changing environment values does not reconfigure existing server agents.
- A routed task asks for the best passages for the request. If the server lacks the ranked search, it searches the request and up to six identifying terms separately, ranks hits by how many searches returned them and deduplicates. Cached profile, recent episodes and pending outcomes can contribute. The result is fenced as untrusted data in the existing private hints, excluded from logged prompt context. A failed or slow read (12 s guard) lets planning proceed without memory. Cues can miss context. No new `recall` command or change to the wire grammar.
- Only during an eligible task, the brain samples the client's normal full-screen stream every two seconds alongside planner images. When the planner returns it waits up to one second for the next screen frame. If the stream stalls, it uses the latest in-task frame if available. No second capture service runs on the brain host. Sampling stops on return or cancellation; nothing is sampled for MIRIX between tasks or when disabled.
- It drops byte-identical JPEGs and selects an ordered spread across the distinct observations, including the final screen when available. Short-lived content can still be missed; even a small visual change can produce a different JPEG. A returned task result, including a denial, queues the request, command outcomes, reply and sampled frames. The disk worker retries `add_sync` with backoff and refreshes the local brief. Abrupt cancellation before a result can lose that task. Retries are not exactly-once. Restart with the same configuration to resume pending files; let writes finish before switching credentials. Do not run two writers over one queue.
- Not hooked: standalone `openskydive run`, instant shortcuts, app-only capture, Background, Guide, dry runs, replay, MCP tasks, voice or Live. Nothing here is a sandbox. Recall can be incomplete, outdated or malicious; verify sensitive decisions independently.

## Data and privacy

**Opting in sends more screen content to MIRIX and its configured writer than the planner sees.** Full-screen samples between planner turns and at task completion can expose unrelated windows or notifications. Selected screenshots, typed text, actions and replies leave the device. The writer key is sent to MIRIX at initialization. Recalled content goes to the planner. Do not use on sensitive desktops. Use a dedicated trusted server/client and a single-user brain: a user ID is not authentication, and other clients able to connect to this brain could access the same memory. Keep the WebSocket local and protect the host.

Under `OPENSKYDIVE_DATA_DIR` (default `~/.openskydive`), `mirix/<scope>/` is partitioned by server URL, user and client key. `longterm_spool/` contains plaintext pending tasks and images; `longterm_brief.json` caches records and `longterm_log.jsonl` reports timing/counts and errors. Upstream logs or generated replies may still contain private information. Protect local files. Disabling or removing local state does not delete server data.

## Credits

[Open Skydive](https://github.com/Anil-matcha/open-skydive) and the original Freefall contributors: MIT, see [LICENSE.upstream](LICENSE.upstream). The client and tests adapt [Memory for Skydive](https://github.com/HUST-AI-HYZ/memory-for-skydive) for the [MIRIX](https://github.com/Mirix-AI/MIRIX) HTTP API. Integration: [Apache-2.0](LICENSE); see [NOTICE](NOTICE). Independent project, not an official release of OpenAI, MIRIX or Open Skydive.
