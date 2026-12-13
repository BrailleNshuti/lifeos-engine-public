"""One read-only view of committed Telegram evidence, using a disposable history."""
import json
import subprocess
from datetime import date

from lifeos import eventlog, scorecard, skillproof


def test_fetched_continuation_does_not_hide_behind_stale_local_log(tmp_path):
    def git(*args):
        return subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    git("init", "-q")
    log = tmp_path / "logs" / "hourly.jsonl"
    log.parent.mkdir()
    first = json.dumps({"t": "answered", "qid": "one", "at": "2026-01-02T09:00", "topic": "sql", "ok": True})
    second = json.dumps({"t": "answered", "qid": "two", "at": "2026-01-02T10:00", "topic": "sql", "ok": True})
    skip = json.dumps({"t": "answered", "qid": "three", "at": "2026-01-02T10:15", "topic": "sql", "ok": False, "skipped": True})
    log.write_text("\n".join((first, second, skip)) + "\n", encoding="utf-8")
    git("add", ".")
    git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "fixture")
    git("update-ref", "refs/remotes/origin/telegram-logs", "HEAD")
    log.write_text(first + "\n", encoding="utf-8")

    assert eventlog.lines(tmp_path) == [first]  # bot write-side behavior is unchanged
    assert eventlog.display_lines(tmp_path) == [first, second]
    assert "2 answered, 2 right" in scorecard.day_card(tmp_path, date(2026, 1, 2))["items"][0]["detail"]
    assert scorecard.telegram_week(tmp_path, "2025-12-29", "2026-01-04")["answered"] == 2
    assert scorecard.telegram_week(tmp_path, "2026-01-05", "2026-01-11")["answered"] == 0
    assert len(skillproof.lines(tmp_path)) == 1  # the two answers contribute to one topic
    assert log.read_text(encoding="utf-8") == first + "\n"  # never merge or write on read

    log.write_text(second + "\n", encoding="utf-8")  # conflicting origin: don't silently combine histories
    assert eventlog.display_lines(tmp_path) == [second]
