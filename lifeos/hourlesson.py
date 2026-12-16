"""The hourly lesson: one short thing to read each hour, and the five questions of the next hour come from it.

Which track comes next depends on the time of day (class in the morning, German in the evening), on where you are
weak (your last answers per track), and it never repeats one track three times in a row. No model is called: the
lessons are your own files under `learning/lessons/<track>/` and their `## Quiz` lines."""
import datetime as dt
import json
from pathlib import Path

from . import daily, eventlog, focus, lessonplan, lowblock

TIME_WEIGHT = {  # (from hour, to hour) -> weight per track
    (0, 12): {"elective": 5.0, "class": 3.0, "german": 2.0, "career": 1.0},
    (12, 18): {"elective": 4.0, "class": 2.0, "career": 2.0, "german": 1.0},
    (18, 24): {"german": 3.0, "elective": 2.5, "career": 2.0, "class": 1.0},
}
ICON = {"class": "🎓", "career": "💼", "german": "🇩🇪", "elective": "📚"}
WEAK_BELOW = 0.6


def _weights(hour):
    return next(w for (a, b), w in TIME_WEIGHT.items() if a <= hour < b)


def lowest_weight(home, today, weights):
    """A track named by a lowest-priority block in life/study-plan.md gets half the lowest weight, so it comes last."""
    low = lowblock.tracks(home, today) & set(weights)
    floor = min((w for t, w in weights.items() if t not in low), default=1.0) / 2
    return {t: (floor if t in low else w) for t, w in weights.items()}


def _have(home):
    return [t for t in daily.TRACKS if any((Path(home) / "learning" / "lessons" / t).glob("[0-9][0-9][0-9]-*.md"))]


def accuracy(home):
    """{track: (accuracy 0..1, answers)} from the answers log."""
    by_topic = focus.accuracy_by_topic(home)
    out = {t: by_topic.get(t, (0.5, 0)) for t in daily.TRACKS}
    parts = [by_topic[c] for c in lessonplan.COURSES.values() if c in by_topic]
    if parts:  # elective lessons are answered under their course topic
        n = sum(p[1] for p in parts)
        out[lessonplan.TRACK] = (sum(p[0] * p[1] for p in parts) / n if n else 0.5, n)
    return out


def choose_track(home, now, events):
    """(track, reason): time-of-day weight times need, less for a track just served twice."""
    if lessonplan.rest_day(home, now.date()):
        return None, ""  # an exam day or the day before: light recall only, no new lesson of any track
    tracks, acc = _have(home), accuracy(home)
    weights = lowest_weight(home, now.date(), _weights(now.hour))
    rows = daily.load(home)
    off = lowblock.paused(home, now.date())
    tracks = [t for t in tracks if t not in off and (lessonplan.allowed(home, now.date(), rows) if t == lessonplan.TRACK else _unseen(home, t, rows))]
    if not tracks:
        return None, ""
    recent = [e.get("track") for e in events if e.get("t") == "lesson"][-2:]
    best, why = None, ""
    for t in tracks:
        a, n = acc[t]
        need = 0.5 + (1 - a)
        weak = n >= 5 and a < WEAK_BELOW
        score = weights[t] * need * (2.5 if weak else 1) * (0.4 if recent.count(t) == 2 else 1)
        if best is None or score > best[0]:
            reason = f"weak spot, {t} is {round(a * 100)}% right" if weak else "right for this time of day"
            best, why = (score, t), reason
    return best[1], why


def _unseen(home, track, rows):
    """A track other than the electives is served only while it has a lesson not served yet: no copy of an old one."""
    seen = {r["lesson"] for r in rows if r["track"] == track}
    return any(f.stem not in seen for f in (Path(home) / "learning" / "lessons" / track).glob("[0-9][0-9][0-9]-*.md"))


def next_lesson(home, track):
    rows = daily.load(home)
    if track != lessonplan.TRACK and not _unseen(home, track, rows):
        return None
    return daily.pick(home, track, [r["lesson"] for r in rows if r["track"] == track])


REPLAY = "📖 Sent again on request. Your plan and the next hour stay the same."


def card(home, track, key, why, now, replay=False):
    """Title and body of a lesson, never its quiz. `replay` marks a copy sent on request (/lesson)."""
    stem = key.split("-", 1)[1] if key.startswith(track + "-") else key
    lesson = daily.parse((Path(home) / "learning" / "lessons" / track / f"{stem}.md").read_text(encoding="utf-8"))
    rule = "━━━━━━━━━━━━━━"
    lines = [f"{ICON.get(track, '📖')} Lesson · {track} · {now:%H:%M}", rule, lesson["title"], "", lesson["body"], rule,
             REPLAY if replay else f"🧠 {lessonplan.round_size(home, now.date())} questions on this come next hour. Read it once, slowly."]
    if why:
        lines.append(f"Why this one: {why}")
    return "\n".join(lines)


def serve(home, now, events):
    """Pick and log the next lesson. Returns (message, event) or None when there are no lesson files."""
    track, why = choose_track(home, now, events)
    path = next_lesson(home, track) if track else None
    if not path:
        return None
    daily.log_served(home, [{"date": now.date().isoformat(), "track": track, "lesson": path.stem}])
    title = daily.parse(path.read_text(encoding="utf-8"))["title"]
    key = f"{track}-{path.stem}"
    return card(home, track, key, why, now), {"t": "lesson", "at": now.isoformat(timespec="minutes"), "track": track, "key": key, "title": title}


def round_question(home, events, today=None):
    """The next question about the lesson that came before the current round, or None (also when its track is paused)."""
    idx = max((i for i, e in enumerate(events) if e["t"] == "round"), default=None)
    if idx is None:
        return None
    lesson = next((e for e in reversed(events[:idx]) if e["t"] == "lesson"), None)
    if not lesson or (today and lesson.get("track") in lowblock.paused(home, today)):
        return None
    asked = {e["qid"] for e in events[idx:] if e["t"] == "asked"}
    for q in daily.questions(home):
        if q["qid"].startswith(f"l:{lesson['key']}:") and q["qid"] not in asked:
            return {k: v for k, v in q.items() if k != "date"}
    return None


def summary(home, today):
    rows = []
    for raw in eventlog.display_lines(home):
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if e.get("t") == "lesson":
            rows.append(e)
    todays = [e for e in rows if str(e.get("at", "")).startswith(today.isoformat())]
    counts = focus.display_answer_counts(home)
    tracks = []
    for track in daily.TRACKS:
        names = [track] if track != lessonplan.TRACK else list(lessonplan.COURSES.values())
        answers = sum(counts.get(n, (0, 0))[0] for n in names)
        right = sum(counts.get(n, (0, 0))[1] for n in names)
        tracks.append({"track": track, "accuracy": round(100 * right / answers) if answers else 0,
                       "right": right, "answers": answers})
    return {"today": len(todays), "last": rows[-1] if rows else None,
            "tracks": tracks}
