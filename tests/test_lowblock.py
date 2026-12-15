"""Lowest-priority blocks in life/study-plan.md: shown last at 06:00, reported without debt at 22:00, served last by the hourly
lesson. Made-up data only."""
import datetime as dt

from lifeos import hourlesson, lessonplan, lowblock, telegram, tgtext

D = dt.date
PLAN = ("- elective | 2030-02-01 | db\n"
        "- low-priority | 2030-01-01 | Flute | 20 min after everything else\n"
        "- low-priority | 2030-01-20 | Flute | 10 min, audio only\n"
        "- low-priority | 2030-03-01 | Flute | off\n")


def _home(tmp_path, plan=PLAN, hours=""):
    (tmp_path / "life").mkdir(parents=True, exist_ok=True)
    (tmp_path / "life" / "study-plan.md").write_text(plan, encoding="utf-8")
    (tmp_path / "logs").mkdir(exist_ok=True)
    (tmp_path / "logs" / "hours.csv").write_text("date,area,hours,note\n" + hours, encoding="utf-8")
    return tmp_path


def test_the_latest_line_on_or_before_today_wins_and_off_hides_it(tmp_path):
    home = _home(tmp_path)
    assert lowblock.active(home, D(2029, 12, 31)) == {}
    assert lowblock.active(home, D(2030, 1, 5)) == {"Flute": "20 min after everything else"}
    assert lowblock.active(home, D(2030, 1, 20)) == {"Flute": "10 min, audio only"}
    assert lowblock.active(home, D(2030, 3, 1)) == {}


def test_lesson_pacing_ignores_low_priority_lines(tmp_path):
    home = _home(tmp_path)
    assert set(lessonplan.read_plan(home)) == {"elective"}
    assert lessonplan.milestones(home, D(2030, 1, 1)) == []


def test_brief_line_says_lowest_priority_and_skipped_first(tmp_path):
    line = lowblock.brief_lines(_home(tmp_path), D(2030, 1, 5))[0]
    assert "Flute" in line and "lowest priority, skipped first" in line and "20 min after everything else" in line


def test_evening_reports_minutes_and_an_average_without_debt(tmp_path):
    home = _home(tmp_path, hours="2030-01-05,flute,0.5,\n2029-12-20,flute,2,\n2029-12-01,flute,9,\n")
    line = lowblock.evening_lines(home, D(2030, 1, 5))[0]
    assert "30 min today" in line and "0.6 h a week" in line  # (0.5 + 2) / 4 weeks; 1 Dec is outside the 28 days
    for word in ("behind", "catch up", "owe", "debt", "missed"):
        assert word not in line.lower()


def test_evening_on_a_zero_day_is_calm(tmp_path):
    line = lowblock.evening_lines(_home(tmp_path), D(2030, 1, 5))[0]
    assert "none today" in line.lower() and "expires" in line.lower()


def test_no_lines_without_a_block(tmp_path):
    home = _home(tmp_path, plan="- elective | 2030-02-01 | db\n")
    assert lowblock.brief_lines(home, D(2030, 1, 5)) == [] and lowblock.evening_lines(home, D(2030, 1, 5)) == []


def test_morning_plan_puts_the_block_after_every_other_block(tmp_path):
    home = _home(tmp_path)
    text = tgtext.plan_text(home, dt.datetime(2030, 1, 5, 6, 0))
    lines = text.splitlines()
    i = next(n for n, x in enumerate(lines) if "Flute" in x)
    assert i == len(lines) - 2 and "Every hour" in lines[-1]


def test_top3_never_fills_with_the_low_block(tmp_path):
    assert "German" not in tgtext.top3_text(_home(tmp_path), dt.datetime(2030, 1, 5, 7, 0))


def test_evening_summary_includes_the_block(tmp_path):
    class Api:
        sent = []

        def send(self, text, buttons=None, **kw):
            self.sent.append(text)

        def updates(self, offset):
            return []

    home, api = _home(tmp_path, hours="2030-01-05,flute,0.25,\n"), Api()
    telegram.tick(home, api, 42, dt.datetime(2030, 1, 5, 22, 7))
    assert any("Flute" in s and "15 min today" in s for s in api.sent)


def test_hourly_lesson_serves_the_low_track_last(tmp_path):
    home = _home(tmp_path, plan="- low-priority | 2030-01-01 | Flute | 20 min\n")
    for track in ("class", "career", "flute"):
        d = home / "learning" / "lessons" / track
        d.mkdir(parents=True)
        (d / "001-x.md").write_text("# X\nBody.\n\n## Quiz\n- Q: q? | A: a | W: b; c; d\n", encoding="utf-8")
    assert lowblock.tracks(home, D(2030, 1, 5)) == {"flute"}
    assert hourlesson.lowest_weight(home, D(2030, 1, 5), {"class": 1.0, "career": 2.0, "flute": 3.0})["flute"] < 1.0
