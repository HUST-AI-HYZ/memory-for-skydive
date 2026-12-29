"""Delete everything stored for one memory user, on the MIRIX server and in the local queues."""

import argparse
import hashlib
import json
import os
import shutil
import sys
import urllib.error
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import urlopen

from sync_writer import call


def local_paths(user, env=os.environ, home=None):
    """The queues, cached profiles and logs that the SDK, the integrations and watch-along keep for this user."""
    home = home or Path.home()
    url = env["MIRIX_URL"].rstrip("/")

    def scope(text):
        return hashlib.sha256(text.encode()).hexdigest()

    def folder(variable, default):
        return Path(env.get(variable) or home / default).expanduser()

    paths = [
        home / ".local/share/memory-for-skydive/queue" / scope(f"{url}\0{user}"),
        folder("FREEFALL_DATA_DIR", ".freefall") / "mirix" / scope(f"{url}\0{user}"),
        folder("DESKDIVE_MIRIX_HOME", ".local/share/deskdive-mirix") / scope(f"{url}\0{user}"),
        folder("MIRIX_DIR", ".opensky-mirix") / scope(json.dumps([url, user], separators=(",", ":"))),
        folder("OPENSKYDIVE_DATA_DIR", ".openskydive") / "mirix" / scope(json.dumps([url, user, env["MIRIX_API_KEY"]])),
    ]
    # These two folders do not separate memory users, so they go only with the user they are set up for.
    if user == env["MIRIX_USER"]:
        names = ("longterm_spool", "longterm_sent", "longterm_brief.json", "longterm_log.jsonl")
        paths += [folder("OPENSKYDIVE_HOME", ".openskydive") / name for name in names]
    if user == watch_user(env):
        paths += [folder("WATCH_DIR", ".mirix-watch") / name for name in ("spool", "brief.json", "watch_log.jsonl")]
    return [path for path in paths if path.exists()]


def watch_user(env):
    return env.get("WATCH_USER") or env["MIRIX_USER"] + "-watch"


def watching():
    try:
        with urlopen(f"http://127.0.0.1:{os.environ.get('PANEL_PORT') or 29990}/status", timeout=2) as response:
            return "paused" in json.load(response)
    except (OSError, ValueError):
        return False


def known(user):
    try:
        return bool(call("GET", f"/users/{quote(user, safe='')}"))
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return False
        raise


def searchable(user):
    query = urlencode({"user_id": user, "query": "", "memory_type": "all", "search_method": "bm25", "limit": 1,
                       "include_core_memory": "true"})
    return bool(call("GET", "/memory/search?" + query)["results"])


def main():
    parser = argparse.ArgumentParser(prog="./forget.sh", description=__doc__)
    parser.add_argument("user", help="memory user ID: the launch name by default, desktop-watch for watch-along")
    parser.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    options = parser.parse_args()
    user = options.user
    if user == watch_user(os.environ) and watching():
        sys.exit("Watch-along is running. Stop it with Ctrl-C first.")
    on_server, paths = known(user), local_paths(user)
    if not on_server and not paths:
        sys.exit(f"Nothing is stored for memory user {user!r}. Check the ID.")
    print(f"This deletes every memory, message and screenshot that MIRIX keeps for {user!r}. It cannot be undone.")
    for path in paths:
        print(f"  and {path}")
    print("Stop the agent first: one that is still running can write again.")
    if not options.yes:
        try:
            answer = input("Delete? [y/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("y", "yes"):
            sys.exit("Nothing was deleted.")
    for path in paths:  # the queue goes first, so that nothing in it is sent afterwards
        shutil.rmtree(path) if path.is_dir() else path.unlink()
    if on_server:
        call("DELETE", f"/users/{quote(user, safe='')}/memories", timeout=300)
        if searchable(user):
            sys.exit("Something is still stored, probably from a write that was in progress. Run this again.")
    print(f"Done. A search for {user!r} returns nothing.")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.URLError as error:
        sys.exit(f"The MIRIX server did not complete the request ({error}).")
