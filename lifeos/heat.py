"""Evidence heatmap: for each day of the last weeks, which kinds of evidence exist (read-only, no text leaves the logs).

A day is as dark as it has different kinds of evidence (check-in, hours, proof, recall answer, drill), capped at four.
Ten rows of one kind never look better than one row, so the picture cannot be gamed by logging more of the same.
Only dates and kind names are returned: no notes, proofs, links or hours values."""
import datetime as dt
import json
from pathlib import Path

from .store import read_csv_rows

KINDS = ("check-in", "hours", "proof", "recall", "drill")
LEVEL_CAP = 4


def _date(value):
    try:
        return dt.date.fromisoformat(str(value or "").strip()[:10])
    except ValueError:
        return None


def _csv_days(path, positive_field=None):
    for row in read_csv_rows(path):
        if positive_field:
            try:
                if float(str(row.get(positive_field) or "").strip()) <= 0:
                    continue
            except ValueError:
                continue
        day = _date(row.get("date"))
        if day:
            yield day


def _json_days(path, field):
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        day = _date(row.get(field)) if isinstance(row, dict) else None
        if day:
            yield day


def _events(home):
    logs = Path(home) / "logs"
    yield "check-in", _csv_days(logs / "health.csv")
    yield "hours", _csv_days(logs / "hours.csv", "hours")
    yield "proof", _csv_days(logs / "proofs.csv")
    yield "recall", _json_days(logs / "study-attempts.jsonl", "date")
    yield "drill", _json_days(logs / "drill.jsonl", "at")


def heat(home, today=None, weeks=12):
    today = today or dt.date.today()
    weeks = max(1, min(int(weeks), 52))
    start = today - dt.timedelta(days=today.weekday() + 7 * (weeks - 1))
    seen = {}
    for kind, days in _events(home):
        for day in days:
            if start <= day <= today:
                seen.setdefault(day, set()).add(kind)
    grid, active, per_kind = [], 0, {}
    for w in range(weeks):
        cells = []
        for i in range(7):
            day = start + dt.timedelta(days=7 * w + i)
            kinds = [k for k in KINDS if k in seen.get(day, ())]
            for k in kinds:
                per_kind[k] = per_kind.get(k, 0) + 1
            active += 1 if kinds else 0
            cells.append({"date": day.isoformat(), "level": min(len(kinds), LEVEL_CAP), "kinds": kinds, "future": day > today})
        grid.append({"start": cells[0]["date"], "days": cells})
    return {"from": start.isoformat(), "to": today.isoformat(), "weeks": grid, "active_days": active,
            "total_days": (today - start).days + 1, "kinds": per_kind}
