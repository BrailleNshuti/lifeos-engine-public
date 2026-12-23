"""Opt-in recall of explicitly completed textbook units; no inferred completions."""
import datetime as dt
import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

from . import daily, dbcheckpoint, eventlog, lessonplan

_CODE = re.compile(r"[a-z][a-z0-9-]{1,39}")


def _aliases(units, meta):
    names = {code: code for code in (*units, *meta)}
    candidates = {}
    for code, row in meta.items():
        extra = row.get("aliases", [])
        for alias in [row.get("module"), *(extra if isinstance(extra, list) else [])]:
            if isinstance(alias, str) and _CODE.fullmatch(key := alias.lower()):
                candidates.setdefault(key, set()).add(code)
    return {**{a: next(iter(codes)) for a, codes in candidates.items() if len(codes) == 1}, **names}


def parse(home, command):
    _, _, units, meta, _ = _config(home)
    word = " ".join(str(command or "").lower().split())
    explicit = word.startswith("/covered ")
    if explicit:
        word = word[len("/covered "):]
    hit = re.fullmatch(r"([a-z][a-z-]+) *([0-9]{1,2})", word)
    if not hit:
        hit = re.fullmatch(r"([a-z][a-z0-9-]+) ([0-9]{1,2})", word)
    if not hit:
        return None
    raw, unit = hit.groups()
    course = _aliases(units, meta).get(raw, raw if explicit else None)
    return (course, str(int(unit))) if course else None


def _path(home):
    return Path(home) / "life" / "covered-recall.json"


def enabled(home):
    return _path(home).is_file()


def _config(home):
    try:
        config = json.loads(_path(home).read_text(encoding="utf-8-sig"))
        starts = dt.date.fromisoformat(config["starts"])
        records = dt.date.fromisoformat(config.get("record_from", config["starts"]))
        units, meta = config.get("units"), config.get("catalog")
        units = {c: v for c, v in units.items() if _CODE.fullmatch(c)} if isinstance(units, dict) else {}
        meta = {c: v for c, v in meta.items() if _CODE.fullmatch(c) and isinstance(v, dict)} if isinstance(meta, dict) else {}
        return starts, min(starts, records), units, meta, config.get("checkpoint_db_unit1") is True
    except (OSError, ValueError, TypeError, KeyError):
        return dt.date.max, dt.date.max, {}, {}, False


def _recorded(events, starts, day):
    rows = {}
    for e in events:
        at = str(e.get("at", ""))[:10]
        if e.get("t") == "covered_unit" and starts.isoformat() <= at <= day.isoformat():
            key = (str(e.get("course", "")), str(e.get("unit", "")))
            rows.setdefault(key, at)
    return rows


def completion(home, day, events, command):
    starts, records, units, meta, pilot = _config(home)
    if day < records:
        return None, status(home, day)
    parsed = parse(home, command)
    if not parsed:
        return None, "After finishing a unit, send db 1. Send /codes for the list."
    course, unit = parsed
    row = meta.get(course, {})
    sessions = _sessions(row)
    registration_only = sessions or _textbook_units(row)
    if unit not in _course_units(units, course, registration_only):
        return None, "This course/unit is not mapped yet. No questions were unlocked."
    kind = "Session" if sessions else "Unit"
    label = f"{_course_name(course, row)} {kind} {unit}"
    action = (
        f"There are no recall questions mapped to this {kind.lower()} yet."
        if registration_only else f"Reviews start {starts:%d %b}." if day < starts else "Send /round to review."
    )
    if pilot and (course, unit) == ("db", "2") and _db_locked(starts, day, events):
        action = "Unit 2 recall stays locked until a Unit 1 checkpoint reaches 90/100. Send /checkpoint after studying Unit 1."
    if (course, unit) in _recorded(events, records, day):
        return None, f"{label} is already covered. {action}"
    return {"t": "covered_unit", "at": day.isoformat(), "course": course, "unit": unit}, f"{label} marked covered. {action}"


def _db_locked(starts, day, events):
    return not dbcheckpoint.passed(dbcheckpoint.evidence(events, starts, day)[1])


def _db_tags(units, *numbers):
    book = units.get("db", {})
    if not isinstance(book, dict):
        return set()
    return {tag for u in numbers if isinstance(book.get(u), list) for tag in book[u] if isinstance(tag, str)}


def pilot_tags(home):
    _, _, units, _, pilot = _config(home)
    return _db_tags(units, "1", "2") if pilot else set()


def checkpoint(home, day, events):
    starts, records, _, _, pilot = _config(home)
    if not pilot:
        return None
    done = _recorded(events, records, day)
    issued, scored = dbcheckpoint.evidence(events, starts, day)
    view = dbcheckpoint.view(issued, scored, ("db", "1") in done)
    if day < starts:
        view["state"] = "scheduled"
    view["unit2_covered"] = ("db", "2") in done
    view["unit2_eligible"] = view["unit2_covered"] and view["state"] == "passed" and day >= starts
    return view


def checkpoint_command(home, now, events, word):
    starts, records, _, _, pilot = _config(home)
    if not pilot:
        return None, "No Database Unit 1 checkpoint pilot is enabled."
    day = now.date()
    done = _recorded(events, records, day)
    issued, scored = dbcheckpoint.evidence(events, starts, day)
    return dbcheckpoint.command(word, now, issued, scored, ("db", "1") in done, day >= starts)


def _course_name(code, row):
    return str(row.get("name") or lessonplan.NAMES.get(code, code))


def _numbered(n):
    return tuple(str(i) for i in range(1, n + 1)) if type(n) is int and 1 <= n <= 99 else ()


def _sessions(row):
    return _numbered(row.get("slide_sessions"))


def _textbook_units(row):
    return _numbered(row.get("textbook_units"))


def _course_units(units, code, registration_only):
    if registration_only:
        return registration_only
    rows = units.get(code, {})
    if not isinstance(rows, dict):
        return ()
    return tuple(sorted((u for u, tags in rows.items() if re.fullmatch(r"[1-9][0-9]?", u) and isinstance(tags, list) and tags),
                        key=int))


def _progress(code, eligible, done):
    total = len(eligible)
    if not total:
        return None
    count = sum((code, unit) in done for unit in eligible)
    return {"done": count, "total": total, "percent": (100 * count + total // 2) // total}


def catalog(home, day, events):
    starts, records, units, meta, pilot = _config(home)
    done = _recorded(events, records, day)
    db_locked = pilot and _db_locked(starts, day, events)
    courses = []
    for code in dict.fromkeys((*units, *meta)):
        row = meta.get(code, {})
        sessions = _sessions(row)
        verified_book = _textbook_units(row)
        eligible = _course_units(units, code, sessions or verified_book) if records != dt.date.max else ()
        courses.append({"code": code, "name": _course_name(code, row), "official": str(row.get("module") or ""),
                        "kind": "Session" if sessions else "Unit",
                        "scope": "slide sessions" if sessions else "verified textbook units" if verified_book else "mapped textbook units",
                        "progress": _progress(code, eligible, done),
                        "status": "slides only; questions not mapped" if sessions else
                        "textbook progress only; questions not mapped" if verified_book else
                        "recall eligible" if eligible else "questions not mapped",
                        "units": [{"command": f"{code} {u}", "number": u, "covered": (code, u) in done,
                                   "recall_eligible": day >= starts and (code, u) in done and not (sessions or verified_book)
                                   and not (db_locked and (code, u) == ("db", "2"))} for u in eligible]})
    return courses


def coverage_text(home, day, events):
    count = len(questions(home, day, events))
    lines = [f"Covered-unit queue: {count} questions.", "Course coverage, not exam readiness:"]
    if view := checkpoint(home, day, events):
        best = "" if view["best"] is None else f' · best {view["best"]}/100'
        unit2 = "eligible" if view["unit2_eligible"] else "not yet eligible"
        lines.append(f'DB Unit 1 checkpoint: {view["state"]}{best} · Unit 2 recall: {unit2}. /checkpoint')
    for row in catalog(home, day, events):
        progress = row["progress"]
        if progress is None:
            lines.append(f'{row["code"].upper()}: coverage unavailable')
            continue
        scope = row["scope"]
        lines.append(f'{row["code"].upper()}: {progress["done"]}/{progress["total"]} {scope} ({progress["percent"]}%)')
    return "\n".join([*lines, status(home, day)])


def codes(home, day):
    rows = catalog(home, day, ())
    ready = ["{} — {}{} ({})".format(r["code"].upper(), r["name"], f" · {r['official']}" if r["official"] else "", r["status"])
             for r in rows if r["units"]]
    waiting = [r["code"].upper() for r in rows if not r["units"]]
    tail = ["Not mapped yet: " + ", ".join(waiting)] if waiting else []
    return "\n".join(["Send a course code and unit after you finish, e.g. db 1 or db2.", *ready, *tail])


def status(home, day):
    starts, _, _, _, _ = _config(home)
    if starts == dt.date.max:
        return "Covered-unit recall is not configured. No questions unlocked."
    if day < starts:
        return f"Covered-unit recall starts {starts:%d %b}. No questions until a unit is confirmed."
    return "Only confirmed textbook units enter this queue. Send db 1 after finishing Database Unit 1, or /codes to see the list."


def _lessons(home, day, events):
    starts, records, units, meta, pilot = _config(home)
    if day < starts:
        return
    paths = lessonplan.files(home, lessonplan.TRACK)
    db_locked = pilot and _db_locked(starts, day, events)
    restricted = _db_tags(units, "2") if db_locked else set()
    for (course, unit), at in _recorded(events, records, day).items():
        if db_locked and (course, unit) == ("db", "2"):
            continue
        row = meta.get(course, {})
        if _sessions(row) or _textbook_units(row):
            continue  # Registration-only entries cannot unlock mapped lessons.
        by_course = units.get(course, {})
        tags = by_course.get(unit, []) if isinstance(by_course, dict) else []
        if not isinstance(tags, list):
            continue
        for path in paths:
            tag = "-".join(path.stem.split("-")[1:3])
            if tag in tags and tag not in restricted:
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


def eligible_rows(home, day):
    """Read-only covered lesson evidence for other study surfaces."""
    return list(_lessons(home, day, list(_display_events(home))))


def display(home, day):
    if not enabled(home):
        return None
    events = list(_display_events(home))
    items = questions(home, day, events)
    return {"status": status(home, day), "total": len(items), "courses": catalog(home, day, events), "checkpoint": checkpoint(home, day, events),
            "items": [{"id": q["qid"], "prompt": q["question"], "answer": " / ".join(q["shown"]),
                       "topic": q["topic"], "source": q["why"]} for q in items[:50]]}

