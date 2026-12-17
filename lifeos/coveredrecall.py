"""Opt-in recall of explicitly completed textbook units; no inferred completions."""
import datetime as dt
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

from . import daily, eventlog, lessonplan


def _path(home):
    return Path(home) / "life" / "covered-recall.json"


def enabled(home):
    return _path(home).is_file()


def _config(home):
    try:
        config = json.loads(_path(home).read_text(encoding="utf-8-sig"))
        starts = dt.date.fromisoformat(config["starts"])
        records = dt.date.fromisoformat(config.get("record_from", config["starts"]))
        return starts, min(starts, records), config["units"] if isinstance(config["units"], dict) else {}
    except (OSError, ValueError, TypeError, KeyError):
        return dt.date.max, dt.date.max, {}


def _recorded(events, starts, day):
    rows = {}
    for e in events:
        at = str(e.get("at", ""))[:10]
        if e.get("t") == "covered_unit" and starts.isoformat() <= at <= day.isoformat():
            key = (str(e.get("course", "")), str(e.get("unit", "")))
            rows.setdefault(key, at)
    return rows


def completion(home, day, events, command):
    starts, records, units = _config(home)
    if day < records:
        return None, status(home, day)
    hit = re.fullmatch(r"/covered\s+([a-z]+)\s+(\d{1,2})", command)
    if not hit:
        return None, "After finishing a unit, send /covered db 1 (replace db and 1 as needed)."
    course, unit = hit.groups()
    if not isinstance(units.get(course), dict) or not units[course].get(unit):
        return None, "This course/unit is not mapped yet. No questions were unlocked."
    label = f"{lessonplan.NAMES.get(course, course)} Unit {unit}"
    if (course, unit) in _recorded(events, records, day):
        return None, f"{label} is already covered. Send /round to review."
    action = f"Reviews start {starts:%d %b}." if day < starts else "Send /round to review."
    return {"t": "covered_unit", "at": day.isoformat(), "course": course, "unit": unit}, f"{label} marked covered. {action}"


def status(home, day):
    starts, _, _ = _config(home)
    if starts == dt.date.max:
        return "Covered-unit recall is not configured. No questions unlocked."
    if day < starts:
        return f"Covered-unit recall starts {starts:%d %b}. No questions until a unit is confirmed."
    return "Only confirmed textbook units enter this queue. When you finish Database Unit 1, send /covered db 1 in Telegram."


def _lessons(home, day, events):
    starts, records, units = _config(home)
    if day < starts:
        return
    paths = lessonplan.files(home, lessonplan.TRACK)
    for (course, unit), at in _recorded(events, records, day).items():
        by_course = units.get(course, {})
        tags = by_course.get(unit, []) if isinstance(by_course, dict) else []
        if not isinstance(tags, list):
            continue
        for path in paths:
            if "-".join(path.stem.split("-")[1:3]) in tags:
                yield {"date": at, "track": lessonplan.TRACK, "lesson": path.stem}


def questions(home, day, events):
    return daily.questions(home, rows=list(_lessons(home, day, events)))


def fresh_events(home, events):
    cutoff = _config(home)[0].isoformat()
    return [e for e in events if str(e.get("at", ""))[:10] >= cutoff]


def permits(home, day, events, pending):
    if not pending or str(pending.get("at", ""))[:10] < _config(home)[0].isoformat():
        return False
    return any(q["qid"] == pending.get("qid") for q in questions(home, day, events))


_FETCHED_AT = {}
_FETCH_LOCK = threading.Lock()
_REF = "refs/heads/telegram-logs:refs/remotes/origin/telegram-logs"


def sync(home):
    """Refresh only the Telegram tracking ref. Never merge or touch the working tree."""
    home = Path(home)
    if not enabled(home) or not (home / ".git").exists():
        return
    with _FETCH_LOCK:
        now = time.monotonic()
        if now - _FETCHED_AT.get(home, float("-inf")) < 120:
            return
        _FETCHED_AT[home] = now
    threading.Thread(target=_fetch, args=(home,), daemon=True).start()


def _fetch(home):
    try:
        subprocess.run(["git", "-C", str(home), "fetch", "--no-tags", "--no-recurse-submodules", "origin", _REF],
                       env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never"),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12, check=False,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        pass


def _display_events(home):
    for line in eventlog.display_lines(home):
        try:
            event = json.loads(line)
            if isinstance(event, dict):
                yield event
        except ValueError:
            continue


def display(home, day):
    if not enabled(home):
        return None
    events = list(_display_events(home))
    items = questions(home, day, events)
    return {"status": status(home, day), "total": len(items),
            "items": [{"id": q["qid"], "prompt": q["question"], "answer": " / ".join(q["shown"]),
                       "topic": q["topic"], "source": q["why"]} for q in items[:50]]}

