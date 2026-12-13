"""Telegram reminders: the owner's own dated reminders, sent only to the owner's own chat.

Limits (owner decision 2026-12-13): quiet hours 22:00-06:00, at most 4 a day, nothing to anyone else,
an off switch (a file called reminders-off in the home) and a dry-run mode (LIFEOS_REMIND_DRY=1).
"""
import datetime as dt
from pathlib import Path

from lifeos import captures

QUIET_FROM, QUIET_TO, MAX_PER_DAY = 22, 6, 4


def is_off(home):
    return (Path(home) / "reminders-off").exists()


def key(date, text):
    return f"{date}|{text}"


def due(home, now, sent, sent_today=None):
    """(key, message) pairs to send now: due or overdue, not yet sent, inside daytime and the daily cap."""
    if is_off(home) or not QUIET_TO <= now.hour < QUIET_FROM:
        return []
    room = MAX_PER_DAY - (len(sent) if sent_today is None else sent_today)
    today, out = now.date(), []
    for item in captures.load(home)["reminders"]:
        k = key(item["date"], item["text"])
        if k in sent or dt.date.fromisoformat(item["date"]) > today or len(out) >= room:
            continue
        late = dt.date.fromisoformat(item["date"]) < today
        out.append((k, f"⏰ Reminder{' (overdue, was ' + item['date'] + ')' if late else ''}: {item['text']}"))
    return out
