import json

from lifeos import itemstats


def _home(tmp_path, rows):
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "hourly.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return tmp_path


def _ans(qid, answer, ok):
    return {"t": "answered", "at": "2026-12-01T10:00", "qid": qid, "topic": "sql", "answer": answer, "ok": ok}


def test_same_wrong_answer_again_and_again_is_flagged(tmp_path):
    home = _home(tmp_path, [_ans("q1", "group by", False)] * 3 + [_ans("q1", "order by", True)])
    assert [c["qid"] for c in itemstats.summary(home)["check"]] == ["q1"]


def test_spread_wrong_answers_are_not_flagged(tmp_path):
    home = _home(tmp_path, [_ans("q1", "a", False), _ans("q1", "b", False), _ans("q1", "c", False), _ans("q1", "d", True)])
    assert itemstats.summary(home)["check"] == []


def test_always_right_after_five_tries_is_easy(tmp_path):
    home = _home(tmp_path, [_ans("q2", "x", True)] * 5)
    assert [e["qid"] for e in itemstats.summary(home)["easy"]] == ["q2"]


def test_no_log_is_empty(tmp_path):
    assert itemstats.summary(tmp_path) == {"check": [], "easy": []}
