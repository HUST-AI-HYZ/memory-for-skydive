# MIRIX for Opensky

[简体中文](README.zh-CN.md)

From the repo root, after [Quick start](../../README.md#quick-start) server setup:

```bash
./run.sh opensky "Remember that my project code is maple-42."
```

First use runs setup automatically and loads the root `.env`. Use Node.js 24 and npm. Omit the task for interactive mode or add `--json` for structured output.

Opt-in long-term memory for **typed requests in Opensky's custom-gateway CLI**. This does not change the Electron bar, voice input or other providers. The CLI controls real desktop input. Use a separate account with nothing sensitive visible and review every approval.

## Manual setup

By default, setup clones the pinned source from the parent repository’s `upstream/opensky` submodule, falling back to GitHub if the commit is unavailable locally. Only the copy under `.local/` is patched. Dependencies may still require network access.

Use Bash, Git, Node.js 24, npm and a graphical session. Tested on Debian X11 with `ffmpeg`, `xdotool`, `xdg-open` and a window manager. Install the applications you intend to control; see [upstream Linux instructions](https://github.com/saadkamal/opensky/blob/4c1b65e199a25457c8016cfb10d27100ceb5aba6/docs/linux.md). You also need a vision and tool-capable Chat Completions gateway and a trusted MIRIX server supporting BM25, full retrieval and synchronous adds. No Python sidecar, Electron build or new server is needed.

From this directory, before exporting credentials:

```bash
./setup.sh
node --test tests/mirix.test.js
```

Setup checks out `4c1b65e199a25457c8016cfb10d27100ceb5aba6` (Opensky 0.9.2), checks the pin, applies `opensky-mirix.patch`, copies `mirix.js` and installs the locked dependencies with lifecycle scripts disabled. It creates `.local/opensky`, never patches a pre-existing tree, and refuses to overwrite it. Move that directory aside to reinstall. For the upstream tests, run `(cd .local/opensky && npm run check)` on an isolated test machine; upstream uses ephemeral loopback test ports.

### Configuration and first request

Supply secrets from your environment or secret manager. Don't type keys into command lines, task text or source files. Environment variables are not loaded from a file. Use HTTPS outside trusted, isolated networks.

| Variable | Purpose |
| --- | --- |
| `OPENSKY_CUSTOM_BASE_URL`, `OPENSKY_CUSTOM_API_KEY` | Agent gateway root, normally ending in `/v1`, and its key if required. |
| `MIRIX_URL`, `MIRIX_API_KEY` | MIRIX API root and client key. No credentials or query parameters in URLs. |
| `MIRIX_LLM_BASE_URL`, `MIRIX_LLM_MODEL`, `MIRIX_LLM_API_KEY` | Writer's OpenAI-compatible endpoint, model and key. These are sent to the MIRIX server, not to the agent gateway. Initialize with the correct client: `update_agents: false` does not reconfigure existing agents. |
| `MIRIX_USER` | Required. Use 1–128 ASCII letters, digits, `_` or `-` (e.g. `opensky-alex`). No prefix is required. Use a separate ID for each agent and person, and reuse it across sessions. A namespace is **not** access control. |
| `OPENSKY_MIRIX` | Set exactly `1` to enable. Otherwise no MIRIX reads or writes. |
| `MIRIX_ROUTER` | `cue` (default), `always` or `never`. `never` disables recall, **not** recording. |
| `MIRIX_DIR` | Optional private state root, default `~/.opensky-mirix`. Use one CLI process per server/user and separate directories for different clients. |

For example, with the gateway, writer and MIRIX credentials already exported, generate an ID **once** and retain it. Substitute your gateway's model ID if different.

```bash
export MIRIX_USER="opensky-$(node -p 'crypto.randomUUID()')"
export OPENSKY_MIRIX=1
node .local/opensky/bin/opensky-cli.js --provider custom --model gpt-6.1-terra \
  'Remember that the project codename is Blue Heron.'
node .local/opensky/bin/opensky-cli.js --provider custom --model gpt-6.1-terra \
  'Do you remember the project codename?'
```

Omit the request to read one typed request per line. Approvals still require the controlling terminal. To turn the integration off, exit the CLI, `unset OPENSKY_MIRIX` and restart it.

## How it works

- The CLI handles local commands first. Only model tasks that produce a screen frame participate. English and Chinese cues such as “yesterday” or “as usual” enable one recall per task. The client asks for the best passages for the request and includes profile, events and other retrieved details. If the server lacks the ranked search, it searches the whole request and up to six distinct terms with BM25 and merges repeated hits first. The `observe` hook places a bounded untrusted record next to the current image. It does not replace the user request or modify native history.
- With MIRIX enabled, the first planner frame starts a screen capture every two seconds, including while waiting for the model or an approval. The client stops polling at task end and tries one fresh screenshot immediately, before reporting the result. It combines these images with the planner frames, removes byte-identical duplicates and selects up to six in order, spread across the distinct frames. A brief change can still be missed. Cancellation stops capture and discards the task. There is no sampling between tasks, during local commands or in screenless conversations.
- At task end, including errors but not cancellation, the client queues the typed request, batch outcomes, answer and selected screenshots. `/memory/add_sync` must acknowledge processing before the local item is removed. Writes retry after 5 seconds, doubling up to 5 minutes while running, and resume on the next enabled launch. One-shot exit can wait for an in-flight write. Failed attempts can leave a pending file.
- Under `MIRIX_DIR`, a hash of server URL and user selects the directory. Inspect `events.jsonl` for `queued`, `write`, `write_failed` and `recall` records, IDs, frame counts, hit counts and milliseconds. A `write` with `status: processed` is an acknowledgement, not a guarantee that the writer read every detail. Pending `.json` files contain plaintext records **and screenshots**. Keep them private. Allow the queue to drain before changing credentials. Deleting local state cannot erase server data.

## Limitations and privacy

**MIRIX and its writer can receive more screen content than the planner sees**, including notifications, other windows and approval prompts visible between model turns or at completion. X11 captures all displays. Only the planner frames go directly to the agent gateway, along with the request and any recalled text. Do not run on confidential desktops.

Recall is fallible and may surface stale or malicious text. Verify important values and trust the current screen over old records. No manual recall tool, offline recall cache, exactly-once guarantee or simultaneous-writer locking is provided. A failed read does not stop the agent. Check events for failed searches or an empty recall. Normal approval, app allowlist, focus and target-change checks can prevent a task from completing. The unattended evaluation fixture and application aliases are not shipped.

The two-day evaluation used disposable XFCE desktops, a simulated calendar and a test user that always approved. None of that is enabled by this patch. A target-change pause can end the CLI request even after approval. Check the current screen before asking again: some actions may already have run, and a new request can create another memory record.

## Credits and licenses

[Opensky](https://github.com/saadkamal/opensky) is MIT licensed; see [LICENSE.opensky](LICENSE.opensky). The JS client and tests adapt the Apache-2.0 [Memory for Skydive](https://github.com/HUST-AI-HYZ/memory-for-skydive) integration for [openskydive](https://github.com/wr-web/openskydive). Tested against the [MIRIX](https://github.com/Mirix-AI/MIRIX) HTTP contract at `df4dacd`. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Independent project, not an official upstream release.
