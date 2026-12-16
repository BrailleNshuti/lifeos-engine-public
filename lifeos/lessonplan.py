"""Lesson pacing: how many new lessons a track may serve today so a block ends on its date.

`life/study-plan.md` holds one line per track: `- elective | 2030-06-01 | db+de, itp+ita`. The date is the day the last lesson must be
served. Courses joined with `+` run hand in hand (the one that is further behind goes next); a later group starts when the earlier one
is done, so `db, de` runs one course after the other. An optional last field `| 2 a day` caps the daily number: a missed day then moves
the end instead of being caught up. `- prep | 2030-01-01 | saturday` (latest line on or before a day applies; `off` ends it) makes that
weekday a mock-prep day: no new lessons, and it is not counted as a lesson day.
A booked written exam in `life/exams.md` (`- 2030-01-12 | topic | exam | 3 | booked`; also `confirmed` or `scheduled-on-demand`) makes
its day and the day before rest days: no new lessons, not counted as lesson days; an exam day is never a prep day, and after
the exam the course leaves the Sunday mocks (`taken`).
Lessons are `learning/lessons/<track>/NNN-<course>-NN-slug.md`; the course code is the word after the number.
The quota is recomputed from what is left each time it is asked, so without a cap a missed day raises tomorrow's number by itself.
No model, no network. Callers pass the served rows (`daily.load`), so this module imports only the shared
mock-counting rule (mockcount)."""
import datetime as dt
import math
import re
from pathlib import Path

from . import mockcount, restart

TRACK = "elective"
COURSES = {"db": "database", "de": "data-engineering", "ita": "it-architecture", "itp": "it-project-mgmt"}
NAMES = {"db": "Database", "de": "Data Engineering", "ita": "IT Architecture", "itp": "IT Project Management"}
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
OVERDUE_QUOTA = 4  # after the finish date the quota is capped so the hourly lessons do not serve everything at once
_STEM = re.compile(r"^\d{3}-([a-z]+)-")
_LINE = re.compile(r"^\s*-\s*([a-z]+)\s*\|\s*(\d{4})-(\d{2})-(\d{2})\s*\|\s*(.+?)\s*$")
_EXAM = re.compile(r"^\s*-\s*(\d{4})-(\d{2})-(\d{2})\s*\|\s*([^|]+?)\s*\|\s*(?:exam|written|written-exam)\s*(?:\|\s*\d\s*)?"
                   r"\|\s*(?:confirmed|booked|scheduled-on-demand)\s*$", re.IGNORECASE)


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
        if m.group(1) in ("milestone", "prep", "restart", "round"):
            continue
        spec, _, extra = m.group(5).partition("|")
        groups = [[c.strip() for c in g.split("+") if c.strip()] for g in spec.split(",")]
        cap = re.fullmatch(r"\s*(\d{1,2})\s+a\s+day\s*", extra)
        plan[m.group(1)] = {"finish": finish, "groups": [g for g in groups if g], "cap": int(cap.group(1)) if cap and int(cap.group(1)) else None}
    return plan


ROUND_DEFAULT = 10  # questions per hourly round and /round when no `- round` line applies (tgstyle.ROUND_SIZE)


def _round_line(home, today):
    """(size, scope) of the latest `- round | date | 10 | electives` line on or before today, or the defaults (10, all)."""
    path = Path(home) / "life" / "study-plan.md"
    best = None
    if path.is_file():
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            m = _LINE.match(raw)
            hit = re.fullmatch(r"(\d{1,2})\s*\|\s*(electives|all)", m.group(5).strip()) if m and m.group(1) == "round" else None
            if not hit:
                continue
            try:
                day = dt.date(int(m.group(2)), int(m.group(3)), int(m.group(4)))
            except ValueError:
                continue
            if day <= today and int(hit.group(1)) > 0 and (best is None or day >= best[0]):
                best = (day, int(hit.group(1)), hit.group(2))
    return (best[1], best[2]) if best else (ROUND_DEFAULT, "all")


EVE_ROUND = 5  # the day before an exam: light recall, misses and due reviews only


def eve(home, day):
    """The day before a booked exam (and not an exam day itself)."""
    exams = exam_days(home)
    return day + dt.timedelta(days=1) in exams and day not in exams


def round_size(home, today):
    size = _round_line(home, today)[0]
    return min(size, EVE_ROUND) if eve(home, today) else size


def round_scope(home, today):
    """`electives`: rounds draw only items of elective lessons already taught (always so the day before an exam, when only
    misses and due reviews are asked); `all`: the whole bank."""
    return "electives" if eve(home, today) else _round_line(home, today)[1]


def _prep_lines(home):
    """[(from date, weekday or None)] of `- prep | date | <weekday>|off` lines, sorted."""
    path = Path(home) / "life" / "study-plan.md"
    out = []
    if path.is_file():
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            m = _LINE.match(raw)
            if m and m.group(1) == "prep":
                word = m.group(5).strip().lower()
                try:
                    day = dt.date(int(m.group(2)), int(m.group(3)), int(m.group(4)))
                except ValueError:
                    continue
                if word == "off" or word in WEEKDAYS:
                    out.append((day, WEEKDAYS.index(word) if word != "off" else None))
    return sorted(out)


def _is_prep(lines, day):
    current = None
    for start, weekday in lines:
        if start <= day:
            current = weekday
    return current is not None and day.weekday() == current


def exam_days(home):
    """{date: [topic, ...]} of the booked written exams in life/exams.md; a date without a booking status does not count."""
    path = Path(home) / "life" / "exams.md"
    out = {}
    if path.is_file():
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            m = _EXAM.match(raw)
            if m:
                try:
                    day = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                except ValueError:
                    continue
                out.setdefault(day, []).append(m.group(4).strip().lower())
    return {day: sorted(set(topics)) for day, topics in out.items()}


def exams_on(home, day):
    return exam_days(home).get(day, [])


def _rest(exams, day):
    return day in exams or day + dt.timedelta(days=1) in exams


def rest_day(home, day):
    """An exam day or the day before one: no new lessons."""
    return _rest(exam_days(home), day)


def taken(home, today):
    """Topics whose last booked exam is before `today`: they leave the Sunday mocks, the prep and the forecast."""
    last = {}
    for day, topics in exam_days(home).items():
        for t in topics:
            last[t] = max(day, last.get(t, day))
    return {t for t, day in last.items() if day < today}


def names(topics):
    """Course names in course order, then any other topic: "Database and Data Engineering"."""
    order = list(COURSES.values())
    ranked = sorted(topics, key=lambda t: (order.index(t) if t in order else len(order), t))
    return " and ".join(course_name(t) for t in ranked)


def prep_day(home, day):
    """Is this day the weekly mock-prep day (no new lessons)? Never on an exam day."""
    return _is_prep(_prep_lines(home), day) and not exams_on(home, day)


def lesson_days(home, first, last):
    """Days from `first` to `last` (both included) that are neither prep days nor rest days."""
    lines, exams = _prep_lines(home), exam_days(home)
    days = (first + dt.timedelta(days=i) for i in range((last - first).days + 1))
    return sum(1 for d in days if not _is_prep(lines, d) and not _rest(exams, d))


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
    cap = plan.get("cap") if plan else None
    prep = bool(plan) and prep_day(home, today)
    rest = bool(plan) and rest_day(home, today)
    days_left = max(1, lesson_days(home, today, finish)) if finish else None
    quota = math.ceil((len(left) + today_n) / days_left) if days_left else 1
    if finish and finish < today:
        quota = min(quota, cap or OVERDUE_QUOTA)
    quota = min(quota, cap) if cap else quota
    if (not left and not today_n) or prep or rest:
        quota = 0
    return {"track": track, "total": len(stems), "served": len(stems) - len(left), "remaining": len(left), "finish": finish,
            "days_left": days_left, "overdue": bool(finish and finish < today and left), "quota": quota, "served_today": today_n,
            "left_today": max(0, quota - today_n) if left else 0, "cap": cap, "prep": prep,
            "exam": exams_on(home, today), "eve": exams_on(home, today + dt.timedelta(days=1))}


def projected_end(home, today, rows, track=TRACK):
    """The day the last lesson comes at the capped pace from today on (prep days skipped), or None without a cap."""
    st = status(home, today, rows, track)
    if not st or not st["cap"] or not st["remaining"]:
        return None
    left, day = st["remaining"] - st["left_today"], today
    while left > 0:
        day += dt.timedelta(days=1)
        if not prep_day(home, day) and not rest_day(home, day):
            left -= st["cap"]
    return day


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


def _why(home, track, codes):
    """Why today's lessons are these: hand in hand, one course at a time, or the furthest behind."""
    plan = read_plan(home).get(track) or {}
    groups = plan.get("groups") or []
    if {"db", "de"} <= set(codes) and any({"db", "de"} <= set(g) for g in groups):
        return "Database and Data Engineering run hand in hand so design and pipelines support each other"
    if groups and all(len(g) == 1 for g in groups):
        order = [g[0] for g in groups]
        if len(codes) > 1:
            return f"one course at a time: {NAMES.get(codes[0], codes[0])} ends today, {NAMES.get(codes[-1], codes[-1])} starts"
        after = order[order.index(codes[0]) + 1:] if codes[0] in order else []
        then = f", then {NAMES.get(after[0], after[0])}" if after else ""
        return f"one course at a time: {NAMES.get(codes[0], codes[0])} until its last lesson{then}"
    return "these courses are the furthest behind their share, so every course reaches the date"


def _prep_brief(home, today, rows, st, track):
    week = len({r["lesson"] for r in rows if r.get("track") == track and 0 < (today - _day(r)).days <= 7})
    return [f"📚 Electives: {today:%A} is mock prep, no new lessons. 07:00 to 12:00: a digest of this week's {week} lessons, your misses first, "
            f"then rounds from this week's lessons only (/prep any time). {st['remaining']} lessons left. From 13:00 the bot is quiet: offline half-day."]


def _rest_brief(st):
    left = f"{st['remaining']} lessons left, {st['days_left']} lesson day(s) to {st['finish']}." if st["remaining"] else ""
    if st["exam"]:
        return [f"📚 Electives: exam day ({names(st['exam'])}), no new lessons. {left}".rstrip()]
    return [f"📚 Electives: no new lessons today, {_exams(st['eve'])} tomorrow: light recall only. {left}".rstrip()]


def _exams(topics):
    return f"the {names(topics)} exam{'s are' if len(topics) > 1 else ' is'}"


def _day(row):
    try:
        return dt.date.fromisoformat(str(row.get("date")))
    except ValueError:
        return dt.date.min


def brief_lines(home, today, rows, track=TRACK):
    """Plain lines for the 06:00 plan: the restart's day 1, pace, today's lessons with the reason, and what is left."""
    return restart.day_one_line(home, today) + _brief(home, today, rows, track)


def _brief(home, today, rows, track):
    st = status(home, today, rows, track)
    if not st:
        return []
    if not st["finish"]:
        return [f"📚 Electives: {st['remaining']} lessons left, one a day (no finish date in life/study-plan.md)."]
    if st["prep"]:
        return _prep_brief(home, today, rows, st, track)
    if st["exam"] or st["eve"]:
        return _rest_brief(st)
    if st["remaining"] == 0 and not st["served_today"]:
        return ["📚 Electives: all lessons are served: today is revision, mistakes first."]
    lines = []
    if st["overdue"]:
        lines.append(f"📚 Electives: finish date {st['finish']} has passed with {st['remaining']} lessons left. Re-plan or catch up today.")
    else:
        lines.append(f"📚 Electives: {st['remaining']} lessons left, {st['days_left']} lesson day(s) to {st['finish']} → {st['quota']} a day. "
                     f"{st['served']}/{st['total']} done.")
    end = projected_end(home, today, rows, track)
    if end and end > st["finish"]:
        lines.append(f"At {st['cap']} a day the last lesson moves to {end}: missed days move the end, they are not caught up.")
    nxt = preview(home, today, rows, track)
    if nxt:
        names = "; ".join(f"{NAMES.get(c, c)}: {t}" for c, t in nxt)
        codes = list(dict.fromkeys(c for c, _ in nxt))
        lines.append(f"Today: {names}. Why: {_why(home, track, codes)}; "
                     f"every lesson is followed by {round_size(home, today)} questions and comes back after 1, 3, 7 and 21 days.")
    elif st["remaining"] == 0:
        lines.append("All elective lessons are served: today is revision, mistakes first.")
    return lines


def coverage(home, rows, code, before, track=TRACK):
    """What a mock of one course may test on `before`: lessons of that course served on an earlier day.
    {covered, total, numbers, tags ({"db-03", ...}, the `L:` tags of the mock pool), label ("lessons 1-7 of 14")}."""
    stems = [f.stem for f in files(home, track) if code_of(f.stem) == code]
    served = {r["lesson"] for r in rows if r.get("track") == track and _day(r) < before}
    nums = sorted(int(s.split("-")[2]) for s in stems if s in served and s.split("-")[2].isdigit())
    return {"covered": len(nums), "total": len(stems), "numbers": nums, "tags": {f"{code}-{n:02d}" for n in nums},
            "label": _range_label(nums, len(stems))}


def _range_label(nums, total):
    if not nums:
        return f"no lessons of {total}"
    parts, start = [], nums[0]
    for a, b in zip(nums, nums[1:] + [None]):
        if b != a + 1:
            parts.append(f"{start}-{a}" if a != start else str(a))
            start = b
    return f"lesson{'s' if len(nums) > 1 else ''} {', '.join(parts)} of {total}"


def evening_lines(home, today, rows, track=TRACK):
    """Plain lines for the 22:00 summary: the restart's day 1, today's lessons against quota, tomorrow's quota."""
    st = status(home, today, rows, track)
    if not st or not st["finish"]:
        return restart.day_one_line(home, today)
    tomorrow = today + dt.timedelta(days=1)
    gap = max(0, st["quota"] - st["served_today"])
    after = status(home, tomorrow, rows, track)
    t = f"; tomorrow's quota {after['quota']}" if after and after["quota"] else ""
    t = "; tomorrow is mock prep, no new lessons" if after and after["prep"] else t
    t = "; tomorrow is an exam day, no new lessons" if after and after["exam"] else t
    t = f"; tomorrow: no new lessons, {_exams(after['eve'])} the day after" if after and after["eve"] else t
    behind = f" {gap} lesson(s) short of today's quota, they move to tomorrow." if gap and st["remaining"] else ""
    return restart.day_one_line(home, today) + [f"📚 Electives: {st['served_today']}/{st['quota']} lessons today, {st['remaining']} left, "
            f"{st['days_left']} lesson day(s) to {st['finish']}{t}.{behind}"]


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
    return ["📍 What today builds toward: " + "; ".join(f"{text} {_when((day - today).days)}" for day, text in rows) + "."]


def _when(days):
    return "today" if days == 0 else "tomorrow" if days == 1 else f"in {days} day(s)"


def mock_percents(home, topic):
    """Percent of each counting mock of a topic, oldest first (the rule lives in mockcount, shared with the forecast)."""
    return [round(mockcount.percent(r), 1) for r in mockcount.counted(home, topic)]


def readiness(home, topic):
    """(streak at 96 % or more, last three) of a topic's full mocks; ready for 1.0 means a streak of three."""
    pcts = mock_percents(home, topic)
    streak = 0
    for p in reversed(pcts):
        if p < 96:
            break
        streak += 1
    return streak, pcts[-3:]


def mock_lines(home, today, exams, available=None, *, mixed=None, cover=None):
    """Sunday only: a mock for every elective, a mini mock for every other written exam still ahead. `exams` = focus.read_exams rows.
    `cover` (fullexam.sunday_plan) limits a course still being taught to a partial mock of the lessons served so far."""
    if today.weekday() != 6:
        return []
    lines = ["📝 Sunday mocks (Cockpit, Mock exam tab, closed book, timed):"]
    done = [t for t in COURSES.values() if t in taken(home, today)]
    for topic in (t for t in COURSES.values() if t not in done):
        state = (cover or {}).get(topic) or {"state": "complete"}
        if state["state"] != "complete":
            lines.append(_partial_line(home, topic, state))
            continue
        streak, last = readiness(home, topic)
        seen = f" last: {', '.join(str(p) + '%' for p in last)}" if last else " no mock yet"
        if mixed is None or topic in mixed:
            lines.append(f"- {topic}: mixed mock in Cockpit. Practice target: three at 96% or above, {streak}/3,{seen}"
                         f"{mockcount.skipped_note(home, topic)}.")
        else:
            lines.append(f"- {topic}: full mock unavailable. Add the missing written rubric or question coverage.")
    if done:
        lines.append(f"- {names(done)}: exam taken, no more mocks.")
    for row in exams:
        if row["kind"] == "exam" and row["topic"] not in COURSES.values() and (available is None or row["topic"] in available):
            lines.append(f"- {row['topic']}: mini mock, 5 questions, 15 minutes (choose {row['topic']}:mini).")
    return lines if len(lines) > 1 else []


def course_name(topic):
    code = next((c for c, t in COURSES.items() if t == topic), None)
    return NAMES.get(code, topic)


def _partial_line(home, topic, state):
    name = course_name(topic)
    if state["state"] == "not started":
        return f"- {name}: not started, not tested yet."
    if state["state"] == "unavailable":
        return f"- {name}: {state['label']} taught, only {state['questions']} tagged question(s): practise in the rounds, no mock yet."
    return (f"- {name}: partial mock, {state['label']} ({state['questions']} multiple-choice questions from those lessons only, "
            f"about {3 * state['questions']} minutes; choose {topic} in Cockpit){mockcount.partial_note(home, topic)}.")
