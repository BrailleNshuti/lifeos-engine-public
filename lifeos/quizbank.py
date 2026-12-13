"""The question bank behind Telegram and the Practice lab's choose format.

Built-in questions, your own in `life/hourly.md` (`topic | question | answer; answer | explanation | wrong; wrong; wrong`) and
the quiz of every lesson already served. `make_quiz` picks questions that have three written wrong options; `grade_quiz`
checks the options you tapped and logs one line to `logs/drill.jsonl` (kind `choice`)."""
import datetime as dt
import hashlib
import json
import random
import secrets
from pathlib import Path

from . import choices, daily
from .drill import KINDS
from .store import store_lock

BANK = (  # topic | question | accepted answers | explanation | three wrong options
    ("sql", "Which clause filters groups after GROUP BY?", ("having",), "HAVING filters groups; WHERE filters rows before grouping.", ("where", "order by", "limit")),
    ("sql", "Which join keeps every row of the left table, matched or not?", ("left join", "left outer join"), "LEFT JOIN keeps all left rows and fills NULL where nothing matches.", ("inner join", "right join", "cross join")),
    ("sql", "What does COUNT(*) count that COUNT(column) does not?", ("nulls", "null", "rows with null"), "COUNT(*) counts rows; COUNT(column) skips NULLs.", ("duplicates", "empty strings", "deleted rows")),
    ("sql", "How do you find rows with no match in another table, with a join?", ("left join where null", "anti join", "left join ... is null"), "LEFT JOIN, then WHERE right.key IS NULL (an anti-join).", ("inner join on the key", "cross join", "union all")),
    ("python", "What does a list comprehension return?", ("a list", "list"), "A new list built from an expression over an iterable.", ("a generator", "a tuple", "a set")),
    ("python", "Which keyword makes a function lazy, producing values one at a time?", ("yield",), "yield turns a function into a generator.", ("return", "lambda", "async")),
    ("python", "What is the result of bool([])?", ("false",), "Empty containers are falsy.", ("true", "none", "an error")),
    ("python", "Which built-in gives (index, item) pairs when looping?", ("enumerate",), "enumerate(iterable) yields (index, item).", ("zip", "range", "map")),
    ("python", "What do you use so a file is always closed, even after an error?", ("with", "with statement", "context manager"), "A with block closes the file on exit, error or not.", ("try", "assert", "global")),
    ("german", "How do you say 'I would like a coffee, please'?", ("ich möchte einen kaffee, bitte", "ich moechte einen kaffee, bitte", "ich möchte einen kaffee bitte"), "Ich möchte einen Kaffee, bitte. (möchte = would like; Kaffee is masculine: einen.)", ("ich möchte ein kaffee, bitte", "ich möchte kaffee einen, bitte", "ich bin ein kaffee, bitte")),
    ("german", "What is the article of 'Tisch' (table)?", ("der", "der tisch"), "der Tisch (masculine).", ("die", "das", "den")),
    ("data", "In machine learning, what do we call data the model never saw while training?", ("test set", "test data", "the test set"), "The test set measures how well the model generalises.", ("training set", "feature matrix", "loss curve")),
)

def _hid(topic, question):
    """A question id that does not change when lines move: a hash of the topic and the question text."""
    return "h" + hashlib.sha1(f"{topic}|{question}".encode("utf-8")).hexdigest()[:8]


def load_bank(home):
    """Questions from life/hourly.md (`topic | question | answer; answer | explanation | wrong; wrong; wrong` (the last part is optional)) plus the built-in set."""
    items = [{"qid": f"b{i}", "topic": t, "question": q, "answers": list(a), "why": w, "wrong": list(x)}
             for i, (t, q, a, w, x) in enumerate(BANK)]
    path = Path(home) / "life" / "hourly.md"
    if path.is_file():
        for n, raw in enumerate(path.read_text(encoding="utf-8-sig").splitlines()):
            parts = [p.strip() for p in raw.lstrip("- ").split("|")]
            if len(parts) in (4, 5) and all(parts[:4]):
                items.append({"qid": _hid(parts[0], parts[1]), "topic": parts[0], "question": parts[1][:600],
                              "answers": [a.strip().lower() for a in parts[2].split(";") if a.strip()], "shown": [a.strip() for a in parts[2].split(";") if a.strip()], "why": parts[3][:600],
                              "wrong": list(choices.split_wrong(parts[4])) if len(parts) == 5 else []})
    items += [{k: v for k, v in q.items() if k != "date"} for q in daily.questions(home)]
    return items


def find_question(home, qid):
    return next((q for q in load_bank(home) if q["qid"] == qid), None)


def _norm(text):
    return " ".join(str(text).lower().strip(" .!?").split())


_SERVED = {}  # proof -> qid for every question handed out and not yet graded; a proof works once


def _proof(qid):
    proof = secrets.token_hex(10)
    while len(_SERVED) > 5000:
        _SERVED.pop(next(iter(_SERVED)))  # drop the oldest proof first
    _SERVED[proof] = str(qid)
    return proof


def make_quiz(home, kind, topic=None, seed=None):
    """A drill of tap-to-answer questions. The answer key never leaves the server."""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of: {', '.join(KINDS)}")
    seed = int(seed) if seed is not None else random.SystemRandom().randrange(1, 10**6)
    pool = [q for q in load_bank(home) if choices.options(q) and (topic in (None, "") or str(topic).lower() == str(q["topic"]).lower())]
    fallback = False
    if not pool:
        fallback = bool(topic)
        pool = [q for q in load_bank(home) if choices.options(q)]
    picked = random.Random(seed).sample(pool, min(KINDS[kind], len(pool)))
    return {"kind": "choice", "seed": seed, "fallback": fallback, "questions": [
        {"id": f"q{n}", "qid": q["qid"], "topic": q["topic"], "type": "choice", "prompt": q["question"], "options": choices.options(q), "proof": _proof(q["qid"])}
        for n, q in enumerate(picked, 1)]}


def grade_quiz(home, answers, proofs=None):
    """Grade `{qid: option text}`. Unknown ids are ignored; text that is not one of the options counts as wrong."""
    items, missed = [], []
    answers = dict(answers or {})
    for qid, proof in list((proofs or {}).items())[:40]:  # a served question you did not answer counts as blank and wrong
        if qid not in answers and _SERVED.get(str(proof)) == str(qid)[:60]:
            answers[qid] = ""
    for qid, given in list(answers.items())[:40]:
        if _SERVED.pop(str((proofs or {}).get(qid, "")), None) != str(qid)[:60]:
            continue  # only questions this server handed out, and only once each, are graded
        q = find_question(home, str(qid)[:60])
        if q is None:
            continue
        opts = choices.options(q)
        given = str(given or "")[:300]
        ok = given in opts and _norm(given) == _norm(q["answers"][0])
        if not ok:
            missed.append(q["topic"])
        items.append({"qid": q["qid"], "topic": q["topic"], "prompt": q["question"], "ok": ok, "your": given,
                      "correction": "" if ok else q["answers"][0], "why": "" if ok else q["why"]})
    score = sum(i["ok"] for i in items)
    total = len(items)
    result = {"kind": "choice", "score": score, "total": total, "percent": round(100 * score / total) if total else 0, "items": items}
    if not total:
        result["error"] = "This quiz expired (the server restarted or it was already handed in). Start a new one."
    if total:
        path = Path(home) / "logs" / "drill.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        line = {"at": dt.datetime.now().isoformat(timespec="minutes"), "kind": "choice", "subject": "choice",
                "score": score, "total": total, "missed": missed}
        with store_lock(home), path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(line) + "\n")
    return result
