import datetime as dt

from lifeos import captures, remindsend, telegram


class Api:
    def __init__(self):
        self.sent = []

    def send(self, text, **kw):
        self.sent.append(text)

    def updates(self, offset):
        return []


def at(h, d=14):
    return dt.datetime(2026, 12, d, h, 5)


def test_a_reminder_due_today_is_due_in_daytime(tmp_path):
    captures.add_reminder(tmp_path, "2026-12-14", "Book the dentist")
    assert [t for _, t in remindsend.due(tmp_path, at(9), [])] == ["⏰ Reminder: Book the dentist"]


def test_future_done_and_quiet_hours_are_not_sent(tmp_path):
    captures.add_reminder(tmp_path, "2026-12-20", "later")
    captures.add_reminder(tmp_path, "2026-12-14", "now")
    assert remindsend.due(tmp_path, at(23), []) == [] and remindsend.due(tmp_path, at(5), []) == []
    assert [t for _, t in remindsend.due(tmp_path, at(8), [])] == ["⏰ Reminder: now"]


def test_an_overdue_reminder_is_sent_once_and_marked_late(tmp_path):
    captures.add_reminder(tmp_path, "2026-12-12", "old")
    (key, text), = remindsend.due(tmp_path, at(9), [])
    assert "overdue" in text and remindsend.due(tmp_path, at(10), [key]) == []


def test_at_most_four_a_day(tmp_path):
    for n in range(7):
        captures.add_reminder(tmp_path, "2026-12-14", f"r{n}")
    assert len(remindsend.due(tmp_path, at(9), [])) == 4
    assert remindsend.due(tmp_path, at(9), ["k1", "k2", "k3"]) and len(remindsend.due(tmp_path, at(9), ["k1", "k2", "k3"])) == 1


def test_the_off_switch_stops_everything(tmp_path):
    captures.add_reminder(tmp_path, "2026-12-14", "x")
    (tmp_path / "reminders-off").write_text("off\n", encoding="utf-8")
    assert remindsend.due(tmp_path, at(9), []) == []


def test_tick_sends_to_the_one_chat_and_does_not_repeat(tmp_path):
    captures.add_reminder(tmp_path, "2026-12-14", "Permit proof")
    api = Api()
    telegram.tick(tmp_path, api, 1, at(8))
    telegram.tick(tmp_path, api, 1, at(9))
    assert sum("Permit proof" in s for s in api.sent) == 1


def test_dry_run_records_but_sends_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("LIFEOS_REMIND_DRY", "1")
    captures.add_reminder(tmp_path, "2026-12-14", "Permit proof")
    api = Api()
    telegram.tick(tmp_path, api, 1, at(8))
    assert not any("Permit proof" in s for s in api.sent)
    assert any(e["t"] == "reminddry" for e in telegram.read_events(tmp_path))
