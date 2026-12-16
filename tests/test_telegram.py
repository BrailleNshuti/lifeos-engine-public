import datetime as dt
import json
from pathlib import Path

from lifeos import telegram

TZ = dt.timezone.utc


def test_sunday_teachback_is_sent_and_marked(tmp_path):
    rubrics = tmp_path / "plan" / "rubrics"
    rubrics.mkdir(parents=True)
    (rubrics / "alpha.md").write_text("alpha | 4 | Explain the technique | Trees: branch; Hashing: digest\n",
                                    encoding="utf-8")
    logs = tmp_path / "logs"
    logs.mkdir()
    rows = [{"topic": "alpha", "rule": "missing:" + label} for label in ["Trees", "Hashing", "Trees", "Trees"]]
    (logs / "misses.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    now = dt.datetime(2027, 1, 3, 21, tzinfo=TZ)
    api = Fake()
    telegram.tick(tmp_path, api, 42, now)
    assert "Explain Trees in four sentences" in api.sent[-1]
    telegram.reply(tmp_path, api, "Trees organize items in a hierarchy. Each branch connects to smaller branches. The root is the starting node. Leaves have no children.", now)
    assert api.sent[-1].startswith("4/4")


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
    for hour in range(11, 17):  # a missed question waits for three other asks (COOLDOWN) before it returns
        telegram.tick(tmp_path, api, 42, at(hour))
    assert qid in [e["qid"] for e in events(tmp_path) if e["t"] == "asked"][1:]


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


def test_sql_command_asks_a_task_and_marks_the_reply(tmp_path):
    api = Fake()
    telegram.reply(tmp_path, api, "/sql", at(10))
    assert "SQL task" in api.sent[0] and "points" in api.sent[0]
    ask = [e for e in events(tmp_path) if e["t"] == "sqlask"][0]
    from lifeos import sqldrill
    t = sqldrill.task_from(ask["seed"])
    telegram.reply(tmp_path, api, " ".join(t["ref"]), at(10, 6))
    assert api.sent[-1].startswith(f"{t['points']:g}/{t['points']}")
    assert [e["t"] for e in events(tmp_path)][-1] == "sqlmark"
    telegram.reply(tmp_path, api, "SELECT 1", at(10, 7))  # nothing open: a plain note
    assert api.sent[-1] == "Noted."


def test_write_command_marks_against_the_rubric_and_logs_missing_concepts(tmp_path):
    api = Fake()
    (tmp_path / "plan" / "rubrics").mkdir(parents=True)
    (tmp_path / "plan" / "rubrics" / "t.md").write_text("database | 6 | Describe a RIGHT JOIN. | right table: right; all rows: all rows; null left: null\n", encoding="utf-8")
    telegram.reply(tmp_path, api, "/write", at(10))
    assert "Written task (6 points)" in api.sent[0]
    telegram.reply(tmp_path, api, "It keeps all rows of the right table.", at(10, 5))
    assert "4/6" in api.sent[-1] and "null left" in api.sent[-1]
    assert "missing:null left" in (tmp_path / "logs" / "misses.jsonl").read_text(encoding="utf-8")



def test_missing_concepts_are_appended_under_the_store_lock(tmp_path, monkeypatch):
    import contextlib
    held, seen = [], []

    @contextlib.contextmanager
    def fake_lock(home, timeout=10.0):
        held.append(True)
        try:
            yield
        finally:
            held.pop()

    real_open = Path.open

    def spy_open(self, *a, **kw):
        if self.name == "misses.jsonl":
            seen.append(bool(held))
        return real_open(self, *a, **kw)

    monkeypatch.setattr(telegram, "store_lock", fake_lock, raising=False)
    monkeypatch.setattr(Path, "open", spy_open)
    api = Fake()
    (tmp_path / "plan" / "rubrics").mkdir(parents=True)
    (tmp_path / "plan" / "rubrics" / "t.md").write_text("database | 6 | Describe a RIGHT JOIN. | right table: right; null left: null\n", encoding="utf-8")
    telegram.reply(tmp_path, api, "/write", at(10))
    telegram.reply(tmp_path, api, "It keeps the right table.", at(10, 5))
    assert seen and all(seen)

def test_commands_work_in_hourly_polling_mode_too(tmp_path):
    api = Fake([msg(1, "/sql")])
    telegram.tick(tmp_path, api, 42, at(11))
    assert any("SQL task" in s for s in api.sent)


def test_a_long_generated_question_reaches_the_phone_in_full(tmp_path):
    (tmp_path / "life").mkdir()
    tail = "How many rows does `SELECT * FROM dept LEFT JOIN emp ON emp.dept_id = dept.id` return?"
    q = "Table emp has 8 rows, 1 of them with dept_id NULL; dept has 4 rows. " + "The data is: emp(dept_id) = [1, None, 3, 3, 2, 2, 3, 2], dept(id) = [1, 2, 3, 4]. " * 2 + tail
    (tmp_path / "life" / "hourly.md").write_text(f"- database | {q} | 9 | why | 8; 7; 6\n", encoding="utf-8")
    from lifeos.quizbank import load_bank
    assert [x for x in load_bank(tmp_path) if x["topic"] == "database"][0]["question"].endswith("return?")


def test_custom_question_discloses_its_evidence_status():
    message, _ = telegram._question_message({
        "qid": "h3", "topic": "alpha", "question": "Recall an idea.",
        "answers": ["example"], "wrong": [],
    })
    assert "Course evidence unverified" in message


def _tap(uid, data, chat=42):
    return {"update_id": uid, "callback_query": {"data": data, "message": {"chat": {"id": chat}}}}


def test_an_hour_is_a_round_of_ten_with_progress_and_a_recap(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    assert "1 of 10" in api.sent[0] and "▱" in api.sent[0]
    for i in range(10):
        pend = telegram._pending(telegram.read_events(tmp_path))
        q = telegram.find_question(tmp_path, pend["qid"])
        telegram.reply(tmp_path, api, q["answers"][0], at(10, 6 + i))
    assert len([e for e in events(tmp_path) if e["t"] == "asked"]) == 10
    assert "2 of 10" in api.sent[1] and "10 of 10" in api.sent[9]
    assert "Round done: 10/10" in api.sent[-1] and "Perfect" in api.sent[-1]
    assert any(e["t"] == "roundend" for e in events(tmp_path)) and telegram._round(telegram.read_events(tmp_path)) is None


def test_hint_never_names_the_right_option_and_skip_moves_on(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    q = telegram.find_question(tmp_path, telegram._pending(telegram.read_events(tmp_path))["qid"])
    telegram.reply(tmp_path, api, "/hint", at(10, 7))
    letter = api.sent[-1].split("not ")[1][0]
    opts = telegram.choices.options(q, telegram._pending(telegram.read_events(tmp_path))["ask_id"])
    assert not telegram._is_right(q, opts["ABCD".index(letter)])
    telegram.reply(tmp_path, api, "/skip", at(10, 8))
    assert "Skipped" in api.sent[-1] and "2 of 10" in api.sent[-1]


def test_buttons_hint_and_skip_work_in_polling_mode_too(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    api.incoming = [_tap(1, "hint"), _tap(2, "skip"), _tap(3, "pick:1", chat=99)]
    telegram.tick(tmp_path, api, 42, at(10, 30))
    assert any("Hint" in s for s in api.sent) and any("Skipped" in s for s in api.sent)


def test_first_and_last_hour_are_detailed_when_a_rubric_exists(tmp_path):
    (tmp_path / "plan" / "rubrics").mkdir(parents=True)
    (tmp_path / "plan" / "rubrics" / "database.md").write_text("database | 6 | Explain a primary key. | unique: unique; row: row\n", encoding="utf-8")
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(7))
    assert "Morning challenge" in api.sent[-1] and "SQL task" in api.sent[-1]
    telegram.tick(tmp_path, api, 42, at(12))
    assert "Question" in api.sent[-1]
    telegram.tick(tmp_path, api, 42, at(21))
    assert "Last call" in api.sent[-1] and "Written task" in api.sent[-1]


def test_round_and_streak_commands(tmp_path):
    api = Fake()
    telegram.reply(tmp_path, api, "/round", at(11))
    assert "New round: 10 questions" in api.sent[0] and "1 of 10" in api.sent[0]
    telegram.reply(tmp_path, api, "/streak", at(11, 5))
    assert "in a row" in api.sent[-1]


def test_style_pieces_are_plain_text_and_scale_with_the_round():
    from lifeos import tgstyle
    assert tgstyle.bar(2, 5) == "▰▰▱▱▱" and tgstyle.bar(9, 5) == "▰▰▰▰▰"
    assert "🔥 3 in a row" in tgstyle.right_line(1, 3) and "🔥" not in tgstyle.right_line(1, 1)
    assert "Perfect" in tgstyle.recap(5, 5, 5) and "Tough" in tgstyle.recap(1, 5, 5)
    assert "Today: 15/15" in tgstyle.recap(3, 5, 99)


def test_skip_resume_and_round_score_only_count_attempts(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    telegram.reply(tmp_path, api, "/skip", at(10, 7))
    telegram.reply(tmp_path, api, "next", at(10, 8))
    assert "2 of 10" in api.sent[-1]
    for i in range(9):
        pending = telegram._pending(telegram.read_events(tmp_path))
        q = telegram.find_question(tmp_path, pending["qid"])
        telegram.reply(tmp_path, api, q["answers"][0], at(10, 9 + i))
    rows = events(tmp_path)
    asked = [e["qid"] for e in rows if e["t"] == "asked"]
    assert len(set(asked)) == len(asked) == 10
    done = next(e for e in rows if e["t"] == "roundend")
    assert done["attempted"] == done["right"] == 9
    assert done["skipped"] == 1
    assert "9/9 attempted answers correct" in api.sent[-1]
    assert telegram.daily_grade(tmp_path, at(10).date().isoformat())["wrong"] == []


def test_round_prioritizes_focus_and_stops_before_repeating(tmp_path, monkeypatch):
    from lifeos import quizbank
    monkeypatch.setattr(quizbank, "BANK", ())
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "hourly.md").write_text(
        "- python | Other topic? | c | why | w; x; y\n"
        "- database | Focus one? | a | why | w; x; y\n"
        "- database | Focus two? | b | why | w; x; y\n", encoding="utf-8")
    monkeypatch.setattr(telegram, "_focus_topic", lambda *_: "database")
    api = Fake()
    telegram.reply(tmp_path, api, "/round", at(10))
    for i in range(3):
        pending = telegram._pending(telegram.read_events(tmp_path))
        q = telegram.find_question(tmp_path, pending["qid"])
        telegram.reply(tmp_path, api, q["answers"][0], at(10, 6 + i))
    assert [r["topic"] for r in events(tmp_path) if r["t"] == "asked"] == ["database", "database", "python"]
    assert "No more distinct questions" in api.sent[-1]
    assert telegram._round(telegram.read_events(tmp_path)) is None
