"""The Cockpit's exam radar: dated courses, days left and weak spots from life/exams.md. Made-up data only."""
import json

from lifeos import clock, cockpit


def test_radar_rows_come_from_exams_and_answers(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "logs").mkdir()
    today = clock.today()
    soon, later = today.replace(year=today.year + 1, month=3, day=12), today.replace(year=today.year + 1, month=8, day=27)
    (tmp_path / "life" / "exams.md").write_text(f"- {soon} | alpha | exam | 2\n- {later} | beta | case\n", encoding="utf-8")
    (tmp_path / "logs" / "hourly.jsonl").write_text(json.dumps({"t": "answered", "at": f"{today}T09:00", "qid": "q1", "topic": "alpha", "ok": False}) + "\n", encoding="utf-8")
    rows = cockpit.exam_radar(tmp_path)
    assert [r["topic"] for r in rows] == ["alpha", "beta"]
    assert rows[0]["days_left"] == (soon - today).days and rows[0]["answers"] == 1 and rows[0]["right"] == 0
    assert set(rows[0]) >= {"topic", "kind", "date", "approx", "days_left", "score", "answers", "right"}


def test_radar_is_empty_without_exams(tmp_path):
    assert cockpit.exam_radar(tmp_path) == []
