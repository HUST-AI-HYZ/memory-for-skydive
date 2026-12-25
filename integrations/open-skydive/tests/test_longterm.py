"""The long-term memory router is meant to be cheap and predictable; these are its fixed points."""

import pytest

from openskydive.longterm import blank_secrets, excerpt, merge_hits, render, route


@pytest.mark.parametrize(
    "text",
    [
        "Yesterday we looked at the GPU pricing. What is the rate for the H100?",
        "Do you remember which editor I used?",
        "Open the report the same as last time.",
        "Set it up as usual.",
        "What did we decide about the budget?",
        "\u6628\u5929\u6211\u4eec\u770b\u8fc7\u7684\u90a3\u4e2a\u8868\uff0cH100 \u591a\u5c11\u94b1\uff1f",
        "\u4f60\u8fd8\u8bb0\u5f97\u6211\u4e0a\u6b21\u7528\u7684\u6a21\u677f\u5417",
        "\u8001\u6837\u5b50\uff0c\u5e2e\u6211\u5efa\u4e00\u4e2a\u5468\u62a5",
    ],
)
def test_recalls_when_the_request_points_at_the_past(text):
    assert route(text).recall


@pytest.mark.parametrize(
    "text",
    [
        "Open the Mousepad text editor and type good morning.",
        "Open Firefox and go to example.org.",
        "Remember that my project codename is Blue Heron.",
        "\u8bb0\u4f4f\u6211\u7684\u9879\u76ee\u4ee3\u53f7\u662f\u84dd\u9e6d",
        "\u6253\u5f00\u6587\u672c\u7f16\u8f91\u5668\uff0c\u7136\u540e\u8f93\u5165\u65e9\u4e0a\u597d\u3002",
        "Scroll down and click the Save button.",
    ],
)
def test_does_not_recall_for_self_contained_requests(text):
    assert not route(text).recall


def test_router_modes():
    assert route("open the editor", "always").recall
    assert not route("what did we see yesterday", "never").recall


def test_render_groups_memory_and_skips_the_persona_block():
    resp = {
        "memories": {
            "core": {
                "scopes": {
                    "rw": {
                        "items": [
                            {"label": "human", "value": "Prefers plain text."},
                            {"label": "persona", "value": "I am..."},
                        ]
                    }
                }
            },
            "episodic": {
                "recent": [
                    {
                        "id": "e1",
                        "timestamp": "2026-12-16T06:13:17+00:00",
                        "summary": "Looked at GPU rates",
                        "details": "H100 $2.60",
                    }
                ],
                "relevant": [
                    {
                        "id": "e1",
                        "timestamp": "2026-12-16T06:13:17+00:00",
                        "summary": "Looked at GPU rates",
                        "details": "H100 $2.60",
                    }
                ],
            },
            "resource": {"items": [{"title": "gpu_pricing.html", "summary": "rates page"}]},
        }
    }
    hits = [{"memory_type": "knowledge_vault", "caption": "scratch pricing", "secret_value": "$4.50 per TB per month"}]
    text, counts = render(resp, hits)
    assert text.startswith("Most relevant things in memory") and "$4.50 per TB per month" in text
    assert "Prefers plain text." in text and "I am..." not in text
    assert text.count("Looked at GPU rates") == 1 and "H100 $2.60" in text
    assert counts == {"search": 1, "core": 1, "episodic": 1, "resource": 1}


def test_fast_read_uses_the_local_copy_and_the_write_queue(tmp_path):
    import json

    from openskydive.longterm import LongTermMemory

    m = LongTermMemory(
        url="http://x", api_key="k", user="u", llm_base_url="", llm_api_key="", llm_model="m", data_dir=tmp_path
    )
    assert m.read == "fast" and m._load_brief() == {}
    m.brief_path.write_text(
        json.dumps(
            {
                "memories": {
                    "core": {"scopes": {"rw": {"items": [{"label": "human", "value": "Keeps notes as .md"}]}}},
                    "episodic": {
                        "recent": [{"id": "e1", "summary": "Saved a note"}],
                        "relevant": [{"id": "e9", "summary": "unrelated"}],
                    },
                    "resource": {"items": [{"title": "from a generic query"}]},
                }
            }
        )
    )
    text, counts = render(m._load_brief(), [])
    assert "Keeps notes as .md" in text and "Saved a note" in text
    assert "unrelated" not in text and "from a generic query" not in text
    (m.spool / "1_a.json").write_text(
        json.dumps(
            {
                "task": "Open the pricing page",
                "messages": [{"role": "assistant", "content": [{"type": "text", "text": "The H100 is $2.60."}]}],
            }
        )
    )
    assert m._not_yet_saved() == ["- request: Open the pricing page | outcome: The H100 is $2.60."]
    m.brief_marker.write_text("1")
    assert m.pending() == 2


def test_write_modes_set_screenshots_and_batching(tmp_path):
    from openskydive.longterm import LongTermMemory, spread

    kw = dict(url="http://x", api_key="k", user="u", llm_base_url="", llm_api_key="", llm_model="m", data_dir=tmp_path)
    assert (LongTermMemory(**kw).max_frames, LongTermMemory(**kw).batch) == (6, 1)
    assert (LongTermMemory(write="lite", **kw).max_frames, LongTermMemory(write="lite", **kw).batch) == (3, 1)
    assert (LongTermMemory(write="allday", **kw).max_frames, LongTermMemory(write="allday", **kw).batch) == (6, 4)
    assert LongTermMemory(write="lite", max_frames=5, **kw).max_frames == 5
    with pytest.raises(ValueError):
        LongTermMemory(write="text", **kw)
    assert spread(list(range(5)), 3) == [0, 2, 4] and spread([7, 8], 3) == [7, 8] and spread([1, 2, 3], 1) == [3]


def test_allday_holds_sessions_and_sends_them_together(tmp_path):
    import asyncio
    import json

    from openskydive.longterm import LongTermMemory

    m = LongTermMemory(
        url="http://x",
        api_key="k",
        user="u",
        llm_base_url="",
        llm_api_key="",
        llm_model="m",
        data_dir=tmp_path,
        write="allday",
        batch_wait=60,
    )
    assert m.max_frames == 6
    sent = []

    async def ensure():
        return "agent"

    async def post(path, body, timeout=0):
        sent.append(body)
        return {"status": "ok"}

    async def brief():
        return None

    m._ensure, m._post, m._refresh_brief = ensure, post, brief

    def queue(i):
        (m.spool / f"{i}_s{i}.json").write_text(
            json.dumps(
                {
                    "session_id": f"skydive-s{i}",
                    "occurred_at": f"2026-12-17T09:0{i}:00",
                    "task": f"task {i}",
                    "status": "done",
                    "frames": 3,
                    "attempts": 0,
                    "messages": [
                        {
                            "role": "user",
                            "content": [{"type": "text", "text": f"[typed request to the desktop agent] task {i}"}],
                        },
                        {"role": "assistant", "content": [{"type": "text", "text": f"answer {i}"}]},
                    ],
                }
            )
        )

    async def run():
        for i in range(3):
            queue(i)
        m.start()
        m._wake.set()
        await asyncio.sleep(0.3)
        assert sent == [] and m.pending() == 3  # fewer than four: held back
        assert any("task 2" in line for line in m._not_yet_saved())  # but a recall still sees them as "just now"
        queue(3)
        m._wake.set()
        await asyncio.sleep(0.3)
        assert len(sent) == 1 and m._items() == []
        msgs = sent[0]["messages"]
        assert len(msgs) == 8 and msgs[0]["content"][0]["text"].startswith("[2026-12-17 09:00:00 UTC] [typed request")
        assert msgs[6]["content"][0]["text"].startswith("[2026-12-17 09:03:00 UTC] ")
        queue(4)
        m.flush_marker.write_text("")
        m._wake.set()  # shutting down: send what is held now
        await asyncio.sleep(0.3)
        assert len(sent) == 2 and m.pending() == 0 and not m.flush_marker.exists()
        await m.close()

    asyncio.run(run())


def test_search_terms_pick_the_identifying_words():
    from openskydive.longterm import merge_hits, search_terms

    assert search_terms("what was the price of the Nimbus server") == ["Nimbus", "server", "price"]
    assert search_terms("H100 GPU pricing")[:2] == ["H100", "GPU"]
    assert search_terms("Nimbus") == ["Nimbus"] and search_terms("") == []
    assert len(search_terms("one two three four five six seven eight nine ten eleven")) == 6
    a, b, c = {"id": "a"}, {"id": "b"}, {"id": "c"}
    assert merge_hits([[a], [b, c], [c, a], [c]]) == [c, a, b]  # found by more of the searches first
    assert merge_hits([[a, b, c]], limit=2) == [a, b]


def test_recall_searches_each_word_and_merges(tmp_path):
    import asyncio

    from openskydive.longterm import LongTermMemory

    m = LongTermMemory(
        url="http://x", api_key="k", user="u", llm_base_url="", llm_api_key="", llm_model="m", data_dir=tmp_path
    )
    rental = {"id": "sem1", "memory_type": "semantic", "summary": "Nimbus server rental from $337"}
    paper = {"id": "res1", "memory_type": "resource", "title": "A paper that mentions servers"}
    asked = []

    async def ensure():
        return "agent"

    async def get(path, params, timeout=0):
        if params["memory_type"] == "knowledge_vault":
            return {"results": []}
        if params["search_method"] == "ranked":  # what MIRIX answers without the patch
            return {"success": True, "search_method": "ranked", "results": [], "count": 0}
        asked.append(params["query"])
        return {"results": {"Nimbus": [rental], "server": [paper, rental], "price": [rental]}.get(params["query"], [])}

    m._ensure, m._get = ensure, get
    m.brief_path.write_text("{}")
    got = asyncio.run(m.recall("Nimbus server price"))
    assert asked == ["Nimbus server price", "Nimbus", "server", "price"]  # the whole query alone finds nothing
    assert got.text.index("$337") < got.text.index("mentions servers")


def test_a_note_goes_to_long_term_memory_at_once_even_when_sessions_are_held(tmp_path):
    import asyncio
    import json

    from openskydive.longterm import LongTermMemory

    m = LongTermMemory(
        url="http://x",
        api_key="k",
        user="u",
        llm_base_url="",
        llm_api_key="",
        llm_model="m",
        data_dir=tmp_path,
        write="allday",
        batch_wait=60,
    )
    sent = []

    async def ensure():
        return "agent"

    async def post(path, body, timeout=0):
        sent.append(body)
        return {"status": "ok"}

    async def brief():
        return None

    m._ensure, m._post, m._refresh_brief = ensure, post, brief
    (m.spool / "1_s1.json").write_text(
        json.dumps(
            {
                "session_id": "skydive-s1",
                "occurred_at": "2026-12-17T09:01:00",
                "task": "task 1",
                "status": "done",
                "frames": 0,
                "attempts": 0,
                "messages": [{"role": "assistant", "content": [{"type": "text", "text": "answer 1"}]}],
            }
        )
    )

    async def go():
        m.submit_note("I prefer aisle seats")
        m.submit_note("   ")
        await asyncio.sleep(0.3)
        m._worker.cancel()

    asyncio.run(go())
    assert len(sent) == 1 and "aisle seats" in sent[0]["messages"][0]["content"][0]["text"]
    assert sent[0]["session_id"].startswith("skydive-note-")
    assert [p.name for p in m._items()] == ["1_s1.json"]  # the session is still held for its batch


def test_a_ranked_search_fills_the_room_with_the_newest_value_last(tmp_path):
    import asyncio
    import json

    from openskydive.longterm import LongTermMemory

    m = LongTermMemory(
        url="http://x", api_key="k", user="u", llm_base_url="", llm_api_key="", llm_model="m", data_dir=tmp_path
    )

    def passage(id, part, day, text, title="Flat"):
        return {"memory_type": "episodic", "id": id, "part": part, "timestamp": f"2026-12-{day:02}T09:00:00Z",
                "title": title, "content": text}

    entry = {"memory_type": "knowledge_vault", "caption": "seen on screen", "timestamp": "2026-12-04T09:00:00Z", "part": 0}
    key = {**entry, "id": "kv1", "entry_type": "api_key", "sensitivity": "low", "secret_value": "sk-demo"}
    card = {**entry, "id": "kv2", "entry_type": "payment_detail", "sensitivity": "high", "secret_value": "4111"}
    best_first = [passage("ep2", 1, 3, "The rent is now $500."), passage("ep2", 0, 3, "It has two rooms."),
                  passage("ep1", 0, 1, "The rent is $400."), key, card, passage("ep3", 0, 2, "Pasted sk-demo.", "Page of sk-demo"),
                  *(passage(f"x{n:02}", 0, 9, "filler " * 60) for n in range(60))]
    asked = []

    async def ensure():
        return "agent"

    async def get(path, params, timeout=0):
        if params["memory_type"] == "knowledge_vault":
            return {"results": [key, card]}
        asked.append((params["search_method"], params["query"]))
        return {"success": True, "ranked": True, "results": best_first, "count": len(best_first)}

    m._ensure, m._get = ensure, get
    core = {"scopes": {"rw": {"items": [{"label": "human", "value": "Keeps notes as .md"}]}}}
    m.brief_path.write_text(json.dumps({"memories": {"core": core}}))
    text = asyncio.run(m.recall("What is the rent?")).text
    assert asked == [("ranked", "What is the rent?")]
    assert text.index("$400") < text.index("two rooms") < text.index("$500") < text.index("filler")
    assert 9400 < len(text) <= 10000 and "Keeps notes as .md" in text
    assert "sk-demo" not in text and "4111" not in text and "Page of [hidden]" in text


def test_credentials_are_left_out_and_facts_are_kept():
    entry = {"memory_type": "knowledge_vault", "caption": "seen on screen"}
    fact = {**entry, "id": "1", "entry_type": "pricing", "sensitivity": "low", "secret_value": "$4.50 per TB"}
    key = {**entry, "id": "2", "entry_type": "api_key", "sensitivity": "low", "secret_value": "sk-demo"}
    card = {**entry, "id": "3", "entry_type": "payment_detail", "sensitivity": "high", "secret_value": "4111"}
    assert merge_hits([[key, fact, card]]) == [fact]
    text, _ = render({"memories": {"knowledge_vault": {"items": [key, fact, card]}}})
    assert "$4.50" in text and "sk-demo" not in text and "4111" not in text
    assert blank_secrets("The key sk-demo costs $4.50 per TB.", [key, fact]) == "The key [hidden] costs $4.50 per TB."


def test_a_long_record_is_cut_around_the_words_searched_for():
    page = "Introduction. " * 400 + "Table 3, Cedar ablation: 57.78" + " More text." * 400
    assert "57.78" in excerpt(page, ["Cedar", "score"]) and len(excerpt(page, ["Cedar"])) == 2000
    assert excerpt(page, ["absent"]) == page[:2000]
    assert excerpt("short", ["Cedar"]) == "short"
