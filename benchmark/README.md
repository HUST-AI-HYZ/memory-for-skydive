# Memory at Work: a memory benchmark for agents that use a computer

[Technical report](https://hust-ai-hyz.github.io/pdf/memory-at-work.pdf) · [Website](https://hust-ai-hyz.github.io/mematwork/) · [Results in short](https://hust-ai-hyz.github.io/blog/memory-at-work/) · [Data and videos](https://huggingface.co/datasets/ai-hyz/mematwork)

An agent spends a morning at a fictional desk. We record what it sees. Every
memory system gets the same screenshots in the same order. Can it answer questions
later? Can another agent use what it saved to do the next day's work?

We contribute to MIRIX. The benchmark runs MIRIX 2.0 with [unified search](https://github.com/Mirix-AI/MIRIX/pull/163),
built from [these patches](systems/mirix/README.md). They were chosen on a separate recording, `gate-01`, not on the five scored scenes. The
other systems run as their makers ship them, with [these settings](systems/IMAGES.md).
These are not all defaults. We changed the MemOS score threshold for the shared
embedding model and repaired how the Omni-SimpleMem adapter indexes and finds
pictures. Mem0 is the open version, not the hosted service.

## Run it

Use Python 3.11. Run commands here, not at the repository root. Recordings, stores,
answers, rulings and traces are a separate [dataset](https://huggingface.co/datasets/ai-hyz/mematwork). Unpack its
`tables.tar.gz` here first; this gives the folder `data/`.

```sh
python tables.py questions data
python tables.py short data
python tables.py long data
python tables.py at-work data         # searching while working
python tables.py while-writing data   # asking while the memory writes
```

- [Recount the tables](DATA.md) from the unpacked data. No Docker, model, key or package install.
- [Add one adapter](QUESTIONS.md) to write a memory and search it for both tests.
- [Run Friday jobs](JOBS.md) on fresh desktops. Check mail, files and site changes.
- Let the agent [search while it works](JOBS.md#search-while-working).
- Play a recording in real time and [ask while the memory writes](QUESTIONS.md#ask-while-the-memory-writes).
- `bench/systems/ocr_search.py` is the reference without a memory system: it searches the OCR text of the screenshots.
- [Make a scene](SCENES.md), record a take, check evidence and write new jobs.

Without the dataset, run `python -m pytest -q tests/test_example.py` on Linux.
It generates a small take, searches it, answers with a stand-in and prepares jobs.
It needs Git, pytest, Pillow, aiohttp, httpx, numpy and 10 GB free disk space for
the runner's reserve. It makes no model calls outside the machine.

Do not upload a run directory. It can contain credentials, screen text and private
paths. Review exports, including images and database contents, before sharing them.

## Results

Means of three writings. Tasks were selected because they need a memory, see [what the scores cover](#what-the-scores-cover).

| | MemOS | Hindsight | MIRIX 2.0 | EverOS | Mem0 | Search in the screen text, one run |
|---|---:|---:|---:|---:|---:|---:|
| Questions (542) | 71.6% | 68.7% | 66.5% | 58.5% | 39.5% | 66.2% |
| Short tasks (92) | 63.0% | 66.7% | 60.9% | 53.6% | 32.6% | 58.7% |
| Long tasks finished, one search (29) | 11.5% | 12.6% | 11.5% | 8.0% | 1.1% | 6.9% |
| Long tasks finished, searching while working (29) | 23.0% | 32.2% | 25.3% | 27.6% | 2.3% | |
| Decisions in long tasks, one search (195) | 47.9% | 45.4% | 52.5% | 43.4% | 14.2% | 40.9% |
| Decisions in long tasks, searching while working (195) | 59.6% | 63.2% | 59.9% | 60.9% | 20.5% | |

A long task is finished only if every decision in it is right. With one search, the first three systems are too close to rank.

## Questions

The five desks are a museum, a teacher's desk, a support desk, an animal clinic and
a bookkeeper's desk. We ask 542 questions in natural language. The five systems in
the main comparison each write three independent memories per scene. MemPalace,
Omni-SimpleMem and picture search run once per scene, as does the no-memory control.
Right notes are a Friday control only.

Each answer gets at most 4,000 tokens of recalled material. We apply the frozen
rules and get a second opinion. A blind reader resolves disagreements. A check
sample does not change the score. Some questions share a fact. We also count pairs:
the case and its opposite must both be right. Spare questions count individually,
not as pairs. Thread counts are a grouping, not proof of independence.

## Friday

One search uses the entire job request. The agent gets its result before the
request. In the main tables it has no further access to the memory. In a second
round of the 29 long jobs it keeps the same first result and can also search the
memory with a function while it works. Programs check the desktop, not the
agent's account of its work. Blind readers settle open points and disagreements.
For long jobs, a decision also needs its prerequisites. We average the fraction
right within each job, giving every job and pass equal weight.

## What the scores cover

- We selected work that needed memory. The results do not estimate how often memory helps in ordinary use. For the regular teacher and museum jobs we reused one search result over three passes. After the runs we kept jobs solved without memory at most once (8 and 9 jobs).
- For the harder teacher and museum sets (13 and 15), support (21), clinic (12) and books (14), separate controls selected the jobs. Pass *n* used writing *n*. After the museum control we accepted either reading of the delivery date in N2. The clinic checks also allow equivalent wording seen in controls.
- Long jobs required at least 80% with notes and at most 20% without memory over three passes. We dropped books L5: the request allowed two calendars but the judge saw only one. For long jobs without memory only the program judged the outcome.
- We corrected questions in the three newer scenes after a blind solver checked the frames, before running the systems. We discarded clinic take 01 because the instructions did not authorize replies to owners. We used take 02.
- We restarted 14 writings after embedding timeouts. Failed searches were retried on the same store. We reran 42 of 4,377 desktop runs after a local name lookup failure, regardless of outcome. Hardware and scheduling varied, so do not compare the times of these runs. We timed writes and searches separately, see [settings](systems/IMAGES.md#search-times).
- These are synthetic English scenes, one morning each, recorded by an agent rather than a person. The writer, answerer, desktop agent and graders use one model family. The blind readings are model judgments, not human verification.
