"""Written answers marked by your own rubric, no model: each task lists the concepts a full answer must contain.

Rubric lines (in your own words): `topic | points | task | concept: keyword, keyword; concept: keyword`
A concept counts when the concept name or one of its keywords appears in your answer. This is a keyword check:
compare with the master solution for wording and depth.
"""
import re
from pathlib import Path


def parse(text):
    tasks = []
    for raw in text.splitlines():
        parts = [p.strip() for p in raw.split("|")]
        if raw.lstrip().startswith("#") or len(parts) < 4 or not parts[1].replace(".", "").isdigit():
            continue
        concepts = []
        for c in "|".join(parts[3:]).split(";"):
            label, _, keys = c.partition(":")
            if label.strip():
                concepts.append({"label": label.strip(), "keys": [label.strip().lower()] + [k.strip().lower() for k in keys.split(",") if k.strip()]})
        if concepts:
            tasks.append({"topic": parts[0].lower(), "points": float(parts[1]), "task": parts[2], "concepts": concepts})
    return tasks


def mark(task, answer):
    low = answer.lower()
    hit = [c["label"] for c in task["concepts"] if any(k in low for k in c["keys"])]
    missing = [c["label"] for c in task["concepts"] if c["label"] not in hit]
    return round(task["points"] * len(hit) / len(task["concepts"]) * 2) / 2, hit, missing


def sheet(path):
    tasks = parse(Path(path).read_text(encoding="utf-8-sig"))
    total = sum(t["points"] for t in tasks)
    body = [f"# Written tasks\nMaximum: {total:g} points. Write in full sentences, answer file `1: <text>`, `2: ...`. Mark: lifeos forge write <rubric> <answers file>\n"]
    body += [f"{i}. ({t['points']:g} points) {t['task']}" for i, t in enumerate(tasks, 1)]
    return "\n".join(body)


def _answers(text):
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^\s*(\d+)\s*[:.)]\s?(.*)$", line)
        if m and int(m.group(1)) == len(out) + 1:
            cur = int(m.group(1))
            out[cur] = m.group(2) + " "
        elif cur:
            out[cur] += line + " "
    return out


def mark_file(rubric, answers):
    """(lines, earned, total, [(topic, missing concept)])"""
    tasks = parse(Path(rubric).read_text(encoding="utf-8-sig"))
    given = _answers(Path(answers).read_text(encoding="utf-8-sig"))
    lines, earned, gaps = [], 0.0, []
    for i, t in enumerate(tasks, 1):
        got, hit, missing = mark(t, given.get(i, ""))
        earned += got
        gaps += [(t["topic"], m) for m in missing]
        lines.append(f"{i}. {got:g}/{t['points']:g}" + (f" · missing: {', '.join(missing)}" if missing else " · all concepts present"))
    return lines, earned, sum(t["points"] for t in tasks), gaps
