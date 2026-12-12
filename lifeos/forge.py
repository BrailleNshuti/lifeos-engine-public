"""The question forge: the system writes, checks and files its own practice questions.

Three jobs, none of which calls a model or the network:
1. `from_notes`: turns definition sentences in your course notes (`A mutex is a lock that ...`) into multiple-choice questions whose
   wrong options are other terms from the same notes.
2. `brief`: writes the teaching brief any model (or you) follows to write more: the topic that needs it most (see `lifeos focus`), the
   exam format, the questions you missed (to write variants), the questions that exist (to avoid repeating), a mix of recall, apply and
   analyse, and the exact line format. The brief is how the method travels between models.
3. `check` and `file_candidates`: the gate every candidate passes before it reaches life/hourly.md: format, one correct answer, three
   distinct wrong options, no 'all of the above', no duplicates of the bank or of the batch."""
import datetime as dt
import json
import re
from pathlib import Path

from . import focus, quizbank

_DEF = re.compile(r"^\s*(?:(?:an?|the)\s+)?([A-Za-z][\w\- ]{1,40}?)\s+(?:is|are|means)\s+(.{20,220}?)\.?\s*$", re.I)
_BAD_WORDS = ("all of the above", "none of the above", "both a and b")
MIX = (("recall", 3), ("apply", 4), ("analyse", 3))


def _norm(text):
    return " ".join(re.sub(r"[^\w ]", " ", str(text).lower()).split())


def from_notes(text, topic):
    """Definition questions from notes; needs at least four terms so each question gets three wrong options."""
    terms = []
    for line in text.splitlines():
        m = _DEF.match(line.lstrip("-* "))
        if m and m.group(1).lower() not in {t[0] for t in terms}:
            terms.append((m.group(1).strip().lower(), m.group(2).strip().rstrip(".")))
    if len(terms) < 4:
        return []
    out = []
    for i, (term, meaning) in enumerate(terms):
        others = [t for t, _ in terms if t != term]
        wrong = [others[(i + k) % len(others)] for k in range(3)]
        out.append({"topic": topic, "question": f"Which term fits this description: {meaning}?", "answer": term,
                    "why": f"{term.capitalize()}: {meaning}.", "wrong": wrong})
    return out


def line(q):
    return f"{q['topic']} | {q['question']} | {q['answer']} | {q['why']} | {'; '.join(q['wrong'])}"


def check(home, lines):
    """Split candidate lines into (good lines, [(line, reason)])."""
    seen = {_norm(q["question"]) for q in quizbank.load_bank(home)}
    good, bad = [], []
    for raw in lines:
        raw = raw.strip().lstrip("- ").strip()
        if not raw or raw.startswith("#"):
            continue
        parts = [p.strip() for p in raw.split("|")]
        if len(parts) != 5 or not all(parts):
            bad.append((raw, "format: need topic | question | answer | explanation | wrong; wrong; wrong"))
            continue
        _, question, answer, _, wrong = parts
        options = [w.strip() for w in wrong.split(";") if w.strip()]
        key = _norm(question)
        if any(b in _norm(raw) for b in _BAD_WORDS):
            bad.append((raw, "contains 'all of the above' or similar"))
        elif len(set(map(_norm, options))) != 3:
            bad.append((raw, "needs exactly three distinct wrong options"))
        elif any(_norm(o) in {_norm(a) for a in answer.split(";")} for o in options):
            bad.append((raw, "a wrong option equals the correct answer"))
        elif key in seen:
            bad.append((raw, "duplicate of an existing or earlier question"))
        else:
            seen.add(key)
            good.append(raw)
    return good, bad


def file_candidates(home, path, today):
    """Check a file of candidate lines and append the good ones to life/hourly.md under a dated header."""
    good, bad = check(home, Path(path).read_text(encoding="utf-8-sig").splitlines())
    if good:
        target = Path(home) / "life" / "hourly.md"
        old = target.read_text(encoding="utf-8-sig") if target.is_file() else ""
        target.write_text(old.rstrip("\n") + f"\n# forge {today.isoformat()}\n" + "\n".join("- " + g for g in good) + "\n", encoding="utf-8")
    return {"added": len(good), "rejected": len(bad), "reasons": bad}


def mix(count):
    """Split `count` questions into recall, apply and analyse (30/40/30), remainder to apply."""
    plan = {k: count * w // 10 for k, w in MIX}
    plan["apply"] += count - sum(plan.values())
    return plan


def _missed(home, topic):
    path = Path(home) / "logs" / "hourly.jsonl"
    last = {}
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(raw)
            except ValueError:
                continue
            if e.get("t") == "answered" and str(e.get("topic", "")).lower() == topic:
                last[e.get("qid")] = bool(e.get("ok"))
    return [qid for qid, ok in last.items() if not ok]


def brief(home, today, topic=None, count=20):
    """The teaching brief for writing `count` new questions on the topic that needs them most (or `topic`)."""
    bank = quizbank.load_bank(home)
    ranks = focus.ranked(home, today, sorted({q["topic"] for q in bank}))
    pick = next((r for r in ranks if r["topic"] == (topic or "").lower()), None) if topic else (ranks[0] if ranks else None)
    name = pick["topic"] if pick else (topic or "general")
    when = f"{pick['kind']} on {pick['date']}, {pick['days_left']} days away" if pick and pick["days_left"] is not None else "no date set"
    mine = [q for q in bank if q["topic"] == name]
    missed = {qid for qid in _missed(home, name)}
    weak = [q["question"] for q in mine if q["qid"] in missed]
    plan = mix(count)
    out = [f"Question brief for topic {name}: {count} new questions ({when}).",
           "",
           "Goal: help me pass this with the best grade, then use it in a job. Write only from the course material I give you; if it is missing, say what you need.",
           f"Mix: {plan['recall']} recall (a term or fact), {plan['apply']} apply (a small case or calculation), {plan['analyse']} analyse (why, compare, find the flaw).",
           "Exam format: many university exams are about half written; check the practice exam. Besides multiple choice, add a few written prompts with 3 to 5 key points a good answer must hit.",
           "Multiple choice rules: one correct answer, three wrong options that are plausible mistakes a student really makes (not silly), similar length, no 'all of the above', no clue in the wording.",
           "Write each question so it tests understanding, not the wording of one slide. Add a one-sentence explanation of why the answer is right and why the commonest wrong option is not.",
           "Hard questions first: at least a third should need two steps of reasoning."]
    if weak:
        out += ["", "I missed these; write a new variant of each (same idea, different case):"] + [f"- {w}" for w in weak[:15]]
    if mine:
        out += ["", f"{len(mine)} questions exist already; avoid repeating them. A sample:"] + [f"- {q['question']}" for q in mine[:10]]
    out += ["", "Output format, one question per line, nothing else:", f"{name} | question | answer | explanation | wrong; wrong; wrong",
            "Save the lines to a file and run `lifeos forge file <file>`: it rejects duplicates and weak lines."]
    return "\n".join(out)
