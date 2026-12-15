"""Telegram morning plan and top-3 text, built from the day view, exams, yield plan and application deadlines."""
from . import applications, daily, focus, fullexam, lessonplan, lowblock, yieldplan
from .dayview import day_view


PREP_LAST = ("🎯 Rounds 07:00 to 12:00, only from this week's lessons, misses first; German, if at all, before 13:00. "
             "Afternoon offline: quiet from 13:00.")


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
        nxt = exams[0]
        lines.append(f"📅 Nearest exam: {nxt['topic']} in {(nxt['date'] - now.date()).days} days" + (f" ({len(exams) - 1} more after it)." if len(exams) > 1 else "."))
    rows = daily.load(home)
    lines += lessonplan.brief_lines(home, now.date(), rows)
    lines += lessonplan.milestone_lines(home, now.date())
    if now.weekday() == 6:
        mixed, minis = fullexam.sunday_modes(home, lessonplan.COURSES.values())
        lines += lessonplan.mock_lines(home, now.date(), exams, minis, mixed=mixed, cover=fullexam.sunday_plan(home, now.date()))
    best = yieldplan.best_hour(home, now.date())
    if best:
        lines.append(f"🎯 Best next hour: {best['topic']}, part {best['part']} (about {best['gain']} points to win" + (f"; missing: {', '.join(best['concepts'])}" if best["concepts"] else "") + ").")
    lines += due_lines(home, now.date())
    lines += lowblock.brief_lines(home, now.date())  # always the last block
    lines.append(PREP_LAST if lessonplan.prep_day(home, now.date()) else
                 "🎯 Every hour from 07:00 a round of 5 questions: just tap. The 07:00 and 21:00 rounds are one detailed task. Hard thing first.")
    return "\n".join(lines)


def top3_text(home, now):
    day = day_view(home, now.date().isoformat())
    items = [t["goal"] or t["id"] for t in day["tasks"][:3]]
    items += ["Study block on your hardest subject", "Gym", "Second study block, mistakes first"][: 3 - len(items)]
    return "⭐ Top 3 for today:\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))
