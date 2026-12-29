"""One count for the threads of both tables, on invented questions."""
from bench import pairs


def test_pairs_need_both_halves_and_singles_stand_apart():
    q = lambda i, kind, role, thread, **more: (i, {"id": i, "kind": kind, "role": role, "thread": thread, **more}); Q = dict([q("a1", "way", "case", "A1"), q("a2", "way", "twin", "A1"), q("a3", "way", "rule", "A1"), q("b1", "way", "case", "A2"), q("b2", "way", "twin", "A2"), q("s1", "way", "case", "A3", spare=True), q("s2", "way", "twin", "A3", spare=True), q("w1", "whole_day", "whole", "F1", ability="F"), q("w2", "whole", "single", "W"), q("r", "recall", "single", "R"), ("p", {"id": "p", "kind": "fact"})])
    got = pairs.count({"a1": True, "a2": True, "a3": False, "b1": True, "b2": False, "s1": True, "s2": True, "w1": True, "w2": False, "r": True, "p": True}, Q)
    assert got["pairs"] == [1, 2] and got["rule"] == [0, 1] and got["single"] == [1, 2] and set(got["by_ability"]) == {"way", "F", "whole"} and got["by_ability"]["way"]["case"] == [2, 2]
    assert pairs.count({"a1": True}, Q)["pairs"] == [0, 0] and pairs.won({"s1": True, "s2": True, "a1": True, "a2": False, "w1": True}, Q) == {"A3": True, "A1": False}


def test_a_draw_takes_threads_whole_and_no_spares():
    from bench import draw
    Q = {f"p{i}": {"kind": "fact"} for i in range(40)}
    for t in range(20):
        for r in ("case", "twin", "rule"):
            Q[f"t{t}{r}"] = {"kind": "way" if t < 10 else "scope", "role": r, "thread": f"t{t}", "spare": t == 0}
    Q["halfcase"] = {"kind": "way", "role": "case", "thread": "half"}
    got = draw.drawn(Q, "everything"); roles = [Q[i].get("role") for i in got]; assert (roles.count("case"), roles.count("twin"), roles.count(None), len(got)) == (19, 19, 11, 49) and "t0case" not in got and "halfcase" not in got
    for use, n in (("check", 60), ("check", 30)):
        ids = draw.drawn(Q, use, n); threads = {Q[i]["thread"] for i in ids if "thread" in Q[i]}; assert abs(len(ids) - n) <= 2 and threads and "half" not in threads and "t0" not in threads and all(f"{t}{r}" in ids for t in threads for r in ("case", "twin", "rule")) and ids == draw.drawn(Q, use, n)


def test_a_spare_is_marked_in_the_list_of_threads_only():
    """As in the file of the long run. Without this the spare thread would be counted and drawn."""
    from bench import draw
    qs = [{"id": f"{t}{r}", "kind": "way", "ability": "B", "thread": t, "role": r} for t in ("B1", "B2") for r in ("case", "twin", "rule")] + [{"id": f"F{n}", "kind": "whole_day", "ability": "F", "thread": f"F{n}", "role": "whole"} for n in (1, 2)] + [{"id": f"p{n}", "kind": "fact"} for n in range(12)]
    Q = pairs.marked({"questions": qs, "threads": [{"id": t, "spare": t in ("B2", "F2"), "questions": [q["id"] for q in qs if q.get("thread") == t]} for t in ("B1", "B2", "F1", "F2")]}); got = pairs.count({i: True for i in Q}, Q)
    assert (got["pairs"], got["rule"], got["single"]) == ([1, 1], [1, 1], [1, 1]) and list(Q) == [q["id"] for q in qs] and "spare" not in qs[3]
    assert not {"B2case", "B2twin", "F2"} & {*draw.drawn(Q, "everything"), *draw.drawn(Q, "check")} and len(draw.drawn(Q, "everything")) == 2 + 11


def test_conflicting_sources_count_as_single_questions():
    q = {"id": "c1", "kind": "source", "ability": "E", "role": "conflict", "thread": "C1"}
    assert pairs.count({"c1": True}, {"c1": q})["single"] == [1, 1]
