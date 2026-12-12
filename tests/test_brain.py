"""The brain: computed questions, mock exams, miss causes and the honest forecast. Made-up data only."""
import datetime as dt
import json
from types import SimpleNamespace

from lifeos import brain

DAY = dt.date(2026, 12, 12)


def _home(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "logs").mkdir()
    (tmp_path / "life" / "hourly.md").write_text("# bank\n", encoding="utf-8")
    (tmp_path / "life" / "exams.md").write_text("- 2027-03-12 | robotics | exam | 2\n- 2027-03-12 | adspl | case | 2\n", encoding="utf-8")
    return tmp_path


def _args(action, **kw):
    base = dict(action=action, arg=None, answers=None, topic="robotics", count=6, seed=1)
    return SimpleNamespace(**{**base, **kw})


def test_gen_add_files_distinct_questions_and_never_twice(tmp_path, capsys):
    home = _home(tmp_path)
    assert brain.run(_args("gen", arg="add"), home, DAY) == 0
    text = (home / "life" / "hourly.md").read_text(encoding="utf-8")
    assert text.count("- robotics |") == 6 and "# brain 2026-12-12" in text
    brain.run(_args("gen", arg="add"), home, DAY)
    assert (home / "life" / "hourly.md").read_text(encoding="utf-8").count("- robotics |") == 6  # same seed: duplicates rejected
    assert "added 0" in capsys.readouterr().out


def test_gen_without_a_topic_follows_the_focus_brain(tmp_path, capsys):
    home = _home(tmp_path)
    assert brain.run(_args("gen", topic=None, count=2), home, DAY) == 0
    assert capsys.readouterr().out.split(" | ")[0] in ("robotics", "adspl")
    assert brain.run(_args("gen", topic="philosophy"), home, DAY) == 1


def test_mock_round_trip_marks_and_logs_with_calibration(tmp_path, capsys):
    home = _home(tmp_path)
    assert brain.run(_args("mock"), home, DAY) == 0
    sheet = home / "reviews" / "mock-robotics-2026-12-12.md"
    info = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
    assert "A)" in sheet.read_text(encoding="utf-8") and "minutes" in sheet.read_text(encoding="utf-8")
    wrong = {"A": "B"}
    answers = "\n".join(f"{n} {wrong.get(l, 'A') if n == '1' else l} 3" for n, l in info["key"].items())
    (tmp_path / "ans.txt").write_text(answers, encoding="utf-8")
    capsys.readouterr()
    assert brain.run(_args("mock", arg=str(sheet), answers=str(tmp_path / "ans.txt")), home, DAY) == 0
    out = capsys.readouterr().out
    assert "robotics: 5 of 6" in out and "illusion of knowing" in out and "forge miss robotics" in out
    row = json.loads((home / "logs" / "mocks.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["right"] == 5 and row["n"] == 6 and row["brier"] > 0


def test_miss_records_causes_and_names_the_biggest(tmp_path, capsys):
    home = _home(tmp_path)
    for cause in ("slip", "slip", "concept"):
        brain.run(_args("miss", arg="robotics", answers=cause), home, DAY)
    assert "Biggest cause: slip" in capsys.readouterr().out
    assert brain.run(_args("miss", arg="robotics", answers="lazy"), home, DAY) == 1


def test_forecast_stays_hidden_until_three_mocks_then_gives_a_range(tmp_path, capsys):
    home = _home(tmp_path)
    for right in (14, 16):
        brain._append(home, "mocks.jsonl", {"date": "2026-12-01", "topic": "robotics", "n": 20, "right": right, "brier": 0.1})
    brain.forecast(home, DAY)
    assert "hidden until 3 mock exams (2 so far)" in capsys.readouterr().out
    brain._append(home, "mocks.jsonl", {"date": "2026-12-08", "topic": "robotics", "n": 20, "right": 15, "brier": 0.1})
    brain.forecast(home, DAY)
    out = capsys.readouterr().out
    assert "65-85%" in out and "grade 1.7 to 3.0" in out and "above the 2.3 target" in out


def test_grade_table():
    assert brain.grade_for(96) == 1.0 and brain.grade_for(75) == 2.3 and brain.grade_for(49) == 5.0
