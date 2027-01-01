"""Private weekly schedule and time gates, with synthetic messages and fake delivery."""
import datetime as dt
import json

import pytest

from lifeos import captures, remindcloud, remindsend

TEXT = "Check fictional supplies"
WEEKLY = {
    "date": "2027-01-02", "text": TEXT, "not_before": "08:00", "repeat_weekly": True,
}


def install(home, rows):
    (home / "weekly-reminders.json").write_text(json.dumps({"version": 1, "weekly": rows}), encoding="utf-8")


def at(day, hour, minute=0):
    return dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hour, minute))


def test_snapshot_two_day_types_and_opt_out(tmp_path):
    captures.add_reminder(tmp_path, "2027-01-02", TEXT)
    install(tmp_path, [WEEKLY])
    assert remindcloud.snapshot(tmp_path) == [{"date": "2027-01-02", "text": TEXT}, WEEKLY]
    (tmp_path / "reminders-off").touch()
    assert remindcloud.snapshot(tmp_path) == []


@pytest.mark.parametrize("patch", [
    {"not_before": "25:00"}, {"not_before": "05:00"}, {"not_before": "22:00"},
    {"repeat_weekly": False}, {"date": "2027-02-31"}, {"text": " "},
])
def test_bad_private_schedule_is_rejected(tmp_path, patch):
    install(tmp_path, [dict(WEEKLY, **patch)])
    with pytest.raises(ValueError):
        remindcloud.snapshot(tmp_path)


def test_same_day_before_time_and_next_weeks(tmp_path):
    rows = [WEEKLY]
    assert remindsend.due(tmp_path, at("2027-01-02", 7, 59), [], rows=rows) == []
    first, = remindsend.due(tmp_path, at("2027-01-02", 8), [], rows=rows)
    assert remindsend.due(tmp_path, at("2027-01-03", 18), [], rows=rows) == []
    second, = remindsend.due(tmp_path, at("2027-01-09", 8), [first[0]], rows=rows)
    assert first[0] != second[0] and first[1] == second[1]
    assert remindsend.due(tmp_path, at("2026-12-26", 8), [], rows=rows) == []
    assert remindsend.due(tmp_path, at("2027-01-09", 8), [second[0]], rows=rows) == []


def test_sunday_evening_and_dated_fallback_dedup(tmp_path):
    evening = dict(WEEKLY, date="2027-01-03", not_before="18:00")
    assert remindsend.due(tmp_path, at("2027-01-03", 12), [], rows=[evening]) == []
    assert len(remindsend.due(tmp_path, at("2027-01-03", 18), [], rows=[evening])) == 1
    dated = {"date": WEEKLY["date"], "text": WEEKLY["text"]}
    sent = []
    remindsend.deliver(tmp_path, at("2027-01-02", 6), sent.append, rows=[dated])
    remindsend.deliver(tmp_path, at("2027-01-02", 8), sent.append, rows=[dated, WEEKLY])
    assert len(sent) == 1
    remindsend.deliver(tmp_path, at("2027-01-09", 8), sent.append, rows=[WEEKLY])
    assert len(sent) == 2


def test_dry_run_and_bad_timing_never_send(tmp_path):
    sent = []
    bad = dict(WEEKLY, not_before="bad")
    assert remindsend.due(tmp_path, at("2027-01-02", 8), [], rows=[bad]) == []
    assert remindsend.deliver(tmp_path, at("2027-01-02", 8), sent.append, rows=[WEEKLY], dry=True)
    assert not sent
    remindsend.deliver(tmp_path, at("2027-01-02", 8), sent.append, rows=[WEEKLY])
    remindsend.deliver(tmp_path, at("2027-01-02", 9), sent.append, rows=[WEEKLY])
    assert len(sent) == 1
