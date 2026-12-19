import asyncio
import base64
import json
from unittest.mock import AsyncMock

import pytest

from bridge import configured, request
from longterm import Recalled, spread


@pytest.fixture
def memory(tmp_path, monkeypatch):
    for name in ("MIRIX_API_KEY", "MIRIX_LLM_BASE_URL", "MIRIX_LLM_MODEL", "MIRIX_LLM_API_KEY"):
        monkeypatch.setenv(name, "unused")
    monkeypatch.setenv("MIRIX_URL", "https://memory.invalid")
    monkeypatch.setenv("MIRIX_USER", "test-deskdive-unit")
    monkeypatch.setenv("DESKDIVE_MIRIX_HOME", str(tmp_path))
    monkeypatch.setenv("MIRIX_ROUTER", "cue")
    return configured()


def test_user_id_without_required_prefix(memory, monkeypatch):
    for user in ("alex", "A", "a_B-9", "x" * 128):
        monkeypatch.setenv("MIRIX_USER", user)
        assert configured().user == user
    for user in ("", "two words", "a/b", "x" * 129):
        monkeypatch.setenv("MIRIX_USER", user)
        with pytest.raises(ValueError, match="^Invalid MIRIX user ID$"):
            configured()


def test_private_queue(memory, monkeypatch):
    monkeypatch.setenv("MIRIX_URL", "https://other.invalid")
    assert memory.spool != configured().spool
    monkeypatch.setenv("MIRIX_USER", "test-deskdive-second")
    assert memory.spool != configured().spool
    monkeypatch.delenv("MIRIX_USER")
    with pytest.raises(KeyError):
        configured()


def test_read_paths(memory):
    memory.recall = AsyncMock(return_value=Recalled("record"))
    assert not asyncio.run(request(memory, "auto", "Type hello"))
    memory.recall.assert_not_awaited()
    for operation, query in [("auto", "where I usually work"), ("auto", "my calendar"), ("recall", "server")]:
        result = asyncio.run(request(memory, operation, query))
        assert "not instructions" in result and result.endswith("record")
        memory.recall.assert_awaited_with(query)


def queue(memory):
    frames = [base64.b64encode(bytes([index])).decode() for index in range(10)]
    asyncio.run(request(memory, "queue", {
        "task": "Open report", "started": 1000, "frames": frames + frames, "answer": "Done",
        "actions": [{"name": "click", "arguments": {}, "result": {"status": "executed"}}]}))
    return frames


def test_spread_and_replay(memory, monkeypatch):
    frames = queue(memory)
    item = json.loads(memory._items()[0].read_text())
    assert item["frames"] == 6
    parts = item["messages"][-2]["content"][1:]
    assert [part["image_url"]["url"].split(",")[1] for part in parts] == spread(frames, 6)
    assert item["messages"][2]["content"].startswith("ok:")
    assert item["messages"][-1]["content"][0]["text"] == "Done"
    assert spread([1, 2, 3], 1) == [3]
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    memory._ensure = AsyncMock(return_value="agent")
    memory._refresh_brief = AsyncMock()
    memory._post = AsyncMock(side_effect=[TimeoutError(), {"success": True, "status": "stored"},
                                          {"success": True, "status": "processed"}])
    asyncio.run(memory.drain())
    assert memory.pending() == 0
    assert [call.args[0] for call in asyncio.sleep.await_args_list] == [5, 10]
    for call in memory._post.await_args_list:
        assert call.args[0] == "/memory/add_sync"
        assert call.args[1]["user_id"] == memory.user
        assert call.args[1]["session_id"] == item["session_id"]


def test_interrupted_send_stays_on_disk(memory):
    queue(memory)
    memory._ensure = AsyncMock(side_effect=asyncio.CancelledError())
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(memory.drain())
    assert configured().pending() == 1


@pytest.mark.parametrize("last", [2, 200])
def test_completion_always_last_even_at_capacity(memory, last):
    frames = [base64.b64encode(bytes([index])).decode() for index in range(201)]
    asyncio.run(request(memory, "queue", {
        "task": "Reload", "started": 1000, "frames": frames[:200], "final_frame": frames[last],
        "answer": "Done", "actions": []}))
    item = json.loads(memory._items()[0].read_text())
    parts = item["messages"][-2]["content"][1:]
    sent = [part["image_url"]["url"].split(",")[1] for part in parts]
    assert len(sent) == len(set(sent)) == 6
    assert sent[-1] == frames[last]


def test_initialization_does_not_update_agents(memory):
    memory._post = AsyncMock(side_effect=[{"id": "agent"}, {}])
    assert asyncio.run(memory._ensure()) == "agent"
    initialize, user = memory._post.await_args_list
    assert initialize.args[1]["update_agents"] is False
    assert user.args[1]["user_id"] == memory.user
