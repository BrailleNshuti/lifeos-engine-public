"""Where does the next hour earn the most exam points? From the newest full mock of each dated topic: the part with the largest
shortfall (points missing), weighted by how close the exam is, plus the concepts you missed most often on that topic.

Counts only: part names, points, concept tags. A topic without a full mock with part scores is not ranked. Read only."""
import datetime as dt
import json
from pathlib import Path

from . import focus, restart


def _rows(home, name):
    """Rows of a log; rows of a restarted scope older than the restart are skipped (they stay in the file)."""
    path, hit = Path(home) / "logs" / name, restart.read(home)
    out = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and restart.keep_mock(hit, row):
                out.append(row)
    return out


def _concepts(home, topic, limit=2):
    topic = str(topic).lower()
    counts = {}
    for r in _rows(home, "misses.jsonl"):
        rule = str(r.get("rule", ""))
        if str(r.get("topic", "")).lower() == topic and rule.startswith("missing:"):
            counts[rule[8:]] = counts.get(rule[8:], 0) + 1
    return [c for c, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]]


def best_hour(home, today):
    """{topic, part, gain, days_left, concepts} for the best next hour, or None."""
    latest = {}
    for r in _rows(home, "mocks.jsonl"):
        if r.get("full") and r.get("parts"):
            latest[str(r["topic"]).lower()] = r
    best = None
    for exam in focus.read_exams(home, today):
        mock = latest.get(str(exam["topic"]).lower())
        if not mock:
            continue
        part, (got, top) = max(mock["parts"].items(), key=lambda kv: kv[1][1] - kv[1][0])
        gain = top - got
        days = max((exam["date"] - today).days, 0)
        try:
            age = max((today - dt.date.fromisoformat(str(mock.get("date"))[:10])).days, 0)
        except ValueError:
            age = 0
        score = gain * exam.get("weight", 1) * 30 / (30 + days) * 0.5 ** (age / 30)  # nearer exam, higher weight, fresher mock count more
        if gain > 0 and (best is None or score > best[0]):
            best = (score, {"topic": exam["topic"], "part": part, "part_code": str(part).strip()[:1].upper(), "gain": round(gain), "days_left": days, "concepts": _concepts(home, exam["topic"])})
    return best[1] if best else None
