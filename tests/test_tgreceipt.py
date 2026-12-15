"""Synthetic public fixtures for quiz receipts; never sends to a real chat."""
import datetime as dt

from lifeos import telegram, tgreceipt


NOW = dt.datetime(2026, 12, 14, 11, 12)


class Bot:
    def __init__(self):
        self.sent = []
        self.fail_next = False

    def send(self, message, buttons=None):
        if self.fail_next:
            self.fail_next = False
            raise OSError("synthetic transport outage")
        self.sent.append((message, buttons))


def rows(home, kind):
    return [e for e in telegram.read_events(home) if e["t"] == kind]


def answer(home):
    pending = telegram._pending(telegram.read_events(home))
    return telegram.find_question(home, pending["qid"])["answers"][0]


def test_interrupted_feedback_does_not_grade_twice(tmp_path):
    bot = Bot()
    telegram.reply(tmp_path, bot, "/round", NOW)
    raw = answer(tmp_path)
    bot.fail_next = True
    assert telegram.reply(tmp_path, bot, raw, NOW, update_id=12)
    receipt = rows(tmp_path, "answered")[0]
    assert receipt["attempt_ref"].startswith("tg-")
    assert receipt["update_id"] == 12
    assert rows(tmp_path, "answer_ack")[0]["attempt_ref"] == receipt["attempt_ref"]
    assert rows(tmp_path, "answer_ack")[0]["kind"] == "receipt"
    assert telegram.reply(tmp_path, bot, raw, NOW, update_id=12)
    assert rows(tmp_path, "answered") == [receipt]
    telegram.reply(tmp_path, bot, "/receipt", NOW)
    assert receipt["attempt_ref"] in bot.sent[-1][0]
    assert "visibility has not been verified" in bot.sent[-1][0]


def test_atomic_write_interruption_leaves_open_question_retryable(tmp_path, monkeypatch):
    bot = Bot()
    telegram.reply(tmp_path, bot, "/round", NOW)
    raw = answer(tmp_path)
    original = tgreceipt.store.atomic_write_bytes
    def fail_before_grade(path, data):
        if b'"attempt_ref"' in data:
            raise OSError("synthetic interrupted durable write")
        return original(path, data)
    with monkeypatch.context() as m:
        m.setattr(tgreceipt.store, "atomic_write_bytes", fail_before_grade)
        assert not telegram.reply(tmp_path, bot, raw, NOW, update_id=13)
    assert not rows(tmp_path, "answered")
    assert telegram.reply(tmp_path, bot, raw, NOW, update_id=13)
    assert len(rows(tmp_path, "answered")) == 1


def test_reasked_same_question_in_same_minute_rejects_old_choice(tmp_path, monkeypatch):
    q = {"qid": "fake-question", "topic": "sql", "question": "Which word is right?",
         "answers": ["right"], "why": "The example is synthetic.", "wrong": ["one", "two", "three"]}
    monkeypatch.setattr(telegram, "_next_question", lambda *args, **kwargs: q)
    bot = Bot()
    telegram.reply(tmp_path, bot, "/round", NOW)
    stale = bot.sent[-1][1][0][0][1]
    telegram.reply(tmp_path, bot, "/round", NOW)
    assert stale != bot.sent[-1][1][0][0][1]
    telegram.reply(tmp_path, bot, telegram._tap_text(stale), NOW, update_id=14)
    assert not rows(tmp_path, "answered")
    assert "already closed" in bot.sent[-1][0]


def test_no_ack_does_not_mean_no_score(tmp_path):
    bot = Bot()
    telegram.reply(tmp_path, bot, "/round", NOW)
    pending = telegram._pending(telegram.read_events(tmp_path))
    row = {"t": "answered", "at": NOW.isoformat(), "qid": pending["qid"], "ok": True, "topic": "sql"}
    ref, fresh = tgreceipt.persist(tmp_path, pending, row, 15)
    assert fresh and tgreceipt.status(telegram.read_events(tmp_path)).startswith("Answer saved · " + ref)
    assert "not confirmed" in tgreceipt.status(telegram.read_events(tmp_path))
    assert tgreceipt.persist(tmp_path, pending, row, 16) == (ref, False)


def _approved_card(home):
    import json
    from lifeos import study
    rel = "learning/sources/fake-note.md"
    source = home / rel
    source.parent.mkdir(parents=True)
    source.write_text("---\ntelegram_topic: sql\n---\n# Sample\n\nQ: Which clause groups matching rows?\nA: GROUP BY\n",
                      encoding="utf-8")
    bank = study.write_question_bank(home, rel)
    qid = json.loads(bank.read_text(encoding="utf-8"))["questions"][0]["id"]
    study.set_question_trust(home, bank.relative_to(home).as_posix(), qid, "verified")
    return source, "study:" + qid


def test_verified_study_card_is_typed_and_receipted(tmp_path):
    source, qid = _approved_card(tmp_path)
    bot = Bot()
    telegram.reply(tmp_path, bot, "/studycard sql", NOW)
    message, buttons = bot.sent[-1]
    assert "Which clause groups matching rows?" in message and buttons is None
    assert "GROUP BY" not in message and source.name not in message
    telegram.reply(tmp_path, bot, "GROUP BY", NOW, update_id=30)
    assert rows(tmp_path, "answered")[0]["qid"] == qid
    assert rows(tmp_path, "answered")[0]["attempt_ref"] in bot.sent[-1][0]



def test_a_verified_study_answer_tolerates_only_a_trailing_semicolon(tmp_path):
    _approved_card(tmp_path)
    bot = Bot()
    for i, (typed, ok) in enumerate([("group by;", True), ("GROUP BY ; ", True), ("GROUP; BY", False), ("GROUP BY.", False)]):
        telegram.reply(tmp_path, bot, "/studycard sql", NOW)
        telegram.reply(tmp_path, bot, typed, NOW, update_id=40 + i)
        assert rows(tmp_path, "answered")[-1]["ok"] is ok, typed

def test_revoked_study_card_cannot_leak_answer_or_record_grade(tmp_path):
    source, _ = _approved_card(tmp_path)
    bot = Bot()
    telegram.reply(tmp_path, bot, "/studycard sql", NOW)
    source.write_text(source.read_text(encoding="utf-8") + "\nChanged source\n", encoding="utf-8")
    telegram.reply(tmp_path, bot, "a guess", NOW, update_id=31)
    assert not rows(tmp_path, "answered")
    assert "No answer was scored." in bot.sent[-1][0] and "GROUP BY" not in bot.sent[-1][0]


def test_study_card_does_not_replace_active_round(tmp_path):
    _approved_card(tmp_path)
    bot = Bot()
    telegram.reply(tmp_path, bot, "/round", NOW)
    telegram.reply(tmp_path, bot, "/studycard sql", NOW)
    assert bot.sent[-1][0] == "A round is running. Finish it or send /skip."
    assert telegram._round(telegram.read_events(tmp_path))["asked"] == 1


def test_a_failure_while_recording_an_error_is_reported_not_swallowed(tmp_path, capsys):
    def broken_handle(*_):
        raise OSError("synthetic send outage")

    calls = {"n": 0}

    def flaky_read(_home):
        calls["n"] += 1
        if calls["n"] > 1:
            raise PermissionError("synthetic storage outage")
        return []

    assert tgreceipt.reply(tmp_path, Bot(), "hello", NOW, 7, flaky_read, broken_handle) is False
    err = capsys.readouterr().err
    assert "OSError" in err and "PermissionError" in err and "update 7" in err
    assert "synthetic" not in err  # type names only: a message could carry private text
