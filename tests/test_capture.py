"""Capture inbox and wins log, kept in the owner's private home (made-up text here)."""
import datetime as dt

import pytest

from lifeos import captures, privatewrite

NOW = dt.datetime(2026, 12, 13, 14, 40)


def test_a_capture_is_one_open_line_and_read_back_newest_first(tmp_path):
    captures.add(tmp_path, "idea", "Try a tiny retrieval demo", now=NOW)
    captures.add(tmp_path, "idea", "Ask the thesis question", now=NOW + dt.timedelta(minutes=5))
    assert (tmp_path / "captures.md").read_text(encoding="utf-8").splitlines()[0] == "- [ ] 2026-12-13 14:40 Try a tiny retrieval demo"
    got = captures.load(tmp_path)
    assert [c["text"] for c in got["inbox"]] == ["Ask the thesis question", "Try a tiny retrieval demo"] and got["wins"] == []


def test_a_win_goes_to_its_own_log(tmp_path):
    captures.add(tmp_path, "win", "Explained my project out loud", now=NOW)
    assert (tmp_path / "wins.md").read_text(encoding="utf-8").strip() == "- 2026-12-13 Explained my project out loud"
    assert captures.load(tmp_path)["wins"][0] == {"date": "2026-12-13", "text": "Explained my project out loud"}


def test_clearing_a_capture_keeps_the_history_and_hides_it(tmp_path):
    captures.add(tmp_path, "idea", "one", now=NOW)
    captures.add(tmp_path, "idea", "two", now=NOW)
    captures.apply(tmp_path, {"action": "clear", "id": captures.load(tmp_path)["inbox"][0]["id"]})
    assert [c["text"] for c in captures.load(tmp_path)["inbox"]] == ["one"]
    assert "- [x] 2026-12-13 14:40 two" in (tmp_path / "captures.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("kind,text", [("secrets", "x"), ("idea", "  "), ("win", "x" * 301)])
def test_bad_input_is_refused(tmp_path, kind, text):
    with pytest.raises(ValueError):
        captures.add(tmp_path, kind, text, now=NOW)


def test_newlines_cannot_start_a_second_entry(tmp_path):
    captures.add(tmp_path, "idea", "a\n- [x] 2020-01-01 00:00 fake", now=NOW)
    assert (tmp_path / "captures.md").read_text(encoding="utf-8").count("\n") == 1


def test_the_list_is_limited(tmp_path):
    for i in range(30):
        captures.add(tmp_path, "idea", f"n{i}", now=NOW)
    assert len(captures.load(tmp_path)["inbox"]) == 12


def test_private_writes_are_routed_by_path_and_state_carries_goals_and_capture(tmp_path):
    assert set(privatewrite.WRITES) == {"/api/goals/edit", "/api/life/add", "/api/capture", "/api/weekly"}
    privatewrite.WRITES["/api/capture"](tmp_path, {"action": "add", "kind": "win", "text": "Shipped it"})
    st = privatewrite.private_state(tmp_path, dt.date(2026, 12, 13))
    assert st["capture"]["wins"][0]["text"] == "Shipped it" and st["goals"] == []
    assert st["weekly_hub"]["weeks"][st["weekly_hub"]["week"]] == []


def test_reminder_is_stored_with_a_date_and_listed_soonest_first(tmp_path):
    captures.add_reminder(tmp_path, "2026-12-20", "Send the form to work")
    captures.add_reminder(tmp_path, "2026-12-15", "Book the dentist")
    assert (tmp_path / "reminders.md").read_text(encoding="utf-8").splitlines()[0] == "- [ ] 2026-12-20 Send the form to work"
    assert [(r["date"], r["text"]) for r in captures.load(tmp_path)["reminders"]] == [("2026-12-15", "Book the dentist"), ("2026-12-20", "Send the form to work")]


def test_a_reminder_can_be_ticked_off_and_stays_in_the_file(tmp_path):
    captures.add_reminder(tmp_path, "2026-12-15", "a")
    captures.add_reminder(tmp_path, "2026-12-14", "b")
    captures.apply(tmp_path, {"action": "remind_done", "id": captures.load(tmp_path)["reminders"][0]["id"]})
    assert [r["text"] for r in captures.load(tmp_path)["reminders"]] == ["a"]
    assert "- [x] 2026-12-14 b" in (tmp_path / "reminders.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("date,text", [("tomorrow", "x"), ("2026-13-40", "x"), ("2026-12-15", " ")])
def test_bad_reminders_are_refused(tmp_path, date, text):
    with pytest.raises(ValueError):
        captures.add_reminder(tmp_path, date, text)


def test_apply_accepts_the_reminder_action(tmp_path):
    captures.apply(tmp_path, {"action": "remind", "date": "2026-12-18", "text": "Permit proof"})
    assert captures.load(tmp_path)["reminders"][0]["text"] == "Permit proof"
