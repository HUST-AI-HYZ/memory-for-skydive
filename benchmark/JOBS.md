# Friday jobs

Work in `benchmark/`. Use a disposable Linux host, local Docker, Python and the
environment from [QUESTIONS.md](QUESTIONS.md). Do not mount a real desktop or mail
account. The fictional sites and mail live inside a fresh networkless desktop per job.
The recorder and agent share its display. Only the agent's local socket reaches the
metered proxy. The endpoint must support streaming Responses, including tools and images,
for the desktop agent, and Chat Completions for the questions and their judging.

## Prepare without Docker

Use the same writing as the questions. `--jobs` on **evaluate.py** takes a whole
`jobs.json`; supply one per world, including each long set. Round `1-questions` is
followed by `2-jobs`, `3-jobs`, etc., in argument order. The query is the entire
request, once, as of Friday 08:30 UTC. No guide, scoring rule or answer goes to search.
The agent receives the returned text before its request. Only the untrusted-records
header changes from the question prompt. The limit is still 4,000 tokens.

```sh
world=data/runs/worlds/day2-support-take01
long=data/runs/worlds/day2-support-long
python friday.py prepare support "$world" mine support-short --search runs/support1 --jobs sn2a
python friday.py prepare support "$long" mine support-long --kind long --round 3-jobs --search runs/support1 --jobs L1
python friday.py prepare support "$world" notes support-notes --jobs sn2a
python friday.py prepare support "$world" none support-none --jobs sn2a
```

Check `runs/<batch>-jobs/jobs.tsv` and the exact input texts. `none` sends no
records. `notes` uses the guide and the morning's end time; add `--take <take>`
for clinic and books. Picture-only rows did not run on Friday. A batch is one
row, writing and desk. Use a distinct name for each. For the published subset:

- `python tables.py short data --ids support` prints the retained IDs. Pass those to `friday.py --jobs ...`. Without `--jobs` it runs **all** candidates. Use each of the seven wave names in [DATA.md](DATA.md); `teacher-hard` means `teacher --kind hard`, likewise museum.
- Use `--kind long` for L1–L6 in teacher and museum, L1–L3 elsewhere. Use `--kind long2` on the corresponding separate desk for L4–L6 elsewhere. Omit books L5 (`--jobs L4 L6`). The agent has 25 minutes, even if the catalog says less. It can continue up to five times after claiming completion, stopping on no change.
- Repeat with three independent writings. In the original regular teacher and museum waves the passes reused one search result per row and job. The harder and later waves use writing *n* for pass *n*.

## Run on a desktop

The folder `mirix/upstream/opensky` must have commit `74d5ffc89b2e226566711c428eb3aff845706757` available. `git archive` reads that object without changing the checkout. Set `OPENSKY_REPO` to an absolute path to another clone if needed.

```sh
git submodule update --init -- ../mirix/upstream/opensky
git -C ../mirix/upstream/opensky fetch origin 74d5ffc89b2e226566711c428eb3aff845706757
bash loop/world/desktop/image.sh
bash loop/record/image.sh
bash loop/agent/image.sh
docker tag loop1223-opensky:dev loop1223-opensky:day2c
python friday.py run support "$world" none dry --jobs sn2a --stand-in
python friday.py run support "$world" mine support-short --search runs/support1 --jobs sn2a
python -m loop.record.many show support-short
python score_jobs.py support "$world" support-short --program-only
```

The supplied Debian desktop build is a reconstruction. It is **not** the measured base
image. For exact playback set `LOOP_IMAGE` to the original finished image, or set
`LOOP_BASE` before building to use the original museum base. Check the display, fonts,
mail, clock, pages and file saves before paid use. Set `BENCH_OCR_IMAGE` separately
if needed. The agent runs opensky 0.9.11 through Codex 0.178.0 without its window.
It uses the screen, not a shell. Friday uses one thread across action errors and the
usual 20-look pause. The model is `gpt-6.1-sol`, low effort. The stand-in tests
plumbing only. A run needs the full initial `desk/`, not just the JSON copied into a trace.

`LOOP_UPSTREAM` overrides `BENCH_UPSTREAM` and `OPENAI_BASE_URL`. `LOOP_PORTS`
defaults to `18770-18831` for batches (end exclusive). `BENCH_RUNS` moves the output.
One desktop at a time by default. `--side` changes concurrency. `--limit` is US$1.50
per short job, $2.50 per long job. `--total` defaults to $12 per batch including
disturbed attempts. These are estimates from the price file, not a provider cap.
`touch runs/<batch>/stop` drains the queue. Remove it and repeat the same command to
resume. Check `results.tsv`, `log/judge.log` and `judged.json`; `python -m loop.record.many judge <batch>` fills missing judgments. Do not count interrupted attempts.

## Search while working

The agent can also search the memory while it works. Start the memory first. It is restored from a
backup of a finished writing and answers on a local port. Nothing is written to it.

```sh
MEMORY_SEARCH=1 AGENT_TAG=search bash loop/agent/image.sh     # the agent with the function memory_search
python evaluate.py serve "$take" mine served1 --from-kept runs/support1 --port 18900 &
python friday.py run support "$long" mine support-long-live --kind long --round 3-jobs --search runs/support1 --memory-port 18900
touch runs/served1/ask/stop                                   # when the jobs are done
```

`$take` is the recording, as in [QUESTIONS.md](QUESTIONS.md). Without `--from-kept`, `serve` writes a
fresh memory first. The agent gets the same first search as before, and one sentence after it says that
there are more records and that `memory_search` searches all of them. Each search returns at most 4,000
tokens. The container still has no network: `loop/agent/door.py` passes this one route to the memory.
Queries, times and returned texts are in `runs/served1/mine/r1/live.jsonl`. Searches that call a model
are paid, $1 at most by default. The port is open on 127.0.0.1 only and has no password.

## Review and count

The checkers read the **end state**, not what the agent said. A provisional score
is not a published verdict. Keep the row names and the key away from the reader.

- Teacher and museum mail: `python mail_review.py teacher ask "$school" 1 school-batch` uses a $1 limit. Run `python mail_review.py teacher compare "$school" school-batch`. Give another reader only `runs/reading/teacher/differ.jsonl`. Collect one `{"key":"…","ruling":"met"}` or `"not met"` per disagreement in `rulings.jsonl` there. `settle` in place of `compare` applies the required points for regular waves. Use the matching wave name and world. Blindly resolve remaining open cases separately, including harder jobs.
- `python review.py "$long" L1 runs/review-L1 runs/support-long-mine-l1` exports changed files, sent mail and submitted forms. Supply all matching runs together. Share only `read.md`, not `key.json`. For short jobs use this on undecided outcomes. Map each label back to its run and record final overrides in `ruled.json`; a job needs every `must`. Use `python score_jobs.py support "$world" support-short --review ruled.json`.
- For long jobs read **every** decision except the no-memory control. Map labels to run names in the reading file described in [DATA.md](DATA.md). Use one policy per disputed decision across rows. `python score_jobs.py support "$long" support-long --review readings.json --policy data/reading/long/rules.json` applies that policy, then dependencies. Missing decisions or disputed points without a rule stop the count. Pool jobs, not batch percentages.
