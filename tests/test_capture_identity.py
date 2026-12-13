"""Regression coverage for stale Cockpit views and retrying an interrupted conversion."""
import datetime as dt

import pytest

from lifeos import captures, privatewrite, tasks

NOW = dt.datetime(2000, 1, 1, 12, 0)
write = privatewrite.WRITES["/api/capture"]


def test_capture_action_keeps_target_when_new_items_arrive(tmp_path):
    captures.add(tmp_path, "idea", "First idea", now=NOW)
    original = captures.load(tmp_path)["inbox"][0]["id"]
    captures.add(tmp_path, "idea", "Another idea", now=NOW)
    write(tmp_path, {"action": "clear", "id": original})
    write(tmp_path, {"action": "clear", "id": original})
    assert [row["text"] for row in captures.load(tmp_path)["inbox"]] == ["Another idea"]


def test_reminder_id_survives_sorting_and_distinguishes_identical_rows(tmp_path):
    for _ in range(2):
        captures.add_reminder(tmp_path, "2000-01-03", "Pack lunch")
    first, second = captures.load(tmp_path)["reminders"]
    assert first["id"] != second["id"]
    captures.add_reminder(tmp_path, "2000-01-02", "Set an alarm")
    write(tmp_path, {"action": "remind_done", "id": first["id"]})
    assert [row["id"] for row in captures.load(tmp_path)["reminders"]][1:] == [second["id"]]


def test_conversion_reconciles_a_failed_capture_write(tmp_path, monkeypatch):
    captures.add(tmp_path, "idea", "Try a tiny data model", now=NOW)
    captured = captures.load(tmp_path)["inbox"][0]["id"]
    payload = {"action": "convert", "id": captured}
    original_write = captures.atomic_write_bytes

    def fail_when_closing(path, *args):
        if path.name == "captures.md":
            raise OSError("Temporary write failure")
        return original_write(path, *args)

    with monkeypatch.context() as patch:
        patch.setattr(captures, "atomic_write_bytes", fail_when_closing)
        with pytest.raises(OSError):
            write(tmp_path, payload)

    assert len(tasks.list_tasks(tmp_path)) == 1
    assert captures.load(tmp_path)["inbox"]
    result = write(tmp_path, payload)
    assert write(tmp_path, payload) == result
    assert not captures.load(tmp_path)["inbox"]
    assert [task["goal"] for task in tasks.list_tasks(tmp_path)] == ["Try a tiny data model"]


def test_old_index_requests_ask_for_refresh_instead_of_mutating_new_rows(tmp_path):
    captures.add(tmp_path, "idea", "First idea", now=NOW)
    with pytest.raises(ValueError, match="Refresh"):
        write(tmp_path, {"action": "clear", "index": 0})
    assert captures.load(tmp_path)["inbox"]
