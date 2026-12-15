"""Private study → typed bot recall → Cockpit, simulated with fabricated source data."""
import datetime as dt
import json
import re
import subprocess

import pytest

from lifeos import cockpit, eventlog, study, telegram

NOW = dt.datetime(2027, 1, 4, 10, 30)
WEEK = "2027-W01"
TRUTH = "Lock mode 2"


class Bot:
    def __init__(self):
        self.sent = []

    def send(self, message, buttons=None):
        self.sent.append((message, buttons))


def seed(home):
    source = study.save_note(home, "Test source", "SQL",
                             f"Q: What was the observed lock mode?\nA: {TRUTH}")
    raw = source.read_text(encoding="utf-8").replace("subject: SQL\n", "subject: SQL\ntelegram_topic: sql\n")
    source.write_text(raw, encoding="utf-8")
    bank = study.write_question_bank(home, source.relative_to(home).as_posix())
    qid = json.loads(bank.read_text(encoding="utf-8"))["questions"][0]["id"]
    return source, bank.relative_to(home).as_posix(), qid


def test_study_round_trip_receipt_and_cockpit_count_share_identity(tmp_path, monkeypatch):
    def git(*args):
        return subprocess.run(["git", "-C", str(tmp_path), *args], check=True, capture_output=True)

    source, bank, qid = seed(tmp_path)
    bot = Bot()
    telegram.reply(tmp_path, bot, "/studycard sql", NOW, update_id=101)
    assert "No verified Study card yet" in bot.sent[-1][0]

    study.set_question_trust(tmp_path, bank, qid, "verified")
    telegram.reply(tmp_path, bot, "/studycard sql", NOW, update_id=102)
    prompt, buttons = bot.sent[-1]
    assert "observed lock mode?" in prompt and buttons is None
    assert TRUTH not in prompt and source.name not in prompt

    log = tmp_path / "logs" / "hourly.jsonl"
    before_answer = log.read_text(encoding="utf-8")
    telegram.reply(tmp_path, bot, "  LOCK  MODE  2  ", NOW, update_id=103)
    receipt, = re.findall(r"tg-[0-9a-f]{20}", bot.sent[-1][0])
    telegram.reply(tmp_path, bot, "Lock mode 2", NOW, update_id=103)
    answers = [e for e in telegram.read_events(tmp_path) if e["t"] == "answered"]
    assert [(e["qid"], e["ok"], e["attempt_ref"]) for e in answers] == [("study:" + qid, True, receipt)]
    telegram.reply(tmp_path, bot, "/receipt", NOW)
    assert receipt in bot.sent[-1][0] and "visibility has not been verified" in bot.sent[-1][0]

    # Different checkouts can hold an older local prefix and a newer fetched commit.
    git("init", "-q")
    git("add", "logs/hourly.jsonl")
    git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "Synthetic answer")
    git("update-ref", "refs/remotes/origin/telegram-logs", "HEAD")
    log.write_text(before_answer, encoding="utf-8")
    eventlog._CACHE.pop(str(tmp_path), None)
    monkeypatch.setattr(cockpit.clock, "today", NOW.date)
    data = cockpit.build_cockpit_data(tmp_path, week=WEEK)
    assert (data["telegram_week"]["answered"], data["telegram_week"]["right"]) == (1, 1)
    assert data["telegram_receipts"] == [{"ref": receipt, "at": NOW.isoformat(timespec="minutes"),
                                          "topic": "sql", "correct": True, "feedback_sent": True}]
    assert receipt in cockpit.render_cockpit_html(tmp_path, week=WEEK)
    assert "1 answered, 1 right" in str(data["scorecard"])
    assert log.read_text(encoding="utf-8") == before_answer


@pytest.mark.parametrize("reason", ("edited", "revoked"))
def test_in_flight_card_is_closed_without_revealing_or_scoring(tmp_path, reason):
    source, bank, qid = seed(tmp_path)
    study.set_question_trust(tmp_path, bank, qid, "verified")
    bot = Bot()
    telegram.reply(tmp_path, bot, "/studycard sql", NOW)
    assert "observed lock mode?" in bot.sent[-1][0]
    if reason == "edited":
        source.write_text(source.read_text(encoding="utf-8") + "\nChanged source.", encoding="utf-8")
    else:
        study.set_question_trust(tmp_path, bank, qid, "grounded")
    telegram.reply(tmp_path, bot, "a guess", NOW, update_id=104)
    assert "No answer was scored." in bot.sent[-1][0] and TRUTH not in bot.sent[-1][0]
    assert not [e for e in telegram.read_events(tmp_path) if e["t"] in ("answered", "answer_ack")]
    data = cockpit.build_cockpit_data(tmp_path, week=WEEK)
    assert data["telegram_week"]["answered"] == 0 and data["telegram_receipts"] == []


@pytest.mark.parametrize("wrong", ("Page size 2", "It was not lock mode 2"))
def test_typed_study_never_grades_an_unrelated_same_number_as_right(tmp_path, wrong):
    _, bank, qid = seed(tmp_path)
    study.set_question_trust(tmp_path, bank, qid, "verified")
    bot = Bot()
    telegram.reply(tmp_path, bot, "/studycard sql", NOW)
    telegram.reply(tmp_path, bot, wrong, NOW, update_id=105)
    answer, = [e for e in telegram.read_events(tmp_path) if e["t"] == "answered"]
    assert answer["ok"] is False
