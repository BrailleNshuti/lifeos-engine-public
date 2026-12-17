"""lifeos daily: one page per track (class, career, german) per day, taken from lesson files and written as one PDF.

Lessons live in `learning/lessons/<track>/NNN-slug.md` (own words, one page, a `## Quiz` of `- Q: ... | A: ...`).
The lowest-numbered lesson not yet used comes first; when all were used the oldest repeats. Each day is logged in
`logs/daily.csv` (it only grows) and asking again the same day returns the same pages."""
import csv
import datetime as dt
from pathlib import Path

from . import choices, lessonplan, minipdf, poolbank, restart

TRACKS = ("class", "career", "german", "elective")
COLUMNS = ["date", "track", "lesson"]
INTERVALS = (1, 3, 7, 21)  # days after a lesson was served when its quiz comes back


def _log(home):
    return Path(home) / "logs" / "daily.csv"


def load(home):
    path = _log(home)
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = [row for row in csv.DictReader(handle) if row.get("track") in TRACKS and row.get("lesson")]
    hit = restart.read(home)  # rows before a restart stay in the file but are not served any more
    return [row for row in rows if restart.keep_row(hit, row)]


def parse(text):
    head, _, quiz = text.partition("\n## Quiz")
    lines = head.strip().splitlines()
    title = lines[0].lstrip("# ").strip() if lines else ""
    pairs = []
    for line in quiz.splitlines():
        if line.startswith("- Q:") and "| A:" in line:
            question, _, answer = line[4:].partition("| A:")
            answer, _, wrong = answer.partition("| W:")
            pairs.append((question.strip(), answer.strip(), choices.split_wrong(wrong)))
    return {"title": title, "body": "\n".join(lines[1:]).strip(), "quiz": pairs}


def pick(home, track, seen):
    if track == lessonplan.TRACK:
        return lessonplan.pick(home, track, seen)
    files = sorted((Path(home) / "learning" / "lessons" / track).glob("[0-9][0-9][0-9]-*.md"))
    if not files:
        return None
    for path in files:
        if path.stem not in seen:
            return path
    used = [name for name in seen if any(f.stem == name for f in files)]
    return next((f for f in files if f.stem == used[0]), files[0])


def _page(track, path):
    lesson = parse(path.read_text(encoding="utf-8"))
    lines = [f"[{track}] {lesson['title']}", "", *lesson["body"].splitlines(), "", "Tomorrow's test (answer from memory first):"]
    return lines + [f"  {n}. {q}" for n, (q, _, _w) in enumerate(lesson["quiz"], 1)]


def make(home, today):
    rows = load(home)
    todays = [r for r in rows if r["date"] == today.isoformat()]
    if not todays:
        for track in TRACKS:
            if track == lessonplan.TRACK and not lessonplan.allowed(home, today, rows, track):
                continue
            seen = [r["lesson"] for r in rows if r["track"] == track]
            path = pick(home, track, seen)
            if path:
                todays.append({"date": today.isoformat(), "track": track, "lesson": path.stem})
        _append(home, todays)
    lines = []
    for row in todays:
        lines += _page(row["track"], Path(home) / "learning" / "lessons" / row["track"] / f"{row['lesson']}.md") + ["", ""]
    if not todays:
        lines = ["No lessons found yet. Add files under learning/lessons/<class|career|german>/NNN-slug.md."]
    out = Path(home) / "outputs" / "daily" / f"{today.isoformat()}.pdf"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(minipdf.build(f"Daily pack {today.isoformat()}", lines))
    return {"pdf": out, "rows": todays}


def _append(home, new):
    if not new:
        return
    path = _log(home)
    fresh = not path.is_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        if fresh:
            writer.writeheader()
        writer.writerows(new)


def log_served(home, rows):
    """Record lessons as served (rows of date, track, lesson); the log only grows."""
    _append(home, rows)


def questions(home, rows=None):
    """Quiz items of every lesson already served, as bot questions (qid `l:<track>-<lesson>:<n>`), with the day served,
    then the mock-pool lines tagged with a served elective lesson (qid `p:<track>-<lesson>:<hash>`, poolbank)."""
    out, seen = [], set()
    rows = load(home) if rows is None else rows
    for row in rows:
        key = f"{row['track']}-{row['lesson']}"
        path = Path(home) / "learning" / "lessons" / row["track"] / f"{row['lesson']}.md"
        if key in seen or not path.is_file():
            continue
        seen.add(key)
        lesson = parse(path.read_text(encoding="utf-8"))
        for n, (question, answer, wrong) in enumerate(lesson["quiz"], 1):
            answers = [a.strip().lower() for a in answer.split(";") if a.strip()]
            out.append({"qid": f"l:{key}:{n}", "topic": lessonplan.topic_of(row["track"], row["lesson"]), "question": question[:200], "answers": answers, "shown": [a.strip() for a in answer.split(";") if a.strip()], "wrong": wrong,
                        "why": f"From the lesson: {lesson['title']}", "date": dt.date.fromisoformat(row["date"])})
    return out + _pool_questions(home, rows)


def _pool_questions(home, rows):
    served = {}  # "db-03" -> (lesson key, first day served)
    for row in rows:
        parts = row["lesson"].split("-")
        if row["track"] == lessonplan.TRACK and len(parts) > 2:
            served.setdefault(f"{parts[1]}-{parts[2]}", (f"{row['track']}-{row['lesson']}", dt.date.fromisoformat(row["date"])))
    out = []
    for topic in lessonplan.COURSES.values() if served else ():
        for item in poolbank.read(home, topic):
            if item["tag"] in served:
                key, day = served[item["tag"]]
                out.append({"qid": poolbank.qid(key, item["question"]), "topic": topic, "question": item["question"],
                            "answers": [item["answer"].lower()], "shown": [item["answer"]], "wrong": item["wrong"],
                            "why": f"Mock pool, lesson {item['tag']}.", "date": day})
    return out
