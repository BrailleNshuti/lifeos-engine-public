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

def test_explicit_mocks_ignore_served_logs_and_follow_checkpoint(tmp_path):
    from lifeos import coveredscope, dbcheckpoint
    _home(tmp_path, served=14, de_served=6)
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "covered-recall.json").write_text(json.dumps({
        "starts": "2030-01-05",
        "units": {"db": {"1": ["db-01", "db-02"],
                         "2": [f"db-{i:02d}" for i in range(3, 15)]},
                  "de": {"1": ["de-01"]}},
        "checkpoint_db_unit1": True}), encoding="utf-8")
    (tmp_path / "life" / "exams.md").write_text(
        "- 2030-01-10 | database | exam | 3 | booked\n"
        "- 2030-01-10 | data-engineering | exam | 3 | booked\n", encoding="utf-8")
    log = tmp_path / "logs" / "hourly.jsonl"
    now = dt.datetime.combine(SUNDAY, dt.time(9))
    events = []
    def save():
        log.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
    def covered(course, unit):
        events.append({"t": "covered_unit", "at": SUNDAY.isoformat(), "course": course, "unit": unit})
        save()
    assert coveredscope.enabled(tmp_path)
    assert coveredscope.eligible_rows(tmp_path, SUNDAY) == []
    assert fullexam.coverage(tmp_path, "database", SUNDAY)["covered"] == 0
    with pytest.raises(ValueError):
        fullexam.build(tmp_path, "database", 3, SUNDAY.isoformat())
    with pytest.raises(ValueError):
        fullexam.build(tmp_path, fullexam.WEAKEST, 3, SUNDAY.isoformat())
    covered("db", "1")
    covered("db", "2")
    covered("de", "1")
    cov = fullexam.coverage(tmp_path, "database", SUNDAY)
    assert cov["tags"] == {"db-01", "db-02"}
    assert {"-".join(r["lesson"].split("-")[1:3]) for r in coveredscope.eligible_rows(tmp_path, SUNDAY)} == {"db-01", "db-02", "de-01"}
    key = _key(fullexam.build(tmp_path, "database", 3, SUNDAY.isoformat())[0])
    assert key["mode"] == "partial" and not key["sql"] and not key["written"]
    assert {q["skill"].split(":")[-1] for q in key["mc"]} <= cov["tags"]
    key = _key(fullexam.build(tmp_path, "database:mini", 5, SUNDAY.isoformat())[0])
    assert {q["skill"].split(":")[-1] for q in key["mc"]} <= cov["tags"]
    weak = _key(fullexam.build(tmp_path, fullexam.WEAKEST, 3, SUNDAY.isoformat())[0])
    assert {q["skill"].split(":")[-1] for q in weak["mc"]} <= {"db-01", "db-02", "de-01"}
    assert weak["mode"] == "practice" and not weak["written"]
    with pytest.raises(ValueError, match="whole paper requires"):
        fullexam.build_from_paper(tmp_path, {"stem": "database-paper-01"}, SUNDAY.isoformat())
    plan = fullexam.paper_plan(tmp_path, SUNDAY)
    assert all(p["state"] not in ("full", "weakest") for p in plan)
    assert any(p["state"] == "weakest-partial" for p in plan)
    form = dbcheckpoint.FORMS[0][0]
    events += [dbcheckpoint._event(dbcheckpoint.ISSUED, form, now),
               dbcheckpoint._event(dbcheckpoint.SCORED, form, now, picks=dbcheckpoint.answer_key(form))]
    save()
    assert {"-".join(r["lesson"].split("-")[1:3]) for r in coveredscope.eligible_rows(tmp_path, SUNDAY)} == {f"db-{i:02d}" for i in range(1, 15)} | {"de-01"}
    assert fullexam.coverage(tmp_path, "database", SUNDAY) is None
    key = _key(fullexam.build(tmp_path, "database", 3, SUNDAY.isoformat())[0])
    assert key["mode"] == "mixed" and len(key["sql"]) == 3
    assert fullexam.coverage(tmp_path, "data-engineering", SUNDAY)["covered"] == 1
