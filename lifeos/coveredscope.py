"""Pure covered-unit evidence shared by recall and mock selection."""
import datetime as dt
import json
import re
from pathlib import Path

from . import dbcheckpoint, eventlog, lessonplan

CODE = re.compile(r"[a-z][a-z0-9-]{1,39}")


def _path(home):
    return Path(home) / "life" / "covered-recall.json"

def enabled(home):
    return _path(home).is_file()

def config(home):
    try:
        config = json.loads(_path(home).read_text(encoding="utf-8-sig"))
        starts = dt.date.fromisoformat(config["starts"])
        records = dt.date.fromisoformat(config.get("record_from", config["starts"]))
        units, meta = config.get("units"), config.get("catalog")
        units = {c: v for c, v in units.items() if CODE.fullmatch(c)} if isinstance(units, dict) else {}
        meta = {c: v for c, v in meta.items() if CODE.fullmatch(c) and isinstance(v, dict)} if isinstance(meta, dict) else {}
        return starts, min(starts, records), units, meta, config.get("checkpoint_db_unit1") is True
    except (OSError, ValueError, TypeError, KeyError):
        return dt.date.max, dt.date.max, {}, {}, False

def recorded(events, starts, day):
    rows = {}
    for e in events:
        at = str(e.get("at", ""))[:10]
        if e.get("t") == "covered_unit" and starts.isoformat() <= at <= day.isoformat():
            key = (str(e.get("course", "")), str(e.get("unit", "")))
            rows.setdefault(key, at)
    return rows

def db_locked(starts, day, events):
    return not dbcheckpoint.passed(dbcheckpoint.evidence(events, starts, day)[1])

def db_tags(units, *numbers):
    book = units.get("db", {})
    if not isinstance(book, dict):
        return set()
    return {tag for u in numbers if isinstance(book.get(u), list) for tag in book[u] if isinstance(tag, str)}

def _numbered(n):
    return tuple(str(i) for i in range(1, n + 1)) if type(n) is int and 1 <= n <= 99 else ()

def sessions(row):
    return _numbered(row.get("slide_sessions"))

def textbook_units(row):
    return _numbered(row.get("textbook_units"))

def lessons(home, day, events):
    starts, records, units, meta, pilot = config(home)
    if day < starts:
        return
    paths = lessonplan.files(home, lessonplan.TRACK)
    locked = pilot and db_locked(starts, day, events)
    restricted = db_tags(units, "2") if locked else set()
    for (course, unit), at in recorded(events, records, day).items():
        if locked and (course, unit) == ("db", "2"):
            continue
        row = meta.get(course, {})
        if sessions(row) or textbook_units(row):
            continue  # Registration-only entries cannot unlock mapped lessons.
        by_course = units.get(course, {})
        tags = by_course.get(unit, []) if isinstance(by_course, dict) else []
        if not isinstance(tags, list):
            continue
        for path in paths:
            tag = "-".join(path.stem.split("-")[1:3])
            if tag in tags and tag not in restricted:
                yield {"date": at, "track": lessonplan.TRACK, "lesson": path.stem}

def display_events(home):
    for line in eventlog.display_lines(home):
        try:
            event = json.loads(line)
            if isinstance(event, dict):
                yield event
        except ValueError:
            continue

def confirmed_events(home):
    """Optional complete event stream for a strict read-only mock eligibility projection."""
    return eventlog.confirmed_coverage_events(home)


def eligible_rows(home, day):
    """Read-only covered lesson evidence for other study surfaces."""
    return list(lessons(home, day, list(display_events(home))))
