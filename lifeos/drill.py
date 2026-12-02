"""lifeos drill: quizzes, tests, mid-terms and exams made on demand, in Python or SQL, graded locally.

Nothing is stored in advance: a drill is rebuilt from (kind, subject, seed), so the grader needs no answer key on disk.
SQL answers run against a small made-up SQLite database that only allows SELECT. Python answers run in a separate
`python -I` process with a time limit. Every graded drill appends one JSON line to `logs/drill.jsonl`; topics you missed
come first in your next drill. No model call, no network, no personal data."""
import datetime as dt
import json
import math
import random
import sqlite3
import subprocess
import sys
from collections import Counter
from itertools import zip_longest
from pathlib import Path

from . import numdrill
from .store import store_lock

KINDS = {"quiz": 5, "test": 8, "midterm": 12, "exam": 20}
SUBJECTS = ("sql", "python", "mixed", "neural", "vision", "robotics", "cloud")
PY_TIMEOUT = 5

# ---------------------------------------------------------------- SQL

REGIONS = ("north", "south", "east", "west")
REPS = ("ana", "ben", "chi", "dev", "eli", "fay")
SCHEMA = ("CREATE TABLE reps(rep TEXT PRIMARY KEY, team TEXT);"
          "CREATE TABLE sales(id INTEGER PRIMARY KEY, rep TEXT, region TEXT, amount INTEGER, month INTEGER);")


def _db(seed):
    rng = random.Random(seed * 7919 + 13)
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO reps VALUES(?,?)", [(r, rng.choice(("red", "blue"))) for r in REPS])
    rows = [(i, rng.choice(REPS[:-1]), rng.choice(REGIONS), rng.randrange(10, 500) * 10 + i % 7, rng.randint(1, 6))
            for i in range(1, 41)]
    con.executemany("INSERT INTO sales VALUES(?,?,?,?,?)", rows)
    con.commit()
    return con


def _sql_templates(rng):
    r, m, t = rng.choice(REGIONS), rng.randint(1, 6), rng.randrange(8, 14) * 500
    return [
        ("filter", f"How many sales happened in region '{r}'? Return one number.",
         f"SELECT COUNT(*) FROM sales WHERE region = '{r}'"),
        ("aggregate", "Total amount per region. Return region and total.",
         "SELECT region, SUM(amount) FROM sales GROUP BY region"),
        ("having", f"Which reps sold more than {t} in total? Return rep and total.",
         f"SELECT rep, SUM(amount) FROM sales GROUP BY rep HAVING SUM(amount) > {t}"),
        ("join", "Total amount per team. Return team and total.",
         "SELECT r.team, SUM(s.amount) FROM sales s JOIN reps r ON r.rep = s.rep GROUP BY r.team"),
        ("anti-join", f"Which reps have no sales in month {m}? Return rep only.",
         f"SELECT r.rep FROM reps r LEFT JOIN sales s ON s.rep = r.rep AND s.month = {m} WHERE s.id IS NULL"),
        ("subquery", "Which sales are above the average amount? Return id only.",
         "SELECT id FROM sales WHERE amount > (SELECT AVG(amount) FROM sales)"),
    ]


def _authorizer(action, *_):
    ok = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE)
    return sqlite3.SQLITE_OK if action in ok else sqlite3.SQLITE_DENY


def _run_sql(con, query):
    con.set_authorizer(_authorizer)
    try:
        return sorted(repr(tuple(row)) for row in con.execute(query).fetchmany(1000))
    finally:
        con.set_authorizer(None)


def _grade_sql(seed, q, answer):
    answer = (answer or "").strip().rstrip(";")
    if not answer or ";" in answer:
        return False, "Write exactly one SELECT statement."
    con = _db(seed)
    try:
        return _run_sql(con, answer) == _run_sql(con, q["solution"]), ""
    except sqlite3.Error as exc:
        return False, f"SQL error: {exc}"
    finally:
        con.close()

# ------------------------------------------------------------- Python

_PY = [  # topic, function, prompt, solution, case generator
    ("strings", "count_vowels", "Return how many vowels (a, e, i, o, u, any case) the string has.",
     "def count_vowels(s):\n    return sum(c in 'aeiouAEIOU' for c in s)",
     lambda g: [["".join(g.choice("abcdeXYZio ") for _ in range(g.randint(0, 12)))] for _ in range(5)]),
    ("dicts", "group_sum", "Given a list of (key, number) pairs, return a dict of key to the sum of its numbers.",
     "def group_sum(rows):\n    out = {}\n    for k, v in rows:\n        out[k] = out.get(k, 0) + v\n    return out",
     lambda g: [[[[g.choice("abc"), g.randint(1, 9)] for _ in range(g.randint(0, 8))]] for _ in range(5)]),
    ("lists", "dedupe", "Return the list without repeated items, keeping the first occurrence and the order.",
     "def dedupe(xs):\n    seen, out = set(), []\n    for x in xs:\n        if x not in seen:\n            seen.add(x)\n            out.append(x)\n    return out",
     lambda g: [[[g.randint(0, 5) for _ in range(g.randint(0, 10))]] for _ in range(5)]),
    ("edge-cases", "second_largest", "Return the second largest distinct number, or None if there is none.",
     "def second_largest(xs):\n    u = sorted(set(xs))\n    return u[-2] if len(u) > 1 else None",
     lambda g: [[[g.randint(0, 6) for _ in range(g.randint(0, 6))]] for _ in range(6)]),
    ("strings", "is_palindrome", "True if the text reads the same backwards, ignoring case and anything that is not a letter or digit.",
     "def is_palindrome(s):\n    t = [c.lower() for c in s if c.isalnum()]\n    return t == t[::-1]",
     lambda g: [[g.choice(["Anna", "A man, a plan", "level!", "abc", "", "Was it a car or a cat I saw?", "ab"])] for _ in range(6)]),
    ("dicts", "word_freq", "Return a dict of lower-cased word to how often it appears (words split on whitespace).",
     "def word_freq(text):\n    out = {}\n    for w in text.lower().split():\n        out[w] = out.get(w, 0) + 1\n    return out",
     lambda g: [[" ".join(g.choice(["Go", "go", "run", "Run", "stop"]) for _ in range(g.randint(0, 7)))] for _ in range(5)]),
]

_RUNNER = ("import json,sys,os\nd=json.load(sys.stdin)\nout=os.fdopen(os.dup(1),'w')\nsys.stdout=open(os.devnull,'w')\n"
           "res=[]\ntry:\n g={}\n exec(d['code'],g)\n f=g[d['func']]\n"
           " for a in d['cases']:\n  try: res.append({'v':f(*a)})\n  except Exception as e: res.append({'e':type(e).__name__})\n"
           "except BaseException as e:\n res={'fatal':type(e).__name__}\n"
           "out.write(json.dumps(res))\n")


def _python_questions(seed, count, order):
    rng = random.Random(seed * 104729 + 7)
    byt = {}
    for t in _PY:
        byt.setdefault(t[0], []).append(t)
    flat = [t for topic in order for t in byt.get(topic, [])]
    flat += [t for t in _PY if t not in flat]
    out = []
    for i in range(count):
        topic, func, prompt, solution, gen = flat[i % len(flat)]
        cases = gen(rng)
        ns = {}
        exec(solution, ns)
        expected = [ns[func](*[json.loads(json.dumps(a)) for a in c]) for c in cases]
        out.append({"topic": topic, "func": func, "prompt": f"Write `def {func}(...)`. {prompt}", "type": "python",
                    "solution": solution, "cases": cases, "expected": expected})
    return out


def _grade_python(q, answer):
    if not (answer or "").strip():
        return False, "No answer."
    payload = json.dumps({"code": answer, "func": q["func"], "cases": q["cases"]})
    try:
        done = subprocess.run([sys.executable, "-I", "-c", _RUNNER], input=payload, capture_output=True, text=True,
                              timeout=PY_TIMEOUT)
    except subprocess.TimeoutExpired:
        return False, f"Time limit: no result within {PY_TIMEOUT} seconds."
    try:
        got = json.loads(done.stdout)
    except ValueError:
        return False, "Your code did not run to the end."
    if isinstance(got, dict):
        return False, f"Your code failed before the checks ({got.get('fatal')})."
    if done.returncode != 0 or not isinstance(got, list) or len(got) != len(q["cases"]):
        return False, "Your code did not return one result for every check."
    for case, want, res in zip(q["cases"], q["expected"], got):
        if not isinstance(res, dict) or not ("v" in res or "e" in res):
            return False, "Your code did not return one result for every check."
        if "e" in res:
            return False, f"For input {json.dumps(case)[:80]} your code raised {str(res['e'])[:40]}."
        if res["v"] != json.loads(json.dumps(want)):
            return False, f"For input {json.dumps(case)[:80]} expected {json.dumps(want)[:60]}."
    return True, ""

# ------------------------------------------------------------ building

def build(kind, subject, seed, weak=()):
    """The full drill with solutions. Internal: `new_drill` strips them."""
    if kind not in KINDS:
        raise ValueError(f"kind must be one of: {', '.join(KINDS)}")
    if subject not in SUBJECTS:
        raise ValueError(f"subject must be one of: {', '.join(SUBJECTS)}")
    count = KINDS[kind]
    if subject in numdrill.GENERATORS:
        qs = numdrill.questions(subject, seed, count, weak)
        for i, q in enumerate(qs, 1):
            q["id"] = f"q{i}"
        return qs
    n_sql = count if subject == "sql" else 0 if subject == "python" else count // 2 + count % 2
    qs = []
    topics = [t[0] for t in _sql_templates(random.Random(seed))]
    topics.sort(key=lambda t: weak.index(t) if t in weak else len(weak))
    for i in range(n_sql):
        want = topics[i % len(topics)]
        topic, prompt, solution = next(t for t in _sql_templates(random.Random(seed * 31 + i)) if t[0] == want)
        qs.append({"topic": topic, "type": "sql", "prompt": prompt, "solution": solution})
    qs += _python_questions(seed, count - n_sql, weak)
    if subject == "mixed":
        qs = [q for pair in zip_longest(qs[:n_sql], qs[n_sql:]) for q in pair if q is not None]
    for i, q in enumerate(qs, 1):
        q["id"] = f"q{i}"
    return qs


def weak_topics(home):
    """Topics you missed, most missed first, from logs/drill.jsonl."""
    path = Path(home) / "logs" / "drill.jsonl"
    misses = Counter()
    if path.is_file():
        for raw in path.read_text(encoding="utf-8").splitlines():
            try:
                misses.update(json.loads(raw).get("missed", []))
            except ValueError:
                continue
    return [t for t, _ in sorted(misses.items(), key=lambda kv: (-kv[1], kv[0]))]


def new_drill(home, kind, subject, seed=None):
    seed = int(seed) if seed is not None else random.SystemRandom().randrange(1, 10**6)
    qs = build(kind, subject, seed, weak=tuple(weak_topics(home)))
    keep = ("id", "topic", "type", "prompt", "func")
    return {"kind": kind, "subject": subject, "seed": seed,
            "questions": [{k: q[k] for k in keep if k in q} for q in qs]}


def _grade_num(q, answer):
    text = (answer or "").strip().replace(",", ".") if "," in (answer or "") and "." not in (answer or "") else (answer or "").strip()
    if not text:
        return False, "No answer."
    try:
        got = float(text)
    except ValueError:
        return False, "That is not a number."
    if not math.isfinite(got):
        return False, "That is not a number."
    tol = 0.5 * 10 ** -q["dp"] + 1e-9 if q["dp"] else 1e-9
    if abs(got - q["answer"]) <= tol:
        return True, ""
    return False, "Not quite. Check the working below."


def grade(home, kind, subject, seed, answers):
    """Grade answers (qid -> text). Rebuilds the drill from the seed, logs it, returns score and corrections."""
    weak = tuple(weak_topics(home))
    qs = build(kind, subject, int(seed), weak=weak)
    items, missed = [], []
    for q in qs:
        answer = (answers or {}).get(q["id"], "")
        ok, note = (_grade_sql(int(seed), q, answer) if q["type"] == "sql" else
                    _grade_num(q, answer) if q["type"] == "num" else _grade_python(q, answer))
        if not ok:
            missed.append(q["topic"])
        items.append({"id": q["id"], "topic": q["topic"], "ok": ok, "note": note, "your": str(answer or "")[:600],
                      "correction": "" if ok else q["solution"]})
    score = sum(i["ok"] for i in items)
    result = {"kind": kind, "subject": subject, "seed": int(seed), "score": score, "total": len(items),
              "percent": round(100 * score / len(items)), "items": items, "weak": list(weak)}
    path = Path(home) / "logs" / "drill.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    line = {"at": dt.datetime.now().isoformat(timespec="minutes"), "kind": kind, "subject": subject, "seed": int(seed),
            "score": score, "total": len(items), "missed": missed}
    with store_lock(home), path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(line) + "\n")
    return result


def retry(home, kind, subject, seed, qid, answer, weak=()):
    """Grade one answer again without logging it. `weak` is the list `grade` returned, so the same question comes back."""
    if not isinstance(weak, (list, tuple)) or len(weak) > 60 or not all(isinstance(t, str) for t in weak):
        raise ValueError("weak must be a list of topic names")
    qs = build(kind, subject, int(seed), weak=tuple(weak))
    q = next((x for x in qs if x["id"] == qid), None)
    if q is None:
        raise ValueError("unknown question")
    return (_grade_sql(int(seed), q, answer) if q["type"] == "sql" else
            _grade_num(q, answer) if q["type"] == "num" else _grade_python(q, answer))


def cmd_drill(args):
    home = Path(args.home)
    try:
        drill = new_drill(home, args.kind, args.subject, args.seed)
    except ValueError as exc:
        print(f"error: {exc}")
        return 2
    if args.json:
        print(json.dumps(drill, indent=1))
        return 0
    print(f"{args.kind} · {args.subject} · seed {drill['seed']}")
    for q in drill["questions"]:
        print(f"\n{q['id']} [{q['topic']}] {q['prompt']}")
    return 0
