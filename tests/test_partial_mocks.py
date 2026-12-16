"""Mocks test only what was taught: a started course gets a partial mock from lessons served before the day, labelled with
its coverage, counted apart from complete papers. Made-up data only."""
import datetime as dt
import json

import pytest

from lifeos import brain, fullexam, lessonplan, mockcount

D = dt.date
SUNDAY = D(2030, 1, 6)


def _home(home, served=7, total=14, de_served=0):
    base = home / "learning" / "lessons" / "elective"
    base.mkdir(parents=True)
    rows = ["date,track,lesson"]
    for code, block, count, done in (("db", 1, total, served), ("de", 2, 6, de_served), ("ita", 3, 4, 0)):
        for i in range(1, count + 1):
            stem = f"{block}{i:02d}-{code}-{i:02d}-topic"
            (base / f"{stem}.md").write_text(f"# {code} {i}\nBody.\n\n## Quiz\n- Q: q{i}? | A: r | W: a; b; c\n", encoding="utf-8")
            if i <= done:
                rows.append(f"2030-01-0{1 + i % 4},elective,{stem}")
    (home / "logs").mkdir()
    (home / "logs" / "daily.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    pool = home / "learning" / "mocks"
    pool.mkdir(parents=True)
    for topic, code, count in (("database", "db", total), ("data-engineering", "de", 6), ("it-architecture", "ita", 4)):
        (pool / f"{topic}-pool.md").write_text("".join(
            f"- Q: {code} question {i}-{k}? | A: right {i}{k} | W: w1 {i}{k}; w2 {i}{k}; w3 {i}{k} | L: {code}-{i:02d}\n"
            for i in range(1, count + 1) for k in range(3)), encoding="utf-8")
    rubrics = home / "plan" / "rubrics"
    rubrics.mkdir(parents=True)
    (rubrics / "database.md").write_text(
        "database | 8 | Explain a join. | join\ndatabase | 10 | Explain keys. | keys\ndatabase | 10 | Explain a dependency. | dependency\n",
        encoding="utf-8")


def _key(sheet):
    return json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))


def test_partial_mock_uses_only_lessons_served_before_the_day(tmp_path):
    _home(tmp_path)
    sheet, total = fullexam.build(tmp_path, "database", 3, SUNDAY.isoformat())
    key = _key(sheet)
    lessons = {q["skill"].split(":")[1] for q in key["mc"]}
    assert lessons <= {f"db-{i:02d}" for i in range(1, 8)} and len(key["mc"]) == 7  # a third of the 21 taught lines
    assert (key["sql"], key["written"], key["mode"]) == ([], [], "partial")
    assert key["coverage"] == {"label": "lessons 1-7 of 14", "covered": 7, "total": 14}
    assert key["minutes"] == total == 21
    text = sheet.read_text(encoding="utf-8")
    assert "Partial mock" in text and "lessons 1-7 of 14" in text


def test_small_coverage_gives_a_small_sheet_and_none_gives_no_sheet(tmp_path):
    _home(tmp_path, de_served=1)
    sheet, _ = fullexam.build(tmp_path, "data-engineering", 3, SUNDAY.isoformat())
    assert len(_key(sheet)["mc"]) == 3 and _key(sheet)["coverage"]["label"] == "lesson 1 of 6"
    with pytest.raises(ValueError, match="has been taught yet"):
        fullexam.build(tmp_path, "it-architecture", 3, SUNDAY.isoformat())


def test_mini_mock_is_restricted_too(tmp_path):
    _home(tmp_path, served=2)
    sheet, _ = fullexam.build(tmp_path, "database:mini", 3, SUNDAY.isoformat(), name="exam-database-mini-2030-01-06")
    assert {q["skill"].split(":")[1] for q in _key(sheet)["mc"]} <= {"db-01", "db-02"}


def test_a_finished_course_gets_the_complete_paper(tmp_path):
    _home(tmp_path, served=14)
    key = _key(fullexam.build(tmp_path, "database", 3, SUNDAY.isoformat())[0])
    assert key["mode"] == "mixed" and len(key["sql"]) == 3 and "coverage" not in key


def test_partial_result_is_logged_with_coverage_and_kept_out_of_readiness(tmp_path, capsys):
    _home(tmp_path)
    sheet, _ = fullexam.build(tmp_path, "database", 3, SUNDAY.isoformat())
    answers = {i: k["answer"] for i, k in enumerate(_key(sheet)["mc"], 1)}
    fullexam.finish(tmp_path, sheet, answers, SUNDAY, recall=False, meta={"elapsed": 600})
    row = mockcount.read(tmp_path)[-1]
    assert row["mode"] == "partial" and row["coverage"]["label"] == "lessons 1-7 of 14"
    assert not mockcount.counts(row) and mockcount.counts_partial(row)
    assert lessonplan.readiness(tmp_path, "database") == (0, [])
    assert mockcount.partial_note(tmp_path, "database") == "; last partial 100% (covers lessons 1-7 of 14)"
    brain.forecast(tmp_path, SUNDAY)
    out = capsys.readouterr().out
    assert "database" in out and "covers lessons 1-7 of 14" in out and "not a forecast for the whole course" in out


def test_overtime_partial_does_not_count():
    row = {"topic": "database", "n": 14, "right": 14, "elapsed": 9999, "overtime": True, "mode": "partial", "full": False,
           "coverage": {"label": "lessons 1-7 of 14", "covered": 7, "total": 14}}
    assert not mockcount.counts_partial(row)
    assert mockcount.counts_partial({**row, "overtime": False})


def test_sunday_plan_and_lines_name_the_coverage_per_course(tmp_path):
    _home(tmp_path, de_served=1)
    plan = fullexam.sunday_plan(tmp_path, SUNDAY)
    assert plan["database"] == {"state": "partial", "label": "lessons 1-7 of 14", "questions": 7}
    assert plan["data-engineering"]["questions"] == 3 and plan["it-architecture"]["state"] == "not started"
    text = "\n".join(lessonplan.mock_lines(tmp_path, SUNDAY, [], cover=plan))
    assert "Database: partial mock, lessons 1-7 of 14 (7 multiple-choice questions from those lessons only" in text
    assert "Data Engineering: partial mock, lesson 1 of 6 (3 multiple-choice" in text
    assert "IT Architecture: not started, not tested yet" in text


def test_sunday_and_saturday_morning_plans(tmp_path):
    from lifeos import tgtext
    _home(tmp_path, de_served=1)
    (tmp_path / "life").mkdir(exist_ok=True)
    (tmp_path / "life" / "study-plan.md").write_text(
        "- elective | 2030-02-01 | db, de, ita | 2 a day\n- prep | 2030-01-01 | saturday\n", encoding="utf-8")
    sunday = tgtext.plan_text(tmp_path, dt.datetime(2030, 1, 6, 6, 0))
    assert "Database: 3 partial papers, lessons 1-7 of 14, 7 questions" in sunday and "IT Architecture" not in sunday
    assert "Data Engineering: 3 partial papers, lesson 1 of 6, 3 questions" in sunday and "6 papers, about 1 h 30 min" in sunday and "same questions" in sunday
    saturday = tgtext.plan_text(tmp_path, dt.datetime(2030, 1, 5, 6, 0))
    assert "mock prep" in saturday and "Every hour from 07:00" not in saturday
    assert "Rounds 07:00 to 12:00" in saturday and saturday.rstrip().endswith("quiet from 13:00.")
