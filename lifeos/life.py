"""Plain-file Life plan: gym split, daily schedule, meals and groceries for the cockpit's Life view.

Files in `<home>/life/` (all optional, all Markdown bullet lists you edit by hand):
  gym.md        - Mon: Legs
  week.md       - 05:00 Wake, water, gym bag
  meals.md      - Sunday prep: rice, chicken, lentils
  groceries.md  - [ ] Eggs   (a checked item is [x])
  classes.md    - 2026-12-04 Fri: 13:15-18:15 Neural Nets (class days, from your calendar)"""
from pathlib import Path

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
    return {"gym": gym, "schedule": schedule, "meals": meals, "groceries": groceries, "classes": classes}
