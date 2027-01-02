"""The way from the agent's container to the memory, and the patch of the agent. Needs no Docker."""
import asyncio
from pathlib import Path
import shutil
import subprocess

import pytest

from bench.paths import ROOT
from loop.agent import door

MIRIX = ROOT.parent / 'mirix/upstream/opensky'


def test_only_the_memory_route_goes_to_the_memory():
    head = b' HTTP/1.1\r\nHost: localhost\r\n\r\n'
    assert door.target_for(b'POST /v1/memory/search' + head, 1, 2) == 2
    assert door.target_for(b'POST /v1/memory/search' + head, 1, 0) == 1
    assert door.target_for(b'POST /v1/responses' + head, 1, 2) == 1


def test_door_keeps_the_body_that_came_with_the_header(tmp_path):
    async def talk():
        async def answer(reader, writer):
            head = await reader.readuntil(b'\r\n\r\n')
            size = int(next(line for line in head.split(b'\r\n') if line.lower().startswith(b'content-length')).split(b':')[1])
            writer.write(await reader.readexactly(size))
            await writer.drain()
            writer.close()
        server = await asyncio.start_server(answer, '127.0.0.1', 0)
        port = server.sockets[0].getsockname()[1]
        spot = tmp_path / 'p.sock'
        task = asyncio.create_task(door.main(spot, 1, port))
        while not spot.exists():
            await asyncio.sleep(.01)
        reader, writer = await asyncio.open_unix_connection(str(spot))
        writer.write(b'POST /v1/memory/search HTTP/1.1\r\nContent-Length: 5\r\n\r\nhello')
        await writer.drain()
        said = await asyncio.wait_for(reader.read(), 10)
        task.cancel()
        server.close()
        return said
    here = Path.cwd()
    try:
        assert asyncio.run(talk()) == b'hello'
    finally:
        import os
        os.chdir(here)


@pytest.mark.skipif(not (MIRIX / '.git').exists() or not shutil.which('git'), reason='needs the opensky submodule')
def test_patch_fits_the_pinned_agent(tmp_path):
    commit = '74d5ffc89b2e226566711c428eb3aff845706757'
    if subprocess.run(['git', '-C', MIRIX, 'cat-file', '-e', commit], capture_output=True).returncode:
        pytest.skip('commit not fetched, see JOBS.md')
    data = subprocess.run(['git', '-C', MIRIX, 'archive', commit, 'app'], check=True, capture_output=True).stdout
    subprocess.run(['tar', '-xf', '-', '-C', tmp_path], input=data, check=True)
    patch = ROOT / 'loop/agent/opensky-memory-search.patch'
    subprocess.run(['git', '-C', tmp_path, 'apply', '-p0', '--no-index', '--whitespace=nowarn', patch], check=True)
    assert 'name: "memory_search"' in (tmp_path / 'app/codex.js').read_text()
