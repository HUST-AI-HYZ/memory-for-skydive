# Capture changes since round 2

The upstream pin and `--mirix` opt-in stay the same. Enabled tasks now sample the selected display approximately every two seconds and grab a fresh screen when the planner returns. These views join the planner inputs, so the memory server may receive sensitive content the planner never saw. The final view is retained when available. Identical JPEGs are sent only once; each task still sends at most six.

Python embedders: pass the running Freefall `Capturer` as the third argument to `await memory.run(brain, text, capturer)`. There is no change to the CLI invocation or required environment variables.

Diff summary against the previous integration, showing the source inside `freefall-mirix.patch` rather than counting the patch file itself. Excludes this summary.

```diff
 README.md                        |   5 +++--
 README.zh-CN.md                  |   5 +++--
 src/freefall/capture/capturer.py |   8 +++++++-
 src/freefall/cli.py              |   2 +-
 src/freefall/longterm.py         |  17 +++++++++--------
 src/freefall/mirix.py            |  52 ++++++++++++++++++++++----
 tests/test_bridge.py             | 112 +++++++++++++++++++++++++++--
 7 files changed, 173 insertions(+), 28 deletions(-)
```

`freefall-mirix.patch` is the complete patch for a clean pinned checkout, not an incremental patch to apply over an older integration.
