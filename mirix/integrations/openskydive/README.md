# MIRIX for wr-web/openskydive

[简体中文](README.zh-CN.md)

From the repo root, after [Quick start](../../README.md#quick-start) server setup:

```bash
./run.sh openskydive
```

First use runs setup automatically and loads the root `.env`. Open `http://127.0.0.1:29998` to enter a task. Pass console options such as `--no-open` after the agent name.

This [patch](ltm-mirix.patch) adds cue-based recall, a planner `recall` action, queued task and screenshot writes, note forwarding and extra destructive-action checks to [openskydive](https://github.com/wr-web/openskydive) at `8d673ee`. It is **not** for [Anil-matcha/open-skydive](../open-skydive/README.md), which uses the same Python package name. Keep the environments separate.

## Manual setup

Follow the [shared setup](../../README.md#quick-start-shared-setup) first. Use Python 3.11, Bash and Git; for desktop control use X11 with `xdotool` and `scrot` on Linux, or `cliclick` and Screen Recording and Accessibility permissions on macOS. Only Linux was tested.

From the repository root:

```bash
./setup.sh
.venv/bin/python -m pytest -q integrations/openskydive/tests
(cd .local/openskydive && ../../.venv/bin/python -m pytest)
./run.sh
```

The root commands delegate to the scripts here. Setup clones `upstream/openskydive` (or GitHub if unavailable) into the root `.local/openskydive`, patches the copy and installs it in the root `.venv`. You can also run `./setup.sh` and `./run.sh` from this directory.

Open `http://127.0.0.1:29998` on a supervised, disposable desktop. Start with strict policy. The console is unauthenticated and controls real input; stop a task there or exit with Ctrl-C. Screenshots and task data can reach MIRIX and the configured models. Protect local queues and logs, and check important facts against the original source. See [configuration, state and tests](../../docs/usage.md), [examples](../../examples/README.md) and [attribution](../../../NOTICE).
