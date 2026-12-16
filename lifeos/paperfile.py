"""Practice papers written once as files: `learning/mocks/papers/<topic>-paper-NN.md` with `<topic>-paper-NN-key.md`.

A paper is used only when it parses completely: every multiple-choice question has four options A to D and a key row
`| 1 | B | why (lesson) |`, and every open part has a rubric line `... | src: <topic>-paper-NN#<n>` in plan/rubrics/<topic>.md
(the mark scheme the marker uses); the key text of the part is shown as the model answer. Pure parsing, no model, no network."""
import re
from pathlib import Path

from . import paperweek, writing

_Q = re.compile(r"^\*\*(\d{1,2})\.\s*(?:\*\*)?\s*(?:\((\d+) points\))?(?:\*\*)?\s*(.*)$")
_OPT = re.compile(r"^-\s*([A-D])\.\s+(.+)$")
_KEY = re.compile(r"^\|\s*(\d{1,2})\s*\|\s*([A-D])\s*\|\s*(.*?)\s*\|\s*$|^(\d{1,2})\.\s+([A-D]):\s*(.+)$")
_PART = re.compile(r"^\*\*(\d{1,2})\s*\((\d+)(?: points)?\)\*\*")
_TAG = re.compile(r"\b([a-z]{2,3}-\d{2})\b")


def folder(home):
    return Path(home) / "learning" / "mocks" / "papers"


def _blocks(text):
    """[(number, points, [lines])] of the bold-numbered questions, in file order."""
    out = []
    for line in text.splitlines():
        m = _Q.match(line.strip())
        if m:
            out.append((int(m.group(1)), int(m.group(2) or 3), [m.group(3).strip()] if m.group(3).strip() else []))
        elif out and not line.startswith("## "):
            out[-1][2].append(line.rstrip())
    return out


def _key(text):
    rows, models, cur = {}, {}, None
    for line in text.splitlines():
        k, p = _KEY.match(line.strip()), _PART.match(line.strip())
        if k and cur is None:
            g = k.groups()
            rows[int(g[0] or g[3])] = (g[1] or g[4], g[2] or g[5])
        elif p:
            cur = int(p.group(1))
            models[cur] = []
        elif cur is not None and line.strip() and not line.startswith("#"):
            models[cur].append(line.strip())
    return rows, {n: "\n".join(v) for n, v in models.items()}


def _mc(n, lines, rows):
    opts = {m.group(1): m.group(2).strip() for m in (_OPT.match(x.strip()) for x in lines) if m}
    stem = "\n".join(x for x in lines if x.strip() and not _OPT.match(x.strip())).strip()
    if sorted(opts) != list("ABCD") or n not in rows or not stem:
        return None
    letter, why = rows[n]
    tag = _TAG.search(why)
    return {"n": n, "question": stem, "answer": opts[letter], "wrong": [opts[x] for x in "ABCD" if x != letter],
            "options": opts, "letter": letter, "why": why, "lesson": tag.group(1) if tag else None}


def parse(paper_text, key_text):
    """{mc: [...], parts: [{n, points, text, model}]} or None when any question cannot be read or has no key."""
    rows, models = _key(key_text)
    mc, parts = [], []
    for n, points, lines in _blocks(paper_text):
        if any(_OPT.match(x.strip()) for x in lines):
            q = _mc(n, lines, rows)
            if q is None:
                return None
            mc.append(q)
        else:
            parts.append({"n": n, "points": points, "text": "\n".join(lines).strip(), "model": models.get(n, "")})
    return {"mc": mc, "parts": parts} if mc else None


def read(home, topic):
    """Every complete practice paper of a course, in file order: [{stem, mc, parts}]."""
    out = []
    for f in sorted(folder(home).glob(f"{topic}-paper-[0-9][0-9].md")):
        key = f.with_name(f.stem + "-key.md")
        parsed = parse(f.read_text(encoding="utf-8-sig"), key.read_text(encoding="utf-8-sig")) if key.is_file() else None
        if parsed:
            out.append({"stem": f.stem, **parsed})
    return out


def written(home, topic, paper):
    """The open parts of a paper as rubric tasks (mark scheme from the rubric line with `src: <stem>#<n>`), or None when one
    part has no rubric line."""
    f = Path(home) / "plan" / "rubrics" / f"{topic}.md"
    rubric = {t["src"]: t for t in writing.parse(f.read_text(encoding="utf-8-sig"))} if f.is_file() else {}
    out = []
    for part in paper["parts"]:
        t = rubric.get(f"{paper['stem']}#{part['n']}")
        if t is None or t["points"] != part["points"]:
            return None
        out.append({**t, "task": part["text"], "model": part["model"] or t["model"]})
    return out


def next_unused(home, topic, used):
    """The first complete paper of a course whose stem is not in `used` (papers already sat since the restart), or None."""
    return next((p for p in read(home, topic) if p["stem"] not in used and written(home, topic, p) is not None), None)


def reserved(home, topics, sat):
    """Question texts (normalised) of the practice papers of these courses not sat yet: pool papers leave them for the paper."""
    return {paperweek.norm(q["question"]) for t in topics for p in read(home, t) if p["stem"] not in sat for q in p["mc"]}
