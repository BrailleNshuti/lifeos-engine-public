"""/lesson in the phone bot: read a lesson again on demand. Read-only: it never writes a log, so the served list, the daily
quota, the review schedule and the next hourly lesson stay exactly as they were. Cards show title and body, never the quiz.

  /lesson                 every lesson served today, oldest first
  /lesson 101-db-01       one lesson by code; also `/lesson 101`, `/lesson db 1`, `/lesson german 1`
  /lesson list [track]    the codes of a track (elective by default), served ones marked"""
import difflib
from pathlib import Path

from . import daily, hourlesson, lessonplan, tgstyle

DONE, OPEN = "✅", "▫️"
MAX_HINTS = 5


def lessons(home):
    """[(track, stem)] of every lesson file, track by track, in file order."""
    return [(t, p.stem) for t in daily.TRACKS for p in sorted((Path(home) / "learning" / "lessons" / t).glob("[0-9][0-9][0-9]-*.md"))]


def label(track, stem):
    """What you type to get a lesson: `101-db-01` for an elective lesson, `german 001` for the others."""
    if track == lessonplan.TRACK and lessonplan.code_of(stem):
        return "-".join(stem.split("-")[:3])
    return f"{track} {stem.split('-')[0]}"


def card_text(home, track, stem, now):
    return hourlesson.card(home, track, f"{track}-{stem}", "", now, replay=True)


def _course(items, code, number):
    out = []
    for track, stem in items:
        parts = stem.split("-")
        if track == lessonplan.TRACK and lessonplan.code_of(stem) == code and (
                number is None or len(parts) > 2 and parts[2].isdigit() and int(parts[2]) == number):
            out.append((track, stem))
    return out


def resolve(home, query):
    """Lessons matching a typed code; one item means found."""
    words, items = query.lower().split(), lessons(home)
    if words and words[0] in daily.TRACKS:
        items = [i for i in items if i[0] == words[0]]
        words = words[1:]
    if not words:
        return items
    if words[0] in lessonplan.COURSES and len(words) <= 2 and (len(words) == 1 or words[1].isdigit()):
        return _course(items, words[0], int(words[1]) if len(words) == 2 else None)
    key = "-".join(words)
    found = [i for i in items if i[1].startswith(key)]
    if not found and key.isdigit():
        found = [i for i in items if i[1].startswith(f"{int(key):03d}-")]
    exact = [i for i in found if label(*i) == key or i[1] == key]
    return exact if len(exact) == 1 else found


def hint(home, query, matches):
    """A short answer for an ambiguous or unknown code, with up to five close codes."""
    if matches:
        names = [label(*i) for i in matches[:MAX_HINTS]]
        more = f" (and {len(matches) - MAX_HINTS} more)" if len(matches) > MAX_HINTS else ""
        return f"Which one? {', '.join(names)}{more}. Send /lesson <code>."
    labels = [label(*i) for i in lessons(home)]
    close = difflib.get_close_matches(query.lower(), labels, n=MAX_HINTS, cutoff=0.4) or labels[:MAX_HINTS]
    near = f" Close: {', '.join(close)}." if close else ""
    return f"No lesson '{query[:30]}'.{near} All codes: /lesson list"


def served_today(home, today):
    """(track, stem) of each lesson served today, oldest first, once each, only when its file still exists."""
    out = []
    for row in daily.load(home):
        item = (row["track"], row["lesson"])
        path = Path(home) / "learning" / "lessons" / item[0] / f"{item[1]}.md"
        if row["date"] == today.isoformat() and item not in out and path.is_file():
            out.append(item)
    return out


def list_text(home, track):
    rows = [i for i in lessons(home) if i[0] == track]
    if not rows:
        return f"No {track} lessons yet. Tracks: {', '.join(daily.TRACKS)}. Try /lesson list"
    served = {(r["track"], r["lesson"]) for r in daily.load(home)}
    lines = [f"📚 {track} lessons ({DONE} served, {OPEN} not yet). Send /lesson <code>."]
    for item in rows:
        title = lessonplan.title_of(Path(home) / "learning" / "lessons" / track / f"{item[1]}.md")
        lines.append(f"{DONE if item in served else OPEN} {label(*item)} · {title[:48]}")
    return "\n".join(lines)


def messages(home, text, now):
    """The messages to send for one /lesson command, already split for Telegram."""
    rest = " ".join(str(text).lower().split()[1:])
    if rest == "list" or rest.startswith("list "):
        track = rest[5:].strip() or lessonplan.TRACK
        if track not in daily.TRACKS:
            return [f"No track '{track[:20]}'. Tracks: {', '.join(daily.TRACKS)}. e.g. /lesson list german"]
        return tgstyle.split_message(list_text(home, track))
    if rest:
        found = resolve(home, rest)
        items = found if len(found) == 1 else []
        if not items:
            return [hint(home, rest, found)]
    else:
        items = served_today(home, now.date())
        if not items:
            return ["No lesson served yet today. Send /lesson list to pick one by code."]
    return [part for track, stem in items for part in tgstyle.split_message(card_text(home, track, stem, now))]


def reply(home, api, text, now):
    for part in messages(home, text, now):
        api.send(part)
