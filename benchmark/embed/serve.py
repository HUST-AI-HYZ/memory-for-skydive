"""Qwen/Qwen3-Embedding-0.6B behind an OpenAI-compatible /v1/embeddings, for all systems that let one choose.

The same text gives the same vector, whoever asks and whatever else is in the queue: a text is padded to one of a few
lengths, and every batch of a length has the same shape, filled up with empty rows. What is left are differences of about
1e-8 in single components, from the place of a text in its batch. Texts longer than the longest length are cut. No
instruction is put before questions; every text is embedded as it comes.

Each request becomes one line in the log: time, caller, number of texts, tokens, seconds. The caller is taken from the
token of the runner ("bench-<secret>-<condition>-r<rep>"), of which only a short hash of the secret is kept.

Settings (environment): EMBED_LISTEN (several with commas), EMBED_LOG, EMBED_DEVICE, EMBED_ROWS (at most so many texts in a batch) and
EMBED_SIDE_BY_SIDE (so many batches at the same time), both for a server without a card. Started by server.sh.

Without a card a text of 8,000 tokens takes a minute or more. EverOS sends such texts, waits 30 seconds and asks again, and so nobody else got through. EMBED_LONG=<tokens>:<workers>:<threads>, for example 1024:2:16, gives texts above this length workers of their own, so they
never stand in the way of the others; and each of these long texts is worked out once: who asks for the same again waits for the same result, or gets it at
once if it is ready (kept for an hour). The vectors are the same. Without EMBED_LONG all of this is off.
"""
from __future__ import annotations

import asyncio, base64, hashlib, json, os, re, struct, time
from collections import OrderedDict, defaultdict
from concurrent.futures import ThreadPoolExecutor

import torch
from aiohttp import web
from transformers import AutoModel, AutoTokenizer

MODEL, REVISION, DIM = "Qwen/Qwen3-Embedding-0.6B", "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3", 1024
SHAPES = {64: 64, 128: 32, 256: 32, 512: 16, 1024: 8, 2048: 4, 4096: 2, 8192: 1, 16384: 1}      # length -> texts per batch
E = os.environ.get
if E("EMBED_ROWS"):                                        # without a card the empty rows cost as much as full ones, so fewer of them
    SHAPES = {length: min(rows, int(E("EMBED_ROWS"))) for length, rows in SHAPES.items()}
LONG, LONG_WORKERS, LONG_THREADS = (int(x) for x in E("EMBED_LONG", "0:0:0").split(":")); KEPT_SECONDS, KEPT_TEXTS = 3600, 2000


class Embedder:
    def __init__(self, device: str):
        self.device = device; self.tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, padding_side="left")
        self.model = AutoModel.from_pretrained(MODEL, revision=REVISION, dtype=torch.float32).to(device).eval()
        self.end = self.tokenizer("")["input_ids"]; self.pad = self.tokenizer.pad_token_id      # taken once: the tokenizer must not be used by two threads, and run() is in another one
        self.waiting: dict[int, list] = defaultdict(list); self.wake = asyncio.Event(); self.long: asyncio.Queue = asyncio.Queue(); self.known: OrderedDict[tuple, tuple[float, asyncio.Future]] = OrderedDict()

    def ids(self, text: str) -> list[int]:
        """The tokenizer adds the end mark whose state is the embedding."""
        end = self.end; ids = self.tokenizer(text, truncation=True, max_length=max(SHAPES))["input_ids"]
        return ids if ids[-len(end):] == end else ids[: max(SHAPES) - len(end)] + end

    @torch.inference_mode()
    def run(self, length: int, rows: list[list[int]]) -> torch.Tensor:
        full = rows + [self.end] * (SHAPES[length] - len(rows)); pad = self.pad
        ids = torch.tensor([[pad] * (length - len(r)) + r for r in full], device=self.device); mask = torch.tensor([[0] * (length - len(r)) + [1] * len(r) for r in full], device=self.device)
        last = self.model(input_ids=ids, attention_mask=mask).last_hidden_state[: len(rows), -1]
        return torch.nn.functional.normalize(last.float(), dim=-1).cpu()

    async def embed(self, rows: list[list[int]]) -> list[torch.Tensor]:
        loop = asyncio.get_running_loop(); out = []
        for r in rows:
            if LONG_WORKERS and len(r) > LONG:
                out.append(self.once(r)); continue
            f = loop.create_future(); self.waiting[next(n for n in SHAPES if len(r) <= n)].append((r, f)); out.append(f)
        self.wake.set(); return await asyncio.gather(*out)

    def once(self, row: list[int]) -> asyncio.Future:
        """The result of a long text, worked out once however often it is asked for. shield(): a caller that goes away does not end it for the next one."""
        now = time.monotonic(); key = tuple(row)
        while self.known and (now - next(iter(self.known.values()))[0] > KEPT_SECONDS or len(self.known) > KEPT_TEXTS):
            self.known.popitem(last=False)
        if key not in self.known or self.known[key][1].done() and (self.known[key][1].cancelled() or self.known[key][1].exception()):
            f = asyncio.get_running_loop().create_future(); self.known[key] = (now, f); self.long.put_nowait((row, f))
        return asyncio.shield(self.known[key][1])

    async def long_worker(self) -> None:
        pool = ThreadPoolExecutor(1, initializer=lambda: torch.set_num_threads(LONG_THREADS)); loop = asyncio.get_running_loop()
        while True:
            row, f = await self.long.get(); length = next(n for n in SHAPES if len(row) <= n)
            try:
                f.set_result((await loop.run_in_executor(pool, self.run, length, [row]))[0])
            except Exception as e:  # noqa: BLE001
                f.set_exception(RuntimeError(f"{type(e).__name__}: {e}"[:200]))

    async def worker(self) -> None:
        while True:
            await self.wake.wait(); self.wake.clear()
            while any(self.waiting.values()):
                for length, size in SHAPES.items():
                    batch = self.waiting[length][:size]; del self.waiting[length][:size]
                    if batch:
                        try:
                            for (_, f), v in zip(batch, await asyncio.to_thread(self.run, length, [r for r, _ in batch])):
                                f.done() or f.set_result(v)
                        except Exception as e:  # noqa: BLE001 - the callers get the error, the server goes on
                            for _, f in batch:
                                f.done() or f.set_exception(RuntimeError(f"{type(e).__name__}: {e}"[:200]))


def caller(request: web.Request) -> dict:
    m = re.fullmatch(r"Bearer bench-([0-9a-f]+)-([a-z0-9_]+)-r(\d+)", request.headers.get("Authorization", ""))
    return {"run": hashlib.sha256(m[1].encode()).hexdigest()[:12], "condition": m[2], "rep": int(m[3])} if m else {"run": "", "condition": "unknown", "rep": 0}


async def main() -> None:
    torch.use_deterministic_algorithms(True); model = Embedder(E("EMBED_DEVICE", "cuda")); log = open(E("EMBED_LOG", "/dev/null"), "a", buffering=1)

    async def embeddings(request: web.Request) -> web.Response:
        body = await request.json(); given = body.get("input"); texts = [given] if isinstance(given, str) else given; dim = body.get("dimensions") or DIM; t0 = time.monotonic()
        refuse = lambda why: web.json_response({"error": {"message": why, "type": "invalid_request_error"}}, status=400)
        if not isinstance(texts, list) or not texts or not all(isinstance(t, str) for t in texts):
            return refuse("input must be a text or a list of texts; token numbers of another model cannot be used")
        if not 32 <= dim <= DIM:
            return refuse(f"dimensions must be between 32 and {DIM}")
        rows = [model.ids(t) for t in texts]; vectors = await model.embed(rows); tokens = sum(map(len, rows))
        if dim < DIM:
            vectors = [torch.nn.functional.normalize(v[:dim], dim=-1) for v in vectors]
        show = (lambda v: base64.b64encode(struct.pack(f"<{dim}f", *v.tolist())).decode()) if body.get("encoding_format") == "base64" else lambda v: v.tolist()
        log.write(json.dumps({"ts": round(time.time(), 3), **caller(request), "texts": len(texts), "tokens": tokens, "cut": sum(len(r) >= max(SHAPES) for r in rows), "seconds": round(time.monotonic() - t0, 4)}) + "\n")
        return web.json_response({"object": "list", "model": MODEL, "data": [{"object": "embedding", "index": i, "embedding": show(v)} for i, v in enumerate(vectors)], "usage": {"prompt_tokens": tokens, "total_tokens": tokens}})

    async def models(_: web.Request) -> web.Response:
        return web.json_response({"object": "list", "data": [{"id": MODEL, "object": "model"}]})

    app = web.Application(client_max_size=2**26); app.add_routes([web.post("/v1/embeddings", embeddings), web.get("/v1/models", models)])
    tasks = [asyncio.create_task(model.worker()) for _ in range(int(E("EMBED_SIDE_BY_SIDE", "1")))] + [asyncio.create_task(model.long_worker()) for _ in range(LONG_WORKERS)]; await model.embed([model.ids("ready")] * 2)
    runner = web.AppRunner(app, access_log=None); await runner.setup()
    for spot in E("EMBED_LISTEN", "127.0.0.1:18420").split(","):
        host, port = spot.rsplit(":", 1); await web.TCPSite(runner, host, int(port)).start()
    print("ready", MODEL, flush=True); await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
