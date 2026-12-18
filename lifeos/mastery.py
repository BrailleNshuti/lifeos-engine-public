"""Has every corner passed my eyes? Items of the elective lessons already taught, what was seen, answered right and mastered.

An item is a lesson quiz question or a mock-pool line tagged with a served lesson (daily.questions). Mastered means answered
right on two different days with the last answer right. Strict rounds (`- round | date | 10 | electives` in
life/study-plan.md) draw only these items: every other slot a review (a miss, an item not mastered, or one due 1, 3, 7 or
21 days after its lesson), the slots between them new items, newest lesson first. Answers before a restart do not count
(eventlog). No model, no network."""
import json

from . import daily, eventlog, lessonplan, paperweek, poolbank

SHOW = 3


def items(home, today):
    """Taught elective items of the courses whose exam is not behind `today`, oldest lesson first."""
    done = lessonplan.taken(home, today)
    return [q for q in daily.questions(home) if q["topic"] in lessonplan.COURSES.values() and q["topic"] not in done]


def _status(events):
    """{qid: {"days": answer days, "right_days": days answered right, "last": last result or None, "n": answers}}."""
    out = {}
    for e in events:
        if e.get("t") not in ("asked", "answered") or not e.get("qid"):
            continue
        s = out.setdefault(e["qid"], {"days": set(), "right_days": set(), "last": None, "n": 0})
        if e["t"] == "answered" and not e.get("skipped"):
            day = str(e.get("at", ""))[:10]
            s["days"].add(day)
            s["n"] += 1
            s["last"] = bool(e.get("ok"))
            if e.get("ok"):
                s["right_days"].add(day)
    return out


def mastered(s):
    return bool(s) and len(s["right_days"]) >= 2 and s["last"] is True


def _due(q, s, today):
    steps = len(s["days"]) if s else 0
    if steps >= len(daily.INTERVALS) or (s and today.isoformat() in s["days"]):
        return False
    return (today - q["date"]).days >= daily.INTERVALS[steps]


def _plain(q):
    return {k: v for k, v in q.items() if k != "date"}


def due_only(pool, events, today):
    states = _status(events)
    day = today.isoformat()
    return [q for q in pool if _due(q, s := states.get(q["qid"]), today)
            or (s and s["last"] is False and s["days"] and max(s["days"]) < day)]


def pick(home, events, today, seen, pool=None):
    """The next strict-round item, or None when every taught item was asked in this round. `seen` = qids of this round."""
    pool = items(home, today) if pool is None else pool
    st, left = _status(events), [q for q in pool if q["qid"] not in set(seen)]
    if not left:
        return None
    review = [q for q in left if (q["qid"] in st and not mastered(st[q["qid"]])) or (q["qid"] in st and _due(q, st[q["qid"]], today))]
    review.sort(key=lambda q: (st[q["qid"]]["last"] is not False, not _due(q, st[q["qid"]], today), q["date"], q["qid"]))
    new = [] if lessonplan.eve(home, today) else [q for q in left if q["qid"] not in st]  # the day before an exam: nothing new
    new.sort(key=lambda q: q["qid"])  # stable sorts: newest day, then latest lesson of that day, lesson quiz before pool lines
    new.sort(key=lambda q: q["qid"][0] != "l")
    new.sort(key=lambda q: (q["date"], q["qid"].split(":")[1]), reverse=True)
    order = review + new if len(seen) % 2 == 0 else new + review
    order = _mock_missed(home, left, st) + order  # a question missed in a mock comes back first, until answered right
    if order:
        return _plain(order[0])
    if lessonplan.eve(home, today):
        return None
    return _plain(min(left, key=lambda q: (st.get(q["qid"], {}).get("n", 0), q["date"], q["qid"])))


def _mock_missed(home, left, st):
    missed = {}
    for m in paperweek.misses(home):
        missed[paperweek.norm(m["question"])] = max(missed.get(paperweek.norm(m["question"]), ""), m["date"])
    out = []
    for q in left:
        day, s = missed.get(paperweek.norm(q["question"])), st.get(q["qid"])
        if day and not (s and s["last"] is True and max(s["right_days"], default="") >= day):
            out.append(q)
    return out


def _all_items(home, topic):
    code = next(c for c, t in lessonplan.COURSES.items() if t == topic)
    n = sum(len(daily.parse(f.read_text(encoding="utf-8"))["quiz"]) for f in lessonplan.files(home, lessonplan.TRACK)
            if lessonplan.code_of(f.stem) == code)
    return n + len(poolbank.read(home, topic))


def _events(home):
    out = []
    for raw in eventlog.lines(home):
        try:
            out.append(json.loads(raw))
        except ValueError:
            continue
    return out


def course_stats(home, today):
    """{topic: {taught, seen, right, mastered, all, weak, unseen}} for each course with taught items."""
    st, out = _status(_events(home)), {}
    for q in items(home, today):
        c = out.setdefault(q["topic"], {"taught": 0, "seen": 0, "right": 0, "mastered": 0, "weak": [], "unseen": []})
        s = st.get(q["qid"])
        c["taught"] += 1
        c["seen"] += bool(s and s["n"])
        c["right"] += bool(s and s["right_days"])
        c["mastered"] += mastered(s)
        if s and s["n"] and not mastered(s):
            c["weak"].append((len(s["right_days"]) / s["n"], -s["n"], q["question"]))
        elif not (s and s["n"]):
            c["unseen"].append(q["question"])
    for topic, c in out.items():
        c["all"] = _all_items(home, topic)
        c["weak"] = [w[2] for w in sorted(c["weak"])]
    return out


def evening_lines(home, today):
    """22:00: one line per course, short."""
    return [f"🧠 {lessonplan.course_name(t)}: {c['mastered']}/{c['taught']} mastered, {c['right']} answered right, "
            f"{c['taught'] - c['seen']} not yet seen; {c['all'] - c['mastered']} of all {c['all']} course items still to master."
            for t, c in course_stats(home, today).items()]


def _short(text, n=70):
    return text if len(text) <= n else text[: n - 1] + "…"


def coverage_text(home, today):
    """/coverage without a topic: per course, what passed your eyes, the weakest items and some not yet seen."""
    stats = course_stats(home, today)
    if not stats:
        return "Nothing taught yet since the restart: coverage starts with the first lesson."
    lines = ["👀 What has passed your eyes (taught lessons only):"]
    for topic, c in stats.items():
        lines.append(f"{lessonplan.course_name(topic)}: {c['seen']}/{c['taught']} seen, {c['right']} right, {c['mastered']} mastered "
                     f"(right on 2 days); whole course {c['all']} items.")
        if c["weak"]:
            lines.append("  Weakest: " + "; ".join(_short(q) for q in c["weak"][:SHOW]))
        if c["unseen"]:
            lines.append(f"  Not yet seen ({len(c['unseen'])}): " + "; ".join(_short(q) for q in c["unseen"][:SHOW]))
    return "\n".join(lines)

