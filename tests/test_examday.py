"""The days around an exam and /calc on the phone: SQL until three days before the Database exam, a light day before an exam
(5 questions from misses and reviews, nothing new, bed by 22:00), the checklist a week ahead, the Sunday of the last week, and
/calc with fresh numbers, a worked solution and mastery. Made-up data only."""
import datetime as dt
import json

from lifeos import examday, fullexam, lessonplan, mastery, telegram, tgcalc, tgtext
from test_strict_prep import Api, _home

D = dt.date
EXAMS = "- 2030-01-19 | database | exam | 3 | booked\n- 2030-01-19 | data-engineering | exam | 3 | booked\n"


def _exam_home(tmp_path, served="2030-01-07,elective,101-db-01-a\n"):
    home = _home(tmp_path, served)
    (home / "life" / "exams.md").write_text(EXAMS, encoding="utf-8")
    (home / "plan" / "rubrics").mkdir(parents=True)
    (home / "plan" / "rubrics" / "database.md").write_text("database | 6 | Explain WHERE. | rows: single rows\n", encoding="utf-8")
    plan = home / "life" / "study-plan.md"
    plan.write_text(plan.read_text(encoding="utf-8") + "- exam-check | 7 | check the exam time and the allowed aids; ID card ready\n",
                    encoding="utf-8")
    return home


def test_sql_every_morning_until_three_days_before_the_database_exam(tmp_path):
    home = _exam_home(tmp_path)
    assert examday.detail_kind(home, D(2030, 1, 16), True) == "sql"  # three days before
    assert examday.detail_kind(home, D(2030, 1, 17), True) == "write"
    assert examday.detail_kind(home, D(2030, 1, 18), True) is None and examday.detail_kind(home, D(2030, 1, 18), False) is None
    assert examday.detail_kind(home, D(2030, 1, 20), True) == "write"  # after the exam


def test_the_day_before_an_exam_is_light_recall_from_misses_only(tmp_path):
    home = _exam_home(tmp_path)
    eve = D(2030, 1, 18)
    assert lessonplan.round_size(home, eve) == 5 and lessonplan.round_size(home, D(2030, 1, 17)) == 10
    assert lessonplan.round_scope(home, eve) == "electives"
    assert mastery.pick(home, [], eve, []) is None  # nothing missed or due: no new material
    wrong = {"t": "answered", "qid": "l:elective-101-db-01-a:2", "ok": False, "at": "2030-01-17T09:00", "topic": "database"}
    assert mastery.pick(home, [wrong], eve, [])["qid"] == "l:elective-101-db-01-a:2"
    assert fullexam.paper_plan(home, eve) == []
    text = tgtext.plan_text(home, dt.datetime(2030, 1, 18, 6, 0))
    assert "light recall only" in text and "bed by 22:00" in text and "no mock" in text and "a light round of 5" in text


def test_a_week_before_each_exam_the_checklist_line_appears_once(tmp_path):
    home = _exam_home(tmp_path)
    assert any("check the exam time" in x and "in 7 days" in x for x in examday.plan_lines(home, D(2030, 1, 12)))
    assert not any("check the exam time" in x for x in examday.plan_lines(home, D(2030, 1, 13)))


def test_the_sunday_of_the_last_week_keeps_three_papers_not_nine(tmp_path):
    from test_papers import _home as paper_home
    home = paper_home(tmp_path, db_served=6, de_served=6, de_day="2030-01-08")  # both taught that week
    plan = fullexam.paper_plan(home, D(2030, 1, 13))
    assert [(p["topic"], p["count"]) for p in plan] == [("database", 1), ("data-engineering", 1), ("weakest", 1)]


def test_calc_gives_fresh_numbers_marks_with_tolerance_and_shows_the_solution(tmp_path):
    home = _exam_home(tmp_path, "2030-01-07,elective,101-db-01-a\n2030-01-08,elective,202-de-02-x\n")
    api, now = Api(), dt.datetime(2030, 1, 9, 10, 0)
    telegram.reply(home, api, "/calc de", now)
    ev = [json.loads(x) for x in (home / "logs" / "hourly.jsonl").read_text(encoding="utf-8").splitlines()]
    ask = next(e for e in ev if e["t"] == "calcask")
    assert ask["gen"] in ("mtbf", "rocof", "pofod") and "🧮" in api.sent[-1]
    q = __import__("lifeos.examcalc", fromlist=["x"]).make(ask["gen"], ask["seed"])
    telegram.reply(home, api, f"about {q['answer']}", now.replace(minute=5))
    assert api.sent[-1].startswith("✅ Right.") and "Worked:" in api.sent[-1]
    telegram.reply(home, api, "/calc de", now.replace(minute=6))
    telegram.reply(home, api, "999999", now.replace(minute=7))
    assert api.sent[-1].startswith("❌ Not quite.") and "Worked:" in api.sent[-1]
    telegram.reply(home, api, "/calc itp", now.replace(minute=8))
    assert "No calculation is taught yet" in api.sent[-1]
    assert "Calculations:" in tgcalc.stats_text(home, telegram.read_events(home), now.date())


def test_calc_mastery_needs_two_right_days(tmp_path):
    rows = [{"t": "calcmark", "gen": "mtbf", "ok": True, "at": "2030-01-08T09:00"}]
    assert not tgcalc.mastered(tgcalc.stats(rows)["mtbf"])
    rows.append({"t": "calcmark", "gen": "mtbf", "ok": True, "at": "2030-01-09T09:00"})
    assert tgcalc.mastered(tgcalc.stats(rows)["mtbf"])


def test_no_best_next_hour_on_the_day_before_or_on_the_exam_day(tmp_path, monkeypatch):
    from lifeos import yieldplan
    home = _exam_home(tmp_path)
    calls = []
    def best_hour(h, d):
        calls.append(d)
        return {"topic": "database", "part": "A", "gain": 9, "concepts": []}
    monkeypatch.setattr(yieldplan, "best_hour", best_hour)
    assert "Best next hour" in tgtext.plan_text(home, dt.datetime(2030, 1, 17, 6, 0))
    assert "Best next hour" not in tgtext.plan_text(home, dt.datetime(2030, 1, 18, 6, 0))
    assert "Best next hour" not in tgtext.plan_text(home, dt.datetime(2030, 1, 19, 6, 0))
    assert calls == [D(2030, 1, 17)]
