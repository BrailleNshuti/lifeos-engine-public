"""Derive factual study evidence without mixing points, items or log streams."""
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path

from . import eventlog


def _rows(raw_lines):
    for raw in raw_lines:
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if isinstance(row, dict):
            yield row


def _read(home, name):
    path = Path(home) / "logs" / name
    try:
        return list(_rows(path.read_text(encoding="utf-8").splitlines()))
    except (OSError, UnicodeError):
        return []


def _line(label, category, rows, unit):
    earned = sum(row[1] for row in rows)
    total = sum(row[2] for row in rows)
    count = len(rows)
    return (f"{label.upper()} · {category}: {earned:g}/{total:g} {unit} ({earned / total:.0%}) "
            f"across {count} record{'s' if count != 1 else ''}, last on {max(row[0] for row in rows)}.")


def _boolean_rows(rows):
    for row in rows:
        if isinstance(row.get("ok"), bool):
            yield {**row, "earned": int(row["ok"]), "total": 1}


def _summary(rows, label_key, earned_key, total_key, category, unit):
    grouped = defaultdict(list)
    for row in rows:
        label = row.get(label_key)
        earned, total = row.get(earned_key), row.get(total_key)
        if not isinstance(label, str) or not label.strip():
            continue
        if type(earned) not in (int, float) or type(total) not in (int, float) or not 0 <= earned <= total or total <= 0:
            continue
        try:
            day = date.fromisoformat(str(row.get("date") or row.get("at", ""))[:10])
        except ValueError:
            continue
        grouped[label.casefold()].append((day, earned, total))
    return [_line(label, category, entries, unit) for label, entries in sorted(grouped.items())]


def lines(home):
    """Public-facing phrasing from counts only. Keep related log streams separate."""
    drills = _read(home, "drill.jsonl")
    mocks = _read(home, "mocks.jsonl")
    practice = _boolean_rows(_read(home, "skillruns.jsonl"))
    bot = _boolean_rows(row for row in _rows(eventlog.display_lines(home)) if row.get("t") == "answered" and not row.get("skipped"))
    return (
        _summary(drills, "subject", "score", "total", "drills", "correct")
        + _summary((row for row in mocks if row.get("full")), "topic", "right", "n", "mocks", "points")
        + _summary((row for row in mocks if not row.get("full")), "topic", "right", "n", "short mocks", "correct")
        + _summary(practice, "skill", "earned", "total", "skill practice", "correct")
        + _summary(bot, "topic", "earned", "total", "Telegram", "correct")
    )


def teachback(home, tasks):
    """Pick the most frequently missed concept that still has a matching rubric."""
    seen = Counter()
    for row in _read(home, "misses.jsonl"):
        rule = row.get("rule")
        if isinstance(rule, str) and rule.startswith("missing:"):
            seen[(str(row.get("topic", "")).casefold(), rule[8:].strip().casefold())] += 1
    options = [
        (seen[(task["topic"].casefold(), concept["label"].casefold())], index, concept)
        for index, task in enumerate(tasks) for concept in task["concepts"]
    ]
    count, index, concept = max(options, key=lambda row: row[0], default=(0, None, None))
    return (index, concept) if count else (None, None)
