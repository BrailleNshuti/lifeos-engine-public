"""Lowest-priority blocks: something worth doing only after everything else, and the first thing to drop.

`life/study-plan.md` may hold lines `- low-priority | 2030-01-01 | Label | what to do`. For each label the latest line dated on or
before today applies; the text `off` pauses it (`paused`): no plan line, no lesson of that track, no question of that topic;
`on` ends the pause and the block: the track is back at its normal priority.
The 06:00 plan shows the block last, the 22:00 summary reports minutes logged
under the area `label.lower()` in `logs/hours.csv` and a four-week average for information only: missed time expires, there is
no catch-up and no debt. The hourly lesson serves a track of that name last. No model, no network, imports nothing from the package."""
import csv
import datetime as dt
import re
from pathlib import Path

_LINE = re.compile(r"^\s*-\s*low-priority\s*\|\s*(\d{4})-(\d{2})-(\d{2})\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*$")
WINDOW_DAYS = 28


def read(home):
    """[(from date, label, text)] from life/study-plan.md; unreadable lines are skipped."""
    path = Path(home) / "life" / "study-plan.md"
    rows = []
    if path.is_file():
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            m = _LINE.match(raw)
            if m:
                try:
                    rows.append((dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), m.group(4), m.group(5)))
                except ValueError:
                    continue
    return rows


def active(home, today):
    """{label: text} of the blocks that apply today."""
    latest = {}
    for day, label, text in sorted(read(home)):
        if day <= today:
            latest[label] = text
    return {k: v for k, v in latest.items() if v.strip().lower() not in ("off", "on")}


def paused(home, today):
    """Labels (lower case) whose latest line on or before today is `off`: their lessons and questions wait for a restart line."""
    latest = {}
    for day, label, text in sorted(read(home)):
        if day <= today:
            latest[label.lower()] = text.strip().lower()
    return {label for label, text in latest.items() if text == "off"}


def tracks(home, today):
    """Lesson track names (label in lower case) of today's blocks."""
    return {label.lower() for label in active(home, today)}


def _hours(home, area, first, last):
    path = Path(home) / "logs" / "hours.csv"
    total = 0.0
    if path.is_file():
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                try:
                    day, hours = dt.date.fromisoformat(row.get("date") or ""), float(row.get("hours") or 0)
                except ValueError:
                    continue
                if (row.get("area") or "").lower() == area and first <= day <= last:
                    total += hours
    return total


def brief_lines(home, today):
    """06:00 plan: one line per block, meant to be the last block of the plan."""
    return [f"⬇️ {label} (lowest priority, skipped first): {text}. Only after everything above; a skipped day simply expires."
            for label, text in active(home, today).items()]


def evening_lines(home, today):
    """22:00 summary: minutes today and a four-week average, stated as information, never as something owed."""
    out = []
    for label in active(home, today):
        area = label.lower()
        minutes = round(60 * _hours(home, area, today, today))
        avg = _hours(home, area, today - dt.timedelta(days=WINDOW_DAYS - 1), today) / (WINDOW_DAYS / 7)
        head = f"{minutes} min today" if minutes else "none today, fine: it is the lowest priority and the time expires"
        out.append(f"⬇️ {label}: {head}. Last 4 weeks: {avg:.1f} h a week (information only).")
    return out
