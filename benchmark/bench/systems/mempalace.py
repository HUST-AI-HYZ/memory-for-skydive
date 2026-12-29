"""MemPalace in its published image: systems/mempalace/compose.yml and serve.py. Notes and settings: systems/IMAGES.md."""
from __future__ import annotations

import asyncio, os, subprocess

import httpx

from .base import Sidecar, TextSystem


class MemPalace(Sidecar):                                            # the same calls, but the program is in a container
    unit = "batch"                                                   # its benchmarks keep a whole session as one text
    embeddings = "own"                                               # all-MiniLM-L6-v2, which comes with it
    title = "MemPalace"
    version = "3.12.0 (12 November 2026), the latest release"
    faults = ()
    name_in = "not told: it has no model that would read it"
    time_is = "of filing, which is the time of the first screenshot of the batch"
    way = "mine"                                                     # a text file per batch and "mempalace mine", as its README begins
    variants = {"note": ("The same as MemPalace, but each batch is filed with the tool mempalace_add_drawer instead of being mined from a text file.", {"way": "note", "title": "MemPalace, filed with the note tool"})}
    versions = TextSystem.versions

    def run(self, *args: str) -> None:
        self.compose(*args, SYS_PORT=str(self.port("http")), SYS_USER=f"{os.getuid()}:{os.getgid()}", SYS_PALACE_WAY=self.way, SYS_PALACE_MODEL="minilm" if self.embeddings == "own" else "openai-compat")

    async def start(self) -> None:
        (self.store / ".cache/chroma/onnx_models/all-MiniLM-L6-v2").mkdir(parents=True, exist_ok=True)      # the model is mounted here; Docker would make the folder as root
        await asyncio.to_thread(self.run, "down", "-v", "--remove-orphans"); await asyncio.to_thread(self.run, "up", "-d")
        self.http = httpx.AsyncClient(base_url=f"http://127.0.0.1:{self.port('http')}", timeout=self.seconds, trust_env=False)
        for _ in range(240):
            try:
                (await self.http.get("/all")).raise_for_status(); return
            except httpx.HTTPError:
                await asyncio.sleep(0.5)
        raise RuntimeError(f"{self.name} does not answer")

    async def search(self, question: str) -> list[dict]:
        said = await self.call("POST", "/search", question=question); self.search_note = {"query": said["query"]} if said["query"] != question else {}; return said["results"]

    async def stop(self) -> None:
        if getattr(self, "http", None):
            await self.http.aclose()
        log = subprocess.run(["docker", "logs", self.project + "-api"], capture_output=True, text=True)
        (self.folder / "server.log").write_text(log.stdout + log.stderr); await asyncio.to_thread(self.run, "down", "-v", "--remove-orphans")
