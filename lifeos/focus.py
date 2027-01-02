"""Focus: which course the next question should come from, decided by exam dates, weak spots and time since last practice.

Reads `life/exams.md` in your home (one line per exam, case study or project: `- 2027-03-02 | topic | exam | weight`;
append `| booked` or `| scheduled-on-demand` to an explicitly dated `written-exam` to enable exam-eve;
a month alone, `2027-05`, counts as the 15th and is marked approximate; weight 1 to 3 is optional) and your answers in
`logs/hourly.jsonl`. Per topic: urgency from the nearest date, weakness from the last 30 answers (with a prior, so two answers
prove little), and staleness from the days since the last answer. Topics without a date stay in the list at a low baseline.
Nothing here calls a model or the network; the numbers are shown so you can disagree with them."""
import datetime as dt
import json
import random
import re
from pathlib import Path

from . import eventlog

WINDOW = 30
STALE_CAP = 14
BASELINE = 0.05
_LINE = re.compile(r"^\s*-\s*(\d{4})-(\d{2})(?:-(\d{2}))?\s*\|\s*([^|]+?)\s*(?:\|\s*([^|]*?)\s*)?(?:\|\s*(\d)\s*)?$")


_STATUSES = {"target", "window", "planned", "confirmed", "booked", "scheduled-on-demand"}
_SITTING = {"confirmed", "booked", "scheduled-on-demand"}
_WRITTEN = {"written", "written-exam"}


def _exam_rows(home, today):
    """Read each valid upcoming assessment and keep status separate from date precision."""
    path = Path(home) / "life" / "exams.md"
    if not path.is_file():
        return []
    rows = []
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        return []
    for raw in lines:
        source, sep, suffix = raw.rpartition("|")
        suffix = suffix.strip().lower()
        status = suffix if sep and suffix in _STATUSES else "unverified"
        m = _LINE.match(source if status != "unverified" else raw)
        if not m:
            continue
        year, month, day, topic, kind, weight = m.groups()
        try:
            date = dt.date(int(year), int(month), int(day or 15))
        except ValueError:
            continue
        if date < today:
            continue
        rows.append({"topic": topic.strip().lower(), "date": date, "approx": day is None,
                     "kind": (kind or "exam").lower(), "status": status,
                     "weight": min(3, max(1, int(weight or 1)))})
    return sorted(rows, key=lambda r: (r["date"], r["topic"]))


def confirmed_sittings(home, today):
    """All dated written sittings, independent of practice coverage or ranking."""
    out, seen = [], set()
    for row in _exam_rows(home, today):
        if row["approx"] or row["kind"] not in _WRITTEN or row["status"] not in _SITTING:
            continue
        key = (row["date"], row["topic"], row["kind"])
        if key in seen:
            continue
        seen.add(key)
        out.append({"date": row["date"].isoformat(), "topic": row["topic"], "kind": row["kind"],
                    "status": row["status"], "approx": False})
    return out


def read_exams(home, today):
    """Upcoming assessments, nearest per topic, for ordinary weighted planning."""
    best = {}
    for row in _exam_rows(home, today):
        old = best.get(row["topic"])
        if old is None or (row["date"] == old["date"] and row["status"] in _SITTING and old["status"] not in _SITTING):
            best[row["topic"]] = {**row, "weight": max(row["weight"], old["weight"]) if old else row["weight"]}
    return sorted(best.values(), key=lambda r: (r["date"], r["topic"]))


def _answers(home, *, display=False):
    by_topic = {}
    for raw in (eventlog.display_lines if display else eventlog.lines)(home):
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if e.get("t") == "answered" and e.get("topic") and e.get("at"):
            by_topic.setdefault(str(e["topic"]).lower(), []).append((str(e["at"])[:10], bool(e.get("ok"))))
    return by_topic


def _accuracy(rows):
    last = sorted(rows, key=lambda r: r[0])[-WINDOW:]  # stable: same-day answers keep their order
    right = sum(ok for _, ok in last)
    return (right + 1) / (len(last) + 2), len(last), right


def _since(rows, today):
    if not rows:
        return None
    try:
        return max(0, (today - dt.date.fromisoformat(max(rows)[0])).days)
    except ValueError:
        return None


def ranked(home, today, extra_topics=()):
    """Topics, most in need first: each a dict with topic, score, days_left, accuracy, answers, stale_days, date, kind."""
    exams = {r["topic"]: r for r in read_exams(home, today)}
    answers = _answers(home)
    out = []
    for topic in list(exams) + [t.lower() for t in extra_topics if t.lower() not in exams]:
        acc, n, right = _accuracy(answers.get(topic, []))
        stale = _since(answers.get(topic, []), today)
        need = 0.2 + 0.5 * (1 - acc) + 0.3 * (min(stale if stale is not None else STALE_CAP, STALE_CAP) / STALE_CAP)
        exam = exams.get(topic)
        if exam:
            days = (exam["date"] - today).days
            score = exam["weight"] * (30 / (30 + days)) * need
        else:
            days, score = None, BASELINE * need
        out.append({"topic": topic, "score": round(score, 4), "days_left": days, "accuracy": acc, "answers": n, "right": right, "stale_days": stale,
                    "date": exam["date"].isoformat() if exam else None, "kind": exam["kind"] if exam else None,
                    "approx": bool(exam and exam["approx"]), "status": exam["status"] if exam else None})
    return sorted(out, key=lambda r: (-r["score"], r["topic"]))


SPRINT_DAYS = 3


def sprint(home, today, only=None):
    """The nearest explicit written sitting within 3 days, restricted to available topics when supplied."""
    for r in _exam_rows(home, today):
        days = (r["date"] - today).days
        if days > SPRINT_DAYS:
            break
        if (not r["approx"] and r["kind"] in _WRITTEN and r["status"] in _SITTING
                and (only is None or r["topic"] in only)):
            return {"topic": r["topic"], "days_left": days, "date": r["date"].isoformat()}
    return None


def pick_topic(home, today, extra_topics=(), seed=None, only=None):
    """One topic chosen at random in proportion to its score; None when there is no exams.md. `only` limits it to topics that have questions."""
    if not (Path(home) / "life" / "exams.md").is_file():
        return None
    eve = sprint(home, today, only)
    if eve:
        return eve["topic"]  # in the last 3 days every round is about the exam that is coming
    rows = [r for r in ranked(home, today, extra_topics) if only is None or r["topic"] in only]
    if not rows:
        return None
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    return rng.choices([r["topic"] for r in rows], weights=[max(r["score"], 1e-6) for r in rows])[0]


def text(home, today, extra_topics=()):
    if not (Path(home) / "life" / "exams.md").is_file():
        return "No exams.md in life/: add one line per exam, e.g. `- 2027-03-02 | topic | exam`, and focus will rank your topics."
    lines = ["Focus now (most in need first):"]
    for n, r in enumerate(ranked(home, today, extra_topics), 1):
        when = "no date" if r["days_left"] is None else f"{r['kind']} in {r['days_left']} days ({r['date']}{', about' if r['approx'] else ''}, {r['status']})"
        did = "not practised yet" if r["stale_days"] is None else f"last practised {r['stale_days']} days ago"
        acc = "no answers yet" if not r["answers"] else f"{r['right']} of {r['answers']} right"
        lines.append(f"{n}. {r['topic']}  score {r['score']:.2f} · {when} · {acc} · {did}")
    return "\n".join(lines)


def accuracy_by_topic(home):
    """{topic: (accuracy 0..1, answers)} over the last answers of each topic."""
    return {t: (lambda r: (r[0], r[1]))(_accuracy(rows)) for t, rows in _answers(home).items()}


def display_answer_counts(home):
    """Return actual answers and correct counts for the recent practice window."""
    return {topic: _accuracy(rows)[1:] for topic, rows in _answers(home, display=True).items()}
