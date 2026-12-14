"""Applications and deadlines: one dated row per application, job or document in `life/applications.md`.

Line format: `- 2027-01-15 | kind | item | status | next step` (kind: masters, job, document, exam).
Open rows (status not done, rejected, offer, withdrawn) that fall due within 14 days, or are overdue, are listed first.
A row that holds a secret (password, ID number, token) is dropped, never shown; a row whose next step looks like contact details keeps its date and item and hides the step."""
import datetime as dt
import re
from pathlib import Path

from .guard import scan_text

CLOSED = {"done", "rejected", "offer", "withdrawn"}
SOON_DAYS = 14
LINE = re.compile(r"^\s*[-*]\s*(\d{4}-\d{2}-\d{2})\s*\|([^|]*)\|([^|]*)\|([^|]*)(?:\|(.*))?$")


def _rows(home, today):
    path = Path(home) / "life" / "applications.md"
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = LINE.match(line)
        if not m:
            continue
        found = scan_text(line, allow_mark=False)
        if any(f[1] == "BLOCK" for f in found):
            continue  # a secret or ID number: never shown
        try:
            date = dt.date.fromisoformat(m.group(1))
        except ValueError:
            continue
        kind, item, status, nxt = (" ".join((g or "").split()) for g in m.groups()[1:])
        out.append({"date": date.isoformat(), "kind": kind.lower(), "item": item, "status": status.lower() or "todo",
                    "next": "(hidden: looks like contact details)" if found else nxt, "days_left": (date - today).days})
    return sorted(out, key=lambda r: (r["date"], r["item"]))


def rows(home, today):
    """All dated rows, soonest first."""
    return _rows(home, today)


def intake_targets(value):
    """Read planned intake months separately from the dated application register."""
    if not isinstance(value, list):
        return []
    targets = []
    for row in value:
        if not isinstance(row, dict) or not str(row.get("goal") or "").strip():
            continue
        if not re.fullmatch(r"[1-9]\d{3}-(?:0[1-9]|1[0-2])", str(row.get("intake", ""))):
            continue
        target = {key: str(row.get(key) or "").strip()[:240] for key in ("intake", "goal", "next")}
        for key in ("application_item", "math_gap", "math_source", "proof_deadline", "proof_source", "ur", "wit"):
            val = row.get(key)
            if isinstance(val, str) and val.strip() and not scan_text(val, allow_mark=False):
                target[key] = " ".join(val.split())[:240]
        if "proof_deadline" in target:
            try:
                target["proof_deadline"] = dt.date.fromisoformat(target["proof_deadline"]).isoformat()
            except ValueError:
                del target["proof_deadline"]
        targets.append(target)
        if len(targets) == 6:
            break
    return targets


def summary(home, today):
    rows = _rows(home, today)
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    due = [r for r in rows if r["status"] not in CLOSED and r["days_left"] <= SOON_DAYS]
    return {"rows": rows, "counts": counts, "due": due}
