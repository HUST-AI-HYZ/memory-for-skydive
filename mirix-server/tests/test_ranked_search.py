"""The ranked search that mirix-ranked-search.patch adds to MIRIX, without a server: words, passages, order, credentials."""

import sys
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "sdk/python"), str(ROOT / "native")]


def load():
    """The new file inside the patch. It needs MIRIX and SQLAlchemy only to read the database."""
    text = (ROOT / "mirix-server/mirix-ranked-search.patch").read_text(encoding="utf-8")
    text = text.split("+++ b/mirix/services/ranked_search.py\n")[1].split("\ndiff --git ")[0]
    module = types.ModuleType("ranked_search")
    with patch.dict(sys.modules, {"ranked_search": module, "sqlalchemy": MagicMock()}):
        exec("\n".join(line[1:] for line in text.splitlines()[1:]), module.__dict__)
    return module


search = load()


def record(kind, title, text="", day=1, secrets=(), id="1", **more):
    columns = {"knowledge_vault": ("caption", "secret_value"), "core": ("label", "value")}.get(kind, ("title", "content"))
    row = types.SimpleNamespace(version="1", id=id, occurred_at=datetime(2026, 12, day), created_at=None,
                                updated_at=datetime(2026, 12, day), **dict(zip(columns, (title, text))),
                                **{"entry_type": "note", "sensitivity": "low", **more})
    return search._cut(kind, row, columns, secrets)


def find(question, *records):
    return [passage.fields for passage in search._rank(question, records)[0]]


class WordTests(unittest.TestCase):
    def test_english_words(self):
        for text, expected in {
            "What was the price of the Nimbus server?": ["price", "nimbu", "server"],
            "H100 GPU pricing, $2.60 per GPU-hour": ["h100", "gpu", "pricing", "2.60", "2", "60", "per", "gpu-hour", "gpu", "hour"],
            "Yesterday we looked at the GPU pricing. What is the hourly rate for the H100, and how many free hours does a lab "
            "get each month for it?": ["yesterday", "looked", "gpu", "pricing", "hourly", "rate", "h100", "many", "free", "hour",
                                       "lab", "get", "each", "month"],
            "Saved plan_01.txt at 9:30": ["saved", "plan_01.txt", "plan", "01", "txt", "9:30", "9", "30"],
            "two classes, 5 buses a b": ["two", "classe", "5", "buse"],
            "": [],
        }.items():
            with self.subTest(text=text):
                self.assertEqual(search.words(text), expected)

    def test_chinese_japanese_and_korean_count_in_pairs(self):
        for text, expected in {
            "显卡价格是多少？": ["显卡", "卡价", "价格", "格是", "是多", "多少"],
            "用GPU训练": ["用", "gpu", "训练"],
            "价格:3000元": ["价格", "3000", "元"],
            "報告.txt と 東京タワー": ["報告", "txt", "と", "東京", "京タ", "タワ", "ワー"],
            "메모리 검색": ["메모", "모리", "검색"],
        }.items():
            with self.subTest(text=text):
                self.assertEqual(search.words(text), expected)

    def test_chinese_questions_find_chinese_and_mixed_records(self):
        records = [
            record("semantic", "显卡租用价格", "H100 每小时 2.60 美元，每月有 120 小时免费。", id="price"),
            record("episodic", "开会", "昨天和李雷讨论了周报的格式，决定用表格。", id="meeting"),
            record("resource", "GPU pricing page", "H100 costs $2.60 per hour. 备注：学生免费。", id="page"),
            record("semantic", "午饭", "食堂的番茄汤很好喝。", id="lunch"),
            record("semantic", "Weekly report", "The report is due on Friday.", id="english"),
        ]
        self.assertEqual(find("显卡的租用价格是多少？", *records)[0]["id"], "price")
        self.assertEqual(find("周报用什么格式？", *records)[0]["id"], "meeting")
        self.assertEqual({hit["id"] for hit in find("H100 学生要付多少钱", *records)}, {"price", "page"})
        self.assertEqual(find("H100 学生免费吗", *records)[0]["id"], "page")
        self.assertEqual(find("天气怎么样", *records), [])


class PassageTests(unittest.TestCase):
    def test_a_long_record_is_cut_and_every_piece_has_its_title(self):
        page = "\n".join(f"Row {n} | cedar {n} | {n}.50" for n in range(100))
        passages = [passage.fields for passage in record("resource", "Price list", page).passages]
        self.assertGreater(len(passages), 5)
        self.assertEqual([passage["part"] for passage in passages], list(range(len(passages))))
        self.assertEqual("\n".join(passage["content"] for passage in passages), page)
        self.assertTrue(all(passage["title"] == "Price list" and len(passage["content"]) <= 400 for passage in passages))
        hits = find("cedar 57 cedar 91", record("resource", "Price list", page))
        self.assertGreater(len({hit["part"] for hit in hits}), 1)
        self.assertEqual({hit["id"] for hit in hits}, {"1"})

    def test_a_long_line_is_cut_after_a_sentence_in_english_and_chinese(self):
        for line in ("One short sentence stands here. " * 40, "这里有一句很短的话。" * 90):
            self.assertTrue(all(len(piece) <= 400 for piece in search.passages(line)))

    def test_a_record_with_a_title_only_is_found(self):
        self.assertEqual(find("cedar", record("episodic", "Bought cedar"))[0]["title"], "Bought cedar")

    def test_the_better_match_comes_first_and_nothing_without_a_word_in_common(self):
        hits = find("cedar price", record("semantic", "Oak", "The price is $5.", id="a"),
                    record("semantic", "Cedar", "The price is $7.", id="b"), record("semantic", "Lunch", "Soup.", id="c"))
        self.assertEqual([hit["id"] for hit in hits], ["b", "a"])

    def test_of_two_that_say_the_same_the_newer_one_is_kept(self):
        text = "the visit of the inspector to the north building begins at nine in room four on the second floor with {} from the office"
        old, new = (record("episodic", "Visit", text.format(name), day, id=name) for name, day in (("Ana", 1), ("Bea", 2)))
        for records in ((old, new), (new, old)):
            self.assertEqual([hit["id"] for hit in find("visit inspector", *records)], ["Bea"])
        short = [record("semantic", "Rent", f"${n}00 a month", n, id=str(n)) for n in (4, 5)]
        self.assertEqual(len(find("rent", *short)), 2)

    def test_the_persona_and_empty_blocks_are_left_out(self):
        self.assertFalse(record("core", "persona", "I am an assistant").passages or record("core", "human", " ").passages)
        self.assertEqual(find("notes", record("core", "human", "Keeps notes as .md"))[0]["content"], "Keeps notes as .md")


class CredentialTests(unittest.TestCase):
    def test_credentials_and_sensitive_entries_never_come_back(self):
        entries = [record("knowledge_vault", "Demo storage", "sk-demo", entry_type="api_key"),
                   record("knowledge_vault", "Demo card", "4111", entry_type="payment_detail", sensitivity="HIGH"),
                   record("knowledge_vault", "Demo storage price", "$4.50 per TB", entry_type="pricing")]
        found, hidden = search._rank("demo storage card sk-demo 4111", entries)
        self.assertEqual([hit.fields["secret_value"] for hit in found], ["$4.50 per TB"])
        self.assertEqual(hidden, 2)
        self.assertNotIn("sk-demo", repr(entries))

    def test_a_credential_is_blanked_in_titles_and_even_where_a_passage_ends(self):
        secret = "first line of the code\nsecond line of the code"
        body = "word " * 70 + "\nIt says:\n" + secret + "\nend"
        cut = record("episodic", f"Copied {secret}", body, secrets=(secret,))
        self.assertGreater(len(record("episodic", "Copied", body).passages), 1)
        self.assertNotIn("line of the code", repr(cut))
        self.assertIn("[hidden]", cut.passages[0].fields["title"])

    def test_server_and_clients_have_the_same_rule(self):
        import memory_for_skydive
        import mirix_watch

        for client in (memory_for_skydive, mirix_watch):
            self.assertEqual(search._SECRET.pattern, client._SECRET.pattern)
            for kind in ("api_key", "password", "pin", "pin board", "pricing", "login_code", "contact", "", None):
                for sensitivity in ("low", "high", "High", None):
                    entry = {"entry_type": kind, "sensitivity": sensitivity, "secret_value": "x"}
                    self.assertEqual(search.is_secret(kind, sensitivity), client.is_secret(entry), entry)


if __name__ == "__main__":
    unittest.main()
