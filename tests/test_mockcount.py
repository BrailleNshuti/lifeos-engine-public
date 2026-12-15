"""One rule for which mocks count: readiness, history and the grade forecast must agree on the same rows. Made-up data only."""
import datetime as dt
import json
import re

from lifeos import brain, fullexam, lessonplan, mockcount

FULL = {"topic": "robotics", "full": True, "mode": "mixed", "mini": False, "n": 90, "elapsed": 3000, "overtime": False,
        "parts": {"A multiple choice": [40, 42], "C written": [20, 28]}}


def _write(tmp_path, rows):
    (tmp_path / "logs").mkdir(exist_ok=True)
    (tmp_path / "logs" / "mocks.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")


def _mixed_fixture():
    return [
        {**FULL, "date": "2026-12-15", "right": 88, "assumed": True},                 # pooled: counts, indicative
        {**FULL, "date": "2026-12-16", "right": 89, "assumed": True},
        {**FULL, "date": "2026-12-17", "right": 87, "assumed": False},
        {**FULL, "date": "2026-12-18", "right": 90, "mini": True, "full": False, "mode": "mini", "n": 15},  # mini: never
        {**FULL, "date": "2026-12-19", "right": 60, "full": False, "mode": "practice", "n": 20},             # MC-only practice
        {**FULL, "date": "2026-12-20", "right": 10, "overtime": True},                                       # overtime
        {**FULL, "date": "2026-12-21", "right": 10, "elapsed": None},                                        # untimed
        {"date": "2026-12-14", "topic": "robotics", "n": 20, "right": 19, "brier": 0.1},                     # quiz sheet, no paper
    ]


def test_readiness_history_and_forecast_count_the_same_mocks(tmp_path, capsys):
    _write(tmp_path, _mixed_fixture())
    pcts = lessonplan.mock_percents(tmp_path, "robotics")
    assert pcts == [97.8, 98.9, 96.7]
    assert [r["percent"] for r in fullexam.history(tmp_path)["robotics"]] == [int(p) for p in pcts]
    brain.forecast(tmp_path, dt.date(2026, 12, 22))
    out = capsys.readouterr().out
    lo, hi = max(0, min(pcts) - 5), min(100, max(pcts) + 5)
    assert f"{int(lo)}-{int(hi)}%" in out and "Indicative: pooled practice questions" in out


def test_forecast_count_matches_readiness_below_three(tmp_path, capsys):
    rows = _mixed_fixture()
    rows[2]["overtime"] = True
    _write(tmp_path, rows)
    n = len(lessonplan.mock_percents(tmp_path, "robotics"))
    brain.forecast(tmp_path, dt.date(2026, 12, 22))
    assert re.search(rf"robotics: hidden until 3 mock exams \({n} so far", capsys.readouterr().out) and n == 2


def test_one_filter_decides_every_row():
    for row in _mixed_fixture():
        expected = row["date"] in ("2026-12-15", "2026-12-16", "2026-12-17")
        assert mockcount.counts(row) is expected, row["date"]


OLD_POOL = {"date": "2026-12-15", "topic": "database", "n": 60, "right": 59, "brier": None, "free": 0, "full": True, "mini": False,
            "elapsed": 4000, "overtime": False, "parts": {"A multiple choice": [59, 60]}}  # 20-question pool sheet, old format
OLD_MIXED = {"date": "2026-12-13", "topic": "database", "n": 90, "right": 88, "full": True, "elapsed": 4000, "overtime": False,
             "parts": {"A multiple choice": [42, 42], "B SQL": [20, 20], "C written": [26, 28]}}


def test_old_multiple_choice_only_pool_sheets_are_reported_not_hidden(tmp_path, capsys):
    _write(tmp_path, [OLD_MIXED, OLD_POOL, {**OLD_POOL, "date": "2026-12-16"}])
    assert lessonplan.mock_percents(tmp_path, "database") == [97.8]  # the old complete paper still counts
    assert mockcount.legacy_skipped(tmp_path, "database") == 2
    out = "\n".join(lessonplan.mock_lines(tmp_path, dt.date(2026, 12, 20), []))
    assert "database" in out and "2 earlier multiple-choice-only sheets not counted" in out
    brain.forecast(tmp_path, dt.date(2026, 12, 20))
    assert "(1 so far; 2 earlier multiple-choice-only sheets not counted)" in capsys.readouterr().out


def test_no_note_without_old_sheets(tmp_path):
    _write(tmp_path, [OLD_MIXED, {**FULL, "topic": "database", "date": "2026-12-17", "right": 80, "parts": {"A multiple choice": [80, 90]}}])
    assert mockcount.legacy_skipped(tmp_path, "database") == 0
    assert "not counted" not in "\n".join(lessonplan.mock_lines(tmp_path, dt.date(2026, 12, 20), []))
