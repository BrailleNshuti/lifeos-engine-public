"""lifeos scorecard: six yes/no proofs for one day, read from plain logs. Made-up data."""
import datetime as dt
import json
import shutil
from pathlib import Path

from lifeos import scorecard

DAY = dt.date(2026, 12, 2)


def _write(home, rel, text):
    path = Path(home) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _events(*events):
    return "".join(json.dumps(e) + "\n" for e in events)


def _answered(qid, ok, day=DAY):
    return {"t": "answered", "at": f"{day.isoformat()}T10:00", "qid": qid, "topic": "german", "answer": "x", "ok": ok}


def test_empty_day_scores_zero_of_five(tmp_path):
    card = scorecard.day_card(tmp_path, DAY)
    assert (card["done"], card["total"]) == (0, 5)
    assert "Daily pack served" not in [i["label"] for i in card["items"]] and card["tier"] == "none"


def test_each_proof_counts_once_it_is_in_the_logs(tmp_path):
    _write(tmp_path, "logs/daily.csv", "date,track,lesson\n2026-12-02,german,001-greetings\n")
    _write(tmp_path, "logs/health.csv", "date,sleep_h,gym,energy_1_5,note\n2026-12-02,7.5,yes,4,\n")
    _write(tmp_path, "logs/hours.csv", "date,area,hours,note\n2026-12-02,study,1.5,\n")
    _write(tmp_path, "logs/hourly.jsonl", _events(_answered("b1", True), _answered("b2", False), _answered("l:german-001-greetings:1", True)))
    card = scorecard.day_card(tmp_path, DAY)
    assert card["done"] == 5 and card["tier"] == "strong"
    questions = next(i for i in card["items"] if i["label"].startswith("Answered"))
    assert "3 answered, 2 right" in questions["detail"]


def test_answers_from_another_day_do_not_count(tmp_path):
    _write(tmp_path, "logs/hourly.jsonl", _events(*[_answered(f"b{n}", True, DAY - dt.timedelta(days=1)) for n in range(5)]))
    assert scorecard.day_card(tmp_path, DAY)["done"] == 0


def test_gym_no_is_not_done_and_two_answers_are_not_enough(tmp_path):
    _write(tmp_path, "logs/health.csv", "date,sleep_h,gym,energy_1_5,note\n2026-12-02,6,no,3,\n")
    _write(tmp_path, "logs/hourly.jsonl", _events(_answered("b1", True), _answered("b2", True)))
    done = {i["label"]: i["done"] for i in scorecard.day_card(tmp_path, DAY)["items"]}
    assert done["Gym"] is False and done["Sleep logged"] is True and done["Answered 3 or more questions"] is False


def test_render_lists_every_item_with_a_mark(tmp_path):
    text = scorecard.render(scorecard.day_card(tmp_path, DAY))
    assert "0/5" in text and text.count("[ ]") == 5


def test_cli_scorecard_prints_the_day(tmp_path, capsys):
    from lifeos.cli import main

    demo = Path(__file__).resolve().parent.parent / "examples" / "demo-home"
    home = tmp_path / "home"
    shutil.copytree(demo, home)
    assert main(["--home", str(home), "scorecard", "--date", "2026-12-02"]) == 0
    assert "Scorecard 2026-12-02" in capsys.readouterr().out


def test_minimum_day_is_a_check_in_plus_one_answer(tmp_path):
    _write(tmp_path, "logs/health.csv", "date,sleep_h,gym,energy_1_5,note\n2026-12-02,6,no,2,\n")
    assert scorecard.day_card(tmp_path, DAY)["tier"] == "none"
    _write(tmp_path, "logs/hourly.jsonl", _events(_answered("b1", True)))
    card = scorecard.day_card(tmp_path, DAY)
    assert card["tier"] == "minimum" and card["done"] == 1


def test_solid_day_adds_movement_or_study_hours(tmp_path):
    _write(tmp_path, "logs/health.csv", "date,sleep_h,gym,energy_1_5,note\n2026-12-02,7,yes,3,\n")
    _write(tmp_path, "logs/hourly.jsonl", _events(_answered("b1", True)))
    assert scorecard.day_card(tmp_path, DAY)["tier"] == "solid"


def test_study_attempts_count_as_answers(tmp_path):
    rows = "".join(json.dumps({"question_id": f"q{i}", "date": DAY.isoformat(), "rating": "good"}) + "\n" for i in range(3))
    _write(tmp_path, "logs/study-attempts.jsonl", rows)
    card = scorecard.day_card(tmp_path, DAY)
    assert card["items"][0]["done"] is True and "3 answered" in card["items"][0]["detail"]


def test_only_study_and_german_hours_count(tmp_path):
    _write(tmp_path, "logs/hours.csv", f"date,area,hours,note\n{DAY.isoformat()},work,6,\n")
    assert scorecard.day_card(tmp_path, DAY)["items"][2]["done"] is False
    _write(tmp_path, "logs/hours.csv", f"date,area,hours,note\n{DAY.isoformat()},work,6,\n{DAY.isoformat()},german,1.5,\n")
    item = scorecard.day_card(tmp_path, DAY)["items"][2]
    assert item["done"] is True and item["detail"] == "1.5 h"


def test_latest_health_row_of_the_day_wins(tmp_path):
    _write(tmp_path, "logs/health.csv", f"date,sleep_h,gym,energy_1_5,note\n{DAY.isoformat()},5,no,2,\n{DAY.isoformat()},7,yes,4,\n")
    items = {i["label"]: i for i in scorecard.day_card(tmp_path, DAY)["items"]}
    assert items["Gym"]["done"] is True and items["Sleep logged"]["detail"] == "7"


def test_receipts_show_only_saved_recent_attempts_once(tmp_path):
    ref = "tg-" + "a" * 20
    other = "tg-" + "b" * 20
    ack = {"t": "answer_ack", "attempt_ref": ref}
    event = {**_answered("private-question", True), "attempt_ref": ref, "update_id": 88}
    missed = {**_answered("private-question", False), "attempt_ref": other}
    _write(tmp_path, "logs/hourly.jsonl", _events(
        {"t": "answer_ack", "attempt_ref": "tg-" + "d" * 20},
        event, ack, event, missed, {**missed, "at": "bad", "skipped": True},
    ))
    date = DAY.isoformat()
    recent = scorecard.recent_telegram_receipts(tmp_path, date, date)
    assert recent == [
        {"ref": ref, "at": f"{date}T10:00", "topic": "german", "correct": True, "feedback_sent": True},
        {"ref": other, "at": f"{date}T10:00", "topic": "german", "correct": False, "feedback_sent": False},
    ]
    assert scorecard.telegram_week(tmp_path, date, date)["answered"] == 2
