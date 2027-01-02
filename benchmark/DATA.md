# Offline data contract

Run from `benchmark/` with Python 3.11. No installs, keys or services are needed.
Unpack the separate dataset at `data/` or replace that path in each command.

```sh
python tables.py questions data
python tables.py short data
python tables.py long data
python tables.py at-work data
python tables.py while-writing data
```

If you only have the aggregate, run `python tables.py summary data/friday-1228.txt`.
It adds the four short groups by pass and reads the reported long means. That checks
the arithmetic in the README, not the judgments. The three commands above start
from individual answers and jobs instead.

The two manifests below go at the dataset root. Use relative paths within the
export, not links to other machines. Only the files named here are needed for
the counts. For a rerun, also include the [prepared takes](QUESTIONS.md) and
full initial desktops, including `desk/`. Keep private backups, credentials,
logs and service URLs out of the export. Share reviewed memory records rather
than database volumes. Do not change answer text: rulings depend on it.

## Questions

`exams.json` maps scene → row → list of relative condition directories, in writing order.
Example fragment: `{"support":{"none":["exams/support/no_memory"]}}`.
Scenes: `museum teacher support clinic books`. Rows: `hindsight memos mirix everos mem0`
(three entries each), `mempalace omni pictures none` (one each). Keep the actual condition
names, including prefixes from grouped judging. For each entry the files are:

```text
exams/support/questions_v2.json
exams/support/void.json
exams/support/rulings.jsonl
exams/support/no_memory/r1/answers.jsonl
```

For one condition run `python tables.py exam data/exams/support --condition no_memory`.
Use `--rules-only` for a provisional result without rulings. Each answer line has `id`,
`wording` and `answer`. Only natural wording counts. Remove void IDs, not spares.
Reapply the named frozen scorer. Override with a final ruling keyed by the leading 16
hex digits of SHA-256 of ID, newline and stripped answer. Ignore `second_look`.
The model's second opinion flags cases for blind review; it does not override a rule.
Keep opinions and disagreement files for audit. Pair wins need both halves in part 2;
exclude spares even when marked only in `threads`. Recall is memory-dependent part 1.
Matters group questions by thread, counting unthreaded questions individually.
Totals pool questions, then average writings. Per-scene counts allow other weightings.

## Friday

Keep `runs/day2-<batch>/results.tsv` (`row job run` columns), `runs/<run>/judged.json`
and `runs/worlds/<world>/jobs.json`. Paths in a trace column are neither needed nor read.
Use final reruns only. Rows marked `disturbed` in `counts as` are skipped. With
`minutes` and `dollars`, the tables also show mean usage over the runs in each
wave, before job selection, including books L5 if present. These are list prices.
Include `reading/<wave>/ruled.json` (run → verdict, `{}` if none).
`short.json` maps each wave to three lists of batch suffixes. For example:

```json
{
  "teacher": [["t1"], ["t2"], ["t3"]],
  "museum": [["m1"], ["m2"], ["m3"]],
  "support": [["se1","se1h","se1o","se1i","se1v","se1z"], ["se2","se2h","se2o","se2i","se2v","se2z"], ["se3","se3h","se3o","se3i","se3v","se3z"]]
}
```

Add the other four waves before counting. Use the same pattern as support for
clinic and books, changing `se` to `ce` or `be`.
List split batches together within a pass, including separate MemOS batches.

- `teacher`, `museum`: include all candidates. Keep jobs right without memory at most once in three passes (8 and 9). This filter was applied after the runs.
- `teacher-hard`, `museum-hard`: `mem-wave2/<wave>/kept.json` names retained pairs in `kept`. Use `day2-school-e`, `day2-museum-c`. Exclude predeclared usual halves (13 and 15 remain).
- `support`, `clinic`, `books`: use `need` job IDs from the same file layout (21, 12, 14). E.g. support pass 1 is `["se1","se1h","se1o","se1i","se1v","se1z"]`.

Long jobs use `day2-<scene>-long` and, for support, clinic and books, `-long2`.
Retain batch suffixes: scene initial + `g` or `k` + pass + `h/o/i/v/z` for the five systems
in the order above. Controls use `x1`–`x3`, except `l2`–`l4` for the latter three scenes' L1–L3.
`reading/long/read-<scene>-1228.json` maps run → point → `[right or wrong, reason]`.
`reading/long/rules.json` maps `scene job point` (lowercase job) to `program` or `reading`
for disagreements. No-memory runs use only the program. Check notes ≥80% and none ≤20%.
Books L5 was excluded: the agent could use a different calendar. Average fractions per job,
not all decisions pooled. “Alone” ignores dependencies. “Whole” requires every point.

## Searching while working

`python tables.py at-work data` recounts the 29 long jobs with the function `memory_search` against the same
jobs with one search. Batches are `runs/live-<set>-<scene>-<long or long2>-<system>-<live or same>`:

- `told`, `told-w2`, `told-w3`: the agent is told that it can search. Writings 1, 2 and 3, 435 runs in all. These give the table.
- `live-told-…-same`: the same jobs on the same day without the function, 34 runs, because the provider had updated its models since the first round.
- no set name (museum and teacher): the function without a word about it, 60 runs.

`reading/at-work/searches.jsonl` has one line for each search. `read-live-*` and `read-live3-*` are the blind
readings, in the form of `reading/long`. Files with `-r2-` are a second reading, used only to settle
disagreements. `settled.json` holds those decisions, keyed by the first 6 hex digits of SHA-256 of the run
name and the point ID. `SETTLED.md` says how they were made. `reading/long/rules.json` has two more rules than
in the release of 30 December 2026. They do not change the earlier tables.

In these runs, the text that `memory_search` returned began with the HTTP header of the request instead of
the sentence about untrusted records. The records themselves were complete. The code here returns the sentence.

## Asking while the memory writes

`python tables.py while-writing data` counts `while-writing/<scene>/`: `plan.json` (questions and minutes),
`<system>.jsonl` (one line for each question and moment: when it was asked, how much was written, the answer),
`<system>.writing.jsonl` (when each batch arrived and was written) and `opinions.jsonl` (the verdicts).
`screen_text` is the search in the text of the screenshots. That text was recognized beforehand.
