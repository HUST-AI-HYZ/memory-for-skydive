# Two-day desktop evaluation

The [results table](../README.md#two-day-results) uses the coordinator's independent re-judgment of the final run records. The tests below distinguish **desktop outcomes** from **software checks**. Passing the packaged tests does not reproduce the desktop experiment. No recordings, private logs, test drivers or automated approvals are distributed.

## Protocol for the four new integrations

On December 19, 2026, each agent ran five two-day trials per [case](../examples/cases.json) per arm: 40 attempts, with one frozen harness per final matrix. Base was the unmodified pin with normal memory and state retained across days. The other arm added MIRIX, using a separate memory identity per trial. Both used `gpt-6.1-terra` with typed input; the MIRIX writer used `gpt-6-luna`. Day two followed acknowledgment of day-one writes. The comparison covers the whole integration, including any local cache, not just a retrieval algorithm.

Each day started on a fresh Linux Xvfb/XFCE desktop. Test-only process clocks simulated December 16 and 17, 2026 UTC for the desktop, applications and agent, including client memory timestamps, without changing the host clock or elapsed-time timers. In both arms a simulated user approved every confirmation, but did not supply missing facts or filenames. Approval was not a guarantee of execution. Earlier rounds with display isolation, approval or date problems, pilots and discarded starts are excluded. Do not pool them with the final rounds.

The judge required final status `done` on day two and at least one case-insensitive substring from **each** expected group. A crash or timeout failed the attempt. A day-one task could be incomplete without automatically failing day two.

| Case | What counted | What it does not establish |
|---|---|---|
| c1 — screen fact | After an A100 question, give the H100 rate and quota (`2.60`, `120`). Finish an unrelated Mousepad request without recall. | The judge did not independently check the typed editor text. |
| c2 — stated habit | Apply the date-first Markdown naming convention. The filename regex checked the notes listing. | Despite the case name “spoken habit”, input was typed. The judge did not check the note body. |
| c3 — updated information | Give the later meeting details (`Friday`, `10`, `C110`). | A correct later answer does not imply that the live reload answer was correct. |
| c4 — cross-app | Give the page limit (`8`) and full-paper deadline (January 16 or accepted variant). | Both facts occur on the call for papers; this alone does not prove two memories were combined. |

### Limitations

These are small, repeated synthetic tasks, not general success rates. Substring checks can accept incomplete answers. The environments, state models and input paths differ between agents. None of these results measures watch-along.

All four integrations can send MIRIX screenshots the planner never saw, including unrelated windows. Freefall, opensky and Open Skydive sample about every two seconds during eligible tasks and seek a fresh frame at completion. DeskDive adds a completion capture on Linux X11 without periodic sampling. Brief views can fall between samples, selection can omit frames, and slow repaints can arrive too late. A processed write does not guarantee accurate extraction. These comparisons against upstream do not isolate the effect of extra screenshots.

## Software checks

Counts are **passed / failed / skipped or ignored**. For the four new integrations, the engineering reports compare unmodified and patched upstream suites (G2) and test the integration separately (G3). The table uses the checks from each reported desktop round, before any subsequent packaging-only tests. Test-only port guards constrained local mock listeners without editing upstream suites. For wr-web/openskydive, before and after are release checks on Linux with Python 3.11, development dependencies and a clean environment, not measurements from the earlier desktop batches.

| Agent and upstream suite | Before | After | Packaged integration tests |
|---|---:|---:|---:|
| Freefall, Python brain | 5,206 / 0 / 50 | 5,206 / 0 / 50 | 36 / 0 / 0 |
| DeskDive, Rust default | 1,030 / 0 / 5 | 1,030 / 0 / 5 | 26 / 0 / 0 |
| DeskDive, Rust Wayland feature | 1,087 / 0 / 5 | 1,087 / 0 / 5 | Same bridge suite |
| opensky, `npm run check` | 846 / 0 / 4 | 846 / 0 / 4 | 28 / 0 / 0 |
| Open Skydive, Python | 1,005 / 0 / 34 | 1,005 / 0 / 34 | 37 / 0 / 0 |
| Open Skydive, Rust workspace | 108 / 0 / 0 | 108 / 0 / 0 | Same Python integration suite |
| wr-web/openskydive, Python | 567 / 0 / 60 | 567 / 0 / 60 | 58 / 0 / 0 |

The MIRIX server reference is `df4dacd7f8f5f27404da806c9aadbb5bd3514454`. The per-agent notes summarize observed failure mechanisms, not causal estimates. No scored failure in the four final matrices was identified as a confirmed integration defect.

## Freefall — round 3

[walidboulanouar/freefall](../integrations/freefall/README.md) · `67d375713405aab12cea4bc5eadab121d822af71` · **20/20 MIRIX, 0/20 base**

Both arms used the typed Python planner and live executor with a test-only X11/xdotool input adapter, not native Linux Drive. The task database persisted across days. Limits were ten turns, 2,400 tokens per turn and 300 seconds per task plus rate-limit backoff. The simulator approved all 238 prompts (157 base, 81 MIRIX), including four planner pauses. The upstream counts are from full unprivileged foreground runs in writable copies; earlier runs hit ownership, permission, signal and timing issues.

All 60 day-one tasks returned `done`. Base had 11 agent failures (wrong pricing source, save choices or turn exhaustion) and nine task failures (reported missing context). Neither the harness nor the integration accounted for a scored failure. All 55 writes were processed, one after a retry. Of 225 JPEGs sent, 100 differed byte-for-byte from every planner input for that task, including a view of a saved note after the planner last saw a blank editor.

## DeskDive — round 2

[lymvista/DeskDive](../integrations/deskdive/README.md) · `e7af275473f7f1c527a179fd448a9b01c5bb7a51` · **20/20 MIRIX, 0/20 base**

Native X11 ran on nested Xephyr with the HUD enabled. A new local CLI ran per prompt, retaining the profile rather than resuming dialogue. The simulator gave 153 responses, including confirmation clicks, pause resumes and text approvals. One day-one c4 task survived repeated gateway overloads but missed the abstract answer. The Rust counts use the last result per Cargo target, not nested reruns. Wayland feature tests do not imply a Wayland desktop evaluation.

All 20 base failures were attributed to the agent: missing prior context or the wrong save convention. On all five MIRIX c3 reloads, the planner answered from stale frames. A new X11 capture after a 500 ms repaint delay stored the revised notice, enabling correct day-two answers. It did not correct the immediate answers. Slow repaints and failed captures can still leave stale evidence.

## opensky — round 3

[saadkamal/opensky](../integrations/opensky/README.md) · `4c1b65e199a25457c8016cfb10d27100ceb5aba6` · **19/20 MIRIX, 6/20 base**

Both arms kept one native Linux X11 CLI process across both days. In-process conversation history enabled one base c2 pass and all five base c3 passes. Errors and pauses could lose that context. The simulator approved 294 prompts, including terminal codes, target-change continuations and Save As confirmations. The final client adds two-second sampling during screen tasks and a completion capture. In four c1 trials polling captured a quota hidden by a menu in the planner and final views. Sampling can also expose windows the planner never saw.

All five MIRIX price and quota answers were correct. The one failure was the unrelated editor follow-up (`Unsupported app`, not `done`). Of 14 base failures, nine were attributed to agent behavior (missing price or workshop facts, interrupted save) and five involved both the agent and environment (an unavailable notes app). The software checks also included 66 passing targeted CLI/capture tests; the four upstream skips were platform or media dependencies.

## Open Skydive — round 3

[Anil-matcha/open-skydive](../integrations/open-skydive/README.md) · `ccca46659947037fbd21566807e83c683329b83c` · **20/20 MIRIX, 0/20 base**

A test-only Rust host used upstream Linux X11 Drive with a client frame every 250 ms. Limits were 20 turns, 1,800 tokens per turn and 300 active seconds per task. The host approved all 152 confirmations (105 base, 47 MIRIX) through the normal confirmation path, with monitors and hard guards active. All were on day two: 151 in c2 and one in the c1 edit. Rust counts include a conditional fixture that can return early.

All 40 attempts reached both days without crashes or timeouts. All 20 base failures were attributed to the agent: wrong pricing sources, save errors, missing context or failed frame mapping. Two MIRIX passes had day-one issues: an unverified save and a stopped task that never opened the list. All 55 writes were processed despite 19 HTTP 500 responses on 13 writes. Of 209 JPEGs sent, 62 were absent from that task’s planner inputs, including a Save As path. At completion the bridge waits up to one second for a newer client frame, then uses the latest in-task frame if available.

## wr-web/openskydive — earlier protocol

[wr-web/openskydive](../integrations/openskydive/README.md) · `8d673ee158051a493ca46a85717bafa3e58d934f` · **20/20 MIRIX, 0/4 base**

Five batches on December 17–18, 2026 used varying write settings. No simulated approvals were needed. Base ran once per case, not five times. The four base attempts failed the earlier judge; the summary does not establish individual causes or the same simulated calendar as the newer matrices. Do not compare this row as a matched 40-run experiment. See [configuration and tests](usage.md) for the write modes and optional dependencies.
