import datetime as dt
import json

from lifeos import surecal

TODAY = dt.date(2026, 12, 13)


def _home(tmp_path, rows):
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "hourly.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return tmp_path


def _a(ok, sure=False, at="2026-12-10T10:00"):
    return {"t": "answered", "at": at, "qid": "q", "topic": "sql", "answer": "x", "ok": ok, **({"sure": True} if sure else {})}


def test_sure_taps_that_are_often_wrong_are_over_confident(tmp_path):
    home = _home(tmp_path, [_a(True, True)] * 2 + [_a(False, True)] * 3 + [_a(True)] * 4)
    s = surecal.summary(home, TODAY)
    assert s["sure"] == {"n": 5, "right": 2} and s["unsure"] == {"n": 4, "right": 4} and s["verdict"] == "over"


def test_reliable_ticks_are_fair_and_few_ticks_give_no_verdict(tmp_path):
    assert surecal.summary(_home(tmp_path, [_a(True, True)] * 5), TODAY)["verdict"] == "fair"
    (tmp_path / "x").mkdir()
    assert surecal.summary(_home(tmp_path / "x", [_a(False, True)]), TODAY)["verdict"] is None


def test_old_answers_are_ignored(tmp_path):
    assert surecal.summary(_home(tmp_path, [_a(True, True, at="2026-10-01T10:00")] * 6), TODAY)["verdict"] is None
