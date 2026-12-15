"""Booked exam days: no lessons on the exam day or the day before, no Saturday prep or rounds on an exam day, and a course
whose exam has passed leaves the Sunday mocks, the prep coverage and the forecast. Made-up data only."""
import datetime as dt
import json

from lifeos import brain, daily, fullexam, hourlesson, lessonplan, telegram, tgprep, tgtext

D = dt.date
EVE, EXAM, SUN = D(2030, 1, 11), D(2030, 1, 12), D(2030, 1, 13)  # Friday, Saturday, Sunday
EXAMS = """# Exams
- 2030-01-12 | database | exam | 3 | booked
- 2030-01-12 | data-engineering | exam | 3 | booked
- 2030-02-02 | it-architecture | exam | 2 | booked
- 2030-01-23 | robotics | exam | 1
- 2030-01-30 | some-project | project | 2
"""


class Api:
    def __init__(self):
        self.sent = []

    def send(self, text, buttons=None, **kw):
        self.sent.append(text)

    def updates(self, offset):
        return []


def _home(home, served_until=D(2030, 1, 9)):
    """db 4 and de 4 lessons, all served by the 9th; ita 6 lessons, 2 served; one class lesson that is never served."""
    base = home / "learning" / "lessons"
    rows = ["date,track,lesson"]
    for code, block, count, done in (("db", 1, 4, 4), ("de", 2, 4, 4), ("ita", 4, 6, 2)):
        for i in range(1, count + 1):
            stem = f"{block}{i:02d}-{code}-{i:02d}-topic"
            (base / "elective").mkdir(parents=True, exist_ok=True)
            (base / "elective" / f"{stem}.md").write_text(
                f"# {code} lesson {i}\nBody.\n**Earns marks:** point {i}.\n\n## Quiz\n- Q: {code} q{i}? | A: r | W: a; b; c\n",
                encoding="utf-8")
            if i <= done:
                rows.append(f"{(served_until - dt.timedelta(days=count - i)).isoformat()},elective,{stem}")
    (base / "class").mkdir(parents=True)
    (base / "class" / "001-some-class-topic.md").write_text("# A class topic\nBody.\n\n## Quiz\n- Q: c? | A: r | W: a; b; c\n",
                                                            encoding="utf-8")
    (home / "logs").mkdir()
    (home / "logs" / "daily.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (home / "life").mkdir()
    (home / "life" / "study-plan.md").write_text("- elective | 2030-01-22 | db, de, ita | 2 a day\n- prep | 2030-01-01 | saturday\n",
                                                 encoding="utf-8")
    (home / "life" / "exams.md").write_text(EXAMS, encoding="utf-8")
    mock = {"topic": "database", "n": 20, "right": 19, "elapsed": 60, "mode": "mixed", "full": True, "date": "2030-01-06"}
    (home / "logs" / "mocks.jsonl").write_text(json.dumps(mock) + "\n", encoding="utf-8")


def test_only_booked_written_exams_with_a_day_count(tmp_path):
    _home(tmp_path)
    assert lessonplan.exams_on(tmp_path, EXAM) == ["data-engineering", "database"]
    assert lessonplan.exams_on(tmp_path, D(2030, 1, 23)) == []  # a placeholder date without a booking
    assert lessonplan.exams_on(tmp_path, D(2030, 1, 30)) == []  # a project hand-in is not an exam day
    assert lessonplan.rest_day(tmp_path, EVE) and lessonplan.rest_day(tmp_path, EXAM)
    assert not lessonplan.rest_day(tmp_path, D(2030, 1, 10))


def test_no_lessons_on_the_eve_or_the_exam_day_and_neither_counts_as_a_lesson_day(tmp_path):
    _home(tmp_path)
    rows = daily.load(tmp_path)
    for day in (EVE, EXAM):
        st = lessonplan.status(tmp_path, day, rows)
        assert (st["quota"], st["left_today"]) == (0, 0) and not lessonplan.allowed(tmp_path, day, rows)
    assert not lessonplan.prep_day(tmp_path, EXAM)  # a Saturday, but an exam day is not a prep day
    # 10 to 22 Jan: 13 days, minus Saturday 19th, the eve and the exam day = 10 lesson days
    assert lessonplan.lesson_days(tmp_path, D(2030, 1, 10), D(2030, 1, 22)) == 10


def test_projected_end_skips_the_eve_and_the_exam_day(tmp_path):
    _home(tmp_path)
    rows = daily.load(tmp_path)
    # 4 ita lessons left on Thursday the 10th: 1 that day (4 over 10 lesson days), then 2 a day from Sunday the 13th
    # (11th eve, 12th exam): the 13th and the 14th. Without the skip it would end on the 13th.
    assert lessonplan.projected_end(tmp_path, D(2030, 1, 10), rows) == D(2030, 1, 14)


def test_morning_and_evening_lines_name_the_eve_and_the_exam(tmp_path):
    _home(tmp_path)
    rows = daily.load(tmp_path)
    eve = "\n".join(lessonplan.brief_lines(tmp_path, EVE, rows))
    assert "no new lessons" in eve and "Database and Data Engineering" in eve and "tomorrow" in eve and "Today:" not in eve
    day = "\n".join(lessonplan.brief_lines(tmp_path, EXAM, rows))
    assert "exam day" in day and "mock prep" not in day
    thursday = "\n".join(lessonplan.evening_lines(tmp_path, D(2030, 1, 10), rows))
    assert "tomorrow: no new lessons" in thursday
    friday = "\n".join(lessonplan.evening_lines(tmp_path, EVE, rows))
    assert "tomorrow is an exam day" in friday and "mock prep" not in friday


def test_plan_text_on_the_exam_day_shows_the_exam_and_no_rounds(tmp_path):
    _home(tmp_path)
    text = tgtext.plan_text(tmp_path, dt.datetime(2030, 1, 12, 6, 0))
    assert "Nearest exams: data-engineering and database today" in text
    assert "mock prep" not in text and "Every hour from 07:00" not in text and "Rounds 07:00" not in text
    assert "No rounds today" in text
    week = tgtext.plan_text(tmp_path, dt.datetime(2030, 1, 9, 6, 0))
    assert "Nearest exams: data-engineering and database in 3 days (3 more after them)." in week


def test_top3_on_the_exam_day_starts_with_the_exam(tmp_path):
    _home(tmp_path)
    text = tgtext.top3_text(tmp_path, dt.datetime(2030, 1, 12, 9, 0))
    assert "1. Exam: Database and Data Engineering" in text and "Study block" not in text


def test_exam_saturday_sends_no_prep_no_round_no_lesson_and_no_evening(tmp_path):
    _home(tmp_path)
    before = (tmp_path / "logs" / "daily.csv").read_text(encoding="utf-8")
    assert not tgprep.active(tmp_path, EXAM) and tgprep.quiet(tmp_path, dt.datetime(2030, 1, 12, 8, 0))
    api = Api()
    for hour in (7, 8, 10, 12, 15, 21, 22):
        telegram.tick(tmp_path, api, 1, dt.datetime(2030, 1, 12, hour, 7))
    assert api.sent == []
    assert not [e for e in telegram.read_events(tmp_path) if e["t"] in ("round", "asked", "lesson")]
    assert (tmp_path / "logs" / "daily.csv").read_text(encoding="utf-8") == before


def test_the_eve_serves_no_lesson_of_any_track(tmp_path):
    _home(tmp_path)
    before = (tmp_path / "logs" / "daily.csv").read_text(encoding="utf-8")
    assert hourlesson.choose_track(tmp_path, dt.datetime(2030, 1, 11, 8, 7), []) == (None, "")
    api = Api()
    telegram.tick(tmp_path, api, 1, dt.datetime(2030, 1, 11, 8, 7))
    assert not any("Lesson ·" in s for s in api.sent)
    assert (tmp_path / "logs" / "daily.csv").read_text(encoding="utf-8") == before
    normal = hourlesson.choose_track(tmp_path, dt.datetime(2030, 1, 10, 8, 7), [])[0]
    assert normal is not None


def test_a_course_whose_exam_passed_leaves_mocks_prep_and_forecast(tmp_path, capsys):
    _home(tmp_path)
    assert lessonplan.taken(tmp_path, SUN) == {"database", "data-engineering"}
    assert lessonplan.taken(tmp_path, EXAM) == set()
    plan = fullexam.sunday_plan(tmp_path, SUN)
    assert set(plan) == {"it-architecture", "it-project-mgmt"} and plan["it-architecture"]["state"] != "complete"
    assert {"database", "data-engineering"} <= set(fullexam.sunday_plan(tmp_path, D(2030, 1, 6)))
    lines = lessonplan.mock_lines(tmp_path, SUN, [], cover=plan)
    text = "\n".join(lines)
    assert "- database:" not in text and "- data-engineering:" not in text
    assert "exam taken" in text and "IT Architecture" in text
    prep = tgprep.pack_text(tmp_path, dt.datetime(2030, 1, 19, 7, 7), [])
    assert "Database:" not in prep and "Data Engineering:" not in prep
    brain.forecast(tmp_path, SUN)
    out = capsys.readouterr().out
    assert "- database" not in out and "- data-engineering" not in out


def test_milestones_today_and_tomorrow_read_plainly(tmp_path):
    _home(tmp_path)
    (tmp_path / "life" / "study-plan.md").write_text(
        "- milestone | 2030-01-12 | the exams\n- milestone | 2030-01-13 | rest\n- milestone | 2030-01-20 | next\n", encoding="utf-8")
    text = "\n".join(lessonplan.milestone_lines(tmp_path, EXAM))
    assert "the exams today" in text and "rest tomorrow" in text and "next in 8 day(s)" in text


def test_nearest_line_names_at_most_three_and_counts_the_rest():
    rows = [{"topic": t, "date": D(2030, 3, 1)} for t in ("a", "b", "c", "d", "e")] + [{"topic": "f", "date": D(2030, 4, 1)}]
    assert tgtext.nearest_line(rows, D(2030, 2, 1)) == "📅 Nearest exams: a, b, c and 2 more in 28 days (1 more after them)."
    assert tgtext.nearest_line(rows[:2], D(2030, 2, 28)) == "📅 Nearest exams: a and b tomorrow."
    assert tgtext.nearest_line(rows[5:], D(2030, 4, 1)) == "📅 Nearest exam: f today."


def test_after_the_last_lesson_the_lines_do_not_count_lesson_days(tmp_path):
    _home(tmp_path)
    rows = daily.load(tmp_path) + [{"date": "2030-01-10", "track": "elective", "lesson": f"4{i:02d}-ita-{i:02d}-topic"} for i in range(3, 7)]
    for day in (SUN, EVE, EXAM):
        text = "\n".join(lessonplan.brief_lines(tmp_path, day, rows))
        assert "lesson day(s)" not in text and "0 lessons left" not in text
    assert "revision" in "\n".join(lessonplan.brief_lines(tmp_path, SUN, rows))
