"""Mock prep in the phone bot: on the weekly prep day (`- prep | date | saturday` in life/study-plan.md) no new lessons come.
The bot sends, from 07:00, what tomorrow's mock covers, the week's misses first, a digest of the week's lessons (title and the
`**Earns marks:**` line, or the first point, from your own lesson files) and a checklist, then a round every hour until 12:00 drawn
only from the week's lessons, misses first. From 13:00 it sends nothing: the afternoon is offline. `/prep` sends the same any day.
On a booked exam day (life/exams.md) there is no prep, no round and no evening summary: the 06:00 plan names the exam.
No model, no network; it writes only the round events that every round writes."""
import datetime as dt
import json
from pathlib import Path

from . import choices, daily, fullexam, lessonplan, restart

LAST_HOUR = 12  # the last hourly prep round; nothing is sent after it on a prep day
WEEK = 7
MAX_MISSED = 6
ROUND_LEAD = "🧭 Mock prep round: 5 questions from this week's lessons, misses first."
CHECKLIST = ("✅ Checklist: 1) read this digest once, slowly; 2) answer every missed question above from memory, then check; "
             "3) say each lesson's key point aloud without notes, /lesson <code> for any you cannot; 4) tomorrow: Cockpit, Mock exam tab, "
             "closed book, timed, one sheet per course above; 5) stop by 13:00: the afternoon is offline.")


def active(home, day):
    return lessonplan.prep_day(home, day)


def exam_day(home, day):
    return bool(lessonplan.exams_on(home, day))


def quiet(home, now):
    """True on a prep day from 13:00 and all day on an exam day: the bot sends nothing on its own."""
    return (active(home, now.date()) and now.hour > LAST_HOUR) or exam_day(home, now.date())


def offline(home, day):
    """No 22:00 summary: the prep day (offline afternoon) and an exam day."""
    return active(home, day) or exam_day(home, day)


def week_lessons(home, today):
    """Elective lesson stems served in the seven days up to today, oldest first, once each."""
    out = []
    for row in daily.load(home):
        try:
            age = (today - dt.date.fromisoformat(row["date"])).days
        except ValueError:
            continue
        if row["track"] == lessonplan.TRACK and 0 <= age < WEEK and row["lesson"] not in out:
            out.append(row["lesson"])
    return [s for s in out if (Path(home) / "learning" / "lessons" / lessonplan.TRACK / f"{s}.md").is_file()]


def _last_answers(events):
    last, asked = {}, {}
    for e in events:
        if e.get("t") == "answered":
            last[e["qid"]] = e["ok"]
        elif e.get("t") == "asked":
            asked[e["qid"]] = asked.get(e["qid"], 0) + 1
    return last, asked


def _week_questions(home, today):
    keys = {f"{lessonplan.TRACK}-{s}" for s in week_lessons(home, today)}
    return [q for q in daily.questions(home) if q["qid"].split(":")[1] in keys and choices.options(q)]


def next_question(home, events, today, exclude=()):
    """The next prep question: from the week's lessons only; last answered wrong first, then the least asked, oldest lesson first."""
    last, asked = _last_answers(events)
    qs = [q for q in _week_questions(home, today) if q["qid"] not in set(exclude)]
    if not qs:
        return None
    best = min(qs, key=lambda q: (last.get(q["qid"]) is not False, asked.get(q["qid"], 0), q["date"], q["qid"]))
    return {k: v for k, v in best.items() if k != "date"}


def mock_day(today):
    """The Sunday the prep is for: tomorrow on a Saturday, else the coming Sunday (today when it is Sunday)."""
    return today + dt.timedelta(days=(6 - today.weekday()) % 7)


def _coverage_lines(home, today):
    day = mock_day(today)
    head = "📝 Tomorrow's mock" if day - today == dt.timedelta(days=1) else f"📝 Sunday's mock ({day}, as of now)"
    lines = [head + ": only what was taught before it."]
    for topic, st in fullexam.sunday_plan(home, day).items():
        name = lessonplan.course_name(topic)
        if st["state"] == "not started":
            lines.append(f"- {name}: not started, not tested yet.")
        elif st["state"] == "complete":
            lines.append(f"- {name}: the whole course, complete paper.")
        else:
            lines.append(f"- {name}: {st['label']}, {st['questions']} multiple-choice questions from those lessons.")
    return lines


def _missed_lines(home, today, events):
    last, _ = _last_answers(events)
    wrong = [q for q in _week_questions(home, today) if last.get(q["qid"]) is False][:MAX_MISSED]
    lines = [f"- {q['question']} -> {q['shown'][0] if q.get('shown') else q['answers'][0]}" for q in wrong]
    gaps = _concept_gaps(home, today)
    if gaps:
        lines.append("- Concepts missing in your written answers: " + ", ".join(gaps) + ".")
    return ["❗ Missed this week, do these first:"] + lines if lines else ["❗ No misses this week: the rounds start with the least practised."]


def _concept_gaps(home, today):
    path = Path(home) / "logs" / "misses.jsonl"
    courses, out, hit = set(lessonplan.COURSES.values()), [], restart.read(home)
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(raw)
                age = (today - dt.date.fromisoformat(str(row.get("date")))).days
            except (ValueError, AttributeError):
                continue
            rule = str(row.get("rule", ""))
            if row.get("topic") in courses and restart.keep_mock(hit, row) and 0 <= age < WEEK and rule.startswith("missing:") and rule[8:] not in out:
                out.append(rule[8:])
    return out[:8]


def key_point(text):
    """The `**Earns marks:**` line of a lesson, or its first bullet point, shortened."""
    body = daily.parse(text)["body"].splitlines()
    marks = next((line.split(":**", 1)[1].strip() for line in body if line.startswith("**Earns marks:**")), "")
    first = next((line[2:].strip() for line in body if line.startswith("- ")), "")
    point = marks or first
    return point if len(point) <= 220 else point[:217].rstrip() + "..."


def _digest_lines(home, today):
    stems = week_lessons(home, today)
    if not stems:
        return ["📖 No elective lessons this week yet."]
    lines = [f"📖 This week's {len(stems)} lesson(s), key points:"]
    for stem in stems:
        text = (Path(home) / "learning" / "lessons" / lessonplan.TRACK / f"{stem}.md").read_text(encoding="utf-8")
        code = "-".join(stem.split("-")[:3])
        lines.append(f"• {daily.parse(text)['title']}: {key_point(text)} (/lesson {code})")
    return lines


def pack_text(home, now, events):
    today = now.date()
    rule = "━━━━━━━━━━━━━━"
    return "\n".join([f"🧭 Mock prep · {today:%a %d %b}", *_coverage_lines(home, today), rule, *_missed_lines(home, today, events), rule,
                      *_digest_lines(home, today), rule, CHECKLIST])

