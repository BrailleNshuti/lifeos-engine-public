"""Mock-pool lines as practice questions: `learning/mocks/<topic>-pool.md` lines `- Q: ... | A: right | W: a; b; c | L: db-03`.

Only lines with a lesson tag (`L:`) and three distinct wrong options are used, so every question is traceable to a lesson
and can be shown as A to D. Pure parsing: no model, no network, imports nothing from the package."""
import hashlib
import re
from pathlib import Path

_POOL = re.compile(r"^\s*-\s*Q:\s*(.+?)\s*\|\s*A:\s*(.+?)\s*\|\s*W:\s*(.+?)\s*\|\s*L:\s*([a-z]+-\d{2})\s*$")


def read(home, topic):
    """[{tag, question, answer, wrong}] of one course pool, in file order; duplicates and malformed lines are skipped."""
    path = Path(home) / "learning" / "mocks" / f"{topic}-pool.md"
    out, seen = [], set()
    if not path.is_file():
        return out
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        m = _POOL.match(raw)
        if not m:
            continue
        right = m.group(2).split(";")[0].strip()
        wrong = [w.strip() for w in m.group(3).split(";") if w.strip()]
        key = " ".join(m.group(1).casefold().split())
        if len(wrong) != 3 or len({" ".join(v.casefold().split()) for v in [right, *wrong]}) != 4 or key in seen:
            continue
        seen.add(key)
        out.append({"tag": m.group(4), "question": m.group(1), "answer": right, "wrong": tuple(wrong)})
    return out


def qid(lesson_key, question):
    """`p:<track>-<lesson>:<hash>`: the middle part names the lesson, like the lesson quiz ids `l:<track>-<lesson>:<n>`."""
    return f"p:{lesson_key}:" + hashlib.sha1(question.encode("utf-8")).hexdigest()[:8]
