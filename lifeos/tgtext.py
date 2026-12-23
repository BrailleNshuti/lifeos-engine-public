"""Telegram morning plan and top-3 text, built from the day view, exams, yield plan and application deadlines."""
from . import applications, daily, examday, focus, fullexam, lessonplan, lowblock, yieldplan
from .dayview import day_view


EXAM_LAST = "🎯 No rounds today: exam day. The bot stays quiet until tomorrow's 06:00 plan. Good luck."
PREP_LAST = "🎯 Rounds 07:00 to 12:00, only from this week's lessons, misses first.{low} Afternoon offline: quiet from 13:00."


def prep_last(home, today):
    low = ", ".join(lowblock.active(home, today))
    return PREP_LAST.format(low=f" {low}, if at all, before 13:00." if low else "")


def due_lines(home, today, limit=3):
    """Open applications and deadlines due within 14 days (overdue first), as short plan lines."""
    rows = applications.summary(home, today)["due"][:limit]
    return [f"📌 {r['item']}: " + (f"{-r['days_left']} days overdue" if r["days_left"] < 0 else "today" if r["days_left"] == 0 else f"in {r['days_left']} days")
            + (f" · {r['next']}" if r["next"] else "") for r in rows]


def plan_text(home, now):
    day = day_view(home, now.date().isoformat())
    lines = [f"☀️ Good morning. {day['weekday']} {day['date']}."]
    lines.append(f"🏋️ Gym: {day['gym_plan'] or 'rest or free choice'}.")
    if day["classes"]:
        lines.append("Classes: " + "; ".join(day["classes"]))
    if day["tasks"]:
        lines.append("Due today: " + "; ".join(t["goal"] or t["id"] for t in day["tasks"][:5]))
    exams = sorted(focus.read_exams(home, now.date()), key=lambda r: r["date"])
    if exams:
        lines.append(nearest_line(exams, now.date()))
    rows = daily.load(home)
    lines += lessonplan.brief_lines(home, now.date(), rows)
    lines += lessonplan.milestone_lines(home, now.date())
    lines += fullexam.paper_lines(home, now.date())  # Sunday: 3 papers per course in play; exam week: 3 a day
    if now.weekday() == 6 and lessonplan.round_scope(home, now.date()) != "electives":  # electives only: no mini mocks of others
        _, minis = fullexam.sunday_modes(home, lessonplan.COURSES.values())
        lines += [x for x in lessonplan.mock_lines(home, now.date(), exams, minis, cover={}) if "mini mock" in x]
    best = None if lessonplan.rest_day(home, now.date()) else yieldplan.best_hour(home, now.date())
    if best:
        lines.append(f"🎯 Best next hour: {best['topic']}, part {best['part']} (about {best['gain']} points to win" + (f"; missing: {', '.join(best['concepts'])}" if best["concepts"] else "") + ").")
    lines += due_lines(home, now.date())
    lines += examday.plan_lines(home, now.date())  # a week before an exam: the checklist; the day before: light recall, bed by 22:00
    lines += lowblock.brief_lines(home, now.date())  # always the last block
    lines.append(EXAM_LAST if lessonplan.exams_on(home, now.date()) else prep_last(home, now.date()) if lessonplan.prep_day(home, now.date()) else
                 examday.last_line(home, now.date()))
    return "\n".join(lines)


def nearest_line(exams, today):
    """All assessments on the nearest date, with days left in words: "Nearest exams: a and b in 3 days (2 more after them)." """
    first = exams[0]["date"]
    same = [r["topic"] for r in exams if r["date"] == first]
    days = (first - today).days
    when = "today" if days == 0 else "tomorrow" if days == 1 else f"in {days} days"
    more = len(exams) - len(same)
    after = f" ({more} more after {'them' if len(same) > 1 else 'it'})." if more else "."
    shown = same[:3] + ([f"{len(same) - 3} more"] if len(same) > 3 else [])
    head = ", ".join(shown[:-1]) + " and " + shown[-1] if len(shown) > 1 else shown[0]
    return f"📅 Nearest exam{'s' if len(same) > 1 else ''}: {head} {when}{after}"


def top3_text(home, now):
    day = day_view(home, now.date().isoformat())
    exam = lessonplan.exams_on(home, now.date())
    items = [f"Exam: {lessonplan.names(exam)}"] if exam else []
    items += [t["goal"] or t["id"] for t in day["tasks"][:3 - len(items)]]
    fill = (["Eat and rest well, no new content", "A walk or light movement"] if exam else
            ["Study block on your hardest subject", "Gym", "Second study block, mistakes first"])
    items += fill[: 3 - len(items)]
    return "⭐ Top 3 for today:\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))


def score_text(answered):
    if not answered:
        return "No answers yet. Send next to start."
    by_topic = {}
    for e in answered:
        right, total = by_topic.get(e["topic"], (0, 0))
        by_topic[e["topic"]] = (right + e["ok"], total + 1)
    right = sum(e["ok"] for e in answered)
    lines = [f"All time: {right}/{len(answered)} right ({round(100 * right / len(answered))}%)."]
    for topic, (r, n) in sorted(by_topic.items(), key=lambda kv: kv[1][0] / kv[1][1]):
        lines.append(f"{topic}: {r}/{n} ({round(100 * r / n)}%)")
    lines.append("Weakest first. /weak lists what to repeat.")
    return "\n".join(lines)


def weak_text(answered, find):
    last = {}
    for e in answered:
        last[e["qid"]] = e["ok"]
    wrong = [find(qid) for qid, ok in last.items() if not ok]
    wrong = [q for q in wrong if q][:5]
    if not wrong:
        return "Nothing weak yet: no open mistakes."
    return "Repeat these:\n" + "\n".join(f"- ({q['topic']}) {q['question']} -> {q['answers'][0]}" for q in wrong)
