"""Does your "I am sure" tap mean something? From the Telegram answers of the last 30 days: how often an answer tapped with a tick
(A✓ to D✓) was right, against an answer tapped without one. A tick that is right less than 80 % of the time means you are surer
than the record supports (rule 2: numbers decide). Counts only. Read only."""
import datetime as dt
import json

from . import eventlog

DAYS = 30


def summary(home, today):
    since = (today - dt.timedelta(days=DAYS)).isoformat()
    out = {"sure": {"n": 0, "right": 0}, "unsure": {"n": 0, "right": 0}}
    for raw in eventlog.lines(home):
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if e.get("t") != "answered" or str(e.get("at", ""))[:10] < since:
            continue
        side = out["sure" if e.get("sure") else "unsure"]
        side["n"] += 1
        side["right"] += 1 if e.get("ok") else 0
    s = out["sure"]
    out["verdict"] = None if s["n"] < 5 else ("over" if s["right"] / s["n"] < 0.8 else "fair")
    return out
