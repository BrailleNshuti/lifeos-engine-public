"""Deliver due reminders at most once, recording the claim before contacting Telegram."""
import datetime as dt
import hashlib
import json
import urllib.error
from pathlib import Path

from . import captures
from .store import atomic_write_bytes, run_lock

QUIET_FROM, QUIET_TO, MAX_PER_DAY = 22, 6, 4
STATE = Path("logs/telegram-reminder-deliveries.json")


class Rejected(Exception):
    """Telegram confirmed that it didn't accept this message."""


def send_message(call, chat, text):
    try:
        result = call("sendMessage", chat_id=chat, text=text)
    except urllib.error.HTTPError as error:
        if not 400 <= error.code < 500:
            raise
        result = json.loads(error.read())
    if result.get("ok") is False and 400 <= result.get("error_code", 0) < 500:
        raise Rejected
    if result.get("ok") is not True or not isinstance((result.get("result") or {}).get("message_id"), int):
        raise ValueError("Telegram did not confirm delivery.")


def is_off(home):
    return (Path(home) / "reminders-off").exists()


def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _occurrence(item, now):
    """Resolve today's weekly occurrence, or the original due date for a one-time reminder."""
    if "repeat_weekly" in item or "not_before" in item:
        item = captures.weekly_reminder_row(item)
        anchor = dt.date.fromisoformat(item["date"])
        today = now.date()
        if today < anchor or today.weekday() != anchor.weekday() or now.strftime("%H:%M") < item["not_before"]:
            return None
        return today
    return dt.date.fromisoformat(item["date"])


def due(home, now, sent, sent_today=None, *, rows=None):
    """Return pairs of delivery ID and message, including overdue items."""
    if is_off(home) or not QUIET_TO <= now.hour < QUIET_FROM:
        return []
    seen = set(sent)
    room = MAX_PER_DAY - (len(sent) if sent_today is None else sent_today)
    today, out = now.date(), []
    if rows is None:
        rows = captures.reminder_rows(home) + captures.weekly_reminder_rows(home)
    for item in rows:
        if len(out) >= room:
            break
        try:
            when = _occurrence(item, now)
        except (ValueError, KeyError, TypeError):
            continue
        if when is None or when > today:
            continue
        identity = _digest(f"{when.isoformat()}|{item['text']}")
        if identity in seen:
            continue
        seen.add(identity)
        late = f" (overdue, was {when})" if when < today else ""
        out.append((identity, f"⏰ Reminder{late}: {item['text']}"))
    return out


def _read_state(path):
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(state, dict) or any(
        not isinstance(row, dict) or row.get("status") not in {"claimed", "sent", "unconfirmed"}
        or not isinstance(row.get("day"), str) for row in state.values()
    ):
        raise ValueError("Invalid Telegram reminder delivery log.")
    return state


def _persist(path, state, checkpoint):
    atomic_write_bytes(path, (json.dumps(state, sort_keys=True, indent=2) + "\n").encode("utf-8"))
    if checkpoint:
        checkpoint(path)


def _deliver_one(path, state, identity, day, text, send, checkpoint):
    state[identity] = {"day": day, "status": "claimed"}
    _persist(path, state, checkpoint)
    try:
        send(text)
    except Rejected:
        del state[identity]
    except Exception:  # no response or ambiguous failure: avoid a duplicate on the next run
        state[identity]["status"] = "unconfirmed"
    else:
        state[identity]["status"] = "sent"
    _persist(path, state, checkpoint)
    return identity in state


def deliver(home, now, send, *, legacy=(), rows=None, checkpoint=None, dry=False):
    home = Path(home)
    day, path = now.date().isoformat(), home / STATE
    path.parent.mkdir(parents=True, exist_ok=True)
    with run_lock(home, "telegram-reminders"):
        state = _read_state(path)
        old = {_digest(event["key"]): event.get("day")
               for event in legacy if event.get("t") == "remindsent" and isinstance(event.get("key"), str)}
        done = set(state) | set(old)
        used = sum(old.get(k) == day or state.get(k, {}).get("day") == day for k in done)
        candidates = due(home, now, done, used, rows=rows)
        if dry:
            return [identity for identity, _ in candidates]
        for identity, text in candidates:
            if not _deliver_one(path, state, identity, day, text, send, checkpoint):
                break  # an explicit rejection may apply to all sends; try on the next tick
    return []
