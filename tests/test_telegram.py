import datetime as dt
import json

from lifeos import telegram

TZ = dt.timezone.utc


class Fake:
    def __init__(self, incoming=()):
        self.sent, self.incoming, self.offsets = [], list(incoming), []

    def send(self, text, buttons=None):
        self.sent.append(text)

    def updates(self, offset):
        self.offsets.append(offset)
        return [u for u in self.incoming if u["update_id"] >= offset]


def msg(uid, text, chat=42):
    return {"update_id": uid, "message": {"chat": {"id": chat}, "text": text}}


def at(h, m=5, day=1):
    return dt.datetime(2026, 12, day, h, m)


def events(home):
    return [json.loads(x) for x in (home / "logs" / "hourly.jsonl").read_text().splitlines()]


def test_one_question_per_hour_and_none_outside_the_window(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    telegram.tick(tmp_path, api, 42, at(10, 40))
    assert len(api.sent) == 1 and "Question" in api.sent[0]
    telegram.tick(tmp_path, api, 42, at(3))
    assert len(api.sent) == 1


def test_a_right_answer_is_recorded_and_praised(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    q = telegram.find_question(tmp_path, [e for e in events(tmp_path) if e["t"] == "asked"][0]["qid"])
    api.incoming = [msg(1, q["answers"][0])]
    telegram.tick(tmp_path, api, 42, at(10, 30))
    assert [e["ok"] for e in events(tmp_path) if e["t"] == "answered"] == [True]
    assert "Right" in api.sent[-1]


def test_a_wrong_answer_gets_the_correction_and_comes_back(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    qid = [e for e in events(tmp_path) if e["t"] == "asked"][0]["qid"]
    api.incoming = [msg(1, "no idea")]
    telegram.tick(tmp_path, api, 42, at(10, 30))
    q = telegram.find_question(tmp_path, qid)
    assert "Not quite" in api.sent[-1] and q["answers"][0] in api.sent[-1]
    telegram.tick(tmp_path, api, 42, at(11))
    telegram.tick(tmp_path, api, 42, at(12))
    assert [e for e in events(tmp_path) if e["t"] == "asked"][-1]["qid"] == qid


def test_other_chats_are_ignored_and_updates_are_not_replayed(tmp_path):
    api = Fake([msg(5, "hello", chat=99)])
    telegram.tick(tmp_path, api, 42, at(10))
    telegram.tick(tmp_path, api, 42, at(11))
    assert not [e for e in events(tmp_path) if e["t"] == "answered"]
    assert api.offsets[-1] == 6


def test_private_looking_answers_are_not_stored(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    api.incoming = [msg(1, "my iban DE89370400440532013000")]  # lifeos-guard: allow
    telegram.tick(tmp_path, api, 42, at(10, 30))
    assert "DE89" not in (tmp_path / "logs" / "hourly.jsonl").read_text()
    assert "not saved" in api.sent[-1].lower()


def test_morning_plan_once_a_day_and_evening_summary(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "gym.md").write_text("- Tue: Back and biceps\n")
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(6))
    telegram.tick(tmp_path, api, 42, at(6, 50))
    assert sum("Good morning" in s for s in api.sent) == 1
    telegram.tick(tmp_path, api, 42, at(10))
    api.incoming = [msg(1, "no idea")]
    telegram.tick(tmp_path, api, 42, at(10, 30))
    telegram.tick(tmp_path, api, 42, at(22))
    last = api.sent[-1]
    assert "0/1" in last and "Correction" in last and "Quote" in last


def test_a_second_morning_message_lists_the_top_three(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(9))
    assert any("Top 3" in s for s in api.sent)


def test_a_failing_poll_does_not_stop_the_hourly_question(tmp_path):
    class Broken(Fake):
        def updates(self, offset):
            raise OSError("webhook is set")

    api = Broken()
    telegram.tick(tmp_path, api, 42, at(10))
    assert len(api.sent) == 1


def test_reply_grades_one_message_without_polling(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    q = telegram.find_question(tmp_path, [e for e in events(tmp_path) if e["t"] == "asked"][0]["qid"])
    telegram.reply(tmp_path, api, q["answers"][0], at(10, 2))
    assert "Right" in api.sent[-1] and api.offsets == [0]


def test_next_plan_and_summary_commands_work_at_any_hour(tmp_path):
    api = Fake()
    telegram.reply(tmp_path, api, "next", at(3))
    assert "Question" in api.sent[-1]
    telegram.reply(tmp_path, api, "/plan", at(3))
    assert "Good morning" in api.sent[-1]
    telegram.reply(tmp_path, api, "/summary", at(3))
    assert "Day summary" in api.sent[-1]
    assert len([e for e in events(tmp_path) if e["t"] == "asked"]) == 1


def test_a_second_next_while_one_is_open_repeats_it_instead_of_skipping(tmp_path):
    api = Fake()
    telegram.reply(tmp_path, api, "next", at(3))
    telegram.reply(tmp_path, api, "next", at(3, 5))
    assert api.sent[0] == api.sent[1]
    assert len([e for e in events(tmp_path) if e["t"] == "asked"]) == 1


def test_worker_forwards_only_telegram_messages_from_the_owner():
    import shutil
    import subprocess
    from pathlib import Path

    import pytest

    if not shutil.which("node"):
        pytest.skip("node not installed")
    script = Path(__file__).resolve().parent.parent / "integrations" / "telegram-worker.test.mjs"
    done = subprocess.run(["node", str(script)], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stdout + done.stderr


def _answer(home, api, right, hour):
    telegram.reply(home, api, "next", at(hour))
    qid = [e for e in events(home) if e["t"] == "asked"][-1]["qid"]
    q = telegram.find_question(home, qid)
    telegram.reply(home, api, q["answers"][0] if right else "zzz", at(hour, 2))
    return q


def test_score_says_so_when_nothing_was_answered_and_reports_topics_after(tmp_path):
    api = Fake()
    telegram.reply(tmp_path, api, "/score", at(10))
    assert "No answers yet" in api.sent[-1]
    _answer(tmp_path, api, True, 10)
    _answer(tmp_path, api, False, 11)
    telegram.reply(tmp_path, api, "/score", at(12))
    assert "1/2" in api.sent[-1] and "50%" in api.sent[-1]


def test_weak_lists_open_mistakes_with_the_correct_answer(tmp_path):
    api = Fake()
    telegram.reply(tmp_path, api, "/weak", at(10))
    assert "Nothing weak yet" in api.sent[-1]
    q = _answer(tmp_path, api, False, 10)
    telegram.reply(tmp_path, api, "/weak", at(11))
    assert q["answers"][0] in api.sent[-1]


def test_next_with_a_topic_asks_from_that_topic(tmp_path):
    api = Fake()
    telegram.reply(tmp_path, api, "next german", at(10))
    assert "Question (german)" in api.sent[-1]
    telegram.reply(tmp_path, api, "next nonsense", at(10, 5))
    assert "No topic" in api.sent[-1]


def test_notes_lists_todays_notes_and_a_question_is_not_saved_as_a_note(tmp_path):
    api = Fake()
    telegram.reply(tmp_path, api, "gym done, felt strong", at(10))
    assert api.sent[-1] == "Noted."
    telegram.reply(tmp_path, api, "what did you note ?", at(10, 5))
    assert "/notes" in api.sent[-1] and "Noted." not in api.sent[-1]
    telegram.reply(tmp_path, api, "/notes", at(10, 6))
    assert "gym done, felt strong" in api.sent[-1] and "what did you note" not in api.sent[-1]


def test_voice_notes_get_a_clear_answer_instead_of_silence(tmp_path):
    api = Fake()
    telegram.reply(tmp_path, api, "/voice", at(10))
    assert "type" in api.sent[-1].lower() and "voice" in api.sent[-1].lower()
    assert not (tmp_path / "logs" / "hourly.jsonl").exists()


def test_exams_command_counts_down_to_each_date(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "exams.md").write_text("- 2026-12-20 | alpha | exam | 2\n- 2027-02 | beta | case\n", encoding="utf-8")
    api = Fake()
    telegram.reply(tmp_path, api, "/exams", at(10))
    assert "alpha" in api.sent[0] and "19 days" in api.sent[0] and "beta" in api.sent[0] and "about" in api.sent[0]


def test_coverage_command_names_concepts_without_questions(tmp_path):
    (tmp_path / "life" / "courses").mkdir(parents=True)
    (tmp_path / "life" / "courses" / "alpha.md").write_text("- mutex\n- deadlock\n", encoding="utf-8")
    (tmp_path / "life" / "hourly.md").write_text("- alpha | Which lock is a mutex? | mutex | w | a; b; c\n", encoding="utf-8")
    api = Fake()
    telegram.reply(tmp_path, api, "/coverage alpha", at(10))
    assert "deadlock" in api.sent[0] and "no questions" in api.sent[0]
