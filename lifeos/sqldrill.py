"""SQL writing tasks made and marked with no model: the system builds a small database, you write the SQL,
it runs your SQL and the reference side by side and gives step marks (columns, rows, order, state, keys).
"""
import json
import random
import re
import sqlite3
import time
from pathlib import Path

SURNAMES = ["Meyer", "Okafor", "Lindgren", "Haddad", "Novak", "Ferreira", "Tanaka", "Brandt", "Idris", "Kovacs", "Moreau", "Santos"]
FIRSTS = ["Anna", "Ben", "Chidi", "Dara", "Emil", "Fatou", "Gita", "Hugo", "Ines", "Jonas"]
MODELS = ["Astra", "Brio", "Cirrus", "Dune", "Ember", "Falcon", "Gale", "Helix", "Iris", "Jolt", "Kite", "Lumen"]
PETS = ["Maunz", "Bello", "Luna", "Rex", "Mimi", "Odin", "Pia", "Quinn", "Rocky", "Sunny", "Tilda", "Vito"]
SPECIES = ["cat", "dog", "rabbit", "parrot"]
OWNER = "CREATE TABLE owner (ownerID INTEGER PRIMARY KEY, surname TEXT, firstname TEXT)"
CAR = "CREATE TABLE car (carID INTEGER PRIMARY KEY, model TEXT, hp INTEGER, year INTEGER, ownerID INTEGER REFERENCES owner(ownerID))"
PET = "CREATE TABLE pet (petID INTEGER PRIMARY KEY, name TEXT, species TEXT, ownerID INTEGER REFERENCES owner(ownerID))"
TREAT = "CREATE TABLE treatment (treatID INTEGER PRIMARY KEY, petID INTEGER NOT NULL REFERENCES pet(petID), descr TEXT, cost INTEGER)"
INSTR = "CREATE TABLE instructor (instID INTEGER PRIMARY KEY, surname TEXT)"
LIMIT_S = 2.0


def _owners(rng, n):
    names = rng.sample(SURNAMES, n)
    return [f"INSERT INTO owner VALUES ({i}, '{s}', '{rng.choice(FIRSTS)}')" for i, s in enumerate(names, 1)]


def _cars(rng, n_owner=5):
    rows, cid = [], 1
    for oid in range(1, n_owner + 1):
        for _ in range(rng.choice([1, 2, 2, 3]) if oid > 1 else 3):
            rows.append(f"INSERT INTO car VALUES ({cid}, '{rng.choice(MODELS)}{cid}', {rng.randrange(60, 300, 10)}, {rng.randint(2008, 2022)}, {oid})")
            cid += 1
    return rows


def _pets(rng, n_owner=5):
    names = rng.sample(PETS, 7)
    pets = [f"INSERT INTO pet VALUES ({i}, '{n}', '{rng.choice(SPECIES)}', {rng.randint(1, n_owner - 1)})" for i, n in enumerate(names, 1)]
    treats = [f"INSERT INTO treatment VALUES ({i}, {rng.randint(1, 7)}, '{rng.choice(['vaccination', 'check-up', 'x-ray', 'dental'])}', {rng.randrange(20, 200, 10)})" for i in range(1, 9)]
    return pets, treats


def _t(id_, title, points, text, schema, data, ref, kind, tables, order=False):
    return {"id": id_, "title": title, "points": points, "text": text, "schema": schema, "data": data, "ref": ref, "kind": kind, "tables": tables, "order": order}


def select_where(rng):
    data = _owners(rng, 5) + _cars(rng)
    hps = sorted(int(re.search(r", (\d+), \d{4}, \d+\)$", d).group(1)) for d in data if d.startswith("INSERT INTO car"))
    x = hps[len(hps) // 2]
    return _t("select_where", "Filter rows", 6, f"Formulate an SQL command that determines all cars with at least {x} hp.", [OWNER, CAR], data,
              [f"SELECT * FROM car WHERE hp >= {x};"], "rows", ["car"])


def join_order(rng):
    data = _owners(rng, 5) + _cars(rng)
    y = rng.randint(2012, 2016)
    return _t("join_order", "Join and sort", 6, f"Formulate an SQL command that outputs the cars built after {y} together with their owners. Sort by the surname of the owner (default sorting).",
              [OWNER, CAR], data, [f"SELECT * FROM car INNER JOIN owner USING(ownerID) WHERE year > {y} ORDER BY surname;"], "rows", ["car", "owner"], True)


def group_having(rng):
    data = _owners(rng, 5) + _cars(rng)
    return _t("group_having", "Group and filter groups", 8, "Output the surname of each owner and the number of cars, only for owners with at least 2 cars. Sort by the number of cars descending, then by surname.",
              [OWNER, CAR], data, ["SELECT surname, COUNT(*) AS cars FROM owner INNER JOIN car USING(ownerID) GROUP BY ownerID HAVING COUNT(*) >= 2 ORDER BY cars DESC, surname;"],
              "rows", ["owner", "car"], True)


def left_join(rng):
    pets, treats = _pets(rng)
    data = _owners(rng, 5) + pets + treats
    return _t("left_join", "Outer join with a count", 8, "Output every owner (also owners without pets) with the number of pets they have.", [OWNER, PET, TREAT], data,
              ["SELECT surname, COUNT(pet.petID) AS pets FROM owner LEFT JOIN pet USING(ownerID) GROUP BY owner.ownerID;"], "rows", ["owner", "pet"])


def delete_consistent(rng):
    pets, treats = _pets(rng)
    data = _owners(rng, 5) + pets + treats
    pid = rng.randint(1, 7)
    name = re.search(rf"VALUES \({pid}, '(\w+)'", "\n".join(pets)).group(1)
    data.append(f"INSERT INTO treatment VALUES (99, {pid}, 'check-up', 40)")
    return _t("delete_consistent", "Delete so the data stays consistent", 8, f"Delete the pet '{name}' with the appropriate SQL commands so that the data is consistent throughout.", [OWNER, PET, TREAT], data,
              [f"DELETE FROM treatment WHERE petID = {pid};", f"DELETE FROM pet WHERE name = '{name}';"], "state", ["pet", "treatment"])


def update_state(rng):
    data = _owners(rng, 5) + _cars(rng)
    y, d = rng.randint(2012, 2016), rng.choice([10, 20, 30])
    return _t("update_state", "Update rows", 6, f"Increase the horsepower (hp) of all cars built before {y} by {d}.", [OWNER, CAR], data, [f"UPDATE car SET hp = hp + {d} WHERE year < {y};"], "state", ["car"])


def insert_state(rng):
    pets, treats = _pets(rng)
    data = _owners(rng, 5) + pets
    owner = "Zimmermann"
    data = [f"INSERT INTO owner VALUES (6, '{owner}', 'Zoe')"] + data
    name, sp = "Nala", rng.choice(SPECIES)
    return _t("insert_state", "Insert with a lookup", 6, f"Add a new pet named '{name}' ({sp}) that belongs to the owner with the surname '{owner}'. The petID is assigned automatically.", [OWNER, PET], data,
              [f"INSERT INTO pet (name, species, ownerID) VALUES ('{name}', '{sp}', (SELECT ownerID FROM owner WHERE surname = '{owner}'));"], "state", ["pet"])


def create_table(rng):
    tbl, cred = rng.choice([("course", "credits"), ("module", "ects"), ("seminar", "points")])
    data = [f"INSERT INTO instructor VALUES (1, '{rng.choice(SURNAMES)}')"]
    return _t("create_table", "Create a table with keys", 10,
              f"Create the table {tbl} with: {tbl}ID (integer, primary key), title (text, must not be empty/NULL), {cred} (integer) and instID (integer) that references the existing table instructor(instID).",
              [INSTR], data, [f"CREATE TABLE {tbl} ({tbl}ID INTEGER PRIMARY KEY, title TEXT NOT NULL, {cred} INTEGER, instID INTEGER, FOREIGN KEY (instID) REFERENCES instructor(instID));"], "create", [tbl])


TASKS = [{"id": f.__name__, "fn": f} for f in (select_where, join_order, group_having, left_join, delete_consistent, update_state, insert_state, create_table)]


def make(count, seed):
    rng = random.Random(f"sql:{seed}")
    order = list(TASKS)
    rng.shuffle(order)
    return [order[i % len(order)]["fn"](random.Random(f"sql:{seed}:{i}")) for i in range(count)]


def _db(t):
    con = sqlite3.connect(":memory:")
    con.execute("PRAGMA foreign_keys=ON")
    for s in t["schema"] + t["data"]:
        con.execute(s)
    con.commit()
    return con


def _guard(con):
    deadline = time.time() + LIMIT_S

    def auth(action, a, b, c, d):
        if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH) or (action == sqlite3.SQLITE_PRAGMA and str(a).lower() == "foreign_keys"):
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK
    con.set_authorizer(auth)
    con.set_progress_handler(lambda: 1 if time.time() > deadline else 0, 2000)


def split_statements(sql):
    """Statements split at each ';' that really ends one (quotes respected), several on one line allowed."""
    out, buf = [], ""
    for ch in sql:
        buf += ch
        if ch == ";" and sqlite3.complete_statement(buf):
            out.append(buf)
            buf = ""
    if buf.strip():
        out.append(buf)
    return out


def _run(con, sql):
    """Run every statement; return (columns, rows) of the last query, or raise."""
    cols, rows = [], []
    for stmt in split_statements(sql):
        cur = con.execute(stmt)
        if cur.description:
            cols, rows = [d[0].lower() for d in cur.description], cur.fetchall()
    con.commit()
    return cols, rows


def _norm(v):
    return round(v, 6) if isinstance(v, float) else v


def _half(x):
    return round(x * 2) / 2


def _why_error(e):
    m = str(e)
    if "FOREIGN KEY" in m.upper():
        return "foreign key blocks it: delete or change the child rows first, then the parent"
    return f"SQL error: {m}"


def _rows_mark(t, user, ref):
    uc, ur = user
    rc, rr = ref
    names_ok = all(c in uc for c in rc)
    if names_ok:
        idx = [uc.index(c) for c in rc]
        ur = [tuple(r[i] for i in idx) for r in ur]
    cols_ok = names_ok or len(uc) == len(rc)
    pool = [tuple(map(_norm, r)) for r in rr]
    common = 0
    for r in ur:
        r = tuple(map(_norm, r))
        if r in pool:
            pool.remove(r)
            common += 1
    extras = len(ur) - common
    frac = max(0.0, (common - extras) / max(len(rr), 1))
    order_ok = [tuple(map(_norm, r)) for r in ur] == [tuple(map(_norm, r)) for r in rr]
    w_order = 0.2 if t["order"] else 0.0
    got = (0.2 if cols_ok else 0) + (0.8 - w_order) * frac + (w_order if order_ok and frac == 1 else 0)
    why = f"columns {'ok' if cols_ok else 'wrong'}; rows {common} of {len(rr)} right" + (f", {extras} extra" if extras else "") + ("; order " + ("ok" if order_ok else "wrong") if t["order"] else "")
    return got, why


def _table_state(con, name):
    return sorted(tuple(map(_norm, r)) for r in con.execute(f"SELECT * FROM {name}"))


def _structure(con, name):
    info = [(r[1].lower(), (r[2] or "").upper(), r[3], r[5]) for r in con.execute(f"PRAGMA table_info({name})")]
    fks = [(r[2].lower(), r[3].lower(), (r[4] or "").lower()) for r in con.execute(f"PRAGMA foreign_key_list({name})")]
    return info, fks


def _ts(con, name):
    try:
        return _table_state(con, name)
    except sqlite3.Error:  # the answer dropped or damaged the table
        return None


def mark_one(t, sql):
    """(points earned, reason, detail) for one answer."""
    ref = _db(t)
    for s in t["ref"]:
        _run(ref, s)
    ref_res = _run(ref, t["ref"][-1]) if t["kind"] == "rows" else None
    con = _db(t)
    _guard(con)
    err = None
    res = ([], [])
    try:
        res = _run(con, sql)
    except sqlite3.Error as e:
        err = _why_error(e)
    except Exception as e:  # noqa: BLE001  (user SQL can fail in many ways)
        err = _why_error(e)
    con.set_authorizer(lambda *a: sqlite3.SQLITE_OK)
    con.set_progress_handler(None, 0)
    P = t["points"]
    if t["kind"] == "rows":
        if err:
            return 0, err, {}
        got, why = _rows_mark(t, res, ref_res)
        return _half(got * P), why, {}
    if t["kind"] == "state":
        tabs = t["tables"]
        base = _db(t)
        right = sum(1 for n in tabs if _ts(con, n) is not None and _ts(con, n) == _ts(ref, n))
        changed = any(_ts(con, n) != _ts(base, n) for n in tabs)  # a statement that changes nothing earns nothing
        got = (0.25 if (not err and changed) else 0) + 0.75 * right / len(tabs)
        why = (err + "; " if err else "") + f"{right} of {len(tabs)} tables end in the right state"
        return _half(got * P), why, {}
    name = t["tables"][0]
    try:
        a, b = _structure(con, name), _structure(ref, name)
    except sqlite3.Error:
        return 0, err or "the table was not created", {}
    if not a[0]:
        return 0, err or "the table was not created", {}
    names = {r[0] for r in a[0]}
    rn = {r[0] for r in b[0]}
    f_names = max(0, len(names & rn) - len(names - rn)) / len(rn)
    f_types = (len(set(a[0]) & set(b[0]))) / len(b[0])
    f_fk = 1.0 if set(a[1]) == set(b[1]) else 0.0
    got = 0.4 * f_names + 0.3 * f_types + 0.3 * f_fk
    return _half(got * P), f"column names {int(f_names * 100)}%, types/NOT NULL/key {int(f_types * 100)}%, foreign key {'ok' if f_fk else 'missing or wrong'}", {}



def repair_exercise(task_id):
    """Small, fabricated regression prompt for a missed query skill, not a diagnosis."""
    cases = {
        "join_order": {
            "skill": "Join grain",
            "setup": "CREATE TABLE orders (id INTEGER PRIMARY KEY, total INTEGER);\n"
                     "CREATE TABLE items (id INTEGER PRIMARY KEY, order_id INTEGER);\n"
                     "INSERT INTO orders VALUES (1, 30), (2, 20);\n"
                     "INSERT INTO items VALUES (1, 1), (2, 1), (3, 2);",
            "prompt": "Calculate total order revenue. Explain why joining orders to items first can duplicate revenue.",
            "check": "Revenue = 50, not 80. The total must count one row per order.",
            "rebuild": "Without this query or fixture, create an invoices/payments case with an invoice paid in parts. "
                       "Define invoice revenue and cash received separately and test both.",
        },
        "left_join": {
            "skill": "Unmatched rows",
            "setup": "CREATE TABLE accounts (id INTEGER PRIMARY KEY);\n"
                     "CREATE TABLE payments (id INTEGER PRIMARY KEY, account_id INTEGER);\n"
                     "INSERT INTO accounts VALUES (1), (2);\n"
                     "INSERT INTO payments VALUES (1, 1), (2, 1);",
            "prompt": "Report payment counts for every account. Write a check that fails if the empty account disappears.",
            "check": "Account 1 has 2 payments and account 2 has 0; a padded outer-join row is not a payment.",
            "rebuild": "Without this query or fixture, build a projects/tasks example with one empty project and "
                       "a second project with three tasks. Test both rows.",
        },
        "group_having": {
            "skill": "Filter groups",
            "setup": "CREATE TABLE events (id INTEGER PRIMARY KEY, team TEXT);\n"
                     "INSERT INTO events VALUES (1, 'A'), (2, 'A'), (3, 'B');",
            "prompt": "Report only teams with at least two events. Explain what happens before and after grouping.",
            "check": "Only team A appears, with count 2.",
            "rebuild": "Without this query or fixture, create a delivery/zone example with groups on both sides "
                       "of a three-delivery threshold and test the boundary group.",
        },
    }
    return cases.get(task_id)

def show(t):
    con = _db(t)
    out = []
    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({name})")]
        rows = con.execute(f"SELECT * FROM {name}").fetchall()
        out.append(f"{name}({', '.join(cols)})" + "".join(f"\n    {r}" for r in rows))
    return "\n  ".join(out)


def task_from(seed):
    """One task, the same for the same seed."""
    return make(1, seed)[0]


def pick(points, seed):
    """One task per entry of `points` (6, 8 or 10), different kinds where possible."""
    rng = random.Random(f"sqlpick:{seed}")
    kinds = {6: ["select_where", "join_order", "update_state", "insert_state"], 8: ["group_having", "left_join", "delete_consistent"], 10: ["create_table"]}
    used, out = set(), []
    for k, pts in enumerate(points):
        names = [n for n in kinds.get(pts, kinds[8]) if n not in used] or kinds.get(pts, kinds[8])
        name = rng.choice(names)
        used.add(name)
        out.append(next(f for f in TASKS if f["id"] == name)["fn"](random.Random(f"sqlpick:{seed}:{k}")))
    return out


def write_sheet(home, count, seed, date_iso, mpp):
    tasks = make(count, seed)
    total = sum(t["points"] for t in tasks)
    base = Path(home) / "reviews" / f"sql-{date_iso}"
    base.parent.mkdir(parents=True, exist_ok=True)
    body = [f"# SQL tasks · {date_iso}\nMaximum: {total} points. Time: {round(total * mpp)} minutes. No notes, no AI. Your SQL is run and marked by the system.\n"
            "Answer file: `1: <your SQL>` (several lines allowed), then `2: ...`. Mark: lifeos forge sql <this sheet> <answers file>\n"]
    for i, t in enumerate(tasks, 1):
        body.append(f"## {i}. {t['title']} ({t['points']} points)\n{t['text']}\n  {show(t)}\n")
    base.with_suffix(".md").write_text("\n".join(body), encoding="utf-8")
    base.with_suffix(".key.json").write_text(json.dumps(tasks, ensure_ascii=False), encoding="utf-8")
    return base.with_suffix(".md"), tasks


def parse_answers(text):
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^\s*(\d+)\s*[:.)]\s?(.*)$", line)
        if m and (cur is None or int(m.group(1)) == len(out) + 1):
            cur = int(m.group(1))
            out[cur] = m.group(2) + "\n"
        elif cur is not None:
            out[cur] += line + "\n"
    return out


def mark_sheet(sheet, answers_file):
    tasks = json.loads(Path(sheet).with_suffix(".key.json").read_text(encoding="utf-8"))
    ans = parse_answers(Path(answers_file).read_text(encoding="utf-8-sig"))
    lines, earned = [], 0.0
    for i, t in enumerate(tasks, 1):
        got, why, _ = mark_one(t, ans[i]) if i in ans else (0, "no answer", {})
        earned += got
        lines.append(f"{i}. {t['title']}: {got:g}/{t['points']} · {why}" + ("" if got == t["points"] else f"\n   reference: {' '.join(t['ref'])}"))
    return lines, earned, sum(t["points"] for t in tasks)
