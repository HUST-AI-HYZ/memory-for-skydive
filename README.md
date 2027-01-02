[![It saw everything. Watch the film (90 s)](assets/film-cover.jpg)](https://hust-ai-hyz.github.io/blog/memory-at-work/)

# Memory for Skydive

[简体中文](README.zh-CN.md) · [Website](https://hust-ai-hyz.github.io/mematwork/) · [Technical report](https://hust-ai-hyz.github.io/pdf/memory-at-work.pdf) · [Blog: Memory at Work](https://hust-ai-hyz.github.io/blog/memory-at-work/) · [Blog: Memory for Skydive](https://hust-ai-hyz.github.io/blog/memory-for-skydive/) · [Data and videos](https://huggingface.co/datasets/ai-hyz/mematwork)

Agents such as Skydive can operate a computer live. To pick up tomorrow where you left off, they need to remember what was on the screen today. This repository gives them a memory, and measures how good such memories are.

| Part | What it does | Start here |
|---|---|---|
| [`mirix/`](mirix/README.md) **Memory for your agent** | Connects [MIRIX](https://github.com/Mirix-AI/MIRIX) to five open desktop agents, or runs beside the native app and watches the screen. Ask in a new session about things you saw or did before. | [Quick start](mirix/README.md#quick-start) · [Supported agents](mirix/README.md#supported-agents) |
| [`benchmark/`](benchmark/README.md) **Memory at Work** | Tests memory systems for agents that use a computer. Each one watches the same recorded mornings of work. Then it is asked questions, and another agent does the next day's work with what it kept. | [Run it](benchmark/README.md#run-it) · [Add a memory system](benchmark/QUESTIONS.md) · [Make a scene](benchmark/SCENES.md) |

## News

- **2 January 2027** · The code and data of two more tests are here: [searching while working](benchmark/JOBS.md#search-while-working) and [asking while the memory writes](benchmark/QUESTIONS.md#ask-while-the-memory-writes).
- **1 January 2027** · The [technical report](https://hust-ai-hyz.github.io/pdf/memory-at-work.pdf) and the [website](https://hust-ai-hyz.github.io/mematwork/) of Memory at Work are out.
- **30 December 2026** · **Memory at Work** is out: code, [data and videos](https://huggingface.co/datasets/ai-hyz/mematwork) and [first results](https://hust-ai-hyz.github.io/blog/memory-at-work/) for five memory systems.
- **28 December 2026** · The integration also searches by meaning when an embedding model is set.
- **25 December 2026** · All memories are searched together and returned in one ranked list.
- **21 December 2026** · Long memories show the part that matches, the memory panel is protected, credentials stay out of recall, and `forget.sh` deletes everything stored for a user.
- **19 December 2026** · First release: MIRIX as a memory for openskydive, Freefall, opensky, Open Skydive and DeskDive.

## Memory at Work: does memory help an agent do the work?

We set up five workplaces, a museum, a school, a support desk, an animal clinic and a bookkeeper's desk, and recorded the screen while an agent worked there for a morning: 13.5 hours and 8,701 screenshots. Every memory system sees the same pictures and decides for itself what to keep. Then come 542 questions. On the next day, another agent operates a computer desktop and does 92 short and 29 long tasks with what the memory kept. What counts is what the agent leaves behind: files, mails and web records.

![One task from the recording to the result](assets/example.svg)

*On Friday a colleague takes over the support phone and asks what to tell six customers. The answers were on Thursday's screen, and some had changed: one fault was fixed, broken again, fixed, and is still open. Seven details must be right.*

| | MemOS | Hindsight | MIRIX 2.0 | EverOS | Mem0 | Text search, no memory system |
|---|---:|---:|---:|---:|---:|---:|
| Questions right (542) | **71.6%** | 68.7% | 66.5% | 58.5% | 39.5% | 66.2% |
| Short tasks finished (92) | 63.0% | **66.7%** | 60.9% | 53.6% | 32.6% | 58.7% |
| Long tasks finished, searching while working (29) | 23.0% | **32.2%** | 25.3% | 27.6% | 2.3% | |
| Long tasks finished, one search before the work (29) | 11.5% | **12.6%** | 11.5% | 8.0% | 1.1% | 6.9% |
| Single decisions in long tasks, one search (195) | 47.9% | 45.4% | **52.5%** | 43.4% | 14.2% | 40.9% |

Means of three memories written by each system; the last column was run once. MIRIX 2.0 runs with [unified search](https://github.com/Mirix-AI/MIRIX/pull/163), see the [build](benchmark/systems/mirix/README.md). A long task is finished only if every decision in it is right. With the right notes, the agent finishes 94.3% of the long tasks. The tasks were chosen because they need a memory. With one search, the first three systems are too close to rank. [How we test and what the scores cover](benchmark/README.md#what-the-scores-cover).

What we learned so far:

- **Often the information is there, but it does not come back.** In 64% of the 561 wrong decisions we went through, what the agent needed was already stored, and the search returned none or only part of it.
- **Memory is what holds the agent back.** With the right notes it finishes 94% of the long tasks. With the best memory system it finishes 32%, even when it can search the memory as often as it likes.
- **Memories fall behind the screen.** Five minutes after something was on the screen, the best system answers 25% of the questions about it. Plain search in the text on the screenshots answers 67%.
- **Searching the text on the screenshots is a strong baseline.** On the 542 questions it does better than two of the five systems and comes close to the other three.

Check the tables yourself. This needs no model, key or Docker:

```bash
git clone https://github.com/HUST-AI-HYZ/memory-for-skydive.git
cd memory-for-skydive/benchmark
python3.11 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q tests/test_example.py     # a small recording, a search and stand-in answers
```

Then [recount our results](benchmark/DATA.md) from the data set, or [add your own memory system](benchmark/QUESTIONS.md).

## Give your agent a memory

https://github.com/user-attachments/assets/12c7c7a1-c611-42b8-910d-6da666298e49

```bash
git clone --recursive https://github.com/HUST-AI-HYZ/memory-for-skydive.git
cd memory-for-skydive/mirix
umask 077
cp .env.example .env
```

Set `MODEL_BASE_URL`, `MODEL` and `MODEL_API_KEY` in `.env` for an OpenAI-compatible vision model, then:

```bash
./mirix-server/setup.sh
./run.sh freefall "Remember that my project code is maple-42."
./run.sh freefall "What is my project code?"
```

We asked four open agents the next day about things they had seen, 20 times each. With this memory 79 of 80 answers were right, without it 6 of 80. [How we tested](https://hust-ai-hyz.github.io/blog/memory-for-skydive/).

Do you have an agent of your own? Give your coding agent this line, or follow the [guide](mirix/docs/integrate-your-agent.md):

```text
Read https://github.com/HUST-AI-HYZ/memory-for-skydive/blob/main/mirix/AGENTS.md and add Memory for Skydive to this project.
```

<details>
<summary>Updating a checkout from before 29 December 2026</summary>

The integration has moved to `mirix/`. Your settings and the local MIRIX server stay in `.env` and `.local`, which Git does not move. Stop the agents, pull, and move both:

```bash
git pull && git submodule sync && git submodule update --init
mv .env .local mirix/
```

The old `upstream/` folder can be deleted. Then start as before from `mirix/`. The agents are installed again at their next start.
</details>

## Citation

```bibtex
@misc{mematwork2026,
  title  = {Memory at Work: Benchmarking Memory Systems for Computer-Use Agents},
  author = {Hu, Yuanzhe and Wang, Yu},
  year   = {2026},
  url    = {https://hust-ai-hyz.github.io/blog/memory-at-work/}
}
```

## License

[Apache License 2.0](LICENSE), see also [NOTICE](NOTICE). The memory systems and agents keep their own licenses. Skydive is an OpenAI product name. This project is independent of OpenAI, MIRIX and the other upstream projects. We contribute to MIRIX.
