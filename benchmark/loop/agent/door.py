"""The only way out of the agent's container: a unix socket in a folder that it shares with this program, which passes everything
on to the billing proxy on 127.0.0.1.   usage: python -m loop.agent.door <socket> <port>"""
import asyncio, os, sys
from pathlib import Path


async def main(spot: Path, port: int):
    async def passage(reader, writer):
        try:
            up_reader, up_writer = await asyncio.open_connection("127.0.0.1", port)
        except OSError:                                    # the proxy is away: the agent sees a closed connection and tries again
            writer.close(); return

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
    asyncio.run(main(Path(sys.argv[1]).resolve(), int(sys.argv[2])))
