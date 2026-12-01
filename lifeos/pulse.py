"""lifeos pulse: one short question per hour from 07:00 to 22:00, a calendar file for the phone, and plain-file answers.

Questions live in `life/pulse.md` (one `HH:00 | question` per line); a missing file uses the defaults below. The calendar
file is a standard .ics with one daily repeating event per hour, so the phone's own calendar sends the reminder: free,
local, no account. Answers go to `logs/pulse.md` as one line each, after the privacy guard."""
import datetime as dt
from pathlib import Path

from .guard import private_patterns, scan_text
from . import clock
from .store import store_lock

MAX_ANSWER = 200
DEFAULT_PULSE = (
    (7, "Up and fed? What is the first block today?"),
    (8, "Gym done or on its way? Yes or no."),
    (9, "Focus block started? On what?"),
    (10, "Water and a stretch done? Energy 1 to 5?"),
    (11, "What did you finish this morning?"),
    (12, "Lunch: what did you eat?"),
    (13, "One exam or German question done? Yes or no."),
    (14, "Still on plan? What is in the way?"),
    (15, "Stand up and move for five minutes. Done?"),
    (16, "Energy 1 to 5? One win so far?"),
    (17, "Class or work done? What is next?"),
    (18, "Dinner: what and when?"),
    (19, "German for 15 minutes. Done?"),
    (20, "One thing you learned today, in one line?"),
    (21, "Tomorrow's top 3 written? Alarm set for 5?"),
    (22, "Phone away. Sleep time set?"),
)


def load_pulse(home):
    """Return [(hour, question)] from life/pulse.md, or the defaults when the file is missing or empty."""
    path = Path(home) / "life" / "pulse.md"
    slots = {}
    if path.is_file():
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            when, sep, question = raw.partition("|")
            when, question = when.strip(), question.strip()
            if not sep or not question or len(when) != 5 or when[2] != ":" or when[3:] != "00":
                continue
            if when[:2].isdigit() and 0 <= int(when[:2]) <= 23:
                slots[int(when[:2])] = question[:140]
    return sorted(slots.items()) if slots else list(DEFAULT_PULSE)


def question_for(home, now=None):
    """The slot for the current hour as (hour, question), or None outside the pulse window."""
    now = now or clock.now()
    for hour, question in load_pulse(home):
        if hour == now.hour:
            return hour, question
    return None


def _esc(text):
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line):
    out, current = [], ""
    for ch in line:
        if len((current + ch).encode("utf-8")) > 74:
            out.append(current)
            current = " " + ch
        else:
            current += ch
    return out + [current]


def render_ics(home, today=None):
    """A daily repeating calendar event with an on-time alert for every pulse hour."""
    today = today or clock.today()
    stamp = today.strftime("%Y%m%d")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//LifeOS//pulse//EN", "CALSCALE:GREGORIAN", "X-WR-CALNAME:LifeOS pulse"]
    for hour, question in load_pulse(home):
        lines += [
            "BEGIN:VEVENT", f"UID:lifeos-pulse-{hour:02d}00@lifeos.local", f"DTSTAMP:{stamp}T000000Z",
            f"DTSTART:{stamp}T{hour:02d}0000", f"DTEND:{stamp}T{hour:02d}0500", "RRULE:FREQ=DAILY",
            f"SUMMARY:{_esc(question)}", "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_esc(question)}",
            "TRIGGER:PT0M", "END:VALARM", "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(part for line in lines for part in _fold(line)) + "\r\n"


def log_pulse(home, answer, now=None):
    """Append one answer line to logs/pulse.md and return it. Refuses empty, long or private text."""
    now = now or clock.now()
    text = " ".join(str(answer or "").splitlines()).strip()
    if not text:
        raise ValueError("An answer is required.")
    if len(text) > MAX_ANSWER:
        raise ValueError(f"Answer is {len(text)} characters (max {MAX_ANSWER}).")
    if scan_text(text, private_patterns(), allow_mark=False):
        raise ValueError("Refused by privacy guard.")
    slot = question_for(home, now)
    question = slot[1] if slot else "free note"
    line = f"- {now:%Y-%m-%d %H:%M} | {question} | {text}"
    path = Path(home) / "logs" / "pulse.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    with store_lock(home):
        head = "" if path.exists() else "# Pulse answers\n\n"
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(head + line + "\n")
    return line


def cmd_pulse(args):
    home = Path(args.home)
    if args.ics:
        Path(args.ics).write_text(render_ics(home), encoding="utf-8", newline="")
        print(f"{args.ics}  ({len(load_pulse(home))} daily reminders; import it into your phone calendar)")
        return 0
    if args.answer:
        now = dt.datetime.fromisoformat(args.at) if args.at else None
        try:
            print(log_pulse(home, args.answer, now=now))
        except ValueError as exc:
            print(f"error: {exc}")
            return 2
        return 0
    slot = question_for(home)
    print(f"{slot[0]:02d}:00  {slot[1]}" if slot else "No question right now (the pulse runs 07:00 to 22:00).")
    return 0
