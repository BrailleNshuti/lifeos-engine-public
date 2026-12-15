"""/studycard says exactly which practice blocks it, and what to do when no card exists. Synthetic data only."""
import datetime as dt

from lifeos import telegram, tgresume

NOW = dt.datetime(2026, 12, 14, 11, 12)


class Bot:
    def __init__(self):
        self.sent = []

    def send(self, message, buttons=None):
        self.sent.append((message, buttons))


def _event(home, row):
    telegram._add(home, row)


def test_open_question_outside_a_round_is_named(tmp_path):
    bot = Bot()
    telegram.reply(tmp_path, bot, "next", NOW)
    telegram.reply(tmp_path, bot, "/studycard", NOW)
    assert bot.sent[-1][0] == "Open quiz question. Answer it or send /skip."


def test_running_round_is_named(tmp_path):
    bot = Bot()
    telegram.reply(tmp_path, bot, "/round", NOW)
    telegram.reply(tmp_path, bot, "/studycard", NOW)
    assert bot.sent[-1][0] == "A round is running. Finish it or send /skip."


def test_open_sql_task_is_named_even_after_a_closed_round(tmp_path):
    _event(tmp_path, {"t": "round", "kind": "mc", "size": 1, "at": "2026-12-14T10:00"})
    _event(tmp_path, {"t": "roundend", "at": "2026-12-14T10:05", "right": 0, "size": 0, "attempted": 0, "skipped": 0})
    _event(tmp_path, {"t": "sqlask", "at": "2026-12-14T10:30", "seed": 1, "fingerprint": "x"})
    bot = Bot()
    telegram.reply(tmp_path, bot, "/studycard", NOW)
    assert bot.sent[-1][0] == "Open SQL task. Send your SQL or /skip."


def test_open_written_task_is_named(tmp_path):
    _event(tmp_path, {"t": "writeask", "at": "2026-12-14T10:30", "i": 0, "fingerprint": "x"})
    bot = Bot()
    telegram.reply(tmp_path, bot, "/studycard", NOW)
    assert bot.sent[-1][0] == "Open written task. Send your answer or /skip."


def test_no_card_messages_with_and_without_a_topic(tmp_path):
    bot = Bot()
    telegram.reply(tmp_path, bot, "/studycard sql", NOW)
    assert bot.sent[-1][0] == "No verified Study card yet for sql. Use /round or /concept."
    telegram.reply(tmp_path, bot, "/studycard", NOW)
    assert bot.sent[-1][0] == "No verified Study card yet. Use /round or /concept."


def test_block_text_prefers_the_drill_then_the_round_then_the_question():
    drill, rnd, pending = {"t": "sqlask"}, {"kind": "mc"}, {"qid": "b1"}
    assert tgresume.studycard_block(pending, drill, rnd).startswith("Open SQL task")
    assert tgresume.studycard_block(pending, None, rnd).startswith("A round is running")
    assert tgresume.studycard_block(pending, None, None).startswith("Open quiz question")
    assert tgresume.studycard_block(None, None, None) == ""
