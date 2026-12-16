"""A fresh start: `- restart | 2030-01-10 | elective` in life/study-plan.md makes the electives count from that day.

Lessons of the `elective` track served before the day are not served any more (lesson 1 comes again), and answers, lesson
events and mocks of the elective courses dated before it are left out of every count: pacing, accuracy, mastery, reviews,
weak items, coverage and mocks. Nothing is deleted: the logs keep their history, readers just skip it. The latest restart
line applies; the scope `all` covers every track and topic. No model, no network, imports nothing from the package."""
import datetime as dt
import re
from pathlib import Path

ELECTIVE_TOPICS = frozenset({"database", "data-engineering", "it-architecture", "it-project-mgmt"})
_LINE = re.compile(r"^\s*-\s*restart\s*\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*([a-z]+)\s*$")


def read(home):
    """(date, scope) of the latest restart line, or None."""
    path = Path(home) / "life" / "study-plan.md"
    found = []
    if path.is_file():
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            m = _LINE.match(raw)
            if m and m.group(2) in ("elective", "all"):
                try:
                    found.append((dt.date.fromisoformat(m.group(1)), m.group(2)))
                except ValueError:
                    continue
    return max(found) if found else None


def cutoff(home):
    hit = read(home)
    return hit[0] if hit else None


def _before(value, day):
    try:
        return dt.date.fromisoformat(str(value)[:10]) < day
    except ValueError:
        return False


def _in_scope(scope, track=None, topic=None):
    if scope == "all":
        return True
    return track == "elective" or str(topic or "").lower() in ELECTIVE_TOPICS


def keep_row(hit, row):
    """A served-lesson row (`date`, `track`) counts unless it is an elective row from before the restart."""
    return not (hit and _in_scope(hit[1], track=row.get("track")) and _before(row.get("date"), hit[0]))


def keep_event(hit, event):
    """An event (`at`, `topic` or `track`) counts unless it belongs to the restarted scope and is older than the restart."""
    if not hit or not isinstance(event, dict) or not (event.get("topic") or event.get("track")):
        return True
    return not (_in_scope(hit[1], event.get("track"), event.get("topic")) and _before(event.get("at") or event.get("date"), hit[0]))


def keep_mock(hit, row):
    return not (hit and _in_scope(hit[1], topic=row.get("topic")) and _before(row.get("date"), hit[0]))


def day_number(home, today):
    """1 on the restart day, 2 the day after; None without a restart or before it."""
    day = cutoff(home)
    return (today - day).days + 1 if day and today >= day else None


def day_one_line(home, today):
    """One plain line on the restart day, nothing on other days."""
    if day_number(home, today) != 1:
        return []
    return ["🔄 Day 1 of the restart: everything counts from today, each course starts at lesson 1."]
