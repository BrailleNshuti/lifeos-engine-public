"""Private weekly commitments and the evidence recorded for them."""
import datetime as dt
import json
from pathlib import Path
from uuid import uuid4

from . import clock
from .guard import private_patterns, scan_text
from .store import atomic_write_bytes, store_lock

LIMIT = 3
MINUTES = (15, 45, 90)
SPAN = dt.timedelta(days=7)


def _path(home):
    return Path(home) / "logs" / "weekly-commitments.json"


def _read(home):
    try:
        data = json.loads(_path(home).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("The commitment ledger could not be read.") from error
    if not isinstance(data, dict):
        raise ValueError("The commitment ledger could not be read.")
    return data


def _monday(today):
    return today - dt.timedelta(days=today.weekday())


def snapshot(home, today):
    monday = _monday(today)
    keys = [(monday + SPAN * offset).isoformat() for offset in range(-4, 2)]
    try:
        saved = _read(home)
    except ValueError:
        return {"week": monday.isoformat(), "weeks": {}, "unavailable": True}
    return {"week": monday.isoformat(), "weeks": {key: saved.get(key, []) for key in keys}}


def _week(value, today):
    try:
        day = dt.date.fromisoformat(str(value))
    except ValueError:
        raise ValueError("Choose a valid week.") from None
    monday = _monday(today)
    if day.weekday() or not monday - 4 * SPAN <= day <= monday + SPAN:
        raise ValueError("Choose a week shown in Weekly Review.")
    return day


def _text(body, field, limit):
    value = body.get(field)
    value = " ".join(value.split()) if isinstance(value, str) else ""
    if not value or len(value) > limit:
        raise ValueError(f"Enter {field} in 1 to {limit} characters.")
    if any(finding[1] == "BLOCK" for finding in scan_text(value, private_patterns(), allow_mark=False)):
        raise ValueError(f"Remove sensitive values from {field} and try again.")
    return value


def _add(rows, body):
    minutes = body.get("minutes")
    if type(minutes) is not int or minutes not in MINUTES:
        raise ValueError("Choose 15, 45 or 90 minutes.")
    item = {"title": _text(body, "title", 100), "outcome": _text(body, "outcome", 200),
            "small": _text(body, "small", 160), "minutes": minutes}
    match = next((row for row in rows if row["status"] != "carried"
                  and all(row.get(key) == value for key, value in item.items())), None)
    if match:
        return match
    if sum(row["status"] != "carried" for row in rows) >= LIMIT:
        raise ValueError("Choose up to three commitments per week.")
    item.update(id=uuid4().hex, status="open", proof="")
    rows.append(item)
    return item


def _carry(data, item, week, today):
    target = max(week + SPAN, _monday(today))
    if target > _monday(today) + SPAN:
        raise ValueError("Next week is the furthest you can plan here.")
    if item["status"] == "carried":
        return item
    if item["status"] != "open":
        raise ValueError("Only open commitments can be moved.")
    rows = data.setdefault(target.isoformat(), [])
    _add(rows, item)
    item.update(status="carried", carried_to=target.isoformat())
    return item


def apply(home, body, today=None):
    """Update one record under the home lock. Carry writes both weeks together."""
    today = today or clock.today()
    week = _week(body.get("week"), today)
    action = body.get("action")
    path = _path(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    with store_lock(home):
        data = _read(home)
        rows = data.setdefault(week.isoformat(), [])
        if action == "add":
            if week < _monday(today):
                raise ValueError("Add new commitments to this week or next week.")
            item = _add(rows, body)
        else:
            item = next((row for row in rows if row["id"] == body.get("id")), None)
            if item is None:
                raise ValueError("The commitment was not found. Refresh Weekly Review.")
            if action == "prove" and item["status"] in ("open", "proved") and week <= _monday(today):
                item.update(status="proved", proof=_text(body, "proof", 300), proved_on=today.isoformat())
            elif action == "carry":
                _carry(data, item, week, today)
            else:
                raise ValueError("That change is not available for this commitment.")
        atomic_write_bytes(path, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())
    return item
