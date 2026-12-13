"""The Cockpit's exam radar: dated courses, days left and weak spots from life/exams.md. Made-up data only."""
import datetime as dt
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


def test_cockpit_sprint_requires_coverage_and_confirmed_written_date(tmp_path):
    (tmp_path / "life").mkdir()
    today = clock.today()
    tomorrow = today + dt.timedelta(days=1)
    two_days = today + dt.timedelta(days=2)
    exams = tmp_path / "life" / "exams.md"
    exams.write_text(f"- {today} | uncovered-topic | written-exam | 3 | booked\n"
                     f"- {tomorrow} | sql | written-exam | 2 | target\n", encoding="utf-8")
    initial = cockpit.build_cockpit_data(tmp_path)
    assert initial["sprint"] is None
    assert {row["status"] for row in initial["exam_radar"]} == {"target", "booked"}
    with exams.open("a", encoding="utf-8") as handle:
        handle.write(f"- {two_days} | sql | written-exam | booked\n")
    assert cockpit.build_cockpit_data(tmp_path)["sprint"] == {
        "topic": "sql", "days_left": 2, "date": two_days.isoformat(),
    }
