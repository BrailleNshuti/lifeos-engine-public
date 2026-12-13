import datetime as dt

from lifeos import appplan

TODAY = dt.date(2026, 12, 13)


def _home(tmp_path, lines):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "applications.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tmp_path


def test_needs_parse():
    assert appplan.needs("needs: copies 21d; letters 30d") == [("copies", 21), ("letters", 30)]
    assert appplan.needs("send form") == []


def test_plan_counts_back_from_the_deadline(tmp_path):
    home = _home(tmp_path, ["- 2027-01-15 | masters | Example MSc | todo | needs: copies 21d; letters 30d",
                            "- 2027-01-15 | masters | Closed one | done | needs: copies 21d",
                            "- 2027-03-01 | job | Role | todo | call them"])
    steps = appplan.plan(home, TODAY)
    assert [(s["what"], s["start_by"], s["late"]) for s in steps] == [("letters", "2026-12-16", False), ("copies", "2026-12-25", False)]
    assert steps[0]["days_to_start"] == 3


def test_plan_marks_late_steps(tmp_path):
    home = _home(tmp_path, ["- 2026-12-20 | masters | Example MSc | todo | needs: letters 30d"])
    assert appplan.plan(home, TODAY)[0]["late"] is True


def test_plan_empty_without_file(tmp_path):
    assert appplan.plan(tmp_path, TODAY) == []
