"""lifeos scorecard: six yes/no proofs for one day, read from the plain logs (no new data is written).

Pack served (logs/daily.csv), 3 or more questions answered and a lesson test taken (logs/hourly.jsonl), study hours
(logs/hours.csv), gym and sleep (logs/health.csv). Each item says what it found, so a zero is explained, not guessed."""
import json
import re
from pathlib import Path

from . import eventlog
from .store import read_csv_rows

NEED_ANSWERS = 3
YES = {"yes", "y", "true", "1", "done"}
RIGHT = {"good", "easy", "right", "correct"}
STUDY_AREAS = ("study", "german")


def _rows(home, name, iso):
    return [r for r in read_csv_rows(Path(home) / "logs" / name) if (r.get("date") or "").strip() == iso]


def _event_rows(home):
    for raw in eventlog.display_lines(home):
        try:
            event = json.loads(raw)
        except ValueError:
            continue
        if isinstance(event, dict):
            yield event


def _attempt_ref(event):
    ref = event.get("attempt_ref")
    if isinstance(ref, str) and re.fullmatch(r"tg-[0-9a-f]{20}", ref):
        return ref
    return None


def _telegram_answers(home, rows=None):
    seen = set()
    for event in _event_rows(home) if rows is None else rows:
        if event.get("t") != "answered" or type(event.get("ok")) is not bool or event.get("skipped"):
            continue
        ref = _attempt_ref(event)
        if ref and ref in seen:
            continue
        if ref:
            seen.add(ref)
        yield event


def recent_telegram_receipts(home, start, end):
    """Project only a bounded set of saved attempts; never expose text, raw question IDs or update IDs."""
    rows = list(_event_rows(home))
    sent = {_attempt_ref(e) for e in rows if e.get("t") == "answer_ack"}
    receipts = []
    for e in _telegram_answers(home, rows=rows):
        ref = _attempt_ref(e)
        at = str(e.get("at", ""))
        if not ref or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}", at):
            continue
        if start <= at[:10] <= end:
            topic = re.sub(r"[^a-zA-Z0-9 _-]", "", str(e.get("topic", "")))[:48].strip()
            receipts.append({"ref": ref, "at": at, "topic": topic or "Practice", "correct": e["ok"],
                             "feedback_sent": ref in sent})
    return sorted(receipts, key=lambda e: e["at"], reverse=True)[:5]


def _answers(home, iso):
    return [event for event in _telegram_answers(home) if str(event.get("at", ""))[:10] == iso]


def telegram_week(home, start, end):
    """The same attempted Telegram items as Today, restricted to an inclusive date range."""
    items = [event for event in _telegram_answers(home) if start <= str(event.get("at", ""))[:10] <= end]
    return {"from": start, "to": end, "answered": len(items), "right": sum(event["ok"] for event in items)}


def _attempts(home, iso):
    """Study-bank attempts of the day count as answered questions too."""
    path = Path(home) / "logs" / "study-attempts.jsonl"
    out = []
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            if isinstance(row, dict) and str(row.get("date", "")) == iso:
                out.append({"ok": str(row.get("rating", "")).lower() in RIGHT})
    return out


def _hours(rows):
    total = 0.0
    for row in rows:
        if (row.get("area") or "").strip().lower() not in STUDY_AREAS:
            continue
        try:
            total += float((row.get("hours") or "0").strip() or 0)
        except ValueError:
            continue
    return total


def day_card(home, day):
    iso = day.isoformat()
    answers = _answers(home, iso) + _attempts(home, iso)
    right = sum(1 for a in answers if a.get("ok"))
    lessons = [a for a in answers if str(a.get("qid", "")).startswith("l:")]
    health = (_rows(home, "health.csv", iso) or [{}])[-1]
    hours = _hours(_rows(home, "hours.csv", iso))
    gym = (health.get("gym") or "").strip()
    items = [
        {"label": f"Answered {NEED_ANSWERS} or more questions", "done": len(answers) >= NEED_ANSWERS, "detail": f"{len(answers)} answered, {right} right"},
        {"label": "Lesson test taken", "done": bool(lessons), "detail": f"{len(lessons)} lesson question(s) answered"},
        {"label": "Study hours logged", "done": hours > 0, "detail": f"{hours:g} h"},
        {"label": "Gym", "done": gym.lower() in YES, "detail": gym or "no evening check-in yet"},
        {"label": "Sleep logged", "done": bool((health.get("sleep_h") or "").strip()), "detail": (health.get("sleep_h") or "").strip() or "no evening check-in yet"},
    ]
    done = {i["label"]: i["done"] for i in items}
    checked_in, answered = done["Sleep logged"], len(answers) >= 1
    solid = checked_in and answered and (done["Gym"] or done["Study hours logged"])
    tier = "strong" if sum(done.values()) >= 4 else "solid" if solid else "minimum" if checked_in and answered else "none"
    return {"date": iso, "done": sum(done.values()), "total": len(items), "items": items, "tier": tier}


def render(card):
    lines = [f"Scorecard {card['date']}: {card['done']}/{card['total']}"]
    lines += [f"  [{'x' if i['done'] else ' '}] {i['label']}: {i['detail']}" for i in card["items"]]
    return "\n".join(lines)
