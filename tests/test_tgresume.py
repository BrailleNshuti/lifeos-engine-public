"""Synthetic verification of the same open prompt, no automatic scoring or rotation."""
import datetime as dt

import pytest

from lifeos import quizbank, study, telegram, tgkeep, tgresume

NOW = dt.datetime(2026, 12, 14, 11, 12)


class Bot:
    def __init__(self):
        self.sent = []

    def send(self, message, buttons=None):
        self.sent.append((message, buttons))


def current(home, bot, now=NOW):
    before = telegram.read_events(home)
    assert telegram.reply(home, bot, "/resume", now)
    assert telegram.read_events(home) == before
    return bot.sent[-1]


def test_empty_resume_does_not_start_anything(tmp_path):
    text, buttons = current(tmp_path, Bot())
    assert "/round" in text and "No practice is open" in text and buttons is None


def test_resume_preserves_round_and_button_scope(tmp_path):
    bot = Bot()
    telegram.reply(tmp_path, bot, "/round", NOW)
    old, keys = bot.sent[-1]
    text, buttons = current(tmp_path, bot)
    assert "\n\n".join(old.split("\n\n")[1:]) == text.split("\n\n", 1)[1]
    assert "1 of 10" in text and buttons == keys
    telegram.reply(tmp_path, bot, telegram._tap_text(buttons[0][0][1]), NOW, update_id=19)
    text, _ = current(tmp_path, bot)
    assert "2 of 10" in text


@pytest.mark.parametrize("kind", ["sql", "write"])
def test_resume_exact_drill(tmp_path, kind):
    bot = Bot()
    rubric = tmp_path / "plan" / "rubrics" / "fixture.md"
    rubric.parent.mkdir(parents=True)
    rubric.write_text("- sql | 3 | Explain grouping. | hidden phrase: group by\n", encoding="utf-8")
    telegram.reply(tmp_path, bot, "/" + kind, NOW)
    old, _ = bot.sent[-1]
    text, keys = current(tmp_path, bot)
    assert text.split("\n\n", 1)[1] == old
    assert "hidden phrase" not in text and keys is None
    if kind == "write":
        rubric.write_text("- sql | 3 | Replacement prompt. | hidden phrase: group by\n", encoding="utf-8")
        text, _ = current(tmp_path, bot)
        assert "can’t verify" in text and "Replacement prompt" not in text
    expired, _ = current(tmp_path, bot, NOW + dt.timedelta(hours=4))
    assert "No practice is open" in expired


def test_resume_refuses_typed_card_when_review_was_revoked(tmp_path):
    import json
    rel = "learning/sources/fixture.md"
    source = tmp_path / rel
    source.parent.mkdir(parents=True)
    source.write_text("---\ntelegram_topic: sql\n---\n# Sample\n\nQ: Which clause groups matching rows?\nA: GROUP BY\n",
                      encoding="utf-8")
    bank = study.write_question_bank(tmp_path, rel)
    qid = json.loads(bank.read_text(encoding="utf-8"))["questions"][0]["id"]
    bank_rel = bank.relative_to(tmp_path).as_posix()
    study.set_question_trust(tmp_path, bank_rel, qid, "verified")
    bot = Bot()
    telegram.reply(tmp_path, bot, "/studycard sql", NOW)
    text, keys = current(tmp_path, bot)
    assert "Which clause groups matching rows?" in text and "GROUP BY" not in text and keys is None
    source.write_text(source.read_text(encoding="utf-8") + "\nRevision.\n", encoding="utf-8")
    text, keys = current(tmp_path, bot)
    assert "no longer available" in text and "Which clause" not in text and keys is None


def test_changed_choice_versions_cannot_score_old_button(tmp_path, monkeypatch):
    bot = Bot()
    monkeypatch.setattr(quizbank, "BANK", ())
    (tmp_path / "life").mkdir()
    bank = tmp_path / "life" / "hourly.md"
    bank.write_text("- sql | Example prompt? | original | Explanation. | first; second; third\n", encoding="utf-8")
    telegram.reply(tmp_path, bot, "/round", NOW)
    stale = bot.sent[-1][1][0][0][1]
    bank.write_text("- sql | Example prompt? | replacement | Explanation. | first; second; third\n", encoding="utf-8")
    text, keys = current(tmp_path, bot)
    assert "can’t verify" in text and keys is None
    telegram.reply(tmp_path, bot, telegram._tap_text(stale), NOW)
    assert "Nothing was scored" in bot.sent[-1][0]
    assert not any(e["t"] == "answered" for e in telegram.read_events(tmp_path))


def test_keep_carries_exact_third_question_through_one_slot(tmp_path):
    class PollBot(Bot):
        def updates(self, offset):
            return []

    bot = PollBot()
    telegram.reply(tmp_path, bot, "/round", NOW)
    telegram.reply(tmp_path, bot, telegram._tap_text(bot.sent[-1][1][0][0][1]), NOW)
    telegram.reply(tmp_path, bot, telegram._tap_text(bot.sent[-1][1][0][0][1]), NOW)
    third = bot.sent[-1][1][0][0][1]
    telegram.reply(tmp_path, bot, "/keep", NOW)
    assert "Kept for 12:00" in bot.sent[-1][0]
    later = NOW + dt.timedelta(hours=1)
    telegram.tick(tmp_path, bot, 42, later)
    assert "Continue current round" in bot.sent[-1][0]
    text, keys = current(tmp_path, bot, later)
    assert "3 of 10" in text and keys[0][0][1] == third
    telegram.tick(tmp_path, bot, 42, later)
    assert sum("Continue current round" in m for m, _ in bot.sent) == 1
    telegram.reply(tmp_path, bot, telegram._tap_text(third), later, update_id=77)
    text, keys = current(tmp_path, bot, later)
    assert "4 of 10" in text
    fourth = keys[0][0][1]
    telegram.reply(tmp_path, bot, telegram._tap_text(third), later, update_id=78)
    assert "already closed" in bot.sent[-1][0]
    telegram.reply(tmp_path, bot, "/keep", later)
    assert "already used" in bot.sent[-1][0]
    telegram.tick(tmp_path, bot, 42, later + dt.timedelta(hours=1))
    assert "1 of 10" in bot.sent[-1][0] and bot.sent[-1][1][0][0][1] != fourth


def test_keep_never_overrides_new_confirmed_written_exam(tmp_path):
    class PollBot(Bot):
        def updates(self, offset):
            return []

    bot = PollBot()
    telegram.reply(tmp_path, bot, "/round", NOW)
    telegram.reply(tmp_path, bot, "/keep", NOW)
    plan = tmp_path / "life" / "exams.md"
    plan.parent.mkdir(exist_ok=True)
    plan.write_text("- 2026-12-15 | sql | written-exam | 1 | booked\n", encoding="utf-8")
    assert telegram.focus.sprint(tmp_path, NOW.date())
    telegram.tick(tmp_path, bot, 42, NOW + dt.timedelta(hours=1))
    assert "New hour, new round" in bot.sent[-1][0]
    assert not any(e["t"] == "keep_used" for e in telegram.read_events(tmp_path))



def test_resume_fingerprint_is_independent_of_mapping_order_and_keep_expires():
    assert tgresume.fingerprint({"a": 0, "b": 1}) == tgresume.fingerprint({"b": 1, "a": 0})
    assert not tgkeep.held([], NOW, None, False)
