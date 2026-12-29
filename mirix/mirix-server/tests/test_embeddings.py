"""The optional embeddings that mirix-embeddings.patch adds to the ranked search, with an endpoint and a database made of Python objects."""

import asyncio
import subprocess
import sys
import tempfile
import types
import unittest
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import numpy  # noqa: F401 - it cannot be loaded again for every test

SERVER = Path(__file__).resolve().parents[1]
MEANING = {"rent": (1, 0, 0), "monthly cost of the flat": (0.9, 0.1, 0), "soup": (0, 1, 0)}


class Endpoint:
    """Answers POST /embeddings. A text has the direction of the first phrase of MEANING in it."""

    def __init__(self):
        self.requests, self.headers, self.status, self.refused, self.delay = [], [], 200, "\0", 0

    def client(self, *, headers, timeout):
        self.headers.append(headers)
        client = MagicMock()
        client.__aenter__ = AsyncMock(return_value=types.SimpleNamespace(post=self.post))
        client.__aexit__ = AsyncMock(return_value=False)
        return client

    async def post(self, url, json):
        await asyncio.sleep(self.delay)
        self.requests.append(json["input"])
        status = 400 if any(self.refused in text for text in json["input"]) else self.status
        rows = [next((v for k, v in MEANING.items() if k in text.lower()), (0, 0, 1)) for text in json["input"]]
        data = [{"index": i, "embedding": [2 * x for x in row]} for i, row in enumerate(rows)]
        failed = MagicMock(side_effect=OSError(f"status {status}") if status >= 400 else None)
        return types.SimpleNamespace(status_code=status, json=lambda: {"data": data[::-1]}, raise_for_status=failed)


@asynccontextmanager
async def database():
    empty = MagicMock()
    empty.all.return_value = empty.scalars.return_value.all.return_value = []
    yield types.SimpleNamespace(execute=AsyncMock(return_value=empty), commit=AsyncMock(), connection=AsyncMock(return_value=AsyncMock()))


class EmbeddingTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        """The two files as setup.sh leaves them, after both patches."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name in ("mirix-ranked-search", "mirix-embeddings"):
            command = ["git", "apply", "--include=mirix/services/ranked_*.py", str(SERVER / f"{name}.patch")]
            subprocess.run(command, cwd=folder.name, check=True)
        self.endpoint = Endpoint()
        names = ("mirix", "mirix.log", "mirix.services", "mirix.server", "mirix.server.server", "ranked_vectors", "ranked_search")
        modules = {name: types.ModuleType(name) for name in names}
        modules |= {"sqlalchemy": MagicMock(), "httpx": MagicMock(AsyncClient=self.endpoint.client)}
        modules["mirix.log"].get_logger = MagicMock()
        modules["mirix.server.server"].db_context = database
        self.vectors, self.search = modules["ranked_vectors"], modules["ranked_search"]
        modules["mirix.services"].ranked_vectors, modules["mirix.services"].ranked_search = self.vectors, self.search
        modules["mirix.services.ranked_search"] = self.search
        settings = {"MIRIX_EMBED_BASE_URL": "http://models/v1/", "MIRIX_EMBED_MODEL": "m", "MIRIX_EMBED_API_KEY": "k"}
        for change in (patch.dict(sys.modules, modules), patch.dict("os.environ", settings)):
            change.start()
            self.addCleanup(change.stop)
        for module in (self.vectors, self.search):
            exec((Path(folder.name) / f"mirix/services/{module.__name__}.py").read_text(encoding="utf-8"), module.__dict__)
        self.search._tables = dict

    def record(self, id, title, text="", kind="semantic", secrets=(), **more):
        columns = ("caption", "secret_value") if kind == "knowledge_vault" else ("title", "content")
        when = datetime(2026, 12, 1)
        row = types.SimpleNamespace(version="1", id=id, occurred_at=when, created_at=when, updated_at=when, title=title, content=text,
                                    caption=title, secret_value=text, **{"entry_type": "note", "sensitivity": "low", **more})
        return (kind, id), self.search._cut(kind, row, columns, secrets)

    async def near(self, question, *records, gone=lambda: False):
        return await self.vectors.nearness(question, "alex", dict(records), gone)

    async def test_a_record_without_a_word_in_common_is_found_by_its_meaning(self):
        records = dict([self.record("a", "Lunch", "The soup was good."), self.record("b", "Contract", "Monthly cost of the flat: $500.")])
        near = await self.vectors.nearness("How much rent?", "alex", records, lambda: False)
        self.assertEqual([round(cosine, 2) for cosine in near], [0, 0.99])
        self.assertEqual(self.search._rank("How much rent?", list(records.values()))[0], [])
        found = self.search._rank("How much rent?", list(records.values()), near)[0]
        self.assertEqual([hit.fields["id"] for hit in found], ["b"])

    async def test_what_both_orders_find_comes_first(self):
        records = [self.record("words", "Rent of a bike"), self.record("both", "Rent of the flat"), self.record("meaning", "What we pay")]
        found = self.search._rank("rent of the flat", [record for _, record in records], [0, 0.8, 0.9])[0]
        self.assertEqual([hit.fields["id"] for hit in found], ["both", "meaning", "words"])

    async def test_a_passage_is_sent_once_and_again_only_if_it_changed(self):
        page = "\n".join(f"Row {n} | " + "cedar " * 60 for n in range(25))
        records = [self.record("page", "Prices", page, "resource"), self.record("a", "Lunch", "Soup")]
        self.assertEqual(len(await self.near("rent", *records)), 26)
        self.assertEqual(self.endpoint.requests[0], ["rent"])
        self.assertEqual(sorted(map(len, self.endpoint.requests[1:])), [6, 10, 10])
        self.assertEqual({header["Authorization"] for header in self.endpoint.headers}, {"Bearer k"})
        self.endpoint.requests.clear()
        await self.near("soup", *records)
        await self.near("soup", records[0], self.record("a", "Lunch", "Bread"))
        self.assertEqual(self.endpoint.requests, [["soup"], ["soup"], ["Lunch\nBread"]])

    async def test_credentials_are_not_sent(self):
        await self.near("rent", self.record("a", "Signed in with hunter2", "hunter2 worked", secrets=("hunter2",)),
                        self.record("b", "Portal", "hunter2", "knowledge_vault", entry_type="password"),
                        self.record("c", "Offer number", "A-77", "knowledge_vault"))
        self.assertEqual(self.endpoint.requests[1:], [["Signed in with [hidden]\n[hidden] worked", "Offer number\nA-77"]])

    async def test_a_refused_text_does_not_stop_the_others(self):
        self.endpoint.refused = "odd"
        near = await self.near("rent", self.record("a", "Something odd"), self.record("b", "The rent"))
        self.assertEqual([round(cosine, 2) for cosine in near], [0, 1])

    async def test_words_alone_decide_while_the_endpoint_fails(self):
        self.endpoint.status = 401
        self.assertIsNone(await self.near("rent", self.record("a", "The rent")))
        self.assertIsNone(await self.near("rent", self.record("a", "The rent")))
        self.assertEqual(self.endpoint.requests, [["rent"]])  # nothing is asked again for a minute, and no memory was sent
        self.vectors._paused_until, self.endpoint.status = 0, 200
        self.assertIsNotNone(await self.near("rent", self.record("a", "The rent")))

    async def test_a_search_does_not_wait_for_slow_embeddings_and_the_next_one_has_them(self):
        self.vectors.WAIT, self.endpoint.delay = 0.3, 0.2
        self.assertIsNone(await self.near("rent", self.record("a", "The rent")))
        await asyncio.gather(*self.vectors._TASKS.values())
        self.assertIsNotNone(await self.near("rent", self.record("a", "The rent")))
        self.assertEqual(self.endpoint.requests, [["rent"], ["The rent"], ["rent"]])

    async def test_nothing_is_kept_of_a_user_who_was_erased_during_a_search(self):
        self.assertIsNone(await self.near("rent", self.record("a", "The rent"), gone=lambda: len(self.endpoint.requests) > 1))
        self.assertEqual(self.vectors._KNOWN["alex"], {})


if __name__ == "__main__":
    unittest.main()
