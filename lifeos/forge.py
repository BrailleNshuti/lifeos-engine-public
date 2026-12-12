"""The question forge: the system writes, checks and files its own practice questions.

Three jobs, none of which calls a model or the network:
1. `from_notes`: turns definition sentences in your course notes (`A mutex is a lock that ...`) into multiple-choice questions whose
   wrong options are other terms from the same notes.
2. `brief`: writes the teaching brief any model (or you) follows to write more: the topic that needs it most (see `lifeos focus`), the
   exam format, the questions you missed (to write variants), the questions that exist (to avoid repeating), a mix of recall, apply and
   analyse, and the exact line format. The brief is how the method travels between models.
3. `check` and `file_candidates`: the gate every candidate passes before it reaches life/hourly.md: format, one correct answer, three
   distinct wrong options, no 'all of the above', no duplicates of the bank or of the batch."""
import json
import random
import re
from pathlib import Path

from . import focus, quizbank, study

_DEF = re.compile(r"^\s*(?:(?:an?|the)\s+)?([A-Za-z][\w\- ]{1,40}?)\s+(?:is|are|means)\s+(.{20,220}?)\.?\s*$", re.I)
_BAD_WORDS = ("all of the above", "none of the above", "both a and b")
MIX = (("recall", 3), ("apply", 4), ("analyse", 3))


def _norm(text):
    """Lower-case words without punctuation; a minus sign before a digit stays (-6 and 6 are different answers)."""
    return " ".join(re.sub(r"[^\w ]", " ", re.sub(r"(?<!\w)-(?=\d)", "neg", str(text).lower())).split())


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


def _words(text):
    return [w for w in _norm(text).split() if len(w) > 3]


def grounded(answer, notes):
    """True when every longer word of the correct answer appears in the notes (a cheap guard against invented facts)."""
    pool = set(_norm(notes).split())
    parts = [a for a in str(answer).split(";") if a.strip()]
    return any(all(w in pool for w in _words(a)) if _words(a) else _norm(a) in _norm(notes) for a in parts)


def check(home, lines, notes=None):
    """Split candidate lines into (good lines, [(line, reason)]). With `notes`, the answer must also appear in them."""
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
        elif notes is not None and not grounded(answer, notes):
            bad.append((raw, "answer not found in the notes"))
        else:
            seen.add(key)
            good.append(raw)
    return good, bad


def file_candidates(home, path, today, notes=None):
    """Check a file of candidate lines and append the good ones to life/hourly.md under a dated header."""
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    audit = study.evidence_audit(home)
    if audit["status"] == "blocked":  # one trust pipeline: no new questions while the source evidence is broken
        why = "study evidence audit is blocked (" + "; ".join(audit.get("problems", [])[:2]) + "); run `lifeos study audit`"
        return {"added": 0, "rejected": len(lines), "reasons": [(l, why) for l in lines if l.strip()]}
    good, bad = check(home, lines, notes)
    if good:
        target = Path(home) / "life" / "hourly.md"
        old = target.read_text(encoding="utf-8-sig") if target.is_file() else ""
        target.write_text(old.rstrip("\n") + f"\n# forge {today.isoformat()}\n" + "\n".join("- " + g for g in good) + "\n", encoding="utf-8")
    return {"added": len(good), "rejected": len(bad), "reasons": bad}


def blind(lines, seed=1):
    """A numbered sheet of questions with shuffled options and no key, for a second reader (another model or you), plus the key.
    The reader never sees the first answer (rule 7: blind review)."""
    rng = random.Random(seed)
    sheet, key = [], {}
    for n, raw in enumerate(lines, 1):
        parts = [p.strip() for p in raw.lstrip("- ").split("|")]
        answer = parts[2].split(";")[0].strip()
        options = [answer] + [w.strip() for w in parts[4].split(";") if w.strip()]
        rng.shuffle(options)
        key[str(n)] = "ABCD"[options.index(answer)]
        sheet.append(f"{n}. {parts[1]}\n" + "\n".join(f"   {'ABCD'[i]}) {o}" for i, o in enumerate(options)))
    return "\n\n".join(sheet) + "\n", key


def compare(key, given):
    """Compare a second reader's answers (`1 B` per line) with the key: agree, disagree (n, key, given) and missing."""
    got = {}
    for raw in str(given).splitlines():
        m = re.match(r"^\s*(\d+)\s*[.:)\-]?\s*([A-Da-d])\b", raw)
        if m:
            got[m.group(1)] = m.group(2).upper()
    out = {"agree": [], "disagree": [], "missing": []}
    for n, letter in key.items():
        if n not in got:
            out["missing"].append(n)
        elif got[n] == letter:
            out["agree"].append(n)
        else:
            out["disagree"].append((n, letter, got[n]))
    return out


def concepts(text):
    """Concepts in notes: markdown headings and defined terms, in order, without repeats."""
    found = []
    for raw in text.splitlines():
        m = re.match(r"^#{2,4}\s+(.+?)\s*$", raw)
        name = m.group(1).lower() if m else None
        if not name:
            d = _DEF.match(raw.lstrip("-* "))
            name = d.group(1).strip().lower() if d else None
        if name and name not in found:
            found.append(name)
    return found


def write_map(home, topic, notes):
    """Write life/courses/<topic>.md: one concept per line. Edit it by hand: it is the map of what the course contains."""
    path = Path(home) / "life" / "courses" / f"{topic}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {topic}: concepts (one per line; the forge checks every concept has questions)\n" + "\n".join(f"- {c}" for c in concepts(notes)) + "\n", encoding="utf-8")
    return path


def _results(home):
    path = Path(home) / "logs" / "hourly.jsonl"
    out = {}
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(raw)
            except ValueError:
                continue
            if e.get("t") == "answered":
                out.setdefault(e.get("qid"), []).append(bool(e.get("ok")))
    return out


def coverage(home, topic):
    """Per concept in life/courses/<topic>.md: how many questions touch it and how the answers went (last 10 per question)."""
    path = Path(home) / "life" / "courses" / f"{topic}.md"
    if not path.is_file():
        return []
    names = [l.lstrip("- ").strip().lower() for l in path.read_text(encoding="utf-8-sig").splitlines() if l.strip().startswith("-")]
    bank = [q for q in quizbank.load_bank(home) if q["topic"] == topic]
    results = _results(home)
    rows = []
    for name in names:
        hit = [q for q in bank if name in _norm(" ".join([q["question"], " ".join(q["answers"]), q["why"]]))]
        got = [ok for q in hit for ok in results.get(q["qid"], [])[-10:]]
        rows.append({"concept": name, "questions": len(hit), "answers": len(got), "right": sum(got)})
    return rows


def coverage_text(home, topic):
    rows = coverage(home, topic)
    if not rows:
        return f"No map for '{topic}'. Make one with `lifeos forge map <notes file> --topic {topic}`."
    out = [f"{topic}: {len(rows)} concepts"]
    for r in sorted(rows, key=lambda r: (r["questions"] > 0, (r["right"] / r["answers"]) if r["answers"] else 1, r["concept"])):
        state = "no questions yet" if not r["questions"] else (f"{r['right']} of {r['answers']} right" if r["answers"] else f"{r['questions']} questions, not answered yet")
        out.append(f"- {r['concept']}: {state}")
    return "\n".join(out)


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
    gaps = coverage(home, name)
    if gaps:
        empty = [r["concept"] for r in gaps if not r["questions"]]
        shaky = [r["concept"] for r in gaps if r["answers"] >= 2 and r["right"] / r["answers"] < 0.6]
        if empty:
            out += ["", "Concepts with no questions yet (cover these first): " + ", ".join(empty[:20])]
        if shaky:
            out += ["", "Concepts I keep getting wrong (write several angles on each): " + ", ".join(shaky[:10])]
    if weak:
        out += ["", "I missed these; write a new variant of each (same idea, different case):"] + [f"- {w}" for w in weak[:15]]
    if mine:
        out += ["", f"{len(mine)} questions exist already; avoid repeating them. A sample:"] + [f"- {q['question']}" for q in mine[:10]]
    out += ["", "Output format, one question per line, nothing else:", f"{name} | question | answer | explanation | wrong; wrong; wrong",
            "Save the lines to a file and run `lifeos forge file <file>`: it rejects duplicates and weak lines."]
    return "\n".join(out)


def run(args, home, today):
    """The `lifeos forge` command."""
    read = lambda path: Path(path).read_text(encoding="utf-8-sig")
    if args.action == "brief":
        print(brief(home, today, topic=args.arg, count=args.count))
    elif args.action == "notes":
        qs = from_notes(read(args.arg), args.topic or Path(args.arg).stem.lower())
        print("\n".join(line(q) for q in qs) or "Fewer than four 'X is ...' definitions found; nothing made.")
    elif args.action == "map":
        topic = args.topic or Path(args.arg).stem.lower()
        print(f"wrote {write_map(home, topic, read(args.arg))}")
    elif args.action == "coverage":
        print(coverage_text(home, (args.arg or "").lower()))
    elif args.action == "blind":
        lines = [l for l in read(args.arg).splitlines() if l.strip() and not l.startswith("#")]
        sheet, key = blind(lines, seed=args.seed)
        base = Path(args.arg)
        base.with_suffix(".blind.txt").write_text(sheet, encoding="utf-8")
        base.with_suffix(".key.json").write_text(json.dumps(key), encoding="utf-8")
        print(f"wrote {base.with_suffix('.blind.txt')} (give this to a second reader) and {base.with_suffix('.key.json')} (keep it)")
    elif args.action == "compare":
        res = compare(json.loads(read(args.arg)), read(args.answers))
        print(f"agree {len(res['agree'])}, disagree {len(res['disagree'])}, missing {len(res['missing'])}")
        for n, want, got in res["disagree"]:
            print(f"- question {n}: first answer {want}, second reader {got}: check this one against the course material")
        return 1 if res["disagree"] else 0
    else:
        notes = read(args.notes) if args.notes else None
        res = file_candidates(home, args.arg, today, notes)
        print(f"added {res['added']}, rejected {res['rejected']}")
        for raw, why in res["reasons"]:
            print(f"- {why}: {raw[:80]}")
        return 0 if res["added"] or not res["rejected"] else 1
    return 0
