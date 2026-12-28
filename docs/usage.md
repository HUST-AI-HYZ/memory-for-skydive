# Configuration and tests: wr-web/openskydive and watch-along

## Local state

Run the scripts from the repository root. Both launchers source `.env` if present; its assignments take precedence over exported variables. Without that file, export the settings yourself. Never put a real credential in `.env.example`. Use HTTPS for non-local endpoints. An existing MIRIX server must accept the writer configuration and support BM25 search.

| Location | Contents |
| --- | --- |
| `.local/openskydive`, `.local/mirix` | Pinned Git checkouts created by the respective setups |
| `.local/server.env`, `.local/credentials/api-key` | Random database, cache and signing secrets; private MIRIX key created by `mirix-server/make_api_key.py` |
| Docker volumes in the `mirix-for-skydive` Compose project | PostgreSQL, Redis and MIRIX data, retained across `down` |
| `~/.openskydive` | Agent history, `longterm_spool`, `longterm_brief.json` and `longterm_log.jsonl`, including recalled text |
| `~/.mirix-watch` | Pending screenshots in `spool`, `brief.json` and `watch_log.jsonl` |

Protect and back up credentials together with the data they unlock. The bundled server uses upstream container names and loopback ports 8531, 5432 and 6379. Don't run a second copy alongside it. The Compose override disables embedding builds. Three optional patches change MIRIX, and a fourth one is applied if you set `MIRIX_EMBED_MODEL`. The first adds `search_method=ranked` to `GET /memory/search`: one list of passages over all kinds of memory, without a model call. Its answer carries `"ranked": true`; the clients use the older search if this is missing. Credentials are left out on the server, and their values are blanked in all other records. The server keeps the texts of the last users in memory, checks every record against the database at each search and drops them when a user is deleted. The panel shows the best 25 passages and opens to the whole record. Planners get at most 10,000 characters.

With the second patch, `MIRIX_SEARCH_CONTENT_CHARS` in `mirix-server/override.yml` controls resource text in the answers of the older search, not stored data. There the panel shows the matching part of a long field and opens to all of it, and planners get at most 2,000 characters of a field, around the words searched for. The third patch keeps a screenshot until every memory agent is done with it (see [Writes that stop after a lost screenshot](../README.md#writes-that-stop-after-a-lost-screenshot)). No other MIRIX source changes are made.

The fourth patch, `mirix-server/mirix-embeddings.patch`, adds [search by meaning](../README.md#search-by-meaning) to the ranked search. The passages are ordered a second time by the cosine of their embeddings and the question's, and both orders are joined by reciprocal rank. Passages go to `<MIRIX_EMBED_BASE_URL>/embeddings`, ten in a request, when a search first meets them. The vectors stay in the table `ranked_vectors`. They are replaced when a memory or the model changes, and deleted with the memory at the next search, with the user at once. A search waits at most 4 seconds for vectors. If some are missing by then, or the endpoint fails, it goes by words alone; `"embeddings"` in the answer says which. After a failure the endpoint is left alone for a minute. `docker logs mirix_api` shows the reason.

The launchers use `MIRIX_USER` and, for watch-along, `WATCH_USER` (defaults to `MIRIX_USER` with `-watch` appended). These are memory namespaces, not access controls. **Use a different local state directory for each identity or server** (`OPENSKYDIVE_HOME` or `WATCH_DIR`): old queues and cached results aren't partitioned by user. Let queues drain before changing settings. MIRIX keeps the writer model, endpoint and key of the first launch. For the bundled server, the launchers update them when `.env` changes. On a server you run yourself, use a fresh MIRIX client when switching writers.

## Deleting memories

`./forget.sh <memory user>` deletes what is stored for one user: memories, messages and screenshots in MIRIX, and the local queues, cached profiles and logs. It asks first; `--yes` skips the question. Stop the agent or watch-along before you run it. MIRIX can delete only everything a user has, not a single day. An agent's own history, such as `~/.openskydive/openskydive.db`, is not touched. The server's container log keeps past search queries until `./mirix-server/setup.sh down` and a new start.

## wr-web/openskydive

Set `WRITE` in `.env`:

| Mode | Frames per task | When queued work is sent |
| --- | ---: | --- |
| `native` (default) | Up to 8 | One task at a time |
| `lite` | Up to 3 | One task at a time; first, middle and last frames when available |
| `allday` | Up to 8 | Four tasks together or after `BATCH_WAIT` seconds (default 900) |

The worker retries on failure. Pending tasks contribute requests and outcomes to recall before full indexing. New notes bypass batching. `OPENSKYDIVE_MIRIX_MAX_FRAMES` and `OPENSKYDIVE_MIRIX_BATCH` override the mode limits.

`ROUTER=cue` recognizes English and Chinese references to earlier work. `always` and `never` override automatic recall, not the model's ability to request up to two explicit recalls. `READ=fast` asks for the best passages for the query and adds a locally refreshed profile and recent events. Without the ranked search it searches the query and up to six terms separately and ranks repeated hits first. `READ=full` adds MIRIX retrieval to the foreground. Background refresh can itself use the model.

The patch adds confirmation checks for destructive commands, file deletion shortcuts and overwrite/discard labels. Recalled text is marked as a record, not an instruction. These checks are not a sandbox. On macOS, use the console or Ctrl-C rather than relying on a global stop shortcut.

## Watch-along

`watch.sh` starts `native/mirix_watch.py`. `WATCH_EVERY=4`, `WATCH_BATCH=6`, `WATCH_FLUSH=45` and `WATCH_DIFF=3` set the sampling interval in seconds, frame limit, partial-batch age in seconds and image-change threshold. A frame is kept when one of 16 x 9 screen tiles changes by more than `WATCH_DIFF` on average (0–255). The top 4% and bottom 5%, where clocks tick, don't count. A single changed number can stay below the default. `WATCH_GAP` throttles new batches, not retries. `WATCH_DAILY_MAX=0` removes the cap. `WATCH_SKIP` replaces the case-insensitive foreground regex; Linux checks the window title, macOS also checks the app. `PANEL_PORT` changes the port; update the custom instructions too. Visit `http://127.0.0.1:29990/status` for capture and queue counters. Do not expose the panel to the network.

## Tests

Use a clean shell without provider credentials or overrides (they can affect gateway selection). After `./setup.sh`, run the upstream suite from its checkout and the integration tests from this repository:

```bash
(cd .local/openskydive && ../../.venv/bin/python -m pytest)
.venv/bin/python -m pytest -q integrations/openskydive/tests native/tests mirix-server/tests
```

For a fresh offline install, set `OPENSKYDIVE_SRC` to a trusted local Git checkout containing `8d673ee` and run `OFFLINE=1 ./setup.sh`. This uses system site packages and disables downloads; preinstall setuptools (68+), wheel, aiohttp, Pillow, mss, NumPy and pytest for Python 3.11. `OPENSKYDIVE_SRC` also works without `OFFLINE` when only the Git checkout is local.
