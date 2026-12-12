"""A full exam in the shape of the real paper: multiple choice, then SQL tasks, then written tasks, one sheet, one mark, no model.

For a topic with a fact table (`plan/facts/<topic>.md`), SQL generators and a rubric (`plan/rubrics/<topic>.md`) the sheet has
14 multiple-choice questions (3 points each), SQL tasks (6, 6, 8) and written tasks (8, 10, 10): 90 points. Answers go in one file:
`1: B` ... `14: D`, `15: <SQL>`, ..., `18: <text>`. Counts of parts follow the learned exam style when there is one.
"""
import json
import random
import re
from pathlib import Path

from . import examstyle, genq, sqldrill, writing

SQL_POINTS = (6, 6, 8)
WRITTEN_POINTS = (8, 10, 10)


def _mc(home, topic, seed, n):
    facts = Path(home) / "plan" / "facts" / f"{topic}.md"
    qs = genq.facts_questions(topic, facts.read_text(encoding="utf-8-sig"), n, seed) if facts.is_file() else []
    gens = len(genq.GENERATORS.get(topic, ()))
    i = 0
    while len(qs) < n and gens and i < n * 6:
        q = genq.make(topic, seed * 1000 + i, which=i % gens)
        i += 1
        if q and all(q["question"] != x["question"] for x in qs):
            qs.append(q)
    rng = random.Random(f"fullexam:{topic}:{seed}")
    rng.shuffle(qs)
    return qs[:n]


def _written(home, topic, seed):
    f = Path(home) / "plan" / "rubrics" / f"{topic}.md"
    tasks = [t for t in writing.parse(f.read_text(encoding="utf-8-sig")) if t["topic"] == topic] if f.is_file() else []
    rng = random.Random(f"fullwrite:{topic}:{seed}")
    out, left = [], list(tasks)
    for pts in WRITTEN_POINTS:
        fit = [t for t in left if t["points"] == pts] or left
        if fit:
            t = rng.choice(fit)
            left.remove(t)
            out.append(t)
    return out


def build(home, topic, seed, date_iso, style=None):
    rng = random.Random(f"fullmc:{topic}:{seed}")
    mc, key = _mc(home, topic, seed, 14), []
    for q in mc:
        letters = [q["answer"]] + list(q["wrong"])
        rng.shuffle(letters)
        key.append({"question": q["question"], "options": {"ABCD"[i]: t for i, t in enumerate(letters)}, "answer": "ABCD"[letters.index(q["answer"])],
                    "why": q["explanation"], "skill": q.get("skill", f"{topic}:facts"), "tags": q.get("tags", {}), "points": 3})
    sql = sqldrill.pick(SQL_POINTS, seed) if topic == "database" else []
    written = _written(home, topic, seed)
    total = sum(k["points"] for k in key) + sum(t["points"] for t in sql) + sum(t["points"] for t in written)
    mpp = (style or {}).get("minutes_per_point") or 1.0
    n = len(key)
    body = [f"# Exam: {topic} · {date_iso}", f"Maximum: {total:g} points. Time: {round(total * mpp)} minutes. No notes, no AI, no feedback until you finish.",
            "A wrong, missing or multiple answer in Part A earns 0 points. Answer file: `1: B` ... then `%d: <SQL>`, `%d: <text>`; mark with: lifeos forge exam <sheet> <answers>\n" % (n + 1, n + len(sql) + 1),
            "## Part A: multiple choice (3 points each)"]
    for i, k in enumerate(key, 1):
        body.append(f"{i}. {k['question']}\n" + "\n".join(f"   {l}) {t}" for l, t in k["options"].items()))
    for j, t in enumerate(sql, n + 1):
        body.append(f"\n## {j}. SQL ({t['points']} points)\n{t['text']}\n  {sqldrill.show(t)}")
    for j, t in enumerate(written, n + len(sql) + 1):
        body.append(f"\n## {j}. Written ({t['points']:g} points)\n{t['task']}")
    base = Path(home) / "reviews" / f"exam-{topic}-{date_iso}"
    base.parent.mkdir(parents=True, exist_ok=True)
    base.with_suffix(".md").write_text("\n".join(body) + "\n", encoding="utf-8")
    base.with_suffix(".key.json").write_text(json.dumps({"topic": topic, "mc": key, "sql": sql, "written": written, "total": total}, ensure_ascii=False), encoding="utf-8")
    return base.with_suffix(".md"), total


def _answers(text, expected):
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^\s*(\d+)\s*[:.)]\s?(.*)$", line)
        if m and int(m.group(1)) in expected and int(m.group(1)) not in out:
            cur = int(m.group(1))
            out[cur] = m.group(2) + "\n"
        elif cur is not None:
            out[cur] += line + "\n"
    return out


def mark(sheet, answers_file):
    """(lines, parts{name: (earned, max)}, picks[(rule, picked)], runs[(skill, ok)], gaps[(topic, concept)])"""
    key = json.loads(Path(sheet).with_suffix(".key.json").read_text(encoding="utf-8"))
    n_mc, n_sql, n_w = len(key["mc"]), len(key["sql"]), len(key["written"])
    given = _answers(Path(answers_file).read_text(encoding="utf-8-sig"), set(range(1, n_mc + n_sql + n_w + 1)))
    lines, parts, picks, runs, gaps = [], {}, [], [], []
    a = 0.0
    for i, k in enumerate(key["mc"], 1):
        raw = (given.get(i) or "").strip().upper()
        letters = re.findall(r"\b([A-D])\b", raw)
        ok = len(letters) == 1 and letters[0] == k["answer"]
        a += 3 if ok else 0
        runs.append((k["skill"], ok))
        if len(letters) == 1:
            said = k["options"][letters[0]]
            for opt, rule in k["tags"].items():
                if rule != "near-miss":
                    picks.append((rule, opt == said))
        if not ok:
            lines.append(f"{i}. wrong or missing (right: {k['answer']}) {k['why']}")
    parts["A multiple choice"] = (a, 3 * n_mc)
    b = 0.0
    for j, t in enumerate(key["sql"], n_mc + 1):
        got, why, _ = sqldrill.mark_one(t, given[j]) if j in given else (0, "no answer", {})
        b += got
        runs.append((f"sql:{t['id']}", got == t["points"]))
        lines.append(f"{j}. SQL {t['title']}: {got:g}/{t['points']} · {why}" + ("" if got == t["points"] else f" · reference: {' '.join(t['ref'])}"))
    if n_sql:
        parts["B SQL"] = (b, sum(t["points"] for t in key["sql"]))
    c = 0.0
    for j, t in enumerate(key["written"], n_mc + n_sql + 1):
        got, hit, missing = writing.mark(t, given.get(j, ""))
        c += got
        gaps += [(t["topic"], m) for m in missing]
        lines.append(f"{j}. Written: {got:g}/{t['points']:g}" + (f" · missing: {', '.join(missing)}" if missing else ""))
    if n_w:
        parts["C written"] = (c, sum(t["points"] for t in key["written"]))
    return lines, parts, picks, runs, gaps, key["topic"]
