"""Objective Database Unit 1 checkpoint: versioned synthetic forms and durable, reproducible scoring."""

import datetime as dt
import hashlib
import re
from dataclasses import dataclass
from functools import lru_cache

POLICY = "db-u1-v1"
THRESHOLD = 90
FORMS = (
    # Add a new reviewed ID, dependency pattern and rubric profile; never rewrite an issued form.
    ("db1-a", "Member", "ContactPoint", 2, 3, (10, 11, 12), (10, 11), (11,), "Crossing", 0),
    ("db1-b", "Artist", "StudioRoom", 5, 6, (4, 9), (4,), (4,), "North", 1),
    ("db1-c", "Patron", "PickupLocation", 8, 9, (7, 8, 9, 10), (7, 8), (9,), "Central", 2),
)
LETTERS = "abcd"
ISSUED, SCORED = "db_checkpoint_issued", "db_checkpoint_scored"
SUBMIT = re.compile(r"([a-z0-9-]+)\s+([abcd](?:[\s,]*[abcd]){11})", re.ASCII)


@dataclass(frozen=True)
class Item:
    text: str
    options: tuple[str, ...]
    answer: str
    points: int
    source: str
    repair: str


def _item(prompt, answer, wrong, points, source, repair):
    return Item(prompt, (answer, *wrong), answer, points, source, repair)


def _fmt(values):
    return ", ".join(str(v) for v in values) if values else "None"


def _form(key):
    return next(row for row in FORMS if row[0] == key)


def _applied(row):
    _, owner, place, target, other, ids, links, kept, label, _ = row
    ours, theirs = tuple((target, p) for p in links), tuple((other, p) for p in kept)
    removable = tuple(p for p in links if p not in kept)
    options = dict.fromkeys(map(_fmt, [removable, links, ids, kept, (), (ids[-1],)]))
    answer = _fmt(removable)
    options.pop(answer)
    return (
        _item("Which query finds exactly the target owner?", f"SELECT * FROM {owner} WHERE oid={target};",
              (f"SELECT * FROM {owner} WHERE label='{label}';", f"SELECT * FROM {owner} WHERE oid={other};",
               f"SELECT * FROM {owner};"), 10, "1.2", "Use the unique owner ID, not a label that can repeat."),
        _item("Which link rows must be deleted to remove that owner?", _fmt(ours),
              (_fmt(theirs), _fmt((*ours, *theirs)), "None"), 10, "1.2",
              "Remove links for the target ID only; preserve other owners' links."),
        _item(f"Which {place} IDs become eligible for clean-up under the rule?", answer,
              tuple(options)[:3], 10, "1.2",
              "Trace references from other owners. An unrelated orphan was not made orphan by this deletion."),
        _item("After removing the target links, which statement deletes exactly the target owner?",
              f"DELETE FROM {owner} WHERE oid={target};",
              (f"DELETE FROM {owner} WHERE label='{label}';", f"DELETE FROM {owner} WHERE oid={other};", f"DELETE FROM {owner};"),
              10, "1.2", "Confirm the same primary key in the WHERE clause before deleting the owner."),
    )


def _structured(row, n):
    _, owner, place, target, other, ids, links, _, label, _ = row
    cases = (
        (f"Try OwnerPlace({target},{links[0]}).", "Duplicate composite primary key"),
        (f"Try OwnerPlace({other},{ids[-1]}).", "Valid new link"),
        (f"Try OwnerPlace({other},99).", "Referenced place does not exist"),
    )
    choices = ("Duplicate composite primary key", "Valid new link", "Referenced place does not exist", "Owner does not exist")
    case, outcome = cases[n]
    bad, constraint, errors = (
        (f"{owner}({target},'New label')", "Duplicate primary key", ("Missing non-key label", "No violation", "Unknown place")),
        (f"{place}(NULL)", "Primary key may not be NULL", ("A place cannot have an ID", "No violation", "Duplicate label")),
        (f"{owner}({other},'{label}')", "Duplicate primary key", ("Duplicate label is always illegal", "No violation", "Missing place")),
    )[n]
    pair_prompt, cardinality = (
        ("Each coach trains many players; each player may have many coaches.", "Many-to-many"),
        ("Each item has one category; each category can contain many items.", "One-to-many"),
        ("Each employee has at most one parking allocation; each allocation has at most one employee.", "One-to-one"),
    )[n]
    return (
        _item("When either ID can repeat but their pair cannot, what is the link table's primary key?", "(oid, pid)",
              ("oid alone", "pid alone", "label alone"), 10, "1.1", "Two reusable foreign keys jointly identify a unique link."),
        _item(case + " What is the outcome under the stated schema?", outcome,
              tuple(v for v in choices if v != outcome), 10, "1.1", "First check the pair, then that both foreign keys refer to listed rows."),
        _item(f"Insert {bad} as written. Why is it rejected?", constraint, errors,
              10, "1.1", "Primary keys are unique and not NULL; an ordinary label need not be unique."),
        _item(pair_prompt + " What is the relationship family?", cardinality,
              tuple(v for v in ("Many-to-many", "One-to-many", "One-to-one", "No relationship") if v != cardinality),
              10, "1.1", "Use the maximum number allowed on each side, not a count from a small sample."),
    )


def _concept(n):
    context, term = (
        ("The stored collection of facts itself", "Database"),
        ("The software for managing the stored collection", "DBMS"),
        ("The stored facts and their managing software together", "Database system"),
    )[n]
    source, command = (("INSERT", "DML"), ("ALTER TABLE", "DDL"), ("GRANT", "DCL"))[n]
    null_context = ("Optional reading has no reported measurement.", "Optional count has not been recorded.",
                    "Optional numeric estimate is unknown.")[n]
    portability = ("Assuming common syntax is identical on every server", "Moving a schema using a vendor extension",
                   "Comparing date functions in two database products")[n]
    return (
        _item(context + ": which term fits?", term,
              tuple(v for v in ("Database", "DBMS", "Database system", "Foreign key") if v != term),
              5, "1.1", "Distinguish the stored data, the management software, and the system combining both."),
        _item(null_context + " What represents the absence of a known value?", "NULL",
              ("Numeric zero", "A blank string", "Primary key"), 5, "1.1", "NULL expresses missing or unknown, not zero or text."),
        _item(f"Which SQL sublanguage does {source} belong to?", command,
              tuple(v for v in ("DML", "DDL", "DCL", "TCL") if v != command),
              5, "1.3", "DML changes data, DDL changes schema, DCL changes access, and TCL controls transactions."),
        _item(portability + ": which advice is sound?", "Check vendor syntax even though SQL has a common standard.",
              ("All implementations are identical.", "SQL has no common standard.", "A shared standard guarantees identical extensions."),
              5, "1.3", "SQL has standards; products still differ in extensions and syntax."),
    )


@lru_cache(maxsize=12)
def paper(key):
    row = _form(key)
    n = row[-1]
    questions = _applied(row) + _structured(row, n) + _concept(n)
    return tuple(
        replace_options(item, tuple(sorted(item.options, key=lambda x: hashlib.sha256(f"{key}:{i}:{x}".encode()).digest())))
        for i, item in enumerate(questions)
    )


def replace_options(item, options):
    return Item(item.text, options, item.answer, item.points, item.source, item.repair)


def answer_key(key):
    return "".join(LETTERS[q.options.index(q.answer)] for q in paper(key))


@lru_cache(maxsize=12)
def _digest(key):
    return hashlib.sha256(repr((prompt(key), paper(key))).encode()).hexdigest()[:24]


def grade(key, answers):
    missed = [(i + 1, q) for i, q in enumerate(paper(key)) if answers[i] != LETTERS[q.options.index(q.answer)]]
    return 100 - sum(q.points for _, q in missed), missed


def prompt(key):
    _, owner, place, target, other, ids, links, kept, label, _ = _form(key)
    rows = (f"Owners {target} and {other} share the label {label}. Places: {_fmt(ids)}. "
            f"OwnerPlace links: {_fmt([(target, p) for p in links] + [(other, p) for p in kept])}.")
    intro = (
        f"Database Unit 1 checkpoint · {key} · 100 points · 90 to pass\n"
        "Budget about 25 minutes, closed-book. Work the case out on paper before choosing.\n\n"
        f"{owner}(oid PK, label), {place}(pid PK), OwnerPlace(oid FK, pid FK, PRIMARY KEY(oid,pid)). "
        "Both FKs are required. No cascading deletes.\n"
        f"{rows} Remove owner {target}; clean up only places linked to the target that become unreferenced. Preserve existing unrelated rows.\n"
        "Use the original rows for each question unless it explicitly says after a step.\n"
    )
    shown = []
    for i, q in enumerate(paper(key), 1):
        choices = "  ".join(f"{letter.upper()}) {label}" for letter, label in zip(LETTERS, q.options))
        shown.append(f"{i}. [{q.points} pt] {q.text}\n{choices}")
    return intro + "\n\n".join(shown) + f"\n\nSubmit all 12 letters: /checkpoint-submit {key} LETTERS"


def result_message(key, answers, saved=False):
    score, missed = grade(key, answers)
    reason = (
        "Unit 1 passed. Unit 2 recall opens once this result syncs and Unit 2 is marked covered."
        if score >= THRESHOLD else "Unit 2 recall is still locked. Repair these gaps before requesting a fresh /checkpoint."
    )
    head = f"{key} · {score}/100" + (" · already saved" if saved else "")
    details = [f"Q{i} (Unit 1 §{q.source}): {q.answer}. {q.repair}" for i, q in missed]
    return "\n".join((head, reason, *(["Repair:"] + details if details else [])))


def _date(event):
    try:
        return dt.date.fromisoformat(str(event.get("at", ""))[:10])
    except ValueError:
        return dt.date.min


def evidence(events, start, today):
    issued, scored = {}, {}
    forms = {row[0] for row in FORMS}
    for event in events:
        key = event.get("paper")
        if not isinstance(key, str) or key not in forms or event.get("checkpoint") != POLICY:
            continue
        if not start <= _date(event) <= today or event.get("digest") != _digest(key):
            continue
        if event.get("t") == ISSUED:
            issued.setdefault(key, _date(event))
        picks = event.get("picks")
        if event.get("t") == SCORED and key in issued and issued[key] <= _date(event):
            if isinstance(picks, str) and re.fullmatch(r"[abcd]{12}", picks):
                scored.setdefault(key, picks)
    return issued, scored


def passed(scored):
    return any(grade(key, picks)[0] >= THRESHOLD for key, picks in scored.items())


def view(issued, scored, covered):
    best = max((grade(k, a)[0] for k, a in scored.items()), default=None)
    if passed(scored):
        state = "passed"
    elif not covered:
        state = "study first"
    elif any(key not in scored for key in issued):
        state = "paper open"
    elif len(scored) >= len(FORMS):
        state = "fresh form needed"
    else:
        state = "repair then retry" if scored else "ready"
    return {"state": state, "best": best, "threshold": THRESHOLD}


def command(word, now, issued, scored, covered, opened):
    key, _, arg = word.partition(" ")
    if key == "/checkpoint-submit":
        hit = SUBMIT.fullmatch(arg)
        if not hit:
            return None, "Submit the paper ID followed by all 12 A–D answers."
        paper_id, letters = hit.groups()
        if paper_id in scored:
            return None, result_message(paper_id, scored[paper_id], saved=True)
        if paper_id not in issued or not opened or not covered or passed(scored):
            return None, "No matching open checkpoint. No result was recorded."
        picks = "".join(re.findall(r"[abcd]", letters))
        return _event(SCORED, paper_id, now, picks=picks), result_message(paper_id, picks)
    if arg not in ("", "db 1", "db1"):
        return None, "This checkpoint pilot only covers Database Unit 1. Send /checkpoint or /checkpoint db 1."
    if not opened or not covered:
        return None, "Mark Database Unit 1 covered and wait for covered recall to start before opening a checkpoint."
    if passed(scored):
        return None, "Database Unit 1 checkpoint already passed. No retake is required."
    next_open = next((p for p in issued if p not in scored), None)
    if next_open:
        return None, prompt(next_open)
    next_fresh = next((row[0] for row in FORMS if row[0] not in issued), None)
    if not next_fresh:
        return None, "Fresh form needed: no unused reviewed papers remain. Unit 2 recall stays locked. Ask for a new reviewed form after repair."
    return _event(ISSUED, next_fresh, now), prompt(next_fresh)


def _event(kind, key, now, **extra):
    return {"t": kind, "at": now.isoformat(timespec="minutes"), "paper": key, "checkpoint": POLICY,
            "digest": _digest(key), **extra}
