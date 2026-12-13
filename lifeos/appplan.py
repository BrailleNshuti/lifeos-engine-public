"""Plan an application backwards from its deadline. A row in `life/applications.md` may carry lead times in its next-step field:
`needs: copies 21d; letters 30d`. Each need becomes a start-by date (deadline minus lead time). Open rows only; a need whose
start-by date has passed is `late`. Names stay out of the output except the row's own item text. Read only."""
import datetime as dt
import re

from . import applications

NEED = re.compile(r"([A-Za-z][\w -]{0,30}?)\s+(\d{1,3})\s*(?:d|days?)\b")


def needs(text):
    """[(what, days)] from 'needs: copies 21d; letters 30d' inside a next-step text."""
    m = re.search(r"needs:\s*(.+)", str(text), re.I)
    if not m:
        return []
    return [(w.strip().lower(), int(d)) for w, d in NEED.findall(m.group(1).replace(";", " ; ").replace(";", " "))]


def plan(home, today):
    """Start-by steps for every open row that lists needs, soonest first: [{item, what, start_by, days_to_start, late}]."""
    out = []
    for r in applications.rows(home, today):
        if r["status"] in applications.CLOSED:
            continue
        deadline = dt.date.fromisoformat(r["date"])
        for what, days in needs(r["next"]):
            start = deadline - dt.timedelta(days=days)
            left = (start - today).days
            out.append({"item": r["item"], "what": what, "start_by": start.isoformat(), "days_to_start": left, "late": left < 0})
    return sorted(out, key=lambda s: (s["start_by"], s["item"], s["what"]))
