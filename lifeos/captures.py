"""Quick capture inbox (captures.md) and wins log (wins.md) in the owner's private home."""
import datetime as dt
import re
from pathlib import Path

from .store import atomic_write_bytes

LIMIT, MAX_LEN = 12, 300
_FILES = {"idea": "captures.md", "win": "wins.md"}


def _clean(text):
    text = " ".join(str(text).split())
    if not text or len(text) > MAX_LEN:
        raise ValueError(f"Write one short line (up to {MAX_LEN} characters).")
    return text


def add(home, kind, text, now=None):
    if kind not in _FILES:
        raise ValueError("Choose idea or win.")
    text, now = _clean(text), now or dt.datetime.now()
    line = f"- [ ] {now:%Y-%m-%d %H:%M} {text}" if kind == "idea" else f"- {now:%Y-%m-%d} {text}"
    path = Path(home) / _FILES[kind]
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    atomic_write_bytes(path, (old + ("" if not old or old.endswith("\n") else "\n") + line + "\n").encode("utf-8"))
    return line


def _lines(home, name):
    try:
        return (Path(home) / name).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []


def _open_indexes(lines):
    return [n for n, l in enumerate(lines) if re.match(r"- \[ \] \d{4}-\d{2}-\d{2} \d{2}:\d{2} ", l)]


def load(home):
    lines = _lines(home, "captures.md")
    inbox = [{"date": lines[n][6:16], "text": lines[n][23:]} for n in _open_indexes(lines)]
    wins = []
    for l in _lines(home, "wins.md"):
        m = re.match(r"- (\d{4}-\d{2}-\d{2}) (.+)$", l)
        if m:
            wins.append({"date": m.group(1), "text": m.group(2)})
    return {"inbox": inbox[::-1][:LIMIT], "wins": wins[::-1][:LIMIT], "reminders": [{"date": d, "text": t} for d, _, t in _reminders(home)]}


def clear(home, index):
    """Mark the index-th item of the list shown (newest first) as done; the line stays in the file."""
    lines = _lines(home, "captures.md")
    opened = _open_indexes(lines)[::-1][:LIMIT]
    if not 0 <= index < len(opened):
        raise ValueError("That item does not exist.")
    lines[opened[index]] = lines[opened[index]].replace("- [ ]", "- [x]", 1)
    atomic_write_bytes(Path(home) / "captures.md", ("\n".join(lines) + "\n").encode("utf-8"))


def _reminders(home):
    out = []
    for n, l in enumerate(_lines(home, "reminders.md")):
        m = re.match(r"- \[ \] (\d{4}-\d{2}-\d{2}) (.+)$", l)
        if m:
            out.append((m.group(1), n, m.group(2)))
    return sorted(out)[:20]


def add_reminder(home, date, text):
    try:
        dt.date.fromisoformat(str(date))
    except ValueError as e:
        raise ValueError("Pick a date.") from e
    line, path = f"- [ ] {date} {_clean(text)}", Path(home) / "reminders.md"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    atomic_write_bytes(path, (old + ("" if not old or old.endswith("\n") else "\n") + line + "\n").encode("utf-8"))
    return line


def remind_done(home, index):
    items, lines = _reminders(home), _lines(home, "reminders.md")
    if not 0 <= index < len(items):
        raise ValueError("That reminder does not exist.")
    n = items[index][1]
    lines[n] = lines[n].replace("- [ ]", "- [x]", 1)
    atomic_write_bytes(Path(home) / "reminders.md", ("\n".join(lines) + "\n").encode("utf-8"))


def apply(home, body):
    if body.get("action") == "add":
        return add(home, body.get("kind", ""), body.get("text", ""))
    if body.get("action") == "clear":
        try:
            return clear(home, int(body.get("index", -1)))
        except (TypeError, OverflowError) as e:
            raise ValueError("Those values do not look right.") from e
    if body.get("action") == "remind":
        return add_reminder(home, body.get("date", ""), body.get("text", ""))
    if body.get("action") == "remind_done":
        try:
            return remind_done(home, int(body.get("index", -1)))
        except (TypeError, OverflowError) as e:
            raise ValueError("Those values do not look right.") from e
    raise ValueError("Unknown capture action.")
