import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "mirix-server"), str(ROOT / "sdk" / "python")]
import forget
from memory_for_skydive import Memory

ENV = {"MIRIX_URL": "http://127.0.0.1:8531/", "MIRIX_API_KEY": "mock-client", "MIRIX_USER": "desktop",
       "MIRIX_LLM_BASE_URL": "mock", "MIRIX_LLM_API_KEY": "mock", "MIRIX_LLM_MODEL": "mock"}


class LocalPathTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)

    def test_finds_the_queue_that_the_sdk_writes(self):
        with patch.dict(os.environ, ENV), patch.object(Path, "home", return_value=self.home):
            queue = Memory("toy-alex").queue
        self.assertEqual(forget.local_paths("toy-alex", ENV, self.home), [queue])
        self.assertEqual(forget.local_paths("toy-sam", ENV, self.home), [])

    def test_shared_folders_go_only_with_their_own_user(self):
        agent, watch = self.home / ".openskydive" / "longterm_spool", self.home / ".mirix-watch" / "spool"
        history = self.home / ".openskydive" / "openskydive.db"
        for folder in (agent, watch):
            folder.mkdir(parents=True)
        history.touch()
        self.assertEqual(forget.local_paths("freefall", ENV, self.home), [])
        self.assertEqual(forget.local_paths("desktop", ENV, self.home), [agent])
        self.assertEqual(forget.local_paths("desktop-watch", ENV, self.home), [watch])


if __name__ == "__main__":
    unittest.main()
