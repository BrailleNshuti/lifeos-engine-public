"""The days around a booked exam: the daily SQL task, the light day before, and the checklist lines a week ahead.

- The 07:00 detailed task is one SQL task while a booked Database exam is at least SQL_LEAD days ahead (every day when no
  Database exam is booked, none after it); otherwise a written task. The day before an exam and the exam day have none.
- The day before an exam: rounds of EVE_ROUND questions (lessonplan.round_size) from misses and due reviews only (mastery.pick),
  no new material, no mock, no detailed task; the 06:00 plan says so and says bed by 22:00.
- `- exam-check | 7 | text` lines in life/study-plan.md: the text appears in the 06:00 plan that many days before each booked
  exam day (for example: check the exam time and allowed aids, ID card ready, route). Keep personal numbers out of it.
No model, no network."""
import re
from pathlib import Path

from . import lessonplan

SQL_LEAD = 3
_CHECK = re.compile(r"^\s*-\s*exam-check\s*\|\s*(\d{1,2})\s*\|\s*(.+?)\s*$")


def sql_day(home, day):
    dates = sorted(d for d, topics in lessonplan.exam_days(home).items() if "database" in topics and d >= day)
    if not any("database" in t for t in lessonplan.exam_days(home).values()):
        return True
    return bool(dates) and (dates[0] - day).days >= SQL_LEAD


def detail_kind(home, day, first):
    """`sql`, `write` or None for the 07:00 (first) or 21:00 detailed task of `day`."""
    rubrics = Path(home) / "plan" / "rubrics"
    if not rubrics.is_dir() or not any(rubrics.glob("*.md")) or lessonplan.rest_day(home, day):
        return None
    if first and (rubrics / "database.md").is_file() and sql_day(home, day):
        return "sql"
    return "write"


def checks(home):
    path = Path(home) / "life" / "study-plan.md"
    out = []
    for raw in path.read_text(encoding="utf-8-sig").splitlines() if path.is_file() else []:
        m = _CHECK.match(raw)
        if m:
            out.append((int(m.group(1)), m.group(2)))
    return out


def checklist_lines(home, day):
    out = []
    for exam_day, topics in sorted(lessonplan.exam_days(home).items()):
        for lead, text in checks(home):
            if (exam_day - day).days == lead:
                out.append(f"🧾 {lessonplan.names(topics)} exam {'tomorrow' if lead == 1 else f'in {lead} days'} ({exam_day:%a %d %b}): {text}")
    return out


def plan_lines(home, day):
    out = checklist_lines(home, day)
    if lessonplan.eve(home, day):
        out.append(f"🌙 Day before the exam: light recall only. Rounds of {lessonplan.round_size(home, day)} questions from your own misses "
                   "and due reviews; no new material, no mock, no detailed task. Stop by 21:30, bed by 22:00.")
    return out


def last_line(home, day):
    size = lessonplan.round_size(home, day)
    if lessonplan.eve(home, day):
        return f"🎯 Every hour from 07:00 a light round of {size}: just tap."
    first, last = detail_kind(home, day, True), detail_kind(home, day, False)
    detail = ("The 07:00 round is one SQL task, the 21:00 round one written task." if first == "sql" else
              "The 07:00 and 21:00 rounds are one written task each." if first and last else "")
    return f"🎯 Every hour from 07:00 a round of {size} questions: just tap. {detail} Hard thing first.".replace("  ", " ")
