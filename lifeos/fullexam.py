"""A full exam in the shape of the real paper: multiple choice, then SQL tasks, then written tasks, one sheet, one mark, no model.

For a topic with a fact table (`plan/facts/<topic>.md`), SQL generators and a rubric (`plan/rubrics/<topic>.md`) the sheet has
14 multiple-choice questions (3 points each), SQL tasks (6, 6, 8) and written tasks (8, 10, 10): 90 points. Answers go in one file:
`1: B` ... `14: D`, `15: <SQL>`, ..., `18: <text>`. Counts of parts follow the learned exam style when there is one.
A course still being taught gets a partial mock: multiple choice only, from pool lines whose `L:` lesson was served before the day
(SQL and written tasks are not tied to lessons, so they wait for the complete paper). Nothing is tested before its lesson.
"""
import datetime as dt
import json
import random
import re
from pathlib import Path

from . import coveredscope, daily, eventlog, examstyle, genq, lessonplan, mockcount, paperfile, paperweek, sqldrill, writing
from .store import atomic_write_bytes, store_lock

SQL_POINTS = (6, 6, 8)
WRITTEN_POINTS = (8, 10, 10)


POOL_N = 20
POOL_MINUTES = 90
MINI_N = 5
PARTIAL_MIN = 3  # fewer questions than this is not a mock
WEEK_PAPERS = 3  # different papers per course on a Sunday, and per day in the last week before an exam
ELECTIVE_FORMATS = {
    "database": (14, SQL_POINTS, WRITTEN_POINTS),
    "it-architecture": (7, (), (6, 8, 10)),
    "data-engineering": (14, (), (6, 6, 8, 8, 10, 10)),
    "it-project-mgmt": (14, (), (6, 6, 8, 8, 10, 10)),
}


def split_topic(topic):
    """`database:mini` is the small Sunday mock of `database`: five questions, no SQL or written part."""
    return (topic[:-5], True) if str(topic).endswith(":mini") else (str(topic), False)


def pool_file(home, topic):
    return Path(home) / "learning" / "mocks" / f"{topic}-pool.md"


def pool_questions(home, topic, n, seed, lessons=None, slot=None, exclude=None):
    """Questions from learning/mocks/<topic>-pool.md, lines `- Q: ... | A: right | W: a; b; c [| L: lesson]`, in a seeded order.
    With `exclude` (normalised texts asked in the last seven days) fresh questions come first; asked ones only fill a gap."""
    path = pool_file(home, topic)
    out, seen = [], set()
    if path.is_file():
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"^\s*-\s*Q:\s*(.+?)\s*\|\s*A:\s*(.+?)\s*\|\s*W:\s*(.+?)\s*(?:\|\s*L:\s*(\S+)\s*)?$", raw)
            if not m:
                continue
            right = m.group(2).split(";")[0].strip()
            wrong = [w.strip() for w in m.group(3).split(";") if w.strip()]
            question = " ".join(m.group(1).lower().split())
            choices = {" ".join(v.casefold().split()) for v in [right, *wrong]}
            taught = lessons is None or m.group(4) in lessons
            if len(wrong) == 3 and right and len(choices) == 4 and question not in seen and taught:
                seen.add(question)
                out.append({"question": m.group(1), "answer": right, "wrong": wrong[:3], "explanation": f"Lesson {m.group(4)}." if m.group(4) else "See the lesson.",
                            "skill": f"{topic}:{m.group(4) or 'pool'}", "tags": {}})
    if exclude is not None:
        random.Random(f"pool:{topic}:{slot[0] if slot else seed}").shuffle(out)
        fresh = [q for q in out if paperweek.norm(q["question"]) not in exclude]
        return (fresh + [q for q in out if q not in fresh])[:n]
    if slot and out:  # the k-th paper of a week takes the next slice of one weekly order: no repeat until the pool runs out
        random.Random(f"pool:{topic}:{slot[0]}").shuffle(out)
        k = slot[1] * n % len(out)
        return (out[k:] + out[:k])[:n]
    random.Random(f"pool:{topic}:{seed}").shuffle(out)
    return out[:n]


def _mc(home, topic, seed, n, slot=None, exclude=None):
    if pool_file(home, topic).is_file():
        return pool_questions(home, topic, n, seed, slot=slot, exclude=exclude)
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


def _written(home, topic, seed, points=WRITTEN_POINTS, strict=False, slot=None, exclude=None, weight=None):
    """Written tasks of the given sizes. With `exclude` (task texts of the last seven days) an unused variant of each size comes
    first, the lessons in `weight` (wrong answers per lesson) before others; a used one only when no variant is left."""
    f = Path(home) / "plan" / "rubrics" / f"{topic}.md"
    tasks = [t for t in writing.parse(f.read_text(encoding="utf-8-sig")) if t["topic"] == topic.lower()] if f.is_file() else []
    rng = random.Random(f"fullwrite:{topic}:{slot[0] if slot else seed}")
    out, left = [], list(tasks)
    if slot or exclude is not None:
        rng.shuffle(left)
    if exclude is not None:
        left.sort(key=lambda t: (paperweek.norm(t["task"]) in exclude, -(weight or {}).get(t.get("lesson"), 0)))
    for pts in points:
        fit = [t for t in left if t["points"] == pts] or ([] if strict else left)
        if fit:
            t = fit[0] if exclude is not None else fit[slot[1] % len(fit)] if slot else rng.choice(fit)  # the next unused task
            left.remove(t)
            out.append(t)
    return out


def _full_sections(topic, mc, sql, written):
    profile = ELECTIVE_FORMATS.get(topic)
    if not profile:
        return bool(sql or written)
    mc_n, sql_points, written_points = profile
    return (len(mc) == mc_n and tuple(t["points"] for t in sql) == sql_points
            and tuple(t["points"] for t in written) == written_points)


def coverage(home, topic, day):
    """Lesson coverage of an elective course on `day` (lessonplan.coverage), or None when the whole course may be tested:
    not an elective, no lesson files, or every lesson served before the day."""
    code = next((c for c, t in lessonplan.COURSES.items() if t == topic), None)
    if not code:
        return None
    if coveredscope.enabled(home):
        # Use the same explicit unit confirmations and checkpoint as Telegram.
        rows = coveredscope.eligible_rows(home, day)
        cov = lessonplan.coverage(home, rows, code, day + dt.timedelta(days=1))
        return cov if not cov["total"] or cov["covered"] < cov["total"] else None
    cov = lessonplan.coverage(home, daily.load(home), code, day)
    return cov if cov["total"] and cov["covered"] < cov["total"] else None


def topic_eligibility(home, topic, day, scope):
    """Read-only setup facts; coverage is not mastery, and a bank is not a guaranteed paper."""
    topic, mini = split_topic(topic)
    code = next((c for c, t in lessonplan.COURSES.items() if t == topic), None)
    row = next((c for c in (scope or {}).get("courses", []) if c["code"] == code), {})
    progress = row.get("progress")
    units = {"done": progress["done"], "total": progress["total"], "scope": row["scope"]} if progress else None
    checkpoint = (scope or {}).get("checkpoint") or {}
    result = {"state": "unknown", "basis": "explicit" if scope is not None else "served", "mini": mini,
              "units": units, "lessons": None, "pool_questions": None,
              "eligible_questions": None, "paper_questions": None,
              "starts_later": (scope or {}).get("starts") if ((scope or {}).get("starts") or "") > day.isoformat() else None,
              "checkpoint_locked": code == "db" and bool(checkpoint.get("unit2_covered") and not checkpoint.get("unit2_eligible"))}
    try:
        pooled = pool_file(home, topic).is_file()
        if pooled:
            result["pool_questions"] = len(pool_questions(home, topic, 10 ** 6, 0))
        # Unmapped, unreadable or registration-only data are not an authoritative zero of lessons studied.
        if not code or (scope is not None and (not scope.get("confirmed") or not units or row.get("scope") != "mapped textbook units")):
            return result
        if scope is not None:
            # Use the same validated snapshot for counts and lesson eligibility, not another permissive read.
            scoped = lessonplan.coverage(home, scope["lesson_rows"], code, day + dt.timedelta(days=1))
            cov = scoped if not scoped["total"] or scoped["covered"] < scoped["total"] else None
        else:
            if not (Path(home) / "logs" / "daily.csv").is_file():
                return result
            cov = coverage(home, topic, day)
        total = sum(lessonplan.code_of(f.stem) == code for f in lessonplan.files(home, lessonplan.TRACK))
        if not total:
            return result
        result["lessons"] = {"eligible": cov["covered"] if cov else total, "total": total}
        if cov is None:
            return {**result, "state": "whole", "eligible_questions": result["pool_questions"]}
        n = len(pool_questions(home, topic, 10 ** 6, 0, cov["tags"])) if pooled else 0
        paper_n = min(n, MINI_N) if mini else partial_size(home, topic, cov)
        state = "blocked" if n == 0 else "limited" if paper_n < (MINI_N if mini else PARTIAL_MIN) else "partial"
        return {**result, "state": state, "eligible_questions": n, "paper_questions": paper_n}
    except (OSError, ValueError, TypeError, KeyError):
        # A damaged or changing local bank must not turn uncertainty into a disabled action.
        return result


def partial_size(home, topic, cov):
    """Questions per partial paper: a third of the taught pool lines, so a Sunday's three papers do not overlap; at most a full
    paper's count. Below three a third, all taught lines (the papers then repeat: the pool is too small)."""
    total = len(pool_questions(home, topic, 10 ** 6, 0, cov["tags"])) if pool_file(home, topic).is_file() else 0
    full = ELECTIVE_FORMATS.get(topic, (14,))[0]
    return min(full, total // WEEK_PAPERS if total // WEEK_PAPERS >= PARTIAL_MIN else total)


def _partial_parts(home, topic, mini, seed, cov, slot=None, used=None):
    if not cov["covered"]:
        raise ValueError(f"Nothing of {topic} has been taught yet, so there is no mock until its first lesson.")
    n = MINI_N if mini else partial_size(home, topic, cov)
    mc = pool_questions(home, topic, n, seed, cov["tags"], slot, (used or {}).get("mc")) if pool_file(home, topic).is_file() else []
    return mc, [], [], "mini" if mini else "partial"


def _parts(home, topic, mini, seed, cov=None, slot=None, used=None):
    if cov:
        return _partial_parts(home, topic, mini, seed, cov, slot, used)
    pooled = pool_file(home, topic).is_file()
    if mini:
        return _mc(home, topic, seed, MINI_N), [], [], "mini"
    sql = sqldrill.pick(SQL_POINTS, seed) if topic == "database" else []
    if topic not in ELECTIVE_FORMATS:
        written = _written(home, topic, seed)
        return _mc(home, topic, seed, 14), sql, written, "mixed" if sql or written else "practice"
    mc_n, _, weights = ELECTIVE_FORMATS[topic]
    mc = _mc(home, topic, seed, mc_n, slot, (used or {}).get("mc"))
    written = _written(home, topic, seed, weights, strict=True, slot=slot, exclude=(used or {}).get("written"))
    if _full_sections(topic, mc, sql, written):
        return mc, sql, written, "mixed"
    return (_mc(home, topic, seed, POOL_N) if pooled else mc), [], [], "practice"


def week_slot(home, topic, day):
    """(ISO week, how many sheets of this topic were already built that week): the k-th paper of a week takes slice k."""
    year, week, _ = day.isocalendar()
    done = 0
    for f in (Path(home) / "reviews").glob(f"exam-{topic}-*.key.json"):
        m = re.match(rf"^exam-{re.escape(topic)}-(\d{{4}}-\d{{2}}-\d{{2}})", f.name)
        try:
            done += bool(m) and dt.date.fromisoformat(m.group(1)).isocalendar()[:2] == (year, week)
        except ValueError:
            continue
    return (f"{year}-W{week:02d}", done)


def build(home, topic, seed, date_iso, style=None, name=None):
    """Write one sheet and its key to reviews/. A full paper of a course with practice-paper files takes the next file not sat
    since the restart; every other sheet takes questions and written tasks not asked in the last seven days first."""
    topic, mini = split_topic(topic)
    day = dt.date.fromisoformat(date_iso)
    cov = coverage(home, topic, day)
    slot = None if mini else week_slot(home, topic, day)
    used = None if mini else paperweek.used(home, day)
    if used is not None and not cov and topic != WEAKEST:
        paper = paperfile.next_unused(home, topic, used["papers"] | used["recent"])
        if paper:
            return build_from_paper(home, paper, date_iso, name)
    if used is not None:  # questions of practice papers not sat yet are kept for those papers while fresh ones remain
        used = {**used, "mc": used["mc"] | paperfile.reserved(home, weakest_topics(home, day) if topic == WEAKEST else [topic], used["papers"])}
    if topic == WEAKEST:
        mc, sql, written, mode = _weakest_parts(home, day, slot, used)
    else:
        mc, sql, written, mode = _parts(home, topic, mini, seed, cov, slot, used)
    if not (mc or sql or written) or (mini and len(mc) != MINI_N) or (mode == "partial" and len(mc) < PARTIAL_MIN):
        raise ValueError("There are not enough usable questions for this sheet.")
    key = _keyed(mc, topic, random.Random(f"fullmc:{topic}:{seed}"))
    total = sum(k["points"] for k in key) + sum(t["points"] for t in sql) + sum(t["points"] for t in written)
    mpp = (style or {}).get("minutes_per_point") or 1.0
    minutes = 15 if mini else (45 if topic == "it-architecture" else POOL_MINUTES) if pool_file(home, topic).is_file() else round(total * mpp)
    minutes = round(total * mpp) if mode == "partial" or (topic == WEAKEST and mode == "practice" and coveredscope.enabled(home)) else minutes
    label = {"mixed": "Mixed mock", "mini": "Mini quiz", "practice": "Multiple-choice practice", "partial": "Partial mock"}[mode]
    meta = {"topic": topic, "mc": key, "sql": sql, "written": written, "total": total, "minutes": minutes, "mini": mini, "mode": mode,
            "assumed": pool_file(home, topic).is_file() or mini or mode in ("practice", "partial")}
    if cov:
        meta["coverage"] = {"label": cov["label"], "covered": cov["covered"], "total": cov["total"]}
    scope = f"Covers {cov['label']} only: nothing taught later is tested." if cov else ""
    if topic == WEAKEST and mode == "practice" and coveredscope.enabled(home):
        scope = "Covered-unit practice only; does not count towards whole-course readiness."
    return _write(home, name or f"exam-{topic}{'-mini' if mini else ''}-{date_iso}", f"{label}: {topic} · {date_iso}", meta, scope)


def _keyed(mc, topic, rng):
    key = []
    for q in mc:
        letters = [q["answer"]] + list(q["wrong"])
        rng.shuffle(letters)
        key.append({"question": q["question"], "options": {"ABCD"[i]: t for i, t in enumerate(letters)}, "answer": "ABCD"[letters.index(q["answer"])],
                    "why": q["explanation"], "skill": q.get("skill", f"{topic}:facts"), "tags": q.get("tags", {}), "points": 3})
    return key


def build_from_paper(home, paper, date_iso, name=None):
    """A sheet that is one practice-paper file: its questions in its order, its key, its open parts with their mark schemes."""
    topic = paper["stem"].rsplit("-paper-", 1)[0]
    if coveredscope.enabled(home) and coverage(home, topic, dt.date.fromisoformat(date_iso)) is not None:
        raise ValueError("A whole paper requires all course units to be eligible.")
    key = [{"question": q["question"], "options": q["options"], "answer": q["letter"], "why": q["why"],
            "skill": f"{topic}:{q['lesson'] or 'paper'}", "tags": {}, "points": 3} for q in paper["mc"]]
    written = paperfile.written(home, topic, paper) or []
    total = 3 * len(key) + sum(t["points"] for t in written)
    meta = {"topic": topic, "mc": key, "sql": [], "written": written, "total": total, "minutes": 45 if topic == "it-architecture" else POOL_MINUTES,
            "mini": False, "mode": "paper", "assumed": True, "source": paper["stem"]}
    number = paper["stem"].rsplit("-", 1)[-1]
    return _write(home, name or f"exam-{topic}-{date_iso}", f"Practice paper {number}: {topic} · {date_iso}", meta, "")


def _write(home, name, title, meta, scope):
    key, sql, written, n = meta["mc"], meta["sql"], meta["written"], len(meta["mc"])
    answer_types = (["1: B"] if key else []) + ([f"{n + 1}: <SQL>"] if sql else []) + ([f"{n + len(sql) + 1}: <text>"] if written else [])
    body = [f"# {title}", f"Maximum: {meta['total']:g} points. Time: {meta['minutes']} minutes. No notes, no AI, no feedback until you finish.",
            "Practice format and timing are indicative." if meta["assumed"] else "", scope,
            "Missing answers earn zero. Answer file examples: " + ", ".join(f"`{a}`" for a in answer_types)
            + ". Mark with: lifeos forge exam <sheet> <answers>\n",
            "## Part A: multiple choice (3 points each)"]
    for i, k in enumerate(key, 1):
        body.append(f"{i}. {k['question']}\n" + "\n".join(f"   {l}) {t}" for l, t in k["options"].items()))
    for j, t in enumerate(sql, n + 1):
        body.append(f"\n## {j}. SQL ({t['points']} points)\n{t['text']}\n  {sqldrill.show(t)}")
    for j, t in enumerate(written, n + len(sql) + 1):
        body.append(f"\n## {j}. Written ({t['points']:g} points)\n{t['task']}")
    base = Path(home) / "reviews" / name
    base.parent.mkdir(parents=True, exist_ok=True)
    base.with_suffix(".md").write_text("\n".join(body) + "\n", encoding="utf-8")
    atomic_write_bytes(base.with_suffix(".key.json"), json.dumps(meta, ensure_ascii=False).encode("utf-8"))
    return base.with_suffix(".md"), meta["total"]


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


def _letter(raw):
    """A choice is exactly one letter A to D (brackets or a full stop allowed); anything else is no answer."""
    m = re.fullmatch(r"\(?([A-D])\)?[.)]?", str(raw or "").strip().upper())
    return m.group(1) if m else None


def mark(sheet, answers_file):
    key = json.loads(Path(sheet).with_suffix(".key.json").read_text(encoding="utf-8"))
    n = len(key["mc"]) + len(key["sql"]) + len(key["written"])
    return mark_given(key, _answers(Path(answers_file).read_text(encoding="utf-8-sig"), set(range(1, n + 1))))


def mark_given(key, given):
    """(lines, parts{name: (earned, max)}, picks[(rule, picked)], runs[(skill, ok)], gaps[(topic, concept)], topic) from {number: text}."""
    n_mc, n_sql = len(key["mc"]), len(key["sql"])
    lines, parts, picks, runs, gaps = [], {}, [], [], []
    a = 0.0
    for i, k in enumerate(key["mc"], 1):
        letter = _letter(given.get(i))
        ok = letter == k["answer"]
        a += 3 if ok else 0
        runs.append((k["skill"], ok))
        if letter:
            said = k["options"][letter]
            for opt, rule in k["tags"].items():
                if rule != "near-miss":
                    picks.append((rule, opt == said))
        if not ok:
            lines.append(f"{i}. wrong or missing (right: {k['answer']}, {k['options'][k['answer']]}) {k['why']}")
    parts["A multiple choice"] = (a, 3 * n_mc)
    b = 0.0
    for j, t in enumerate(key["sql"], n_mc + 1):
        got, why, _ = sqldrill.mark_one(t, given[j]) if str(given.get(j, "")).strip() else (0, "no answer", {})
        b += got
        runs.append((f"sql:{t['id']}", got == t["points"]))
        lines.append(f"{j}. SQL {t['title']}: {got:g}/{t['points']} · {why}" + ("" if got == t["points"] else f" · reference: {' '.join(t['ref'])}"))
    if n_sql:
        parts["B SQL"] = (b, sum(t["points"] for t in key["sql"]))
    c = 0.0
    for j, t in enumerate(key["written"], n_mc + n_sql + 1):
        d = writing.mark_detail(t, given.get(j, ""))
        got, missing = d["earned"], d["missing"]
        c += got
        gaps += [(t["topic"], m) for m in missing]
        model = f" · model answer: {t['model']}" if t.get("model") and got < t["points"] else ""
        lines.append(f"{j}. Written: {got:g}/{t['points']:g}" + (f" · missing: {', '.join(missing)}" if missing else "")
                     + " · " + "; ".join(d["lines"]) + model)
    if key["written"]:
        parts["C written"] = (c, sum(t["points"] for t in key["written"]))
    return lines, parts, picks, runs, gaps, key["topic"]


GRADES = ((95, 1.0), (90, 1.3), (85, 1.7), (80, 2.0), (75, 2.3), (70, 2.7), (65, 3.0), (60, 3.3), (55, 3.7), (50, 4.0))
SHEET_NAME = re.compile(r"^exam-[a-z][a-z0-9_-]{0,30}-\d{4}-\d{2}-\d{2}(-s\d{1,9})?$")


def grade_for(pct):
    return next((g for floor, g in GRADES if pct >= floor), 5.0)


WEAKEST = "weakest"  # one 90-point paper across the courses of the next exam day, from the lessons answered wrong most


def weakest_topics(home, day):
    """The elective courses of the nearest booked exam day on or after `day`."""
    ahead = sorted(d for d, ts in lessonplan.exam_days(home).items() if d >= day and set(ts) & set(lessonplan.COURSES.values()))
    return [t for t in lessonplan.COURSES.values() if ahead and t in lessonplan.exam_days(home)[ahead[0]]]


def _wrong_by_lesson(home):
    """{"db-03": wrong answers} from the answer log (lesson quiz and pool ids name their lesson); answers before a restart are out."""
    out = {}
    for raw in eventlog.lines(home):
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        parts = str(e.get("qid", "")).split(":")[1].split("-") if str(e.get("qid", "")).count(":") >= 2 else []
        if e.get("t") == "answered" and e.get("ok") is False and len(parts) > 3:
            out[f"{parts[2]}-{parts[3]}"] = out.get(f"{parts[2]}-{parts[3]}", 0) + 1
    return out


def _weakest_parts(home, day, slot, used=None):
    """14 questions across the courses of the next exam day, lessons answered wrong most first (rounds and mocks), questions
    and written tasks of the last seven days last."""
    wrong, mc, written = _wrong_by_lesson(home), [], []
    for lesson, n in paperweek.by_lesson(home).items():
        wrong[lesson] = wrong.get(lesson, 0) + n
    exclude = (used or {}).get("mc")
    courses = weakest_topics(home, day)
    covs = {topic: coverage(home, topic, day) for topic in courses} if coveredscope.enabled(home) else {}
    partial = any(cov is not None for cov in covs.values())
    for topic in courses:
        cov = covs.get(topic)
        pool = pool_questions(home, topic, 10 ** 6, 0, lessons=cov["tags"] if cov is not None else None,
                              slot=slot, exclude=exclude)
        fresh = [q for q in pool if exclude is None or paperweek.norm(q["question"]) not in exclude]
        ranked = sorted(fresh, key=lambda q: -wrong.get(q["skill"].split(":")[-1], 0)) + [q for q in pool if q not in fresh]
        mc += ranked[: 14 // max(1, len(courses))]
        if not partial:
            written += _written(home, topic, 0, (6, 8, 10), strict=True, slot=slot, exclude=(used or {}).get("written"), weight=wrong)
    return mc, [], written, "mixed" if len(courses) > 1 and mc and written else "practice"


def topics(home):
    """Topics that can make a full sheet: a fact table, a rubric, or generators."""
    found = set(genq.GENERATORS)
    for sub in ("facts", "rubrics"):
        found |= {f.stem for f in (Path(home) / "plan" / sub).glob("*.md")} if (Path(home) / "plan" / sub).is_dir() else set()
    mocks = Path(home) / "learning" / "mocks"
    if mocks.is_dir():
        found |= {f.stem[: -len("-pool")] for f in mocks.glob("*-pool.md")}
    weakest = {WEAKEST} if len(weakest_topics(home, dt.date.today())) > 1 else set()
    return sorted(found | weakest | {f"{t}:mini" for t in found if len(_mc(home, t, 0, MINI_N)) == MINI_N})


def sunday_modes(home, elective_topics):
    available = topics(home)
    if coveredscope.enabled(home):
        day = dt.date.today()
        mixed = {topic for topic in elective_topics if topic in available and coverage(home, topic, day) is None
                 and _parts(home, topic, False, 0)[3] == "mixed"}
        minis = {t[:-5] for t in available if t.endswith(":mini") and
                 ((cov := coverage(home, t[:-5], day)) is None or
                  len(pool_questions(home, t[:-5], MINI_N, 0, cov["tags"])) == MINI_N)}
        return mixed, minis
    mixed = {topic for topic in elective_topics if topic in available and _parts(home, topic, False, 0)[3] == "mixed"}
    minis = {t[:-5] for t in available if t.endswith(":mini")}
    return mixed, minis


def sheet_path(home, sheet_id):
    if not SHEET_NAME.match(str(sheet_id)):
        raise ValueError("Unknown exam sheet.")
    p = Path(home) / "reviews" / f"{sheet_id}.md"
    if not p.with_suffix(".key.json").is_file():
        raise ValueError("Unknown exam sheet.")
    return p


def public(home, sheet_id, style=None):
    """The sheet for a screen: questions and points only, never the key."""
    key = json.loads(sheet_path(home, sheet_id).with_suffix(".key.json").read_text(encoding="utf-8"))
    items, n = [], 0
    for k in key["mc"]:
        n += 1
        items.append({"n": n, "kind": "mc", "points": 3, "text": k["question"], "options": k["options"]})
    for t in key["sql"]:
        n += 1
        items.append({"n": n, "kind": "sql", "points": t["points"], "text": t["text"] + "\n" + sqldrill.show(t)})
    for t in key["written"]:
        n += 1
        items.append({"n": n, "kind": "written", "points": t["points"], "text": t["task"]})
    mpp = (style or {}).get("minutes_per_point") or 1.0
    return {"id": sheet_id, "topic": key["topic"], "total": key["total"], "minutes": key.get("minutes") or round(key["total"] * mpp), "items": items,
            "mode": key.get("mode"), "assumed": bool(key.get("assumed"))}


def history(home):
    """{topic: [{date, percent}]} of counting mock sheets, oldest first (counts only, no questions; rule in mockcount)."""
    out = {}
    for r in mockcount.counted(home):
        out.setdefault(r["topic"], []).append({"date": r["date"], "percent": int(mockcount.percent(r))})
    return out


def _append(home, name, row):
    p = Path(home) / "logs" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def to_recall(home, key, wrong):
    """Questions you missed go into life/hourly.md, so Recall, quizzes and the phone bot ask them again."""
    path = Path(home) / "life" / "hourly.md"
    have = path.read_text(encoding="utf-8-sig") if path.is_file() else ""
    new = []
    for i in wrong:
        k = key["mc"][i - 1]
        right = k["options"][k["answer"]]
        others = [t for l, t in k["options"].items() if l != k["answer"]]
        cells = [key["topic"], k["question"], right, k["why"], "; ".join(others)]
        if any("|" in c or "\n" in c for c in cells) or any(";" in o for o in others + [right]) or k["question"] in have:
            continue
        new.append("- " + " | ".join(cells))
    if new:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(("" if have.endswith("\n") or not have else "\n") + "\n".join(new) + "\n")
    return len(new)



def _repairs(key, runs, today):
    """Recommend fresh synthetic tasks after marking; never export the learner's response."""
    out = []
    offset = len(key["mc"])
    for j, task in enumerate(key["sql"]):
        if runs[offset + j][1]:
            continue
        fixture = sqldrill.repair_exercise(task.get("id"))
        if fixture:
            out.append({**fixture, "question": offset + j + 1,
                        "rebuild_on": (today + dt.timedelta(days=2)).isoformat()})
    return out


def _time_review(elapsed, limit, parts):
    """Compare only recorded positive timing; show paper sections as a review order, not measured splits."""
    timed = type(elapsed) is int and elapsed > 0
    actions = {
        "A multiple choice": "Explain why one missed distractor is wrong without the options.",
        "B SQL": "Recreate the query on paper, then test the result on a fresh fixture.",
        "C written": "Write an outline from memory, then check it against the rubric.",
    }
    steps = [{"part": part, "points": earned, "max": maximum, "next": actions[part]}
             for part, (earned, maximum) in parts.items() if earned < maximum]
    return {"recorded": timed, "limit_minutes": limit,
            "elapsed_seconds": elapsed if timed else None,
            "overtime_seconds": max(0, elapsed - limit * 60) if timed else None, "steps": steps}


def _coverage_field(key):
    return {"coverage": key["coverage"]} if isinstance(key.get("coverage"), dict) else {}


def sunday_plan(home, day, elective_topics=None):
    """{topic: {state, label, questions}} for each elective course on `day`: "complete" (whole course taught), "partial",
    "not started" or "unavailable" (too few tagged questions). One source for the Sunday plan and the Saturday prep.
    A course whose booked exam is before `day` is left out (only when `elective_topics` is not given)."""
    out, done = {}, lessonplan.taken(home, day) if elective_topics is None else set()
    for topic in (t for t in elective_topics or lessonplan.COURSES.values() if t not in done):
        cov = coverage(home, topic, day)
        if cov is None:
            out[topic] = {"state": "complete", "label": "the whole course", "questions": None}
        elif not cov["covered"]:
            out[topic] = {"state": "not started", "label": cov["label"], "questions": 0}
        else:
            n = len(_partial_parts(home, topic, False, 0, cov)[0])
            out[topic] = {"state": "partial" if n >= PARTIAL_MIN else "unavailable", "label": cov["label"], "questions": n}
    return out


def finish(home, sheet, answers, today, recall=True, meta=None):
    """Mark a sheet once, even when two requests arrive together: the key is read again under the store lock."""
    (Path(home) / "logs").mkdir(parents=True, exist_ok=True)  # store_lock does nothing without a logs folder
    with store_lock(home):
        return _finish(home, sheet, answers, today, recall, meta)


def _finish(home, sheet, answers, today, recall=True, meta=None):
    """Mark a sheet once and write what the brain learns from it. `answers` is a dict {number: text} or an answer-file text.
    A sheet counts once: marking it again returns the first result and changes nothing."""
    keyp = Path(sheet).with_suffix(".key.json")
    key = json.loads(keyp.read_text(encoding="utf-8"))
    if key.get("result"):
        return {**key["result"], "again": True, "to_recall": 0}
    if key.get("marking"):
        raise ValueError("This sheet was interrupted while it was being marked. It is closed so nothing is counted twice; start a new mock.")
    total = len(key["mc"]) + len(key["sql"]) + len(key["written"])
    given = _answers(answers, set(range(1, total + 1))) if isinstance(answers, str) else {int(k): str(v) for k, v in answers.items()}
    lines, parts, picks, runs, gaps, topic = mark_given(key, given)
    key["marking"] = True  # written before any log line, so a crash cannot make the next try count everything twice
    atomic_write_bytes(keyp, json.dumps(key, ensure_ascii=False).encode("utf-8"))
    for rule, picked in picks:
        _append(home, "rulepicks.jsonl", {"date": today.isoformat(), "rule": rule, "picked": picked})
    for skill, ok in runs:
        _append(home, "skillruns.jsonl", {"date": today.isoformat(), "skill": skill, "ok": ok})
    for t, concept in gaps:
        _append(home, "misses.jsonl", {"date": today.isoformat(), "topic": t, "cause": "concept", "rule": f"missing:{concept}"})
    got, top = sum(v[0] for v in parts.values()), sum(v[1] for v in parts.values())
    pct = 100 * got / top if top else 0
    meta = meta or {}
    minutes = key.get("minutes") or round(key["total"])
    time_review = _time_review(meta.get("elapsed"), minutes, parts)
    overtime = bool(time_review["overtime_seconds"])
    sure = {int(k): bool(v) for k, v in (meta.get("sure") or {}).items()}
    cal = {"sure_right": 0, "sure_wrong": 0, "unsure_right": 0, "unsure_wrong": 0}
    for i, k in enumerate(key["mc"], 1):
        ok = _letter(given.get(i)) == k["answer"]
        cal[("sure" if sure.get(i) else "unsure") + ("_right" if ok else "_wrong")] += 1
    mixed = _full_sections(topic, key["mc"], key["sql"], key["written"]) and not key.get("mini")
    n, right = (top, got) if mixed else (len(key["mc"]), int(got // 3))
    _append(home, "mocks.jsonl", {"date": today.isoformat(), "topic": topic, "n": n, "right": right, "brier": None, "free": 0,
                                  "full": mixed, "mini": bool(key.get("mini")), "mode": key.get("mode") or ("mixed" if mixed else "practice"),
                                  "assumed": bool(key.get("assumed")),
                                  "elapsed": time_review["elapsed_seconds"], "overtime": overtime,
                                  "parts": {k: [v[0], v[1]] for k, v in parts.items()}, **_coverage_field(key)})
    wrong = [i for i, k in enumerate(key["mc"], 1) if _letter(given.get(i)) != k["answer"]]
    back = to_recall(home, key, wrong) if recall else 0
    paperweek.log_misses(home, key, wrong, today)  # they lead the next rounds and weigh in the weakest-topics paper
    result = {"topic": topic, "lines": lines, "parts": {k: [v[0], v[1]] for k, v in parts.items()}, "points": got, "max": top,
              "percent": int(pct), "grade": None if key.get("assumed") or not mixed else grade_for(pct),
              "indicative_grade": grade_for(pct) if key.get("assumed") and mixed else None, "to_recall": back,
              "mode": key.get("mode") or ("mixed" if mixed else "mini" if key.get("mini") else "practice"),
              "overtime": overtime, "calibration": cal, "time_review": time_review,
              "sql_repairs": _repairs(key, runs, today), "fix": paperweek.fix_list(key, lambda i: _letter(given.get(i)))}
    key["result"] = result
    atomic_write_bytes(keyp, json.dumps(key, ensure_ascii=False).encode("utf-8"))
    return result


def _in_play(home, rows, topic, day):
    """A course gets its own Sunday papers when it was taught that week (Monday to Sunday) or is finished and its exam is next."""
    code = next(c for c, t in lessonplan.COURSES.items() if t == topic)
    if coveredscope.enabled(home):
        rows = coveredscope.eligible_rows(home, day)
        cov = lessonplan.coverage(home, rows, code, day + dt.timedelta(days=1))
    else:
        cov = lessonplan.coverage(home, rows, code, day)
    week = {r["lesson"] for r in rows if r.get("track") == lessonplan.TRACK and lessonplan.code_of(r["lesson"]) == code
            and 0 <= (day - dt.date.fromisoformat(r["date"])).days <= 6}
    return cov["covered"] > 0 and (bool(week) or (cov["covered"] == cov["total"] and topic in weakest_topics(home, day)))


def _paper(home, topic, day, count):
    cov = coverage(home, topic, day)
    if cov is None:
        used = paperweek.used(home, day)
        nxt = paperfile.next_unused(home, topic, used["papers"] | used["recent"])
        return {"topic": topic, "count": count, "state": "full", "minutes": 45 if topic == "it-architecture" else POOL_MINUTES,
                "paper": nxt["stem"].rsplit("-", 1)[-1] if nxt else None}
    n = partial_size(home, topic, cov)
    taught = len(pool_questions(home, topic, 10 ** 6, 0, cov["tags"])) if pool_file(home, topic).is_file() else 0
    return {"topic": topic, "count": count, "state": "partial" if n >= PARTIAL_MIN else "unavailable", "label": cov["label"],
            "questions": n, "minutes": 3 * n, "repeats": n * count > taught}


def paper_plan(home, day):
    """Today's mock papers: in the last week before an exam day (Sunday to Thursday) one full paper per course of that day plus
    one weakest-topics paper; on another Sunday three different papers for every course in play. [] on the exam day and the
    day before, and on other days."""
    exams = lessonplan.exam_days(home)
    if day in exams or day + dt.timedelta(days=1) in exams:
        return []
    near = weakest_topics(home, day)
    exam_day = min((d for d in exams if d >= day and set(exams[d]) & set(near)), default=None)
    if near and exam_day and 2 <= (exam_day - day).days <= 6:
        papers = [_paper(home, t, day, 1) for t in near]
        if coveredscope.enabled(home) and any(coverage(home, t, day) is not None for t in near):
            mc, _, _, _ = _weakest_parts(home, day, None)
            if len(mc) >= PARTIAL_MIN:
                papers.append({"topic": WEAKEST, "count": 1, "state": "weakest-partial", "minutes": 3 * len(mc),
                               "label": lessonplan.names(near)})
            return papers
        return papers + [{"topic": WEAKEST, "count": 1, "state": "weakest", "minutes": POOL_MINUTES,
                          "label": lessonplan.names(near)}]
    if day.weekday() != 6:
        return []
    rows, done = daily.load(home), lessonplan.taken(home, day)
    return [_paper(home, t, day, WEEK_PAPERS) for t in lessonplan.COURSES.values() if t not in done and _in_play(home, rows, t, day)]


def _paper_line(p):
    name = lessonplan.course_name(p["topic"])
    if p["state"] == "weakest-partial":
        return f"- Weakest topics ({p['label']}): covered-unit practice, about {p['minutes']} min (choose {WEAKEST} in Cockpit)."
    if p["state"] == "weakest":
        return f"- Weakest topics ({p['label']}): 1 full paper, {p['minutes']} min (choose {WEAKEST} in Cockpit)."
    if p["state"] == "full":
        first = f"practice paper {p['paper']} comes first, then " if p.get("paper") else ""
        return (f"- {name}: {p['count']} full paper{'s' if p['count'] > 1 else ''}, {p['minutes']} min{' each' if p['count'] > 1 else ''} "
                f"(choose {p['topic']}; {first}each new sheet takes questions not asked in the last 7 days).")
    if p["state"] == "unavailable":
        return f"- {name}: {p['label']} taught, only {p['questions']} tagged question(s): rounds instead, no paper yet."
    same = "; the same questions: too few taught yet" if p.get("repeats") else ""
    return (f"- {name}: {p['count']} partial paper{'s' if p['count'] > 1 else ''}, {p['label']}, {p['questions']} questions and "
            f"about {p['minutes']} min each (choose {p['topic']}; nothing later is tested{same}).")


def paper_lines(home, day):
    """06:00 plan lines: how many papers today, the total time, one line per course."""
    plan = [p for p in paper_plan(home, day) if p["state"] != "unavailable" or day.weekday() == 6]
    if not plan:
        return []
    count = sum(p["count"] for p in plan if p["state"] != "unavailable")
    minutes = sum(p["count"] * p["minutes"] for p in plan if p["state"] != "unavailable")
    head = "📝 Sunday papers" if day.weekday() == 6 and not any(p["state"] == "weakest" for p in plan) else "📝 Exam-week papers"
    return [f"{head}: {count} papers, about {minutes // 60} h {minutes % 60:02d} min (Cockpit, Mock exam tab, closed book, timed):"] + [
        _paper_line(p) for p in plan]
