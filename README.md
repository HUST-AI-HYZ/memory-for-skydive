https://github.com/user-attachments/assets/12c7c7a1-c611-42b8-910d-6da666298e49

# Memory for Skydive

[Simplified Chinese](README.zh-CN.md)

Long-term memory for desktop agents, in two parts that work on their own.

| Folder | What it does | Start here |
|---|---|---|
| [`mirix/`](mirix/README.md) | Connects [MIRIX](https://github.com/Mirix-AI/MIRIX) to Skydive-style desktop agents, so that you can ask about things you saw or did in earlier sessions. | [Quick start](mirix/README.md#quick-start) · [Supported agents](mirix/README.md#supported-agents) · [Add it to your own agent](mirix/README.md#add-memory-to-your-own-agent) |
| [`benchmark/`](benchmark/README.md) | Tests memory systems for desktop agents. Each one watches the same recorded mornings of screen work. Then it is asked questions, and another agent does the next day's work with what it kept. | [Run it](benchmark/README.md#run-it) · [Add a memory system](benchmark/QUESTIONS.md) · [Make a scene](benchmark/SCENES.md) |

Skydive is an OpenAI product name. This project is independent of OpenAI, MIRIX and the other upstream projects. We contribute to MIRIX.

## Try the integration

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

## Try the benchmark

No model, key or Docker is needed for this check. It makes a small recording, searches it and answers with a stand-in.

```bash
cd memory-for-skydive/benchmark
python3.11 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q tests/test_example.py
```

The benchmark needs only this repository without its submodules. [Results in short](https://hust-ai-hyz.github.io/blog/memory-at-work/). The recordings, the memories and the videos are [on Hugging Face](https://huggingface.co/datasets/ai-hyz/mematwork). The technical report is coming soon.

## Updating an older checkout

Since 29 December 2026 the integration is in `mirix/`. Your settings and the local MIRIX server stay in `.env` and `.local`, which Git does not move. Stop the agents, pull, and move both:

```bash
git pull && git submodule sync && git submodule update --init
mv .env .local mirix/
```

The old `upstream/` folder can be deleted. Then start as before from `mirix/`. The agents are installed again at their next start.

## License

[Apache License 2.0](LICENSE), see also [NOTICE](NOTICE). The memory systems and agents keep their own licenses.
