# Settings for the screenshot rows

The authors contribute to MIRIX. We chose our patches on `gate-01`, a different recording.
The other packages are the releases their makers ship, not necessarily their defaults.
We selected the settings below. Omni-SimpleMem also needed an adapter repair.
These are comparisons of these configurations, not of every way to use each product.

Use Linux, Python 3.11, GCC, Docker with Compose v2, and the runner's `requirements.txt`.
Run the relevant `systems/<package>/install.sh` from `benchmark/`. These scripts fetch
dependencies and models. Inspect them before running. For the five systems also run
`bash embed/server.sh start cpu` and later `bash embed/server.sh stop`.
The common model is Qwen3-Embedding-0.6B, 1,024 dimensions. Each system gets up to
eight CPUs. Agents see English screenshots, titles and the recording clock, not OCR.
`gpt-6-luna` writes, `gpt-6.1-terra` answers, `gpt-6.1-sol` gives a second opinion.
These are the recorded model IDs. They may not be available on another endpoint.

| Adapter | Package and inputs | Retrieval and changes |
|---|---|---|
| `hindsight_pictures` | `hindsight` 1.4.1; retain one item per batch, interleaved titles and images | Recall with 10,000 tokens before the common cap. No reflect pass. |
| `memos` | MemOS 2.0.36; one `/product/add` per picture. The local relay resolves picture URLs. Neo4j Community and Qdrant. | `top_k=120`, cosine reranker, `relativity=0` instead of 0.45 because the embedding changed. No Redis queue. |
| `mirix` | MIRIX 2.0 with our patches. One synchronous add per batch. | Core text and one ranked list. See [our patches](mirix/README.md). |
| `everos_pictures` | `everos` 1.8.0, install with Python 3.12; one message per screenshot, one session per day | `top_k=40`, no extra reflection. |
| `mem0_pictures` | Open-source `mem0` 2.2.1, not the hosted service. Vision on, detail auto, one add per image. Reasoning model switch, name in custom instructions, telemetry off. | 200 results instead of 20, threshold 0.1, no reranker. |
| `mempalace_pictures` | MemPalace 3.12.0; media source with EmbeddingGemma 2 on CPU. Time in file date, title in name. | Retrieve pictures. Build `docker build -t bench1224-mempalace-pictures:1 systems/mempalace_pictures`. Populate `systems/mempalace_pictures/.cache/hf` with the model before starting the offline container. |
| `omni_simplemem_repaired` | `omni_simplemem` 0.3.0; one image, default similarity filter, its own caption, MiniLM-L6-v2 (384) and OpenVision | Ordinary text queries missed image records. Use the maker's caption-only insertion and remove the visual-only query filter in this all-image store. See `omni_simplemem/serve.py`. |
| `frame_search` | Qwen3-VL-Embedding-2B, raw recorded frames | Nearest pictures. GPU for museum and teacher; CPU with eight threads elsewhere. Do not compare times. |

For picture search, install `frame_search`, then `bash embed/pictures/install.sh`.
In `embed/pictures` run `HF_HOME=$PWD/.cache/hf HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES='' OMP_NUM_THREADS=8 .venv/bin/python serve.py`.
`BENCH_PICTURES` defaults to `http://127.0.0.1:18421`; `PICTURES_LISTEN` sets the server address.
For text embeddings match `EMBED_PORT` to `BENCH_EMBED` (default `http://127.0.0.1:18420/v1`).
Only bind services on a trusted local network. Do not restore stores from untrusted sources.

The code for each row is in `bench/systems/` and `systems/`. Names and settings are
also recorded in each run. Report corrections with the adapter name, release and setting.

## Search times

Search times depend on the machine and on this setup as much as on the memory system.
Everything ran on processors, without a graphics card. MemOS, MIRIX, EverOS and Mem0 turn
the query into a vector with one local server, which was set up for many writers at once
and gives each text only two threads (`OMP_NUM_THREADS=2`). Hindsight uses the embedding
model and the reranker it ships with.

On our machine, two threads need a median of 0.73 seconds for a job request of 37 to 77
tokens, and eight threads 0.23 seconds. The vectors are the same, so this does not
change what is found. We measured this in a separate process while other work was running.
With more threads per query, a graphics card or a hosted embedding service, expect shorter
searches than we report. To give a query more threads, start the server with
`OMP_NUM_THREADS=8 bash embed/server.sh start cpu`.
