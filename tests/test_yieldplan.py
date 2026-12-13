import datetime as dt
import json

from lifeos import yieldplan

TODAY = dt.date(2026, 12, 13)


def _home(tmp_path, mocks, misses=()):
    (tmp_path / "life").mkdir()
    (tmp_path / "logs").mkdir()
    (tmp_path / "life" / "exams.md").write_text("- 2027-03-02 | database | exam\n- 2027-03-02 | networks | exam\n", encoding="utf-8")
    (tmp_path / "logs" / "mocks.jsonl").write_text("\n".join(json.dumps(r) for r in mocks) + "\n", encoding="utf-8")
    (tmp_path / "logs" / "misses.jsonl").write_text("\n".join(json.dumps(r) for r in misses) + "\n", encoding="utf-8")
    return tmp_path


def test_weakest_part_and_missing_concepts_decide(tmp_path):
    home = _home(tmp_path, [
        {"date": "2026-12-10", "topic": "database", "n": 90, "right": 63, "full": True, "parts": {"A": [24, 42], "C": [4, 28]}},
        {"date": "2026-12-10", "topic": "networks", "n": 90, "right": 63, "full": True, "parts": {"A": [30, 42], "C": [20, 28]}}],
        [{"date": "2026-12-11", "topic": "database", "cause": "concept", "rule": "missing:normalisation"},
         {"date": "2026-12-11", "topic": "database", "cause": "concept", "rule": "missing:normalisation"},
         {"date": "2026-12-11", "topic": "database", "cause": "concept", "rule": "missing:acid"}])
    best = yieldplan.best_hour(home, TODAY)
    assert best["topic"] == "database" and best["part"] == "C" and best["gain"] == 24 and best["concepts"][0] == "normalisation"


def test_none_without_mock_history(tmp_path):
    home = _home(tmp_path, [])
    assert yieldplan.best_hour(home, TODAY) is None


def test_morning_plan_names_the_best_hour(tmp_path):
    from lifeos import telegram
    home = _home(tmp_path, [{"date": "2026-12-10", "topic": "database", "n": 90, "right": 60, "full": True, "parts": {"C": [4, 28]}}])
    assert "Best next hour: database, part C (about 24 points to win" in telegram._plan_text(home, dt.datetime(2026, 12, 13, 6, 0))


def test_topic_case_does_not_matter_and_fresh_mocks_count_more(tmp_path):
    home = _home(tmp_path, [{"date": "2026-10-01", "topic": "Database", "n": 90, "right": 40, "full": True, "parts": {"C": [0, 28]}},
                            {"date": "2026-12-12", "topic": "networks", "n": 90, "right": 40, "full": True, "parts": {"C": [10, 28]}}])
    best = yieldplan.best_hour(home, TODAY)
    assert best["topic"] == "networks"  # the 2.5-month-old mock of Database is discounted
    only = _home(tmp_path / "b", [{"date": "2026-12-12", "topic": "Database", "n": 90, "right": 40, "full": True, "parts": {"C": [0, 28]}}]) if (tmp_path / "b").mkdir() is None else None
    assert yieldplan.best_hour(only, TODAY)["topic"] == "database"
