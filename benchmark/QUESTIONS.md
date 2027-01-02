# Run your own memory

From `benchmark/`, use Python 3.11 on Linux. Install the runner in a virtual environment:

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export BENCH_DOCKER_HOST=''  # local adapter only, no bridge listener
take=/path/to/dataset/recordings/support            # hf download ai-hyz/mematwork --repo-type dataset --local-dir /path/to/dataset
jobs=data/runs/worlds/day2-support-take01/jobs.json  # from worlds.tar.gz, unpacked here
python evaluate.py plan "$take" example trial --jobs "$jobs"
python evaluate.py search "$take" example trial --jobs "$jobs" --stub
python evaluate.py answer "$take" example trial --stub
python tables.py exam runs/trial-q --condition example --rules-only
```

`plan` needs only the standard library. `--stub` uses a local stand-in, counts
characters instead of tokens and reads two batches. It is not a score. The example
in this mode needs only `aiohttp`, `httpx` and `numpy` beyond the standard library.
Measured token counting needs `tiktoken` and `o200k_base.tiktoken`. Set `BENCH_O200K`
to a local copy or allow one checksum-verified download. The take must include `frames/`,
`ticks.jsonl`, `FRAMES.sha256`, `FILES.sha256`, `batches/{day_1.jsonl,summary.json}` and
`questions/{questions_v2.json,captured_v2.json,void.json,task.txt}`. Use prepared files, not
newly generated questions. Never send private screens to an unapproved service.

## One adapter for both tests

Copy `bench/systems/example.py` to `bench/systems/mine.py`. Rename the class and keep
one public adapter class per file. The filename is its command-line name. Implement:

- `take_in(group, batch)`: write one group in order. Each shot has a JPEG `path`, frame name, title and UTC `t`. Set `unit = "screenshot"` for one at a time. Use `start`, `drain` and `stop` for setup, pending writes and shutdown.
- `records()`: return the current text records for auditing. `search(question)` returns ranked dictionaries with `text` and optional ISO `time`. Do not change the store. The same method gets a whole job, without its ID, key or guide.
- The example keeps titles in memory. Leave `project` empty only for an in-process system. Use `self.store` for local files. See `base.py` and `mem0_pictures.py` for a separate service. Use `self.settings()` for `SYS_LLM_URL`, `SYS_LLM_KEY` and model; these route through the metered proxy. Direct API calls bypass its limits.

Set `OPENAI_API_KEY` in the environment. `OPENAI_BASE_URL` defaults to `https://api.openai.com/v1`.
`BENCH_UPSTREAM` and `BENCH_UPSTREAM_KEY` override these values. Set `BENCH_WRITER_MODEL`
and `BENCH_ANSWER_MODEL` if needed. Confirm the rates in `scenario/prices.json` before
spending; add an entry for each new model. Unknown models are refused. Keep the same
settings across steps. Other endpoints or models are different experiments.

```sh
python evaluate.py search "$take" mine support1 --jobs "$jobs" --jobs data/runs/worlds/day2-support-long/jobs.json
python evaluate.py answer "$take" mine support1
python evaluate.py opinion "$take" mine support1 --judge gpt-6.1-sol
python -m bench.by_hand list runs/support1-q
# Teacher only: python -m bench.teacher_review runs/support1-q
# Collect blind rulings as described below, then:
python -m bench.by_hand take runs/support1-q
python tables.py exam runs/support1-q --condition mine
```

Search writes one store, then asks the natural questions and each job list in turn.
The job rounds are `2-jobs`, `3-jobs`, etc. Use a new name for each writing. The original
Friday runs restored the matching Thursday snapshot. To repeat just the job searches from a trusted local backup:

```sh
python evaluate.py search "$take" mine restored --jobs-only --from-kept runs/support1 --jobs "$jobs"
python friday.py prepare support data/runs/worlds/day2-support-take01 mine restored-jobs --search runs/restored --round 1-jobs --jobs sn2a
```

Use the museum snapshot before any later writing. A local MIRIX restore needs the
original API key from that store in the backup's private `access.json`. New backups
save it there. Do not publish this file, `store/access`, raw volumes or dumps.
In-process adapters without a backup should search before stopping instead.
For the question control, start at `python evaluate.py answer "$take" no_memory baseline`
and use the same opinion and review steps with `baseline-q`.
`answer` reuses saved contexts; its output is `runs/support1-q/mine/r1/answers.jsonl`.
To pool blind review across runs use `python -m bench.together` (see its module help).

Give only `by_hand/list.md` to an independent reader. Write `by_hand/rulings.jsonl`, one
`{"key":"…","verdict":"correct","reason":"…","by":"reader"}` or `incorrect` per item.
Review the rest if requested. `take` separates audit samples from decisions that count.
The published review used model readers, not human sign-off. For diagnostics only, skip
opinion and review and use `--rules-only`.

## Ask while the memory writes

`clock` plays the recording in real time. Each batch goes to the memory at the minute at which it
ended, or as soon as the one before is written. Questions are asked meanwhile, 1, 5 and 30 minutes after
their evidence was on the screen, and again when everything is written.

```sh
plan=data/while-writing/support          # from tables.tar.gz: the questions and minutes that we used
mkdir -p runs/asked-support && cp "$plan"/{questions_v2,void,captured_v2}.json "$take/questions/task.txt" runs/asked-support/
python evaluate.py clock "$take" mine timed --plan "$plan/plan.json"
for at in 1 5 30 final; do
  python evaluate.py answer "$take" mine timed --at $at --questions runs/asked-support
  python evaluate.py opinion "$take" mine timed --at $at --questions runs/asked-support
done
```

This takes as long as the recording, and longer for a memory that falls behind. `--speed 4` plays it four
times as fast, which is a different experiment. We ran the support desk and the museum (88 and 103
questions) once. The answers are judged by the second opinion, without blind rulings. For your own
recording, write a plan in the same form: each question with its `evidence_minute` and its `moments`.

## Limits and settings

Writing/search defaults to $5 per system ($3 MemOS, $1.50 Omni, $1 MemPalace or picture
search). Restore defaults to $1. Answers and review each default to $4. Real writes
pause below 25 GB free disk space. The runner also supports a provider usage pause
via `BENCH_USAGE` (see `bench/run.py`).
`--limit` changes one stage. Set a provider-side cap too. The proxy estimates from usage;
it cannot meter outside calls. Near 95% it can pause; inspect `limits.json` and the logs.
The wrapper stops waiting after `--timeout` seconds (86,400 by default). Search retries
errors or partial results up to five times. Three clean empty returns count as empty.
The runner stops a system after ten consecutive failures. Use absolute `BENCH_RUNS` for
another output disk, `BENCH_PORTS` for the port range (28600-29600, upper end excluded).
For Docker systems unset `BENCH_DOCKER_HOST` or set it to the bridge address.
See [settings](systems/IMAGES.md) for the measured adapters and their install scripts.
