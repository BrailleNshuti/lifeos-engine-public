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


NEGATIONS = ("not", "no", "never", "without", "isn't", "isnt", "doesn't", "doesnt", "don't", "dont", "cannot", "nor")


ADMISSIONS = ("do not know", "don't know", "dont know", "no idea", "not sure", "just a guess")


def _has(low, key):
    """The keyword as a whole word (a plural s is fine) and not negated in the three words before it."""
    for m in re.finditer(r"(?<![\w'])" + re.escape(key) + r"(?:s|es|ed|d|ing)?(?![\w'])", low):
        before = re.findall(r"[\w']+", low[:m.start()])[-3:]
        if not any(w in NEGATIONS for w in before):
            return True
    return False


def mark(task, answer):
    """Whole-word, non-negated keywords; a short answer or a list of keywords is capped, so keyword dumping does not pay."""
    low = str(answer).lower()
    hit = [c["label"] for c in task["concepts"] if any(_has(low, k) for k in c["keys"])]
    missing = [c["label"] for c in task["concepts"] if c["label"] not in hit]
    words = re.findall(r"[\w']+", low)
    keys = {w for c in task["concepts"] for k in c["keys"] for w in re.findall(r"[\w']+", k.lower())}
    share = sum(1 for w in words if w in keys) / len(words) if words else 1
    cap = min(1.0, len(words) / (2 * len(task["concepts"])))
    if share > 0.85:
        cap = min(cap, 0.3)
    if any(p in low for p in ADMISSIONS):
        cap = min(cap, 0.5)  # an admission such as "I do not know the rest" earns at most half
    frac = min(len(hit) / len(task["concepts"]), cap)
    return round(task["points"] * frac * 2) / 2, hit, missing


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
