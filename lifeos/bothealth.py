"""Is the Telegram bot alive? Read from the event log: hours since the last question and errors in the last 7 days.

`ok` = a question went out in the last 12 hours, `stale` = longer ago, `unknown` = no log at all (for example before the first
`git fetch` of the logs branch). Read only."""
import datetime as dt
import json

from . import eventlog

FRESH_HOURS = 12


def _when(text):
    try:
        return dt.datetime.fromisoformat(str(text)[:16])
    except ValueError:
        return None


def summary(home, now):
    last, errors, paused_until = None, 0, None
    seen = False
    for raw in eventlog.lines(home):
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        seen = True
        at = _when(e.get("at"))
        if not at:
            continue
        if e.get("t") == "asked" and (last is None or at > last):
            last = at
        if e.get("t") == "error" and dt.timedelta(0) <= now - at <= dt.timedelta(days=7):  # a stamp in the future is not an error
            errors += 1
        if e.get("t") == "pause":
            paused_until = _when(e.get("until")) if e.get("until") else None
    if not seen:
        return {"state": "unknown", "hours_since_ask": None, "errors_7d": 0}
    if paused_until and paused_until > now:
        return {"state": "paused", "hours_since_ask": None if last is None else int((now - last).total_seconds() // 3600), "errors_7d": errors}
    hours = None if last is None else int((now - last).total_seconds() // 3600)
    return {"state": "ok" if hours is not None and hours <= FRESH_HOURS else "stale", "hours_since_ask": hours, "errors_7d": errors}
