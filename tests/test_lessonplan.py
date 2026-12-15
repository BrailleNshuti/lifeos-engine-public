"""Lesson pacing, the 06:00 and 22:00 lines, Sunday mocks and pool mock sheets. Made-up data only."""
import datetime as dt
import json
from pathlib import Path

from lifeos import daily, fullexam, lessonplan, tgtext

D = dt.date


def _lessons(home, spec):
    base = home / "learning" / "lessons" / "elective"
    base.mkdir(parents=True, exist_ok=True)
    n = 100
    for code, count in spec:
        for i in range(1, count + 1):
            n += 1
            (base / f"{n}-{code}-{i:02d}-topic-{i}.md").write_text(
                f"# {code} lesson {i}\nBody.\n\n## Quiz\n- Q: q{i}? | A: right | W: a; b; c\n", encoding="utf-8")


def _plan(home, text):
    (home / "life").mkdir(parents=True, exist_ok=True)
    (home / "life" / "study-plan.md").write_text(text, encoding="utf-8")


def test_quota_is_remaining_over_days_left(tmp_path):
    _lessons(tmp_path, [("db", 10), ("de", 10)])
    _plan(tmp_path, "- elective | 2027-01-10 | db+de\n")
    st = lessonplan.status(tmp_path, D(2027, 1, 1), [])
    assert (st["total"], st["remaining"], st["days_left"], st["quota"]) == (20, 20, 10, 2)


def test_missed_days_raise_the_quota_and_today_stays_stable(tmp_path):
    _lessons(tmp_path, [("db", 10)])
    _plan(tmp_path, "- elective | 2027-01-10 | db\n")
    rows = [{"date": "2027-01-05", "track": "elective", "lesson": "101-db-01-topic-1"}]
    st = lessonplan.status(tmp_path, D(2027, 1, 6), rows)
    assert st["quota"] == 2  # 9 left over 5 days
    rows.append({"date": "2027-01-06", "track": "elective", "lesson": "102-db-02-topic-2"})
    st = lessonplan.status(tmp_path, D(2027, 1, 6), rows)
    assert st["quota"] == 2 and st["left_today"] == 1  # serving one does not shrink today's quota


def test_hand_in_hand_alternates_by_progress_then_next_group(tmp_path):
    _lessons(tmp_path, [("db", 2), ("de", 2), ("itp", 1)])
    _plan(tmp_path, "- elective | 2027-02-01 | db+de, itp\n")
    seen, order = [], []
    for _ in range(5):
        path = lessonplan.pick(tmp_path, "elective", seen)
        order.append(lessonplan.code_of(path.stem))
        seen.append(path.stem)
    assert order == ["db", "de", "db", "de", "itp"]
    assert lessonplan.pick(tmp_path, "elective", seen) is None


def test_no_plan_serves_one_a_day(tmp_path):
    _lessons(tmp_path, [("db", 3)])
    assert lessonplan.allowed(tmp_path, D(2027, 1, 1), [])
    rows = [{"date": "2027-01-01", "track": "elective", "lesson": "101-db-01-topic-1"}]
    assert not lessonplan.allowed(tmp_path, D(2027, 1, 1), rows)
    assert lessonplan.allowed(tmp_path, D(2027, 1, 2), rows)


def test_daily_make_serves_only_the_quota_and_topics_are_courses(tmp_path):
    _lessons(tmp_path, [("db", 4), ("de", 4)])
    _plan(tmp_path, "- elective | 2027-01-04 | db+de\n")
    out = daily.make(tmp_path, D(2027, 1, 1))
    assert [r["track"] for r in out["rows"]] == ["elective"]
    qs = daily.questions(tmp_path)
    assert qs and qs[0]["topic"] == "database"
    assert lessonplan.status(tmp_path, D(2027, 1, 1), daily.load(tmp_path))["left_today"] == 1


def test_morning_and_evening_lines_say_why_and_where_it_leads(tmp_path):
    _lessons(tmp_path, [("db", 4), ("de", 4)])
    _plan(tmp_path, "- elective | 2027-01-04 | db+de\n- milestone | 2027-04-22 | first goal reached\n")
    rows = daily.load(tmp_path)
    text = "\n".join(lessonplan.brief_lines(tmp_path, D(2027, 1, 1), rows) + lessonplan.milestone_lines(tmp_path, D(2027, 1, 1)))
    assert "2 a day" in text and "Database: db lesson 1" in text and "Why:" in text and "first goal reached" in text
    ev = lessonplan.evening_lines(tmp_path, D(2027, 1, 1), rows)[0]
    assert "0/2 lessons today" in ev and "tomorrow's quota" in ev


def test_plan_text_includes_elective_block(tmp_path):
    _lessons(tmp_path, [("db", 2)])
    _plan(tmp_path, "- elective | 2027-01-03 | db\n")
    text = tgtext.plan_text(tmp_path, dt.datetime(2027, 1, 1, 6, 0))
    assert "Electives:" in text


def test_sunday_mock_lines_and_readiness(tmp_path):
    (tmp_path / "logs").mkdir()
    rows = [{"date": f"2027-01-{d:02d}", "topic": "database", "n": 60, "right": r, "full": True,
             "parts": {"C written": [18, 18]}, "elapsed": 3600} for d, r in ((3, 58), (10, 59), (17, 60))]
    (tmp_path / "logs" / "mocks.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    assert lessonplan.readiness(tmp_path, "database") == (3, [96.7, 98.3, 100.0])
    exams = [{"topic": "cloud", "kind": "exam"}, {"topic": "cv-project", "kind": "case"}]
    sunday, monday = D(2027, 1, 17), D(2027, 1, 18)
    text = "\n".join(lessonplan.mock_lines(tmp_path, sunday, exams))
    assert "database: mixed mock" in text and "3/3" in text and "cloud: mini mock" in text and "cv-project" not in text
    assert lessonplan.mock_lines(tmp_path, monday, exams) == []


def test_full_database_keeps_sql_and_writing_when_a_pool_exists(tmp_path):
    pool = tmp_path / "learning" / "mocks"
    pool.mkdir(parents=True)
    pool.joinpath("database-pool.md").write_text(
        "".join(f"- Q: question {i}? | A: right {i} | W: w1 {i}; w2 {i}; w3 {i} | L: db-01\n" for i in range(30)), encoding="utf-8")
    rubrics = tmp_path / "plan" / "rubrics"
    rubrics.mkdir(parents=True)
    (rubrics / "database.md").write_text("database | 8 | Explain a join. | join\ndatabase | 10 | Explain keys. | keys\ndatabase | 10 | Explain a dependency. | dependency\n", encoding="utf-8")
    assert "database" in fullexam.topics(tmp_path) and "database:mini" in fullexam.topics(tmp_path)
    sheet, total = fullexam.build(tmp_path, "database", 7, "2027-01-17")
    key = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
    assert (len(key["mc"]), len(key["sql"]), len(key["written"]), total, key["minutes"]) == (14, 3, 3, 90, 90)
    result = fullexam.mark_given(key, {i: "\n" for i in range(1,21)})[1]
    assert tuple(result["B SQL"]) == (0,20) and tuple(result["C written"]) == (0,28)
    sheet, total = fullexam.build(tmp_path, "database:mini", 7, "2027-01-17", name="exam-database-mini-2027-01-17")
    key = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
    assert (len(key["mc"]), total, key["mini"], key["topic"]) == (5, 15, True, "database")


def test_overdue_quota_is_capped(tmp_path):
    _lessons(tmp_path, [("db", 30)])
    _plan(tmp_path, "- elective | 2027-01-10 | db\n")
    st = lessonplan.status(tmp_path, D(2027, 1, 20), [])
    assert st["overdue"] and st["quota"] == lessonplan.OVERDUE_QUOTA


def test_two_mocks_on_one_day_keep_their_logged_order(tmp_path):
    (tmp_path / "logs").mkdir()
    rows = [{"topic": "database", "date": "2027-01-10", "full": True, "n": 100, "right": p,
             "parts": {"C written": [10, 20]}, "elapsed": 3600} for p in (99, 50)]
    rows.append({"topic": "database", "date": "2027-01-10", "full": True, "n": 60, "right": 60,
                 "parts": {"A multiple choice": [60, 60]}})
    (tmp_path / "logs" / "mocks.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    assert lessonplan.mock_percents(tmp_path, "database") == [99.0, 50.0]
    assert lessonplan.readiness(tmp_path, "database")[0] == 0


def test_mini_sheet_has_its_own_file_and_full_minutes(tmp_path):
    (tmp_path / "learning" / "mocks").mkdir(parents=True)
    lines = "".join(f"- Q: q{i}? | A: right | W: a; b; c\n" for i in range(30))
    (tmp_path / "learning" / "mocks" / "database-pool.md").write_text(lines, encoding="utf-8")
    full, _ = fullexam.build(tmp_path, "database", 1, "2027-01-10")
    mini, _ = fullexam.build(tmp_path, "database:mini", 1, "2027-01-10")
    assert str(full) != str(mini) and "mini" in str(mini)
    sheet_id = Path(full).stem
    assert fullexam.public(tmp_path, sheet_id, {"minutes_per_point": 1.0})["minutes"] == fullexam.POOL_MINUTES
    assert fullexam.public(tmp_path, sheet_id)["mode"] == "practice"


def test_sunday_does_not_advertise_a_pool_without_written_rubrics(tmp_path):
    pool = tmp_path / "learning" / "mocks"
    pool.mkdir(parents=True)
    (pool / "it-architecture-pool.md").write_text(
        "- Q: a synthetic question? | A: right | W: a; b; c\n" * 20, encoding="utf-8")
    mixed, minis = fullexam.sunday_modes(tmp_path, ["it-architecture"])
    text = "\n".join(lessonplan.mock_lines(tmp_path, D(2027, 1, 3), [], minis, mixed=mixed))
    assert "it-architecture: full mock unavailable" in text
    assert "it-architecture" not in minis


def test_sunday_does_not_offer_incomplete_elective_without_a_pool(tmp_path):
    rubric = tmp_path / "plan" / "rubrics"
    rubric.mkdir(parents=True)
    (rubric / "it-architecture.md").write_text("it-architecture | 6 | Explain this. | contrast", encoding="utf-8")
    mixed, _ = fullexam.sunday_modes(tmp_path, ["it-architecture", "database"])
    assert mixed == set()


def test_sunday_line_lists_only_topics_with_a_sheet(tmp_path):
    exams = [{"kind": "exam", "topic": "cloud", "date": D(2027, 3, 1)}, {"kind": "exam", "topic": "networks", "date": D(2027, 3, 2)}]
    out = "\n".join(lessonplan.mock_lines(tmp_path, D(2027, 1, 3), exams, available={"networks"}))
    assert "networks:mini" in out and "cloud:mini" not in out


def test_untimed_and_overtime_mocks_do_not_count_toward_readiness(tmp_path):
    (tmp_path / "logs").mkdir()
    base = {"topic": "database", "full": True, "n": 60, "right": 60, "parts": {"C written": [18, 18]}}
    rows = [{**base, "date": "2027-01-03"}, {**base, "date": "2027-01-10", "elapsed": 99999, "overtime": True},
            {**base, "date": "2027-01-17", "elapsed": 3000}]
    (tmp_path / "logs" / "mocks.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    assert lessonplan.mock_percents(tmp_path, "database") == [100.0]
