import html
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

os.environ.setdefault("WATCH_DIR", tempfile.mkdtemp())
os.environ["MIRIX_API_KEY"] = "mock-client"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mirix_watch as watch

VAULT = {"memory_type": "knowledge_vault", "caption": "seen on screen"}
HITS = [
    {**VAULT, "id": "1", "entry_type": "credential", "sensitivity": "low", "secret_value": "hunter2"},
    {**VAULT, "id": "2", "entry_type": "pricing", "sensitivity": "low", "secret_value": "$4.50 per TB per month"},
]


PAGE = "Introduction. " * 400 + "Table 3, Cedar ablation: <b>57.78</b>" + " More text." * 400


async def mirix(http, method, path, timeout=600, **kwargs):
    if path == "/memory/search" and kwargs["params"]["memory_type"] == "knowledge_vault":
        return {"results": HITS}
    if path == "/memory/search":
        return {"results": [*HITS, {"id": "3", "memory_type": "resource", "title": "A paper", "content": PAGE},
                            {"id": "4", "memory_type": "episodic", "details": "Signed in with hunter2"}]}
    return {"id": "mock-agent"}


class PanelTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        mock = patch.object(watch, "call", mirix)
        mock.start()
        self.addCleanup(mock.stop)
        watch.state["paused"] = False
        self.client = TestClient(TestServer(watch.panel_app(None)))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def page(self, **params):
        response = await self.client.get("/", params=params)
        self.assertEqual(response.status, 200)
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        return await response.text()

    async def test_the_button_pauses_and_resumes(self):
        for paused in (True, False):
            form = dict(re.findall(r'type="hidden" name="(\w+)" value="([^"]+)"', await self.page()))
            await self.client.post("/pause", data=form)
            self.assertIs(watch.state["paused"], paused)

    async def test_another_site_cannot_resume(self):
        watch.state["paused"] = True
        self.assertEqual((await self.client.get("/pause?on=0")).status, 405)
        for data in ({"on": "0"}, {"on": "0", "token": "guess"}):
            self.assertEqual((await self.client.post("/pause", data=data)).status, 403)
        self.assertTrue(watch.state["paused"])

    async def test_only_local_host_names_are_answered(self):
        for host, status in {"127.0.0.1:29990": 200, "localhost": 200, "[::1]:29990": 200,
                             "rebind.example:29990": 403, "127.0.0.1.example": 403}.items():
            for path in ("/", "/status"):
                with self.subTest(host=host, path=path):
                    self.assertEqual((await self.client.get(path, headers={"Host": host})).status, status)

    async def test_credentials_are_hidden_and_facts_are_shown(self):
        page = await self.page(q="storage")
        self.assertIn("$4.50 per TB per month", page)
        self.assertNotIn("hunter2", page)
        self.assertIn("Signed in with [hidden]", page)
        self.assertIn("1 hidden", page)

    async def test_a_long_record_shows_the_match_and_opens_to_its_full_text(self):
        page = await self.page(q="Cedar ablation")
        shown, full = page.split("<details>")
        self.assertIn("Cedar ablation: &lt;b&gt;57.78", shown)
        self.assertLess(len(shown), len(PAGE))
        self.assertIn(f"Show all {len(PAGE):,} characters", full)
        self.assertIn(html.escape(PAGE), full)


if __name__ == "__main__":
    unittest.main()
