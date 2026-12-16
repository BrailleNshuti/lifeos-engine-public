"""What the papers of the last seven days already asked, and what the mocks got wrong.

- `used(home, day)`: multiple-choice questions, written tasks and practice-paper files of every sheet built in the seven days up
  to `day` (reviews/exam-*-<date>.key.json), so a new sheet takes fresh questions and no paper repeats one within a week.
  Practice-paper files sat since the restart are listed separately: each file is sat once before the pool mixes are used.
- `log_misses` / `misses`: every multiple-choice miss of a marked mock goes to logs/mockmisses.jsonl (date, course, lesson and
  question text). Rounds ask these first and the weakest-topics paper weighs their lessons with the round misses.
- `fix_list`: the short fix list after a mock: what was missed, the right answer and the lesson to reread.
No model, no network."""
import datetime as dt
import json
import re
from pathlib import Path

from . import restart

WINDOW = 7
_NAME = re.compile(r"^exam-.+-(\d{4}-\d{2}-\d{2})(?:-s\d+)?\.key$")


def norm(text):
    return " ".join(re.findall(r"[\w']+", str(text).casefold()))


def _sheets(home):
    for f in sorted((Path(home) / "reviews").glob("exam-*.key.json")):
        m = _NAME.match(f.stem)
        if not m:
            continue
        try:
            day = dt.date.fromisoformat(m.group(1))
            yield day, json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue


def used(home, day):
    """{"mc": question texts, "written": task texts, "recent": paper files in the window, "papers": paper files since the restart}."""
    since = restart.cutoff(home) or dt.date.min
    out = {"mc": set(), "written": set(), "recent": set(), "papers": set()}
    for d, key in _sheets(home):
        if key.get("source") and since <= d <= day:
            out["papers"].add(key["source"])
        if not 0 <= (day - d).days < WINDOW:
            continue
        out["mc"] |= {norm(q.get("question", "")) for q in key.get("mc", [])}
        out["written"] |= {norm(t.get("task", "")) for t in key.get("written", [])}
        if key.get("source"):
            out["recent"].add(key["source"])
    return out


def _path(home):
    return Path(home) / "logs" / "mockmisses.jsonl"


def log_misses(home, key, wrong, today):
    """Append one row per missed multiple-choice question of a marked sheet (append-only)."""
    rows = []
    for i in wrong:
        k = key["mc"][i - 1]
        course, _, lesson = str(k.get("skill", "")).partition(":")
        rows.append({"date": today.isoformat(), "topic": course, "lesson": lesson if re.fullmatch(r"[a-z]+-\d{2}", lesson) else None,
                     "question": k["question"][:300]})
    if rows:
        _path(home).parent.mkdir(parents=True, exist_ok=True)
        with _path(home).open("a", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    return len(rows)


def misses(home):
    """Mock misses that count (not older than a restart of their scope), oldest first."""
    hit, out = restart.read(home), []
    p = _path(home)
    for raw in p.read_text(encoding="utf-8").splitlines() if p.is_file() else []:
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("question") and restart.keep_mock(hit, row):
            out.append(row)
    return out


def by_lesson(home):
    """{"db-03": mock misses} for the weakest-topics paper."""
    out = {}
    for row in misses(home):
        if row.get("lesson"):
            out[row["lesson"]] = out.get(row["lesson"], 0) + 1
    return out


def _lesson_ref(lesson):
    m = re.fullmatch(r"([a-z]+)-(\d{2})", str(lesson or ""))
    return f"/lesson {m.group(1)} {int(m.group(2))}" if m else "the lesson"


def fix_list(key, given_letter):
    """Short lines, one per missed multiple-choice question: the right answer and the lesson to reread."""
    out = []
    for i, k in enumerate(key["mc"], 1):
        if given_letter(i) == k["answer"]:
            continue
        lesson = str(k.get("skill", "")).partition(":")[2]
        q = k["question"].replace("\n", " ")
        out.append(f"Fix {i}: {q[:80] + ('…' if len(q) > 80 else '')} → {k['options'][k['answer']]} (reread {_lesson_ref(lesson)}).")
    return out
