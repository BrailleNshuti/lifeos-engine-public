"""Mock papers: three different papers per course in play every Sunday, one full paper per course plus a weakest-topics paper
on each day of the last week before an exam day, none on the day before or on the exam day. Made-up data only."""
import datetime as dt
import json

from lifeos import fullexam

D = dt.date
EXAM = D(2030, 1, 19)  # a Saturday


def _home(home, db_served=6, de_served=0, de_day="2030-01-08"):
    base = home / "learning" / "lessons" / "elective"
    base.mkdir(parents=True)
    rows = ["date,track,lesson"]
    for code, block, count, done, day in (("db", 1, 6, db_served, "2030-01-02"), ("de", 2, 6, de_served, de_day)):
        for i in range(1, count + 1):
            stem = f"{block}{i:02d}-{code}-{i:02d}-topic"
            (base / f"{stem}.md").write_text(f"# {code} {i}\nBody.\n\n## Quiz\n- Q: q{i}? | A: r | W: a; b; c\n", encoding="utf-8")
            if i <= done:
                rows.append(f"{day},elective,{stem}")
    (home / "logs").mkdir()
    (home / "logs" / "daily.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    pool = home / "learning" / "mocks"
    pool.mkdir(parents=True)
    for topic, code in (("database", "db"), ("data-engineering", "de")):
        (pool / f"{topic}-pool.md").write_text("".join(
            f"- Q: {code} question {i}-{k}? | A: right {i}{k} | W: w1 {i}{k}; w2 {i}{k}; w3 {i}{k} | L: {code}-{i:02d}\n"
            for i in range(1, 7) for k in range(7)), encoding="utf-8")
    rubrics = home / "plan" / "rubrics"
    rubrics.mkdir(parents=True)
    for topic in ("database", "data-engineering"):
        (rubrics / f"{topic}.md").write_text("".join(f"{topic} | {p} | Explain {topic} part {p}{k}. | idea: idea\n"
                                                    for p in (6, 8, 10) for k in range(2)), encoding="utf-8")
    (home / "life").mkdir()
    (home / "life" / "exams.md").write_text(f"- {EXAM} | database | exam | 3 | booked\n- {EXAM} | data-engineering | exam | 3 | booked\n",
                                            encoding="utf-8")
    return home


def test_a_sunday_gives_three_papers_for_each_course_taught_that_week(tmp_path):
    home = _home(tmp_path, db_served=6, de_served=2)
    plan = fullexam.paper_plan(home, D(2030, 1, 13) - dt.timedelta(days=7))  # Sun 6 Jan: db taught that week, de not yet
    assert [(p["topic"], p["count"], p["state"]) for p in plan] == [("database", 3, "full")]
    plan = fullexam.paper_plan(_home(tmp_path / "b", db_served=6, de_served=2, de_day="2030-01-02"), D(2030, 1, 6))
    assert [(p["topic"], p["count"], p["state"]) for p in plan] == [("database", 3, "full"), ("data-engineering", 3, "partial")]
    text = "\n".join(fullexam.paper_lines(tmp_path / "b", D(2030, 1, 6)))
    assert "6 papers" in text and "lessons 1-2 of 6" in text


def test_the_last_week_has_three_ninety_minute_papers_a_day_and_the_eve_none(tmp_path):
    home = _home(tmp_path, db_served=6, de_served=6, de_day="2030-01-03")
    for day in (D(2030, 1, 13), D(2030, 1, 14), D(2030, 1, 17)):
        plan = fullexam.paper_plan(home, day)
        assert [p["topic"] for p in plan] == ["database", "data-engineering", "weakest"]
        assert [p["minutes"] for p in plan] == [90, 90, 90]
    assert fullexam.paper_plan(home, D(2030, 1, 18)) == [] and fullexam.paper_plan(home, EXAM) == []
    assert fullexam.paper_plan(home, D(2030, 1, 12)) == []  # a Saturday before the last week: prep, no papers
    assert "3 papers, about 4 h 30 min" in fullexam.paper_lines(home, D(2030, 1, 14))[0]


def test_three_partial_papers_of_one_week_share_no_question(tmp_path):
    home = _home(tmp_path, db_served=3)
    sunday = D(2030, 1, 6)
    seen = []
    for k in range(3):
        sheet, _ = fullexam.build(home, "database", 100 + k, sunday.isoformat(), name=f"exam-database-{sunday}-s{k}")
        key = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
        seen.append({q["question"] for q in key["mc"]})
    assert all(len(s) == 7 for s in seen) and not (seen[0] & seen[1]) and not (seen[1] & seen[2]) and not (seen[0] & seen[2])


def test_the_weakest_paper_mixes_both_courses_and_leans_on_wrong_answers(tmp_path):
    home = _home(tmp_path, db_served=6, de_served=6, de_day="2030-01-03")
    (home / "logs" / "hourly.jsonl").write_text("".join(json.dumps(
        {"t": "answered", "at": "2030-01-10T09:00", "qid": "l:elective-104-db-04-topic:1", "topic": "database", "ok": False}) + "\n"
        for _ in range(3)), encoding="utf-8")
    sheet, total = fullexam.build(home, "weakest", 1, "2030-01-14", name="exam-weakest-2030-01-14-s1")
    key = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
    skills = [q["skill"] for q in key["mc"]]
    assert total == 90 and len(key["mc"]) == 14 and len(key["written"]) == 6
    assert sum(s.startswith("database:") for s in skills) == 7 and all(s == "database:db-04" for s in skills[:7])


def test_electives_only_rounds_leave_out_the_mini_mocks_of_other_exams(tmp_path):
    from lifeos import tgtext
    home = _home(tmp_path, db_served=3)
    (home / "life" / "exams.md").write_text((home / "life" / "exams.md").read_text(encoding="utf-8")
                                            + "- 2030-03-01 | flute | exam | 1\n", encoding="utf-8")
    (home / "life" / "hourly.md").write_text("".join(f"- flute | Note {i}? | c{i} | It is. | a{i}; b{i}; d{i}\n" for i in range(6)),
                                             encoding="utf-8")
    (home / "life" / "study-plan.md").write_text("- elective | 2030-02-01 | db, de | 3 a day\n- round | 2030-01-01 | 10 | electives\n",
                                                 encoding="utf-8")
    sunday = tgtext.plan_text(home, dt.datetime(2030, 1, 6, 6, 0))
    assert "Database: 3 partial papers" in sunday and "flute" not in sunday
    assert "1 full paper, 90 min (" in "\n".join(fullexam.paper_lines(_home(tmp_path / "c", 6, 6, "2030-01-03"), D(2030, 1, 14)))
