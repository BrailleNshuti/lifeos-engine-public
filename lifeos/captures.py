"""Quick capture inbox (captures.md) and wins log (wins.md) in the owner's private home."""
import datetime as dt
import json
import re
from hashlib import sha256
from pathlib import Path

from . import tasks
from .store import atomic_write_bytes

LIMIT, MAX_LEN = 12, 300
_FILES = {"idea": "captures.md", "win": "wins.md"}
_IDEAS = re.compile(r"- \[([ xX])\] (\d{4}-\d{2}-\d{2}) \d{2}:\d{2} (.+)")
_REMINDERS = re.compile(r"- \[([ xX])\] (\d{4}-\d{2}-\d{2}) (.+)")
_REQUEST_MARK = re.compile(r" <!-- lifeos-capture:([a-f0-9]{32}) -->$")


def _clean(text):
    text = " ".join(str(text).split())
    if not text or len(text) > MAX_LEN:
        raise ValueError(f"Write one short line (up to {MAX_LEN} characters).")
    return text


def add(home, kind, text, now=None, *, request_id=None):
    if kind not in _FILES:
        raise ValueError("Choose idea or win.")
    text, now = _clean(text), now or dt.datetime.now()
    if _REQUEST_MARK.search(text):
        raise ValueError("That capture marker is reserved.")
    if request_id is not None and (not isinstance(request_id, str)
                                   or not re.fullmatch(r"[a-f0-9]{32}", request_id)):
        raise ValueError("Invalid capture request reference.")
    line = f"- [ ] {now:%Y-%m-%d %H:%M} {text}" if kind == "idea" else f"- {now:%Y-%m-%d} {text}"
    path = Path(home) / _FILES[kind]
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    if request_id is not None:
        marker = f" <!-- lifeos-capture:{request_id} -->"
        for previous in old.splitlines():
            if not previous.endswith(marker):
                continue
            prior = previous[:-len(marker)]
            if kind == "idea":
                match = _IDEAS.fullmatch(prior)
                prev_text = match.group(3) if match else None
            else:
                prev_text = prior[13:]
            if prev_text != text:
                raise ValueError("This capture reference already belongs to a different draft.")
            return prior
    else:
        marker = ""
    if old and not old.endswith("\n"):
        old += "\n"
    atomic_write_bytes(path, (old + line + marker + "\n").encode("utf-8"))
    return line


def _lines(home, name):
    try:
        return (Path(home) / name).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []


def _entries(lines, pattern):
    """Keep Markdown compatible. Count completed duplicates too so checking a box preserves its ID."""
    seen = {}
    kind = "idea" if pattern is _IDEAS else "reminder"
    for index, line in enumerate(lines):
        match = pattern.fullmatch(line)
        if match:
            checked, date, text = match.groups()
            if kind == "idea":
                text = _REQUEST_MARK.sub("", text)
            content = line[6:]
            seen[content] = occurrence = seen.get(content, 0) + 1
            identity = sha256(f"{kind}:{occurrence}:{content}".encode("utf-8")).hexdigest()[:32]
            yield index, checked == " ", {"id": identity, "date": date, "text": text}


def load(home):
    lines = _lines(home, "captures.md")
    entries = list(_entries(lines, _IDEAS))
    inbox = [row for _, opened, row in entries if opened]
    recent = []
    for row in [row for _, opened, row in entries if not opened][::-1][:LIMIT]:
        try:
            path = tasks.capture_task_path(home, row)
            if path.is_file():
                recent.append({**row, "status": "converted", "task": path.stem})
                continue
        except ValueError:
            pass  # An invalid date in a hand-edited Markdown line must not break the Cockpit.
        recent.append({**row, "status": "done"})
    wins = []
    for l in _lines(home, "wins.md"):
        m = re.match(r"- (\d{4}-\d{2}-\d{2}) (.+)$", l)
        if m:
            wins.append({"date": m.group(1), "text": _REQUEST_MARK.sub("", m.group(2))})
    return {"inbox": inbox[::-1][:LIMIT], "inbox_total": len(inbox), "recent": recent, "wins": wins[::-1][:LIMIT],
            "reminders": reminder_rows(home)[:20]}


def reminder_rows(home, *, strict=False):
    if strict:
        try:
            lines = (Path(home) / "reminders.md").read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            lines = []
    else:
        lines = _lines(home, "reminders.md")
    rows = (row for _, opened, row in _entries(lines, _REMINDERS) if opened)
    return sorted(rows, key=lambda row: row["date"])


def weekly_reminder_row(raw):
    """Validate a private weekly schedule row; dates anchor the weekday, not an end date."""
    if not isinstance(raw, dict) or raw.get("repeat_weekly") is not True:
        raise ValueError("Invalid weekly reminder")
    date, hour, text = raw.get("date"), raw.get("not_before"), raw.get("text")
    if not isinstance(date, str) or dt.date.fromisoformat(date).isoformat() != date:
        raise ValueError("Weekly reminder requires an ISO date")
    if not isinstance(hour, str) or not re.fullmatch(r"(?:0[6-9]|1[0-9]|2[01]):[0-5][0-9]", hour):
        raise ValueError("Weekly reminder time must be in daytime hours")
    if not isinstance(text, str):
        raise ValueError("Weekly reminder requires text")
    return {"date": date, "text": _clean(text), "not_before": hour, "repeat_weekly": True}


def weekly_reminder_rows(home):
    """Optional untracked local schedule; do not silently publish an incomplete invalid schedule."""
    path = Path(home) / "weekly-reminders.json"
    try:
        if path.stat().st_size > 32768:
            raise ValueError("Weekly reminder schedule too large")
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return []
    if not isinstance(raw, dict) or type(raw.get("version")) is not int or raw["version"] != 1:
        raise ValueError("Unsupported weekly reminder schedule")
    rows = raw.get("weekly")
    if not isinstance(rows, list) or len(rows) > 20:
        raise ValueError("Invalid weekly reminder list")
    return [weekly_reminder_row(row) for row in rows]


def _finish(home, action, identity):
    pattern, filename = (_REMINDERS, "reminders.md") if action == "remind_done" else (_IDEAS, "captures.md")
    lines = _lines(home, filename)
    match = next((entry for entry in _entries(lines, pattern) if entry[2]["id"] == identity), None)
    if match is None:
        raise ValueError("Refresh Today. This item has changed or is no longer available.")
    index, opened, row = match
    result = tasks.from_capture(home, row, opened).stem if action == "convert" else None
    if opened:
        lines[index] = lines[index].replace("- [ ]", "- [x]", 1)
        atomic_write_bytes(Path(home) / filename, ("\n".join(lines) + "\n").encode("utf-8"))
    return result


def add_reminder(home, date, text):
    try:
        dt.date.fromisoformat(str(date))
    except ValueError as e:
        raise ValueError("Pick a date.") from e
    line, path = f"- [ ] {date} {_clean(text)}", Path(home) / "reminders.md"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    atomic_write_bytes(path, (old + ("" if not old or old.endswith("\n") else "\n") + line + "\n").encode("utf-8"))
    return line


def apply(home, body):
    action = body.get("action")
    if action == "add":
        return add(home, body.get("kind", ""), body.get("text", ""), request_id=body.get("request_id"))
    if action == "remind":
        return add_reminder(home, body.get("date", ""), body.get("text", ""))
    if action in ("clear", "convert", "remind_done"):
        return _finish(home, action, body.get("id"))
    raise ValueError("Unknown capture action.")
