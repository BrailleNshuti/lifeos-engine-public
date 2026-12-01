"""One date, everything plain files know about it: classes, gym plan, health row, hours, pulse answers and tasks due.

Read-only. Used by the cockpit's clickable week days (`/api/day?date=YYYY-MM-DD`)."""
import datetime as dt
import re
from pathlib import Path

from .life import load_life
from .store import read_csv_rows

_PULSE = re.compile(r"^- (\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) \| (.*?) \| (.*)$")
_DUE = re.compile(r"^due:\s*(\d{4}-\d{2}-\d{2})", re.M)


def _tasks_due(home, iso):
    out = []
    for path in sorted((Path(home) / "tasks").glob("T-*.md")):
        text = path.read_text(encoding="utf-8", errors="replace")[:1500]
        due = _DUE.search(text)
        if not due or due.group(1) != iso:
            continue
        field = lambda key: (re.search(rf"^{key}:\s*(.*)$", text, re.M) or [None, ""])[1].strip()
        out.append({"id": field("id") or path.stem, "goal": field("goal"), "status": field("status")})
    return out


def _pulse_answers(home, iso):
    path = Path(home) / "logs" / "pulse.md"
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = _PULSE.match(line.strip())
        if m and m.group(1) == iso:
            rows.append({"time": m.group(2), "question": m.group(3), "answer": m.group(4)})
    return rows


def day_view(home, iso):
    try:
        day = dt.date.fromisoformat(str(iso))
    except ValueError:
        raise ValueError("date must look like 2026-12-01") from None
    iso = day.isoformat()
    weekday = day.strftime("%a")
    life = load_life(home)
    logs = Path(home) / "logs"
    health = ([r for r in read_csv_rows(logs / "health.csv") if (r.get("date") or "").strip() == iso] or [None])[-1]
    hours = [{"area": (r.get("area") or "").strip(), "hours": (r.get("hours") or "").strip(), "note": (r.get("note") or "").strip()}
             for r in read_csv_rows(logs / "hours.csv") if (r.get("date") or "").strip() == iso]
    return {
        "date": iso, "weekday": weekday, "gym_plan": life["gym"].get(weekday, ""),
        "classes": [c["what"] for c in life["classes"] if c["date"] == iso],
        "health": ({"sleep_h": (health.get("sleep_h") or "").strip(), "gym": (health.get("gym") or "").strip(),
                    "energy": (health.get("energy_1_5") or "").strip(), "note": (health.get("note") or "").strip()} if health else None),
        "hours": hours, "pulse": _pulse_answers(home, iso), "tasks": _tasks_due(home, iso),
    }
