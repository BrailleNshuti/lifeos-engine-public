"""The next-day test: quiz items of lessons already served become bot questions, due after 1, 3, 7 and 21 days. Made-up lessons."""
import datetime as dt
from pathlib import Path

from lifeos import daily, telegram

DAY0 = dt.date(2026, 12, 1)
LESSON = "# Greetings\nSay hello.\n\n## Quiz\n- Q: Good morning in German? | A: Guten Morgen; morgen\n- Q: Hello? | A: Hallo\n"


def _home(tmp_path, served=((DAY0, "german", "001-greetings"),)):
    folder = tmp_path / "learning" / "lessons" / "german"
    folder.mkdir(parents=True)
    (folder / "001-greetings.md").write_text(LESSON, encoding="utf-8")
    (tmp_path / "logs").mkdir()
    rows = "".join(f"{d.isoformat()},{t},{n}\n" for d, t, n in served)
    (tmp_path / "logs" / "daily.csv").write_text("date,track,lesson\n" + rows, encoding="utf-8")
    return tmp_path


def test_questions_come_from_served_lessons_only(tmp_path):
    home = _home(tmp_path, served=())
    assert daily.questions(home) == []
    home = _home(tmp_path / "b")
    got = daily.questions(home)
    assert [q["question"] for q in got] == ["Good morning in German?", "Hello?"]
    assert got[0]["answers"] == ["guten morgen", "morgen"] and got[0]["topic"] == "german"


def test_not_due_on_the_day_it_was_served(tmp_path):
    home = _home(tmp_path)
    assert telegram._next_question(home, [], today=DAY0)["qid"].startswith("l:") is False


def test_due_the_next_day_before_other_questions(tmp_path):
    home = _home(tmp_path)
    q = telegram._next_question(home, [], today=DAY0 + dt.timedelta(days=1))
    assert q["qid"] == "l:german-001-greetings:1"


def test_asked_once_then_wait_until_day_3(tmp_path):
    home = _home(tmp_path)
    asked = [{"t": "asked", "qid": f"l:german-001-greetings:{n}", "topic": "german"} for n in (1, 2)]
    assert not telegram._next_question(home, asked, today=DAY0 + dt.timedelta(days=2))["qid"].startswith("l:")
    assert telegram._next_question(home, asked, today=DAY0 + dt.timedelta(days=3))["qid"].startswith("l:")


def test_unanswered_repeated_deliveries_do_not_extend_the_review_interval(tmp_path):
    home = _home(tmp_path)
    asked = [{"t": "asked", "qid": f"l:german-001-greetings:{n}", "topic": "german"}
             for _ in range(3) for n in (1, 2)]
    assert telegram._next_question(home, asked, today=DAY0 + dt.timedelta(days=3))["qid"].startswith("l:")
    answered = [{"t": "answered", "qid": event["qid"], "ok": True} for event in asked]
    assert not telegram._next_question(home, asked + answered, today=DAY0 + dt.timedelta(days=3))["qid"].startswith("l:")


def test_a_lesson_answer_is_graded_with_alternatives(tmp_path):
    home = _home(tmp_path)
    q = telegram.find_question(home, "l:german-001-greetings:1")
    assert telegram._is_right(q, "Morgen") and telegram._is_right(q, "guten morgen") and not telegram._is_right(q, "Abend")
