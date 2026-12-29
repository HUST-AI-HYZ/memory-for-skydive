# Make a scene

A world is the initial desktop **and** the events that will arrive. A take is one
agent's run in it. A new recording is a new experiment, even at the same seed.
Use the published takes and frozen question files to compare scores. The dates on
screen are Thursday January 14 and Friday January 15, 2027, in simulated UTC.

| Scene | Morning package | Seed | Recorded take | Friday package | Short world |
|---|---|---:|---|---|---|
| Museum | `long` | 2916747047 | `long-take-01` | `day2m` | `day2-museum-b`, `day2-museum-c` |
| Teacher | `school` | 932596038 | `school-take-01` | `day2` | `day2-school-d`, `day2-school-e` |
| Support desk | `support` | 1973658497 | `support-take-01` | `day2_support` | `day2-support-take01` |
| Animal clinic | `clinic` | 1866217107 | `clinic-take-02` | `day2_clinic` | `day2-clinic-take02` |
| Bookkeeper | `books` | 26842122 | `books-take-01` | `day2_books` | `day2-books-take01` |

## Inspect without recording

Run in `benchmark/` with Python 3.11. Use new output folders: several builders replace
their output. Do not point them at the dataset. The following needs no Docker or key.

```sh
export PYTHONHASHSEED=0
morning=runs/worlds/support-1973658497
python -m loop.support.build --seed 1973658497 --lists-only --out "$morning"
python -m loop.questions.support.fill "$morning" --unseen --out runs/draft.json --sheet runs/draft.txt
```

Inspect `values.json`, `jobs.json`, `arrivals.json` and `facts.json`. Start with
`loop/support/draw.py` and `threads.py`: the seed picks names, numbers, exceptions
and changes. `documents`, `mails`, `pages`, `pictures` and `render` put those choices
on the desk. `jobs` defines the morning list. `facts` ties the answer key to places,
times and screen checks. Keep that material away from the agent and adapters.

In `loop/questions/support/`, `forms.py` gives candidate questions, answers and
rules. `part2.py` puts two cases on one matter. `run.py` derives questions about
what actually happened. `fill.py` takes eligible forms in order. Without a take,
there are no time questions. The draft is **not** a scored exam.

## Record and freeze

Build the images and configure the endpoint as in [JOBS.md](JOBS.md). Check the
clock, local sites, mail and end-state extraction with a stand-in before paying.
Use `instructions.txt` for the museum and `instructions-<morning package>.txt`
elsewhere. The morning budget was 200 minutes; allow $22, or $28 for clinic and
books. Use the real take name you chose, not a published directory.

```sh
python -m loop.support.build --seed 1973658497 --out "$morning"
python -m loop.record.take dry-morning --world "$morning" --stand-in desk --done-after 2 --minutes 4 --instructions instructions-support.txt
python -m loop.record.take new-support --world "$morning" --minutes 200 --limit 22 --instructions instructions-support.txt
export BENCH_STREAM=${BENCH_RUNS:-runs}/new-support
export BENCH_SCENARIO=$BENCH_STREAM/questions
python -m loop.record.check "$BENCH_STREAM"
python -m loop.support.check "$BENCH_STREAM" --world "$morning"
python -m bench.realtime
python -m bench.evidence_long text
python -m loop.questions.support.fill "$morning" "$BENCH_STREAM" --out "$BENCH_SCENARIO/questions_v2.json"
python -m bench.evidence_long "$BENCH_STREAM/world"
```

`bench.realtime` runs the integration's watcher over recorded frames, sampling every
two seconds. A change in one of 16 × 9 tiles above 3/255 qualifies. Flush at six
frames or 45 seconds. There is no gap between batches or daily batch limit. OCR
checks the evidence, not the memory input. Museum filling can take `--gate` with
the development question file to exclude overlapping answers. Without it that
exclusion cannot be reproduced from scratch.

Inspect `by_eye/list.json` in the take. For ambiguous frames supply `by_eye/answers.json`
as described in `bench/evidence.py` and rerun `bench.evidence_long`. A fact needs
evidence on a **kept** frame while true. An unanswerable item must not be answered
on any frame. Independently solve from the recording, including all time questions.
Write `fill_check.json` in the take (`by`, `checked`, `void`, `corrected`; see
`bench/fill_check.py`). Fix or void faulty items for everyone **before** any run.

```sh
python -m bench.fill_check "${BENCH_RUNS:-runs}/new-support-exam"
python -m bench.freeze --check
sha256sum "$BENCH_SCENARIO"/*.json "$BENCH_SCENARIO/task.txt" "$BENCH_STREAM"/batches/* > "$BENCH_STREAM/PREPARED.sha256"
```

## Build the next day

Use the complete initial world and take with file times preserved. The Friday
builder takes the desk the agent left, advances mail and pages, and adds the new
forms. Each long set is built **from the short world**, not from another long set.

```sh
desk=runs/worlds/day2-support-take01
python -m loop.day2_support.build --world "$morning" --take "$BENCH_STREAM" --out "$desk"
python -m loop.day2_support.evidence --world "$desk" --take "$BENCH_STREAM"
python -m loop.day2_support.long_build "$desk" runs/worlds/day2-support-long
python -m loop.day2_support.long2_build "$desk" runs/worlds/day2-support-long2
```

For teacher use `loop.day2.build --wave d` and `--wave e` with separate outputs.
For museum run `loop.day2m.build` then `loop.day2m.harder_build --from <b> --out <c> --take <take>`.
For both, use the harder world as source for `long_build`. There is no `long2` there.
Some jobs bind to exact draws or actual actions. A different seed needs new jobs.

## Extend it

Copy a small set of related forms from support into a new morning package and a
matching question package. Replace the draw, desk content, fictional addresses,
`desk.env`, task authorization, arrivals, checks and evidence together. Set `package`
and `with` in `world.json` so the server can import the right pages and dependencies.
Keep the existing question schema and scorer. Test the keys and plausible wrong
answers. `tests/test_scenes.py` checks the unrecorded catalogs.

Create a matching Friday package. Give each job an ID, request, guide and explicit
requirements. For long jobs add point IDs and acyclic dependencies. Implement a
checker using `loop/world/readers.py` on files, mail and site state. Test good,
wrong, incomplete and extra actions. Register the package in `friday.PACKAGES`, its
note time or take summary, and the new scene in `score_jobs.py`. Do not change
the frozen five-scene denominators in `tables.py`.

Run three control passes with no memory and the guide. Check visibility and remove
unseen matters. For new short pairs, require both halves correct with notes all three
times and never both correct without memory. Keep only halves solved without memory
at most once. Run fresh counted passes. For long jobs keep a mean decision share of
at least 80% with notes and at most 20% without. Publish exclusions with reasons.

For short pairs run the two controls over all candidates in each pass. After
review, produce the selection file without reading any memory row:

```sh
python select_jobs.py "$desk" none1,notes1 none2,notes2 none3,notes3 --review ruled.json > kept.json
```

Use the actual batch names. Supply `--unseen unseen.json` for pairs missing from
the recording (pair ID → reason). The clinic excludes `n4`, `n6`, `n7`, `n9`.
For the harder teacher and museum waves only, use `--hard`. Their usual halves
were named in advance (`tables.USUAL`), not inferred from the controls. Reject a
pair if either other half succeeds without memory more than once. Compare this
output with the frozen `kept.json`; do not replace it when recounting.
