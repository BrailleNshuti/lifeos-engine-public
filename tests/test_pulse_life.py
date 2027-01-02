"""Hourly pulse (question of the hour, calendar file, plain-file answers) and the Life plan files."""
import datetime as dt
import shutil

import pytest

from lifeos import cockpit, life, pulse
from lifeos.cli import main


def test_default_pulse_runs_from_seven_to_ten_at_night(tmp_path):
    slots = pulse.load_pulse(tmp_path)
    assert [h for h, _ in slots] == list(range(7, 23))
    assert all(q.endswith("?") or q.endswith(".") for _, q in slots)


def test_pulse_file_overrides_defaults_and_skips_bad_lines(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "pulse.md").write_text(
        "# my questions\n07:00 | Up at 5?\nnonsense\n25:00 | bad hour\n09:30 | half past is ignored\n21:00 | Tomorrow set?\n",
        encoding="utf-8")
    assert pulse.load_pulse(tmp_path) == [(7, "Up at 5?"), (21, "Tomorrow set?")]


def test_question_for_picks_current_hour_and_none_outside_window(tmp_path):
    day = dt.date(2026, 12, 1)
    assert pulse.question_for(tmp_path, dt.datetime.combine(day, dt.time(6, 59))) is None
    assert pulse.question_for(tmp_path, dt.datetime.combine(day, dt.time(7, 5)))[0] == 7
    assert pulse.question_for(tmp_path, dt.datetime.combine(day, dt.time(22, 40)))[0] == 22
    assert pulse.question_for(tmp_path, dt.datetime.combine(day, dt.time(23, 1))) is None


def test_ics_has_one_daily_event_per_slot_with_alarm(tmp_path):
    ics = pulse.render_ics(tmp_path, today=dt.date(2026, 12, 1))
    assert ics.startswith("BEGIN:VCALENDAR\r\n") and ics.endswith("END:VCALENDAR\r\n")
    assert ics.count("BEGIN:VEVENT") == 16 and ics.count("RRULE:FREQ=DAILY") == 16
    assert ics.count("BEGIN:VALARM") == 16
    assert "DTSTART:20261201T070000" in ics and "DTSTART:20261201T220000" in ics
    assert all(len(line.encode("utf-8")) <= 75 for line in ics.split("\r\n"))


def test_ics_escapes_special_characters(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "pulse.md").write_text("07:00 | Up, fed; ready?\n", encoding="utf-8")
    assert "SUMMARY:Up\\, fed\\; ready?" in pulse.render_ics(tmp_path, today=dt.date(2026, 12, 1)).replace("\r\n ", "")


def test_log_pulse_appends_a_plain_line_with_the_question(tmp_path):
    now = dt.datetime(2026, 12, 1, 9, 14)
    line = pulse.log_pulse(tmp_path, "yes, German vocab started", now=now)
    text = (tmp_path / "logs" / "pulse.md").read_text(encoding="utf-8")
    assert line in text and text.startswith("# Pulse answers")
    assert "2026-12-01 09:14" in text and "yes, German vocab started" in text


def test_log_pulse_refuses_empty_long_and_private_answers(tmp_path):
    now = dt.datetime(2026, 12, 1, 9, 14)
    with pytest.raises(ValueError):
        pulse.log_pulse(tmp_path, "   ", now=now)
    with pytest.raises(ValueError):
        pulse.log_pulse(tmp_path, "x" * 201, now=now)
    with pytest.raises(ValueError):
        pulse.log_pulse(tmp_path, "my IBAN is " + "DE89" + "370400440532013000", now=now)


def test_cli_pulse_prints_question_and_writes_ics(tmp_path, capsys):
    assert main(["--home", str(tmp_path), "pulse", "--ics", str(tmp_path / "pulse.ics")]) == 0
    assert (tmp_path / "pulse.ics").read_text(encoding="utf-8").count("BEGIN:VEVENT") == 16
    assert main(["--home", str(tmp_path), "pulse", "--answer", "done", "--at", "2026-12-01T09:14"]) == 0
    assert "done" in (tmp_path / "logs" / "pulse.md").read_text(encoding="utf-8")


def test_life_files_load_into_plain_structures(tmp_path):
    d = tmp_path / "life"
    d.mkdir()
    (d / "gym.md").write_text("- Mon: Legs\n- Tue: Back and biceps\n- Sat: Rest\n", encoding="utf-8")
    (d / "week.md").write_text("- 05:00 Wake, water, bag\n- 06:00 Gym\n", encoding="utf-8")
    (d / "meals.md").write_text("- Sunday prep: rice, chicken, lentils\n- Breakfast: oats and eggs\n", encoding="utf-8")
    (d / "groceries.md").write_text("- [ ] Eggs\n- [x] Rice\n- Oats\n", encoding="utf-8")
    plan = life.load_life(tmp_path)
    assert plan["gym"]["Mon"] == "Legs" and plan["gym"]["Sat"] == "Rest"
    assert plan["schedule"][0] == {"time": "05:00", "what": "Wake, water, bag"}
    assert plan["meals"][0] == {"name": "Sunday prep", "detail": "rice, chicken, lentils"}
    assert plan["groceries"] == [{"item": "Eggs", "done": False}, {"item": "Rice", "done": True}, {"item": "Oats", "done": False}]


def test_life_missing_files_are_empty_not_errors(tmp_path):
    assert life.load_life(tmp_path) == {"gym": {}, "schedule": [], "meals": [], "groceries": [], "classes": []}


@pytest.fixture
def home(tmp_path, demo):
    target = tmp_path / "home"
    shutil.copytree(demo, target)
    return target


def test_cockpit_data_carries_life_pulse_and_checkin_dates(home):
    from lifeos.log import log_health
    log_health(home, "7", "yes", "4", note="ok", date="2026-11-30")
    data = cockpit.build_cockpit_data(home, week="2026-W49")
    assert "gym" in data["life"] and len(data["pulse"]["slots"]) == 16
    assert "2026-11-30" in data["week"]["health"]["dates"]


def test_load_life_reads_class_days(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "classes.md").write_text(
        "---\nname: classes\n---\n# Classes\n- 2026-12-04 Fri: 13:15-18:15 Neural Nets and Deep Learning\n- not a class line\n- 2026-12-07 Mon: 09:00-12:15 Robotics\n",
        encoding="utf-8",
    )
    classes = life.load_life(tmp_path)["classes"]
    assert classes == [
        {"date": "2026-12-04", "what": "13:15-18:15 Neural Nets and Deep Learning"},
        {"date": "2026-12-07", "what": "09:00-12:15 Robotics"},
    ]


def test_cockpit_page_shows_class_days():
    from lifeos import captureui
    assert "(life.classes||[]).filter(c=>c.date===date)" in captureui.CAPTURE_JS
    assert "No class listed for this date." in captureui.CAPTURE_JS
