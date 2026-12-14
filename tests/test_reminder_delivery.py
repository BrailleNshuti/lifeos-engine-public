"""Telegram reminder delivery works without a browser or a real bot."""
import base64
import datetime as dt
import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest

from lifeos import captures, remindcloud, remindsend, telegram

NOW = dt.datetime(2000, 1, 2, 8)
TEXT = "Water the demo seedlings"


@pytest.fixture
def ready(tmp_path):
    captures.add_reminder(tmp_path, "2000-01-02", TEXT)
    return tmp_path


def delivery(home, send, **kw):
    return remindsend.deliver(home, NOW, send, **kw)


def test_overlapping_workers_and_a_later_run_only_send_once(ready):
    sent = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda _: delivery(ready, sent.append), range(2)))
    delivery(ready, sent.append)
    assert sent == ["⏰ Reminder: " + TEXT]


def test_a_lost_acknowledgement_is_never_retried(ready):
    sent = []

    def send(text):
        sent.append(text)
        raise TimeoutError

    delivery(ready, send)
    delivery(ready, sent.append)
    assert len(sent) == 1
    records = json.loads((ready / "logs/telegram-reminder-deliveries.json").read_text(encoding="utf-8"))
    assert [record["status"] for record in records.values()] == ["unconfirmed"]
    assert TEXT not in json.dumps(records)


def test_confirmed_telegram_rejection_can_retry_but_dry_run_does_not_consume(ready):
    sent = []
    assert len(delivery(ready, sent.append, dry=True)) == 1

    def rejected(text):
        raise remindsend.Rejected

    delivery(ready, rejected)
    delivery(ready, sent.append)
    assert len(sent) == 1


def test_no_delivery_without_a_durable_checkpoint(ready):
    sent = []

    def fail(_path):
        raise OSError("checkpoint unavailable")

    with pytest.raises(OSError, match="checkpoint unavailable"):
        delivery(ready, sent.append, checkpoint=fail)
    assert not sent


def test_an_existing_success_record_is_not_sent_again(ready):
    sent = []
    delivery(ready, sent.append, legacy=[{"t": "remindsent", "key": "2000-01-02|" + TEXT, "day": "2000-01-02"}])
    assert not sent


def test_invalid_dates_do_not_block_later_reminders(ready):
    (ready / "reminders.md").write_text(f"- [ ] 2000-01-00 Bad date\n- [ ] 2000-01-02 {TEXT}\n", encoding="utf-8")
    sent = []
    delivery(ready, sent.append)
    assert sent == ["⏰ Reminder: " + TEXT]


def test_publisher_uploads_only_open_reminders_and_skips_an_identical_snapshot(ready, monkeypatch):
    captures.add(ready, "idea", "This is not a reminder")
    captures.add_reminder(ready, "2000-01-03", "Already complete")
    captures.apply(ready, {"action": "remind_done", "id": captures.reminder_rows(ready)[1]["id"]})
    published = {"sha": "example", "content": "W10="}
    uploads = []

    def api(path, payload=None):
        if "/contents/" not in path:
            return {"private": True}
        if payload:
            uploads.append(payload)
            published["content"] = payload["content"]
        return published

    monkeypatch.setattr(remindcloud, "_api", api)
    assert remindcloud.publish(ready, "demo/private-data") is True
    assert remindcloud.publish(ready, "demo/private-data") is False
    assert json.loads(base64.b64decode(uploads[0]["content"])) == [{"date": "2000-01-02", "text": TEXT}]
    (ready / "reminders-off").touch()
    assert remindcloud.publish(ready, "demo/private-data") is True
    assert json.loads(base64.b64decode(uploads[1]["content"])) == []


def test_publisher_refuses_public_repository_before_loading_any_reminders(ready, monkeypatch):
    calls = []

    def public(path, payload=None):
        calls.append(path)
        return {"private": False}

    monkeypatch.setattr(remindcloud, "_api", public)
    with pytest.raises(ValueError, match="private GitHub repository"):
        remindcloud.publish(ready, "demo/public-data")
    assert calls == ["repos/demo/public-data"]


def test_telegram_requires_a_confirmation_and_distinguishes_explicit_rejections():
    response = {}

    def call(method, **params):
        assert method == "sendMessage" and params == {"chat_id": 25, "text": TEXT}
        return response

    with pytest.raises(ValueError, match="did not confirm"):
        remindsend.send_message(call, 25, TEXT)
    response.update(ok=False, error_code=429)
    with pytest.raises(remindsend.Rejected):
        remindsend.send_message(call, 25, TEXT)
    response.update(ok=True, result={"message_id": 58})
    remindsend.send_message(call, 25, TEXT)


def test_reminder_outage_does_not_stop_the_rest_of_the_hourly_job(ready, monkeypatch):
    sent = []

    def offline(*args):
        raise OSError("Temporary queue outage")

    class Api:
        def send(self, text, **kwargs):
            sent.append(text)

        def updates(self, offset):
            return []

    monkeypatch.setattr(telegram, "_send_reminders", offline)
    telegram.tick(ready, Api(), 1, NOW)
    assert sent
    assert any(event.get("t") == "reminderror" for event in telegram.read_events(ready))


@pytest.mark.skipif(shutil.which("git") is None, reason="Git is required for cloud checkpoint integration")
def test_git_cloud_worker_catches_up_once_from_two_fresh_checkouts(tmp_path, monkeypatch):
    remote, seed, first, second = [tmp_path / name for name in ("remote.git", "seed", "first", "second")]
    git(tmp_path, "init", "--bare", str(remote))
    git(tmp_path, "clone", str(remote), str(seed))
    git(seed, "checkout", "-b", "telegram-logs")
    (seed / "now.md").write_text("# Test\n", encoding="utf-8")
    git(seed, "add", "now.md")
    git(seed, "commit", "-m", "Seed synthetic data")
    git(seed, "push", "origin", "telegram-logs")
    captures.add_reminder(seed, "2000-01-02", TEXT)
    queue = remindcloud.snapshot(seed)
    git(seed, "checkout", "-b", "telegram-reminders")
    (seed / "reminders.json").write_text(json.dumps(queue), encoding="utf-8")
    git(seed, "add", "reminders.json")
    git(seed, "commit", "-m", "Publish synthetic queue")
    git(seed, "push", "origin", "telegram-reminders")
    for folder in (first, second):
        git(tmp_path, "clone", "--branch", "telegram-logs", str(remote), str(folder))
        git(folder, "config", "user.name", "Demo Owner")
        git(folder, "config", "user.email", "demo@example.org")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_WORKFLOW", "telegram-hourly")
    sent = []

    def accept_then_lose_ack(text):
        sent.append(text)
        raise TimeoutError

    telegram._send_reminders(first, accept_then_lose_ack, [], NOW)
    git(second, "pull", "--ff-only")
    telegram._send_reminders(second, sent.append, [], NOW)
    assert sent == ["⏰ Reminder: " + TEXT]
    assert TEXT not in (second / "logs/telegram-reminder-deliveries.json").read_text(encoding="utf-8")


def git(folder, *args):
    subprocess.run(["git", "-c", "user.name=Demo Owner", "-c", "user.email=demo@example.org", *args],
                   cwd=folder, capture_output=True, check=True, timeout=30)
