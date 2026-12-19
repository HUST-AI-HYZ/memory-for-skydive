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

Freefall and Open Skydive send only frames their planners used. If content changes or another window covers it after the planner looks, MIRIX may miss the change or the obscured content. DeskDive and opensky also send screenshots taken after each task, and opensky takes additional screenshots during the task. Even these samples can miss brief changes, and processed writes do not guarantee accurate extraction.

## Software checks

Counts are **passed / failed / skipped or ignored**. The four new integrations use the engineering reports for the shipped code: Freefall and Open Skydive kept their original code and checks; DeskDive and opensky reran checks after capture changes. Test-only port guards constrained local mock listeners without editing upstream suites. For wr-web/openskydive, before and after are release checks on Linux with Python 3.11, development dependencies and a clean environment, not measurements from the earlier desktop batches.

| Agent and upstream suite | Before | After | Packaged integration tests |
|---|---:|---:|---:|
| Freefall, Python brain | 5,205 / 1 / 50 | 5,205 / 1 / 50 | 32 / 0 / 0 |
| DeskDive, Rust default | 1,030 / 0 / 5 | 1,030 / 0 / 5 | 26 / 0 / 0 |
| DeskDive, Rust Wayland feature | 1,087 / 0 / 5 | 1,087 / 0 / 5 | Same bridge suite |
| opensky, `npm run check` | 846 / 0 / 4 | 846 / 0 / 4 | 28 / 0 / 0 |
| Open Skydive, Python | 1,005 / 0 / 34 | 1,005 / 0 / 34 | 32 / 0 / 0 |
| Open Skydive, Rust workspace | 108 / 0 / 0 | 108 / 0 / 0 | Same Python integration suite |
| wr-web/openskydive, Python | 567 / 0 / 60 | 567 / 0 / 60 | 58 / 0 / 0 |

The MIRIX server reference is `df4dacd7f8f5f27404da806c9aadbb5bd3514454`. The per-agent notes summarize observed failure mechanisms, not causal estimates. No scored failure in the four final matrices was identified as a confirmed integration defect.

## Freefall — round 2

[walidboulanouar/freefall](../integrations/freefall/README.md) · `67d375713405aab12cea4bc5eadab121d822af71` · **20/20 MIRIX, 0/20 base**

The Python executor used a test-only X11/xdotool backend; the stock Linux headless Rust client refuses Drive. The task store persisted, but its summary drops completed work. The simulated user approved 265 prompts, including planner pauses. The one upstream failure in each tree was a permission test: the privileged runner could write to a mode-0500 directory. All nine tests in that file passed as an unprivileged user in both trees; the table retains the original counts.

Base had 11 agent failures (wrong source, save choices or turn exhaustion) and nine task failures (missing prior facts). One MIRIX c4 trial ran out of turns after opening the list on day one but passed day two. Writes sometimes needed retries. Cue-based recall has no model-requested fallback.

## DeskDive — round 2

[lymvista/DeskDive](../integrations/deskdive/README.md) · `e7af275473f7f1c527a179fd448a9b01c5bb7a51` · **20/20 MIRIX, 0/20 base**

Native X11 ran on nested Xephyr with the HUD enabled. A new local CLI ran per prompt, retaining the profile rather than resuming dialogue. The simulator gave 153 responses, including confirmation clicks, pause resumes and text approvals. One day-one c4 task survived repeated gateway overloads but missed the abstract answer. The Rust counts use the last result per Cargo target, not nested reruns. Wayland feature tests do not imply a Wayland desktop evaluation.

All 20 base failures were attributed to the agent: missing prior context or the wrong save convention. On all five MIRIX c3 reloads, the planner answered from stale frames. A new X11 capture after a 500 ms repaint delay stored the revised notice, enabling correct day-two answers. It did not correct the immediate answers. Slow repaints and failed captures can still leave stale evidence.

## opensky — round 3

[saadkamal/opensky](../integrations/opensky/README.md) · `4c1b65e199a25457c8016cfb10d27100ceb5aba6` · **19/20 MIRIX, 6/20 base**

Both arms kept one native Linux X11 CLI process across both days. In-process conversation history enabled one base c2 pass and all five base c3 passes. Errors and pauses could lose that context. The simulator approved 294 prompts, including terminal codes, target-change continuations and Save As confirmations. The final client adds two-second sampling during screen tasks and a completion capture. In four c1 trials polling captured a quota hidden by a menu in the planner and final views. Sampling can also expose windows the planner never saw.

All five MIRIX price and quota answers were correct. The one failure was the unrelated editor follow-up (`Unsupported app`, not `done`). Of 14 base failures, nine were attributed to agent behavior (missing price or workshop facts, interrupted save) and five involved both the agent and environment (an unavailable notes app). The software checks also included 66 passing targeted CLI/capture tests; the four upstream skips were platform or media dependencies.

## Open Skydive — round 2

[Anil-matcha/open-skydive](../integrations/open-skydive/README.md) · `ccca46659947037fbd21566807e83c683329b83c` · **18/20 MIRIX, 0/20 base**

The stock headless client refuses Drive. A test-only Rust host used the upstream Linux X11 library, an allowlisted launcher and explicit consent. It approved 147 confirmations, all on day two of c2. Input monitoring and hard guards remained active. The brain restarted daily with the same data directory, but the default task store is in memory. Rust checks include a conditional Xvfb fixture that can return early.

The 20 base failures involved wrong pricing sources, save choices, missing context or execution errors. In MIRIX c2, the agent saved the correct file but stopped after a stale target and modifier-key error. In c4, a day-one session ended without a final result for the second task; no second write was queued. It counted as a crash, with no replacement. The trigger is unknown, not an established MIRIX request failure.

## wr-web/openskydive — earlier protocol

[wr-web/openskydive](../integrations/openskydive/README.md) · `8d673ee158051a493ca46a85717bafa3e58d934f` · **20/20 MIRIX, 0/4 base**

Five batches on December 17–18, 2026 used varying write settings. No simulated approvals were needed. Base ran once per case, not five times. The four base attempts failed the earlier judge; the summary does not establish individual causes or the same simulated calendar as the newer matrices. Do not compare this row as a matched 40-run experiment. See [configuration and tests](usage.md) for the write modes and optional dependencies.
