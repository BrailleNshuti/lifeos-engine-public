"""A restart line (`- restart | date | elective`) makes everything of the electives count from that day: lessons served,
answers, reviews, mocks. History stays in the files. Made-up data only."""
import datetime as dt
import json

from lifeos import daily, eventlog, focus, hourlesson, lessonplan, mockcount, restart

D = dt.date
PLAN = "- restart | 2030-01-10 | elective\n- elective | 2030-01-20 | db, de | 3 a day\n- prep | 2030-01-01 | saturday\n"


def _home(tmp_path, plan=PLAN):
    (tmp_path / "life").mkdir(parents=True, exist_ok=True)
    (tmp_path / "life" / "study-plan.md").write_text(plan, encoding="utf-8")
    lessons = tmp_path / "learning" / "lessons" / "elective"
    lessons.mkdir(parents=True, exist_ok=True)
    for stem in ("101-db-01-a", "102-db-02-b", "201-de-01-c"):
        (lessons / f"{stem}.md").write_text(f"# {stem}\nBody.\n\n## Quiz\n- Q: q of {stem}? | A: yes\n", encoding="utf-8")
    (tmp_path / "learning" / "lessons" / "class").mkdir(parents=True, exist_ok=True)
    (tmp_path / "learning" / "lessons" / "class" / "001-x.md").write_text("# x\nBody.\n", encoding="utf-8")
    (tmp_path / "logs").mkdir(exist_ok=True)
    (tmp_path / "logs" / "daily.csv").write_text(
        "date,track,lesson\n2030-01-08,elective,101-db-01-a\n2030-01-08,class,001-x\n2030-01-10,elective,102-db-02-b\n", encoding="utf-8")
    return tmp_path


def _events(home, rows):
    (home / "logs" / "hourly.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_the_restart_line_is_read_and_ignored_by_the_pacing_plan(tmp_path):
    home = _home(tmp_path)
    assert restart.cutoff(home) == D(2030, 1, 10)
    assert set(lessonplan.read_plan(home)) == {"elective"}
    assert restart.cutoff(_home(tmp_path / "none", plan="- elective | 2030-01-20 | db\n")) is None


def test_elective_rows_before_the_restart_are_not_served_any_more(tmp_path):
    home = _home(tmp_path)
    rows = daily.load(home)
    assert [r["lesson"] for r in rows] == ["001-x", "102-db-02-b"]  # other tracks keep their history
    nxt = hourlesson.next_lesson(home, "elective")
    assert nxt.stem == "101-db-01-a"  # lesson 1 again
    assert (home / "logs" / "daily.csv").read_text(encoding="utf-8").count("101-db-01-a") == 1  # nothing deleted


def test_answers_and_lesson_events_of_the_electives_before_the_restart_do_not_count(tmp_path):
    home = _home(tmp_path)
    _events(home, [
        {"t": "answered", "at": "2030-01-09T08:00", "qid": "a", "topic": "database", "ok": False},
        {"t": "answered", "at": "2030-01-09T08:05", "qid": "b", "topic": "python", "ok": True},
        {"t": "lesson", "at": "2030-01-09T09:00", "track": "elective", "key": "elective-101-db-01-a"},
        {"t": "answered", "at": "2030-01-10T08:00", "qid": "c", "topic": "database", "ok": True},
    ])
    kept = [json.loads(r) for r in eventlog.lines(home)]
    assert [e.get("qid") or e["t"] for e in kept] == ["b", "c"]
    assert focus.accuracy_by_topic(home)["database"][1] == 1
    assert (home / "logs" / "hourly.jsonl").read_text(encoding="utf-8").count('"qid": "a"') == 1


def test_mocks_before_the_restart_leave_readiness(tmp_path):
    home = _home(tmp_path)
    (home / "logs" / "mocks.jsonl").write_text(
        json.dumps({"date": "2030-01-09", "topic": "database", "n": 10, "right": 10}) + "\n"
        + json.dumps({"date": "2030-01-11", "topic": "database", "n": 10, "right": 5}) + "\n", encoding="utf-8")
    assert [r["date"] for r in mockcount.read(home)] == ["2030-01-11"]


def test_day_one_of_the_restart_is_one_plain_line_in_the_morning_and_evening(tmp_path):
    home = _home(tmp_path)
    rows = daily.load(home)
    morning = lessonplan.brief_lines(home, D(2030, 1, 10), rows)
    evening = lessonplan.evening_lines(home, D(2030, 1, 10), rows)
    assert sum("Day 1 of the restart" in line for line in morning) == 1
    assert sum("Day 1 of the restart" in line for line in evening) == 1
    assert not any("restart" in line for line in lessonplan.brief_lines(home, D(2030, 1, 11), rows))
    words = " ".join(morning + evening).lower()
    assert not any(w in words for w in ("behind", "failed", "lost", "wasted"))


def test_the_elective_topics_match_the_course_list():
    assert restart.ELECTIVE_TOPICS == frozenset(lessonplan.COURSES.values())


def test_concept_misses_before_the_restart_leave_the_prep_and_the_best_hour(tmp_path):
    from lifeos import tgprep, yieldplan
    home = _home(tmp_path)
    (home / "logs" / "misses.jsonl").write_text(
        json.dumps({"date": "2030-01-09", "topic": "database", "cause": "concept", "rule": "missing:old"}) + "\n"
        + json.dumps({"date": "2030-01-11", "topic": "database", "cause": "concept", "rule": "missing:new"}) + "\n", encoding="utf-8")
    assert tgprep._concept_gaps(home, D(2030, 1, 12)) == ["new"]
    assert yieldplan._concepts(home, "database") == ["new"]
