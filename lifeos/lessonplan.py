"""Lesson pacing: how many new lessons a track may serve today so a block ends on its date.

`life/study-plan.md` holds one line per track: `- elective | 2030-06-01 | db+de, itp+ita`. The date is the day the last lesson must be
served. Courses joined with `+` run hand in hand (the one that is further behind goes next); a later group starts when the earlier one
is done. Lessons are `learning/lessons/<track>/NNN-<course>-NN-slug.md`; the course code is the word after the number.
The quota is recomputed from what is left each time it is asked, so a missed day raises tomorrow's number by itself.
No model, no network. Callers pass the served rows (`daily.load`), so this module imports nothing from the package."""
import datetime as dt
import math
import re
from pathlib import Path

TRACK = "elective"
COURSES = {"db": "database", "de": "data-engineering", "ita": "it-architecture", "itp": "it-project-mgmt"}
NAMES = {"db": "Database", "de": "Data Engineering", "ita": "IT Architecture", "itp": "IT Project Management"}
OVERDUE_QUOTA = 4  # after the finish date the quota is capped so the hourly lessons do not serve everything at once
_STEM = re.compile(r"^\d{3}-([a-z]+)-")
_LINE = re.compile(r"^\s*-\s*([a-z]+)\s*\|\s*(\d{4})-(\d{2})-(\d{2})\s*\|\s*(.+?)\s*$")


def code_of(stem):
    m = _STEM.match(str(stem))
    return m.group(1) if m else None


def topic_of(track, stem):
    """The exam topic of a lesson: the course for elective lessons, else the track name."""
    return COURSES.get(code_of(stem), track) if track == TRACK else track


def read_plan(home):
    """{track: {"finish": date, "groups": [[code, ...], ...]}} from life/study-plan.md; unreadable lines are skipped."""
    path = Path(home) / "life" / "study-plan.md"
    plan = {}
    if not path.is_file():
        return plan
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        m = _LINE.match(raw)
        if not m:
            continue
        try:
            finish = dt.date(int(m.group(2)), int(m.group(3)), int(m.group(4)))
        except ValueError:
            continue
        if m.group(1) == "milestone":
            continue
        groups = [[c.strip() for c in g.split("+") if c.strip()] for g in m.group(5).split(",")]
        plan[m.group(1)] = {"finish": finish, "groups": [g for g in groups if g]}
    return plan


def files(home, track):
    return sorted((Path(home) / "learning" / "lessons" / track).glob("[0-9][0-9][0-9]-*.md"))


def _served_stems(rows, track):
    return {r["lesson"] for r in rows if r.get("track") == track}


def status(home, today, rows, track=TRACK):
    """Pace of one track: totals, what is left, today's quota and how many of it remain. None when the track has no lessons."""
    all_files = files(home, track)
    if not all_files:
        return None
    served = _served_stems(rows, track)
    stems = [f.stem for f in all_files]
    plan = read_plan(home).get(track)
    left = [s for s in stems if s not in served]
    today_n = len({r["lesson"] for r in rows if r.get("track") == track and r.get("date") == today.isoformat()})
    finish = plan["finish"] if plan else None
    days_left = max(1, (finish - today).days + 1) if finish else None
    quota = math.ceil((len(left) + today_n) / days_left) if days_left else 1
    if finish and finish < today:
        quota = min(quota, OVERDUE_QUOTA)
    if not left and not today_n:
        quota = 0
    return {"track": track, "total": len(stems), "served": len(stems) - len(left), "remaining": len(left), "finish": finish,
            "days_left": days_left, "overdue": bool(finish and finish < today and left), "quota": quota, "served_today": today_n,
            "left_today": max(0, quota - today_n) if left else 0}


def allowed(home, today, rows, track=TRACK):
    """May this track serve another new lesson today? A track without a plan serves one a day."""
    st = status(home, today, rows, track)
    return bool(st and st["left_today"] > 0)


def pick(home, track, seen, rows=None):
    """The next lesson file of a planned track: groups in order, inside a group the course that is further behind."""
    all_files = files(home, track)
    plan = read_plan(home).get(track)
    left = [f for f in all_files if f.stem not in set(seen)]
    if not left:
        return None
    if not plan:
        return left[0]
    total, done = {}, {}
    for f in all_files:
        total[code_of(f.stem)] = total.get(code_of(f.stem), 0) + 1
        if f.stem in set(seen):
            done[code_of(f.stem)] = done.get(code_of(f.stem), 0) + 1
    for group in plan["groups"]:
        cands = [(done.get(c, 0) / total[c], i, c) for i, c in enumerate(group) if total.get(c) and done.get(c, 0) < total[c]]
        if cands:
            code = min(cands)[2]
            return next(f for f in left if code_of(f.stem) == code)
    return left[0]


def title_of(path):
    first = Path(path).read_text(encoding="utf-8").splitlines()[:1]
    return first[0].lstrip("# ").strip() if first else Path(path).stem


def preview(home, today, rows, track=TRACK):
    """The lessons that would be served next today, in order, without logging anything: [(code, title)]."""
    st = status(home, today, rows, track)
    if not st:
        return []
    seen = set(_served_stems(rows, track))
    out = []
    for _ in range(st["left_today"]):
        nxt = pick(home, track, seen)
        if not nxt:
            break
        out.append((code_of(nxt.stem), title_of(nxt)))
        seen.add(nxt.stem)
    return out


def brief_lines(home, today, rows, track=TRACK):
    """Plain lines for the 06:00 plan: pace, today's lessons with the reason, and what is left."""
    st = status(home, today, rows, track)
    if not st:
        return []
    if not st["finish"]:
        return [f"📚 Electives: {st['remaining']} lessons left, one a day (no finish date in life/study-plan.md)."]
    lines = []
    if st["overdue"]:
        lines.append(f"📚 Electives: finish date {st['finish']} has passed with {st['remaining']} lessons left. Re-plan or catch up today.")
    else:
        lines.append(f"📚 Electives: {st['remaining']} lessons left, {st['days_left']} day(s) to {st['finish']} → {st['quota']} a day. "
                     f"{st['served']}/{st['total']} done.")
    nxt = preview(home, today, rows, track)
    if nxt:
        names = "; ".join(f"{NAMES.get(c, c)}: {t}" for c, t in nxt)
        codes = {c for c, _ in nxt}
        why = ("Database and Data Engineering run hand in hand so design and pipelines support each other" if {"db", "de"} <= codes
               else "these courses are the furthest behind their share, so every course reaches the date")
        lines.append(f"Today: {names}. Why: {why}; "
                     "every lesson is followed by five questions and comes back after 1, 3, 7 and 21 days.")
    elif st["remaining"] == 0:
        lines.append("All elective lessons are served: today is revision, mistakes first.")
    return lines


def evening_lines(home, today, rows, track=TRACK):
    """Plain lines for the 22:00 summary: today's lessons against quota, tomorrow's quota."""
    st = status(home, today, rows, track)
    if not st or not st["finish"]:
        return []
    tomorrow = today + dt.timedelta(days=1)
    gap = max(0, st["quota"] - st["served_today"])
    after = status(home, tomorrow, rows, track)
    t = f"; tomorrow's quota {after['quota']}" if after and after["quota"] else ""
    behind = f" {gap} lesson(s) short of today's quota, they move to tomorrow." if gap and st["remaining"] else ""
    return [f"📚 Electives: {st['served_today']}/{st['quota']} lessons today, {st['remaining']} left, {st['days_left']} day(s) to {st['finish']}{t}.{behind}"]


def milestones(home, today, limit=3):
    """Dated lines `- milestone | 2030-05-01 | some dated goal` of life/study-plan.md: the next ones, as (date, text)."""
    path = Path(home) / "life" / "study-plan.md"
    rows = []
    if path.is_file():
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            m = _LINE.match(raw)
            if m and m.group(1) == "milestone":
                try:
                    day = dt.date(int(m.group(2)), int(m.group(3)), int(m.group(4)))
                except ValueError:
                    continue
                if day >= today:
                    rows.append((day, m.group(5)))
    return sorted(rows)[:limit]


def milestone_lines(home, today):
    rows = milestones(home, today)
    if not rows:
        return []
    return ["📍 What today builds toward: " + "; ".join(f"{text} in {(day - today).days} day(s)" for day, text in rows) + "."]


def mock_percents(home, topic):
    """Percent of each full mock of a topic, oldest first, from logs/mocks.jsonl (mini mocks are not counted)."""
    import json
    path = Path(home) / "logs" / "mocks.jsonl"
    out = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            sections = r.get("parts") or {}
            if (r.get("topic") == topic and r.get("full") and r.get("n") and not r.get("overtime") and r.get("elapsed") is not None
                and any(sections.get(part, [0, 0])[1] > 0 for part in ("B SQL", "C written"))):
                out.append((r.get("date", ""), 100 * r["right"] / r["n"]))
    return [round(p, 1) for _, p in sorted(out, key=lambda x: x[0])]


def readiness(home, topic):
    """(streak at 96 % or more, last three) of a topic's full mocks; ready for 1.0 means a streak of three."""
    pcts = mock_percents(home, topic)
    streak = 0
    for p in reversed(pcts):
        if p < 96:
            break
        streak += 1
    return streak, pcts[-3:]


def mock_lines(home, today, exams, available=None, *, mixed=None):
    """Sunday only: a full mock for every elective, a mini mock for every other written exam still ahead. `exams` = focus.read_exams rows."""
    if today.weekday() != 6:
        return []
    lines = ["📝 Sunday mocks (Cockpit, Mock exam tab, closed book, timed):"]
    for topic in COURSES.values():
        streak, last = readiness(home, topic)
        seen = f" last: {', '.join(str(p) + '%' for p in last)}" if last else " no mock yet"
        if mixed is None or topic in mixed:
            lines.append(f"- {topic}: mixed mock in Cockpit. Practice target: three at 96% or above, {streak}/3,{seen}.")
        else:
            lines.append(f"- {topic}: full mock unavailable. Add the missing written rubric or question coverage.")
    for row in exams:
        if row["kind"] == "exam" and row["topic"] not in COURSES.values() and (available is None or row["topic"] in available):
            lines.append(f"- {row['topic']}: mini mock, 5 questions, 15 minutes (choose {row['topic']}:mini).")
    return lines if len(lines) > 1 else []
