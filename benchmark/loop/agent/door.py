"""The only way out of the agent's container.

Normal requests go to the billing proxy. When configured, the one benchmark
memory route goes to a host-side live-search server instead; the container still
has no network interface. Usage: ``python -m loop.agent.door <socket> <port>
[--memory-port PORT]``.
"""
import argparse
import asyncio, os, sys
from pathlib import Path


async def read_request(reader, limit: int = 65536) -> bytes:
    """Read through the HTTP headers without dropping body bytes already received."""
    request = bytearray()
    while b"\r\n\r\n" not in request and len(request) < limit:
        chunk = await reader.read(4096)
        if not chunk:
            break
        request.extend(chunk)
    return bytes(request)


def target_for(request: bytes, proxy_port: int, memory_port: int) -> int:
    first = request.split(b"\r\n", 1)[0].split(b" ", 2)
    path = first[1].decode("ascii", "replace") if len(first) > 1 else ""
    return memory_port if memory_port and path.split("?", 1)[0] == "/v1/memory/search" else proxy_port


async def main(spot: Path, port: int, memory_port: int = 0):
    async def passage(reader, writer):
        try:
            request = await read_request(reader)
            target = target_for(request, port, memory_port)
            up_reader, up_writer = await asyncio.open_connection("127.0.0.1", target)
        except OSError:                                    # the proxy is away: the agent sees a closed connection and tries again
            writer.close(); return
        up_writer.write(request); await up_writer.drain()

        async def pipe(a, b):
            try:
                while data := await a.read(65536):
                    b.write(data); await b.drain()
            except (ConnectionError, OSError):
                pass
            finally:
                b.close()
        await asyncio.gather(pipe(reader, up_writer), pipe(up_reader, writer))
    os.chdir(spot.parent); spot.unlink(missing_ok=True); server = await asyncio.start_unix_server(passage, spot.name); os.chmod(spot.name, 0o666)      # the path of a socket may have 107 letters at most
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("socket")
    parser.add_argument("port", type=int)
    parser.add_argument("--memory-port", type=int, default=0)
    args = parser.parse_args()
    asyncio.run(main(Path(args.socket).resolve(), args.port, args.memory_port))
