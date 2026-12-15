"""Cockpit ideas: overtime flag, sure/unsure calibration, readiness history. Made-up data only."""
import datetime as dt
import json

from lifeos import fullexam
from test_review_fixes import _sheet


def test_marking_flags_overtime_and_calibration(tmp_path):
    path = _sheet(tmp_path)
    key = json.loads(path.with_suffix(".key.json").read_text())
    right, wrong = key["mc"][0]["answer"], next(l for l in "ABCD" if l != key["mc"][1]["answer"])
    done = fullexam.finish(tmp_path, path, {1: right, 2: wrong}, dt.date(2026, 12, 1),
                           meta={"elapsed": 99999, "sure": {"1": True, "2": True}})
    assert done["overtime"] is True and done["calibration"]["sure_wrong"] == 1 and done["calibration"]["sure_right"] == 1


def test_on_time_is_not_overtime(tmp_path):
    path = _sheet(tmp_path)
    done = fullexam.finish(tmp_path, path, {1: "A"}, dt.date(2026, 12, 1), meta={"elapsed": 60, "sure": {}})
    assert done["overtime"] is False


def test_history_lists_percent_per_topic_in_date_order(tmp_path):
    for i, (d, pts) in enumerate([("2026-12-01", 30), ("2026-12-08", 45)]):
        fullexam._append(tmp_path, "mocks.jsonl", {"date": d, "topic": "robotics", "n": 90, "right": pts, "full": True, "elapsed": 60, "mode": "mixed"})
    fullexam._append(tmp_path, "mocks.jsonl", {"date": "2026-12-09", "topic": "robotics", "n": 5, "right": 3, "full": False})
    assert fullexam.history(tmp_path) == {"robotics": [{"date": "2026-12-01", "percent": 33}, {"date": "2026-12-08", "percent": 50}]}


def test_history_skips_untimed_and_overtime_mocks(tmp_path):
    base = {"topic": "robotics", "n": 90, "right": 80, "full": True, "mode": "mixed"}
    fullexam._append(tmp_path, "mocks.jsonl", {**base, "date": "2026-12-01", "elapsed": 60})
    fullexam._append(tmp_path, "mocks.jsonl", {**base, "date": "2026-12-02"})
    fullexam._append(tmp_path, "mocks.jsonl", {**base, "date": "2026-12-03", "elapsed": 99999, "overtime": True})
    assert [r["date"] for r in fullexam.history(tmp_path)["robotics"]] == ["2026-12-01"]
