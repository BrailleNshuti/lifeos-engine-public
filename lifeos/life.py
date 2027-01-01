"""Plain-file Life plan: gym split, daily schedule, meals and groceries for the cockpit's Life view.

Files in `<home>/life/` (all optional, all Markdown bullet lists you edit by hand):
  gym.md        - Mon: Legs
  week.md       - 05:00 Wake, water, gym bag
  meals.md      - Sunday prep: rice, chicken, lentils
  groceries.md  - [ ] Eggs   (a checked item is [x])
  kitchen.json  - optional private shopping plan, prices and preparation checklist
  classes.md    - 2026-12-04 Fri: 13:15-18:15 Neural Nets (class days, from your calendar)"""
import datetime as dt
import json
import re
from urllib.parse import urlsplit
from pathlib import Path

from .store import atomic_write_bytes

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MAX_ITEMS = 120
MAX_TEXT = 160


def _bullets(path):
    if not path.is_file():
        return []
    out = []
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if line.startswith(("- ", "* ")):
            out.append(line[2:].strip()[:MAX_TEXT])
    return out[:MAX_ITEMS]


def _kitchen_text(value, limit=280):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("Invalid kitchen text")
    return value.strip()


def _kitchen_item(raw):
    if not isinstance(raw, dict):
        raise ValueError("Invalid kitchen item")
    item = {key: _kitchen_text(raw[key], 120) for key in ("id", "group", "name", "pack")}
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", item["id"]):
        raise ValueError("Invalid kitchen ID")
    low, high = raw["min_cents"], raw["max_cents"]
    if type(low) is not int or type(high) is not int or not 0 <= low <= high <= 100000:
        raise ValueError("Invalid kitchen price range")
    item.update(min_cents=low, max_cents=high)
    return item


def _kitchen_source(raw):
    if not isinstance(raw, dict):
        raise ValueError("Invalid kitchen source")
    label = _kitchen_text(raw["label"], 120)
    url = _kitchen_text(raw["url"], 500)
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Invalid kitchen source URL")
    if any(ord(c) < 33 or c in '<>"' for c in url):
        raise ValueError("Invalid kitchen source URL")
    return {"label": label, "url": url}


def _kitchen_list(raw, key, convert, minimum, maximum):
    values = raw[key]
    if not isinstance(values, list) or not minimum <= len(values) <= maximum:
        raise ValueError("Invalid kitchen list")
    return [convert(value) for value in values]


def _load_kitchen(path):
    if not path.is_file():
        return None
    try:
        # Keep private config bounded; fail closed on invalid or unsupported format.
        if path.stat().st_size > 65536:
            raise ValueError("Kitchen file too large")
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict) or type(raw.get("version")) is not int or raw["version"] != 1:
            raise ValueError("Unsupported kitchen version")
        checked = _kitchen_text(raw["checked_on"], 10)
        if dt.date.fromisoformat(checked).isoformat() != checked:
            raise ValueError("Invalid kitchen date")
        items = _kitchen_list(raw, "items", _kitchen_item, 1, 50)
        if len({item["id"] for item in items}) != len(items):
            raise ValueError("Duplicate kitchen IDs")
        return {
            "status": "ready", "checked_on": checked, "items": items,
            "min_cents": sum(i["min_cents"] for i in items),
            "max_cents": sum(i["max_cents"] for i in items),
            "meals": _kitchen_list(raw, "meals", _kitchen_text, 1, 12),
            "steps": _kitchen_list(raw, "steps", _kitchen_text, 1, 20),
            "sources": _kitchen_list(raw, "sources", _kitchen_source, 0, 10),
        }
    except (OSError, UnicodeError, TypeError, ValueError, KeyError):
        return {"status": "invalid"}


def _load_fitness(path):
    if not path.is_file():
        return None
    try:
        if path.stat().st_size > 16384:
            raise ValueError("Fitness file too large")
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict) or type(raw.get("version")) is not int or raw["version"] != 1:
            raise ValueError("Unsupported fitness version")
        week = _kitchen_list(raw, "week", _kitchen_text, 7, 7)
        routine = raw["routine"]
        if not isinstance(routine, list) or not 1 <= len(routine) <= 12:
            raise ValueError("Invalid routine")
        slots = []
        for row in routine:
            when = row["time"]
            if not isinstance(when, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", when):
                raise ValueError("Invalid routine time")
            if slots and when <= slots[-1]["time"]:
                raise ValueError("Routine times must be increasing")
            slots.append({"time": when, "what": _kitchen_text(row["what"], 120)})
        event_date = raw.get("event_date")
        if event_date is not None and (not isinstance(event_date, str)
                                       or dt.date.fromisoformat(event_date).isoformat() != event_date):
            raise ValueError("Invalid event date")
        return {"status": "ready", "week": week, "routine": slots, "event_date": event_date}
    except (OSError, UnicodeError, TypeError, ValueError, KeyError):
        return {"status": "invalid"}


def _optional_plan(path, convert):
    if not path.is_file():
        return None
    try:
        if path.stat().st_size > 16384:
            raise ValueError("Plan file too large")
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict) or type(raw.get("version")) is not int or raw["version"] != 1:
            raise ValueError("Unsupported plan version")
        return {"status": "ready", **convert(raw)}
    except (OSError, UnicodeError, TypeError, ValueError, KeyError):
        return {"status": "invalid"}


def _home_item(raw):
    item = {key: _kitchen_text(raw[key], 120) for key in ("id", "name")}
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", item["id"]):
        raise ValueError("Invalid task ID")
    return item


def _home_plan(raw):
    daily = _kitchen_list(raw, "daily", _home_item, 1, 8)
    weekly = _kitchen_list(raw, "weekly", _home_item, 1, 12)
    items = daily + weekly
    if len({item["id"] for item in items}) != len(items):
        raise ValueError("Duplicate task ID")
    return {"daily": daily, "weekly": weekly, "optional": _kitchen_list(raw, "optional", _kitchen_text, 0, 8)}


def _exercise_day(raw):
    return {"title": _kitchen_text(raw["title"], 120),
            "steps": _kitchen_list(raw, "steps", _kitchen_text, 0, 10)}


def _exercise_plan(raw):
    return {"days": _kitchen_list(raw, "days", _exercise_day, 7, 7)}


def _equipment_item(raw):
    item = {key: _kitchen_text(raw[key], 160) for key in ("name", "german", "cue", "alternative")}
    if "step" in raw:
        if type(raw["step"]) is not int or not 0 <= raw["step"] < 10:
            raise ValueError("Invalid exercise step index")
        item["step"] = raw["step"]
    return item


def _equipment_day(raw):
    if not isinstance(raw, list) or len(raw) > 10:
        raise ValueError("Invalid equipment day")
    items = [_equipment_item(item) for item in raw]
    indexes = [item["step"] for item in items if "step" in item]
    if len(set(indexes)) != len(indexes):
        raise ValueError("Duplicate exercise step index")
    return items


def _equipment_plan(raw):
    return {"days": _kitchen_list(raw, "days", _equipment_day, 7, 7)}


def load_life(home):
    base = Path(home) / "life"
    gym = {}
    for item in _bullets(base / "gym.md"):
        day, sep, what = item.partition(":")
        if sep and day.strip()[:3].title() in DAYS:
            gym[day.strip()[:3].title()] = what.strip()
    schedule = []
    for item in _bullets(base / "week.md"):
        when, _, what = item.partition(" ")
        if len(when) == 5 and when[2] == ":" and what.strip():
            schedule.append({"time": when, "what": what.strip()})
    schedule.sort(key=lambda row: row["time"])
    meals = []
    for item in _bullets(base / "meals.md"):
        name, sep, detail = item.partition(":")
        meals.append({"name": name.strip(), "detail": detail.strip()} if sep else {"name": item, "detail": ""})
    groceries = []
    for item in _bullets(base / "groceries.md"):
        done = item.lower().startswith("[x]")
        text = item[3:].strip() if item[:1] == "[" and item[2:3] == "]" else item
        if text:
            groceries.append({"item": text, "done": done})
    classes = []
    for item in _bullets(base / "classes.md"):
        day, sep, what = item.partition(" ")
        if len(day) == 10 and day[4] == "-" and day[7] == "-" and ":" in what:
            classes.append({"date": day, "what": what.partition(":")[2].strip()})
    result = {"gym": gym, "schedule": schedule, "meals": meals, "groceries": groceries, "classes": classes}
    kitchen = _load_kitchen(base / "kitchen.json")
    if kitchen is not None:
        result["kitchen"] = kitchen
    fitness = _load_fitness(base / "fitness.json")
    if fitness is not None:
        result["fitness"] = fitness
    for key, filename, convert in (
        ("home_care", "home-care.json", _home_plan),
        ("exercises", "fitness-exercises.json", _exercise_plan),
        ("equipment", "fitness-equipment.json", _equipment_plan),
    ):
        plan = _optional_plan(base / filename, convert)
        if plan is not None:
            result[key] = plan
    return result


_KINDS = {"week": "- {}", "groceries": "- [ ] {}", "meals": "- {}"}


def add_line(home, kind, text):
    """Append one entry to life/week.md, groceries.md or meals.md from the app, so nobody has to edit a file by hand."""
    if kind not in _KINDS:
        raise ValueError("Choose week, groceries or meals.")
    text = " ".join(str(text).split())
    if not text or len(text) > 200:
        raise ValueError("Write one short line (up to 200 characters).")
    if kind == "week" and not re.match(r"^\d\d:\d\d\s+\S", text):
        raise ValueError("Start with a time, for example 07:30 Gym.")
    path = Path(home) / "life" / f"{kind}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    atomic_write_bytes(path, (old + ("" if not old or old.endswith("\n") else "\n") + _KINDS[kind].format(text) + "\n").encode("utf-8"))
    return _KINDS[kind].format(text)
