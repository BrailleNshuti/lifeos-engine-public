import datetime as dt
from lifeos import applications as pipeline

TODAY = dt.date(2026, 12, 13)


def _home(tmp_path, text):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "applications.md").write_text(text, encoding="utf-8")
    return tmp_path


def test_missing_file_gives_empty_summary(tmp_path):
    s = pipeline.summary(tmp_path, TODAY)
    assert s["rows"] == [] and s["counts"] == {} and s["due"] == []


def test_rows_sorted_by_date_with_days_left(tmp_path):
    home = _home(tmp_path, "- 2027-01-15 | masters | Example Uni MSc | todo | order transcript\n"
                           "- 2026-12-20 | job | Example GmbH Werkstudent | applied | follow up\n"
                           "not a row\n")
    s = pipeline.summary(home, TODAY)
    assert [r["item"] for r in s["rows"]] == ["Example GmbH Werkstudent", "Example Uni MSc"]
    assert s["rows"][0]["days_left"] == 7
    assert s["counts"] == {"applied": 1, "todo": 1}


def test_due_lists_open_rows_within_14_days_and_overdue(tmp_path):
    home = _home(tmp_path, "- 2026-12-10 | job | A | applied | chase\n- 2026-12-25 | job | B | todo | x\n"
                           "- 2027-02-01 | job | C | todo | y\n- 2026-12-11 | job | D | rejected | -\n")
    due = pipeline.summary(home, TODAY)["due"]
    assert [r["item"] for r in due] == ["A", "B"] and due[0]["days_left"] == -3


def test_private_looking_text_is_dropped(tmp_path):
    home = _home(tmp_path, "- 2026-12-20 | job | X | todo | " + "pass" + "word: hunter2abc\n")
    assert pipeline.summary(home, TODAY)["rows"] == []


def test_cockpit_data_and_today_card(tmp_path):
    from lifeos import cockpit, cockpit_page
    home = _home(tmp_path, "- 2026-12-20 | job | Example GmbH | applied | follow up\n")
    assert cockpit.build_cockpit_data(home)["applications"]["due"][0]["item"] == "Example GmbH"
    assert "function dueCard(" in open(cockpit_page.__file__, encoding="utf-8").read()


def test_morning_plan_lists_due_rows(tmp_path):
    import datetime as dt
    from lifeos import telegram
    home = _home(tmp_path, "- 2026-12-15 | masters | Example Uni MSc | todo | order transcript\n- 2027-03-01 | job | Later | todo | x\n")
    text = telegram._plan_text(home, dt.datetime(2026, 12, 13, 6, 0))
    assert "Example Uni MSc: in 2 days · order transcript" in text and "Later" not in text
