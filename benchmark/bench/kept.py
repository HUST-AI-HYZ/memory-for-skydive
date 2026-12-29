"""Start a system from a kept copy of its store instead of from nothing: bench.run --hold --from-kept <run>:<condition>,<condition>. Then it can be asked and go on writing (bench/hold.py).

Three kinds of copies, all with a checksum that is compared first:
  folder    kept/store.tar.gz or backup/store.tar.gz: e.g. Mem0, MemOS or EverOS
  volumes   backup/<project>_<volume>.tar.gz, with private access.json for MIRIX
  dump      kept/store.dump: pg_dump of MIRIX (also needs private access.json) or Hindsight
Afterwards the records are listed and compared with those of the source (store.jsonl). If one is missing or another one is there, the row stops before anybody asks it anything."""
from __future__ import annotations

import asyncio, hashlib, json, re, secrets, shutil, subprocess
from collections import Counter
from pathlib import Path
from typing import Any

from . import hold
from .conditions import set_clock
from .systems.mirix import Mirix

HINDSIGHT = ('set -e; I=/home/hindsight/.pg0; J=$I/instances/hindsight/instance.json; g() { python -c "import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])" "$J" "$1"; }; export PGPASSWORD="$(g password)"; U="$(g username)"; D="$(g database)"; '
             'X=$(dirname $(find $I/installation -name pg_restore -type f | head -1)); unset LD_PRELOAD; cat > /tmp/store.dump; '
             '$X/psql -q -h 127.0.0.1 -U "$U" -d postgres -c "select pg_terminate_backend(pid) from pg_stat_activity where datname = \'$D\' and pid <> pg_backend_pid()" > /dev/null; '
             '$X/pg_restore -h 127.0.0.1 -U "$U" -d "$D" --clean --if-exists --no-owner --single-transaction /tmp/store.dump; rm /tmp/store.dump')


def checked(f: Path) -> Path:
    mark = f.with_name(f.name + ".sha256")
    if not f.is_file() or not mark.is_file():
        raise RuntimeError(f"{f} or its checksum is missing")
    if hashlib.sha256(f.read_bytes()).hexdigest() != mark.read_text().split()[0]:
        raise RuntimeError(f"{f} is not the file its checksum was made of")
    return f


def copy_in(source: Path) -> tuple[str, list[Path]]:
    """(kind, files). The newest backup, that is the one after the last writing, unless a copy was kept by hand."""
    if (source / "kept/store.dump").exists():
        return "dump", [checked(source / "kept/store.dump")]
    places = [source / "kept", *sorted((p for p in source.glob("backup*") if p.is_dir()), key=lambda p: p.stat().st_mtime, reverse=True)]
    for p in places:
        volumes = sorted(f for f in p.glob("*.tar.gz") if f.name not in ("store.tar.gz", "server.tar.gz"))
        if volumes:
            return "volumes", [checked(f) for f in volumes] + [checked(p / n) for n in ("store.tar.gz", "server.tar.gz") if (p / n).exists()]
        if (p / "store.tar.gz").exists():
            return "folder", [checked(p / "store.tar.gz")]
    raise RuntimeError(f"{source} has no copy of its store")


def sh(*command: str, **how: Any) -> str:
    r = subprocess.run(command, capture_output=True, **how)
    if r.returncode:
        raise RuntimeError(f"{' '.join(command[:4])}: {(r.stderr or b'')[-400:]!r}")
    return (r.stdout or b"").decode()


def unpack(f: Path, to: Path, name: str) -> None:
    """The runner's copies begin with the folder itself, the first ones that were made by hand with what lies in it."""
    top = {x.split("/")[0] for x in sh("tar", "tzf", str(f)).splitlines()}; where = to if top == {name} else to / name; shutil.rmtree(to / name, ignore_errors=True); where.mkdir(parents=True, exist_ok=True); sh("tar", "xzf", str(f), "-C", str(where))


def fill(volume: str, f: Path) -> None:
    with f.open("rb") as z:
        sh("docker", "run", "-i", "--rm", "--network", "none", "-v", f"{volume}:/v", "--entrypoint", "sh", hold.TAR, "-c", "rm -rf /v/* /v/.[!.]*; tar xzf - -C /v", stdin=z)


async def start(cond: Any, folder: Path, source: Path, at: str) -> dict:
    """The system runs on the copy, its clock at the end of what was written."""
    kind, files = await asyncio.to_thread(copy_in, source); by = {f.name: f for f in files}; mirix = isinstance(cond, Mirix); await cond.client.phase("write", "start")
    shutil.rmtree(cond.store, ignore_errors=True); cond.store.mkdir(parents=True); set_clock(cond.clock, at)
    if kind == "folder":
        await asyncio.to_thread(unpack, by["store.tar.gz"], folder, "store"); set_clock(cond.clock, at); await cond.start()
    elif mirix:
        access = json.loads((files[0].parent / "access.json").read_text())
        if not access.get("api_key"):
            raise ValueError("MIRIX restore needs the store owner's original API key in local access.json")
        cond.secret = access["secret"] if kind == "volumes" else secrets.token_hex(32)
        await asyncio.to_thread(cond.run, "down", "-v", "--remove-orphans")
        if kind == "volumes":
            await asyncio.to_thread(cond.run, "create")
            for f in files:
                await asyncio.to_thread(fill, f"{cond.project}_{f.name.removesuffix('.tar.gz').rsplit('_', 1)[1]}", f)
        else:
            await asyncio.to_thread(cond.run, "up", "-d", "--wait", "db", "redis")
            with files[0].open("rb") as f:
                await asyncio.to_thread(sh, "docker", "exec", "-i", cond.project + "-db", "pg_restore", "-U", "mirix", "-d", "mirix", "--clean", "--if-exists", "--no-owner", stdin=f)
        await cond.up()
        cond.http.headers["X-API-Key"] = access["api_key"]
        cond.agent = (await cond.call("POST", "/agents/meta/initialize", config=cond.config(), update_agents=True))["id"]
    elif kind == "volumes" and hasattr(cond, "run") and hasattr(cond, "up"):
        await asyncio.to_thread(cond.run, "down", "-v", "--remove-orphans"); await asyncio.to_thread(cond.run, "create")
        for f in files:
            if f.name != "store.tar.gz":
                await asyncio.to_thread(fill, f"{cond.project}_{f.name.removesuffix('.tar.gz').rsplit('_', 1)[1]}", f)
        await cond.up()
    elif kind == "dump" and "hindsight" in cond.name:
        await cond.start()
        with files[0].open("rb") as f:
            await asyncio.to_thread(sh, "docker", "exec", "-i", cond.project + "-api", "sh", "-c", HINDSIGHT, stdin=f)
        await cond.http.aclose(); await asyncio.to_thread(cond.run, "restart"); await cond.up()
    else:
        raise RuntimeError(f"{cond.name} cannot be started from a copy of the kind {kind}")
    return {"kind": kind, "from": str(source), "files": {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}


def same(now: list[str], source: Path) -> dict:
    """Raises if the records are not those of the source. Order and blanks at the ends do not count."""
    was = Counter(json.loads(x)["text"].strip() for x in (source / "store.jsonl").read_text(encoding="utf-8").splitlines()); here = Counter(x.strip() for x in now); lacking, more = was - here, here - was
    if lacking or more:
        raise RuntimeError(f"the restored store is not that of {source.parent.name}: {lacking.total()} records of {was.total()} are missing, {more.total()} are not from there")
    return {"records": was.total()}


def carried_over(source: Path, folder: Path) -> str:
    """The write log, standing text and page of the source go along, so that the row knows what is written. Gives back the standing text."""
    for n in ("write_log.jsonl", "standing.json", "handover.json", "store.jsonl"):
        if (source / n).exists():
            shutil.copyfile(source / n, folder / n)
    return json.loads((folder / "standing.json").read_text(encoding="utf-8"))["text"] if (folder / "standing.json").exists() else ""


def asked(spec: str) -> dict[str, Path]:
    """"<run>:a,b" -> {condition: folder of its first repetition}."""
    if not spec:
        return {}
    run, _, names = spec.rpartition(":")
    if not run or not re.fullmatch(r"[\w,]+", names):
        raise SystemExit("--from-kept <folder of the run>:<condition>,<condition>")
    out = {n: Path(run).resolve() / n / "r1" for n in names.split(",")}
    for n, p in out.items():
        copy_in(p)
    return out
