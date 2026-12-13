"""Read the owner's goals from `goals.md` in the private home: title, why, target date, hours area, milestones.

Only counts what is written or logged. Nothing here invents a number."""
import calendar
import csv
import datetime as dt
import re
from pathlib import Path

from .store import atomic_write_bytes

MAX_GOALS, MAX_MILESTONES, MAX_WHY = 12, 20, 300


def _date(text):
    """'2027-12-31' or month-only '2028-03' (taken as the last day of that month); anything else is empty."""
    m = re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", (text or "").strip())
    if not m:
        return None
    y, mo = int(m.group(1)), int(m.group(2))
    try:
        return dt.date(y, mo, int(m.group(3))) if m.group(3) else dt.date(y, mo, calendar.monthrange(y, mo)[1])
    except ValueError:
        return None


def _week_hours(home, area, today):
    path = Path(home) / "logs" / "hours.csv"
    if not area or not path.is_file():
        return None
    total, start = 0.0, today - dt.timedelta(days=6)
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            day = _date(row.get("date", ""))
            try:
                if day and start <= day <= today and (row.get("area") or "").strip().lower() == area:
                    total += float(row.get("hours") or 0)
            except ValueError:
                continue
    return round(total, 2)


def _milestone(line):
    m = re.match(r"-\s*\[( |x|X)\]\s*(.*?)(?:\s*\|\s*(.*))?$", line)
    day = _date(m.group(3) or "") if m else None
    return {"text": m.group(2).strip(), "done": m.group(1).lower() == "x", "date": (m.group(3) or "").strip() if day else ""} if m else None


def load_goals(home, today):
    path = Path(home) / "goals.md"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    out = []
    for line in lines:
        line = line.strip()
        if line.startswith("## "):
            out.append({"title": line[3:].strip(), "why": "", "target": "", "area": "", "status": "active", "milestones": []})
        elif out and (m := re.match(r"(why|target|area|status):\s*(.*)$", line, re.I)):
            out[-1][m.group(1).lower()] = m.group(2).strip()
        elif out and line.startswith("- [") and len(out[-1]["milestones"]) < MAX_MILESTONES and (ms := _milestone(line)):
            out[-1]["milestones"].append(ms)
    for g in out[:MAX_GOALS]:
        end = _date(g["target"])
        g["target"] = g["target"] if end else ""
        g["days_left"] = (end - today).days if end else None
        g["why"] = g["why"][:MAX_WHY]
        g["area"] = g["area"].lower()
        g["status"] = g["status"].lower() if g["status"].lower() in ("active", "proposed") else "active"
        g["total"], g["done"] = len(g["milestones"]), sum(1 for m in g["milestones"] if m["done"])
        g["week_hours"] = _week_hours(home, g["area"], today)
    return out[:MAX_GOALS]


def next_milestone(goal_list):
    """Earliest open milestone that has a date, across active goals."""
    open_ = [dict(m, goal=g["title"]) for g in goal_list if g["status"] == "active" for m in g["milestones"] if not m["done"] and m["date"]]
    return min(open_, key=lambda m: _date(m["date"]), default=None)


def _clean(text, limit):
    return " ".join(str(text).split())[:limit]


def _path(home):
    return Path(home) / "goals.md"


def _read(home):
    try:
        return _path(home).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []


def _write(home, lines):
    atomic_write_bytes(_path(home), ("\n".join(lines).rstrip("\n") + "\n").encode("utf-8"))


def _index(lines):
    """Line numbers of each goal heading and of each milestone, in the same order load_goals reads them."""
    heads, mine = [], []
    for n, raw in enumerate(lines):
        line = raw.strip()
        if line.startswith("## "):
            heads.append(n)
            mine.append([])
        elif heads and line.startswith("- [") and len(mine[-1]) < MAX_MILESTONES and _milestone(line):
            mine[-1].append(n)
    return heads, mine


def add_goal(home, title, why="", target="", area=""):
    title = _clean(title, 80)
    if not title:
        raise ValueError("Give the goal a short name (up to 80 characters).")
    block = ["", f"## {title}"]
    if _clean(why, MAX_WHY):
        block.append(f"why: {_clean(why, MAX_WHY)}")
    if _date(_clean(target, 10)):
        block.append(f"target: {_clean(target, 10)}")
    if re.fullmatch(r"[a-z]{2,20}", _clean(area, 20).lower()):
        block.append(f"area: {_clean(area, 20).lower()}")
    lines = _read(home) or ["# Goals"]
    if sum(1 for l in lines if l.startswith("## ")) >= MAX_GOALS:
        raise ValueError(f"You can keep up to {MAX_GOALS} goals. Finish or remove one first.")
    _write(home, lines + block)


def set_milestone(home, goal, milestone, done):
    lines = _read(home)
    heads, mine = _index(lines)
    if not (0 <= goal < len(heads)) or not (0 <= milestone < len(mine[goal])):
        raise ValueError("That milestone does not exist.")
    n = mine[goal][milestone]
    lines[n] = re.sub(r"^(\s*-\s*\[)[ xX](\])", lambda m: m.group(1) + ("x" if done else " ") + m.group(2), lines[n], count=1)
    _write(home, lines)


def add_milestone(home, goal, text, date=""):
    text = _clean(text, 120).replace("|", "/")
    lines = _read(home)
    heads, mine = _index(lines)
    if not text or not (0 <= goal < len(heads)):
        raise ValueError("Write the milestone and pick a goal.")
    at = (mine[goal][-1] if mine[goal] else heads[goal] + sum(1 for l in lines[heads[goal] + 1:(heads[goal + 1] if goal + 1 < len(heads) else len(lines))] if re.match(r"\s*(why|target|area|status):", l, re.I))) + 1
    lines.insert(at, f"- [ ] {text}" + (f" | {_clean(date, 10)}" if _date(_clean(date, 10)) else ""))
    _write(home, lines)


def set_status(home, goal, status):
    lines = _read(home)
    heads, _ = _index(lines)
    if status not in ("active", "proposed") or not (0 <= goal < len(heads)):
        raise ValueError("That goal does not exist.")
    end = heads[goal + 1] if goal + 1 < len(heads) else len(lines)
    for n in range(heads[goal] + 1, end):
        if re.match(r"\s*status:", lines[n], re.I):
            lines[n] = f"status: {status}"
            break
    else:
        lines.insert(heads[goal] + 1, f"status: {status}")
    _write(home, lines)


def apply(home, body):
    """The only writes the app may make to goals.md: add a goal, add or tick a milestone, keep a suggested goal."""
    act = body.get("action")
    try:
        return _apply(home, act, body)
    except (TypeError, OverflowError) as e:
        raise ValueError("Those values do not look right.") from e


def _apply(home, act, body):
    if act == "add":
        return add_goal(home, body.get("title", ""), body.get("why", ""), body.get("target", ""), body.get("area", ""))
    if act == "check":
        return set_milestone(home, int(body.get("goal", -1)), int(body.get("milestone", -1)), bool(body.get("done")))
    if act == "milestone":
        return add_milestone(home, int(body.get("goal", -1)), body.get("text", ""), body.get("date", ""))
    if act == "keep":
        return set_status(home, int(body.get("goal", -1)), "active")
    raise ValueError("Unknown goals action.")
