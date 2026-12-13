"""A skipped question is neither right nor wrong for focus, the scorecard or the evening score."""
import json

from lifeos import eventlog, focus


def _write(home, rows):
    (home / "logs").mkdir(parents=True, exist_ok=True)
    (home / "logs" / "hourly.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_event_reader_drops_skip_answers(tmp_path):
    _write(tmp_path, [{"t": "answered", "at": "2026-12-12T10:00", "qid": "a", "topic": "sql", "ok": False, "skipped": True},
                      {"t": "answered", "at": "2026-12-12T10:01", "qid": "b", "topic": "sql", "ok": True}])
    rows = [json.loads(x) for x in eventlog.lines(tmp_path)]
    assert [r["qid"] for r in rows] == ["b"]


def test_skips_do_not_lower_focus_accuracy(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "exams.md").write_text("- 2027-03-02 | sql | exam\n", encoding="utf-8")
    import datetime as dt
    _write(tmp_path, [{"t": "answered", "at": "2026-12-12T10:00", "qid": f"s{i}", "topic": "sql", "ok": False, "skipped": True} for i in range(3)])
    row = focus.ranked(tmp_path, dt.date(2026, 12, 13))[0]
    assert row["answers"] == 0


def test_drill_start_next_opens_the_drill_tab_with_the_topic():
    from lifeos import drillui
    body = drillui.DRILL_JS.split("function startNext(", 1)[1].split("\nasync function ", 1)[0]
    assert "setTab('drill')" in body and "d.topic" in body


def test_quiz_topic_match_ignores_case(tmp_path):
    from lifeos import quizbank
    q = quizbank.make_quiz(tmp_path, "quiz", topic="SQL", seed=1)
    assert all(x["topic"].lower() == "sql" for x in q["questions"])
