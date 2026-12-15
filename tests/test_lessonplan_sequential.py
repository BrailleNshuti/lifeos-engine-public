"""One course at a time, a weekly prep day without new lessons, a daily cap and lesson coverage for mocks. Made-up data only."""
import datetime as dt

from lifeos import daily, lessonplan

D = dt.date
TUE = D(2030, 1, 1)  # a Tuesday; 2030-01-05 is a Saturday


def _lessons(home, spec):
    base = home / "learning" / "lessons" / "elective"
    base.mkdir(parents=True, exist_ok=True)
    n = 0
    for block, (code, count) in enumerate(spec, 1):
        for i in range(1, count + 1):
            (base / f"{block}{i:02d}-{code}-{i:02d}-topic-{i}.md").write_text(
                f"# {code} lesson {i}\nBody {i}.\n**Earns marks:** point {code} {i}.\n\n## Quiz\n- Q: {code} q{i}? | A: right | W: a; b; c\n",
                encoding="utf-8")
            n += 1


def _plan(home, text):
    (home / "life").mkdir(parents=True, exist_ok=True)
    (home / "life" / "study-plan.md").write_text(text, encoding="utf-8")


def _row(day, stem):
    return {"date": day.isoformat(), "track": "elective", "lesson": stem}


def _serve(home, day, rows):
    """Serve today's quota the way the hourly bot does: one pick at a time."""
    while lessonplan.allowed(home, day, rows):
        path = daily.pick(home, "elective", [r["lesson"] for r in rows])
        rows.append(_row(day, path.stem))
    return rows


def test_comma_groups_run_one_course_after_another(tmp_path):
    _lessons(tmp_path, [("db", 2), ("de", 2), ("ita", 1), ("itp", 1)])
    _plan(tmp_path, "- elective | 2030-02-01 | db, de, ita, itp\n")
    seen = ["201-de-01-topic-1"]  # an early lesson of a later course is never repeated
    order = []
    while True:
        path = lessonplan.pick(tmp_path, "elective", seen)
        if not path:
            break
        order.append(path.stem[:9])
        seen.append(path.stem)
    assert order == ["101-db-01", "102-db-02", "202-de-02", "301-ita-0", "401-itp-0"]


def test_prep_day_serves_nothing_and_is_not_counted_as_a_lesson_day(tmp_path):
    _lessons(tmp_path, [("db", 20)])
    _plan(tmp_path, "- elective | 2030-01-14 | db\n- prep | 2030-01-01 | saturday\n")
    sat = D(2030, 1, 5)
    assert lessonplan.prep_day(tmp_path, sat) and not lessonplan.prep_day(tmp_path, TUE)
    st = lessonplan.status(tmp_path, sat, [])
    assert (st["quota"], st["left_today"], st["prep"]) == (0, 0, True)
    assert not lessonplan.allowed(tmp_path, sat, [])
    # 1 to 14 Jan is 14 days with two Saturdays: 12 lesson days for 20 lessons -> 2 a day
    st = lessonplan.status(tmp_path, TUE, [])
    assert (st["days_left"], st["quota"]) == (12, 2)


def test_prep_line_off_and_a_later_start(tmp_path):
    _lessons(tmp_path, [("db", 4)])
    _plan(tmp_path, "- elective | 2030-02-01 | db\n- prep | 2030-01-06 | saturday\n- prep | 2030-01-20 | off\n")
    assert not lessonplan.prep_day(tmp_path, D(2030, 1, 5))
    assert lessonplan.prep_day(tmp_path, D(2030, 1, 12))
    assert not lessonplan.prep_day(tmp_path, D(2030, 1, 26))
    assert "prep" not in lessonplan.read_plan(tmp_path)


def test_full_run_two_a_day_saturdays_off_ends_on_the_plan_date(tmp_path):
    _lessons(tmp_path, [("db", 5), ("de", 6), ("ita", 4), ("itp", 5)])
    # 20 lessons, 2 served on day one; 18 left over 2 to 11 Jan without Saturday the 5th = 9 lesson days -> 2 a day
    _plan(tmp_path, "- elective | 2030-01-11 | db, de, ita, itp | 2 a day\n- prep | 2030-01-01 | saturday\n")
    rows = [_row(TUE, "101-db-01-topic-1"), _row(TUE, "201-de-01-topic-1")]
    assert lessonplan.status(tmp_path, TUE, rows)["left_today"] == 0
    day, per_day = TUE + dt.timedelta(days=1), {}
    while lessonplan.status(tmp_path, day, rows)["remaining"]:
        before = len(rows)
        _serve(tmp_path, day, rows)
        per_day[day] = len(rows) - before
        day += dt.timedelta(days=1)
    assert per_day[D(2030, 1, 5)] == 0 and max(per_day.values()) == 2
    assert max(d for d, n in per_day.items() if n) == D(2030, 1, 11)
    stems = [r["lesson"] for r in rows]
    assert len(stems) == len(set(stems)) == 20
    codes = [lessonplan.code_of(s) for s in stems[2:]]
    assert codes == sorted(codes, key=["db", "de", "ita", "itp"].index)


def test_cap_keeps_two_a_day_and_a_missed_day_moves_the_end(tmp_path):
    _lessons(tmp_path, [("db", 10)])
    _plan(tmp_path, "- elective | 2030-01-05 | db | 2 a day\n")
    assert lessonplan.read_plan(tmp_path)["elective"]["cap"] == 2
    st = lessonplan.status(tmp_path, D(2030, 1, 4), [])  # 10 left, 2 days: 5 without a cap
    assert st["quota"] == 2
    assert lessonplan.projected_end(tmp_path, D(2030, 1, 4), []) == D(2030, 1, 8)
    late = lessonplan.status(tmp_path, D(2030, 1, 9), [])
    assert late["overdue"] and late["quota"] == 2
    text = "\n".join(lessonplan.brief_lines(tmp_path, D(2030, 1, 4), []))
    assert "moves to 2030-01-08" in text and "not caught up" in text


def test_why_line_makes_sense_for_one_course(tmp_path):
    _lessons(tmp_path, [("db", 3), ("de", 2)])
    _plan(tmp_path, "- elective | 2030-01-03 | db, de\n")
    text = "\n".join(lessonplan.brief_lines(tmp_path, TUE, []))
    assert "one course at a time" in text and "Database" in text and "then Data Engineering" in text
    assert "hand in hand" not in text and "furthest behind" not in text


def test_why_line_names_the_switch_when_a_course_ends_today(tmp_path):
    _lessons(tmp_path, [("db", 1), ("de", 3)])
    _plan(tmp_path, "- elective | 2030-01-02 | db, de\n")
    text = "\n".join(lessonplan.brief_lines(tmp_path, TUE, []))
    assert "Database ends today" in text and "Data Engineering starts" in text


def test_prep_day_morning_lines(tmp_path):
    _lessons(tmp_path, [("db", 6)])
    _plan(tmp_path, "- elective | 2030-01-14 | db | 2 a day\n- prep | 2030-01-01 | saturday\n")
    rows = [_row(D(2030, 1, 3), "101-db-01-topic-1"), _row(D(2030, 1, 4), "102-db-02-topic-2")]
    text = "\n".join(lessonplan.brief_lines(tmp_path, D(2030, 1, 5), rows))
    assert "mock prep" in text and "no new lessons" in text and "13:00" in text and "this week's 2 lessons" in text
    friday = "\n".join(lessonplan.evening_lines(tmp_path, D(2030, 1, 4), rows))
    assert "tomorrow is mock prep" in friday


def test_coverage_counts_lessons_served_before_the_day(tmp_path):
    _lessons(tmp_path, [("db", 14), ("de", 3)])
    rows = [_row(D(2030, 1, d), f"1{i:02d}-db-{i:02d}-topic-{i}") for d, i in ((1, 1), (2, 2), (2, 3), (3, 4))]
    cov = lessonplan.coverage(tmp_path, rows, "db", D(2030, 1, 3))
    assert (cov["covered"], cov["total"], cov["label"], cov["tags"]) == (3, 14, "lessons 1-3 of 14", {"db-01", "db-02", "db-03"})
    assert lessonplan.coverage(tmp_path, rows, "de", D(2030, 1, 3))["covered"] == 0
    gap = [_row(D(2030, 1, 1), "101-db-01-topic-1"), _row(D(2030, 1, 1), "103-db-03-topic-3")]
    assert lessonplan.coverage(tmp_path, gap, "db", D(2030, 1, 2))["label"] == "lessons 1, 3 of 14"
    one = lessonplan.coverage(tmp_path, rows[:1], "db", D(2030, 1, 2))
    assert one["label"] == "lesson 1 of 14"
