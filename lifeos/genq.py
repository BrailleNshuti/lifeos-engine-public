"""Question generators: hard, multi-step exam items made from rules, with the answer computed and not guessed.

No model and no network. Each generator draws random numbers from a seeded generator, computes the true answer in Python
(or with sqlite3 for SQL), and builds wrong options from an error model: the slips students really make (degrees against
radians, a forgotten offset, an off-by-one, the join that keeps unmatched rows). Same seed, same question.
`make(topic, seed)` returns {topic, question, answer, explanation, wrong} or None for a topic with no generator."""
import itertools
import math
import random
import re
import sqlite3


def _n(x, d=2):
    """A number as short text: rounded, no trailing zeros, no negative zero."""
    s = f"{round(x + 0.0, d):.{d}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _pair(x, y, d=2):
    return f"({_n(x, d)}, {_n(y, d)})"


def _same(a, b):
    """True when two options read as the same number (so a near miss cannot count as a second right answer)."""
    try:
        x, y = float(a.split()[0].rstrip("%")), float(b.split()[0].rstrip("%"))
    except (ValueError, IndexError):
        return False
    return abs(x - y) < 1e-9 and a.split()[1:] == b.split()[1:]


RETIRED = set()  # error rules nobody picks any more (set by the brain); their options are replaced by near misses


def _build(topic, question, answer, why, wrong, rng):
    """Keep three distinct wrong options that differ from the answer; retired error rules give way to near misses."""
    seen, picked, tags = {answer}, [], {}
    cands = [w if isinstance(w, tuple) else (w, "near-miss") for w in wrong]

    def take(w, tag):
        if w not in seen and not _same(w, answer) and len(picked) < 3:
            seen.add(w)
            picked.append(w)
            tags[w] = tag

    for w, tag in cands:
        if tag not in RETIRED:
            take(w, tag)
    nums = re.findall(r"-?\d+(?:\.\d+)?", answer)
    step = 1
    while nums and len(picked) < 3 and step < 40:
        sign = rng.choice((-1, 1))
        take(re.sub(r"-?\d+(?:\.\d+)?", lambda m: _n(float(m.group(0)) + sign * step * max(0.5, abs(float(m.group(0))) * 0.1)), answer), "near-miss")
        step += 1
    for w, tag in cands:  # last resort: a retired rule is better than no question
        take(w, tag)
    if len(picked) < 3:
        return None
    picked = _spread(answer, picked, tags, rng)
    return {"topic": topic, "question": question, "answer": answer, "explanation": why, "wrong": picked[:3], "tags": {w: tags[w] for w in picked[:3]}}


def _first(text):
    m = re.search(r"-?\d+(?:\.\d+)?", text)
    return float(m.group(0)) if m else None


def _spread(answer, picked, tags, rng):
    """Put the right answer at a random size rank: k wrong options below it and 3-k above, so the second-smallest is not a giveaway."""
    a = _first(answer)
    if a is None or any(_first(w) is None for w in picked):
        return picked
    pool = list(picked)
    for step in range(1, 7):
        for sign in (-1, 1):
            w = re.sub(r"-?\d+(?:\.\d+)?", lambda m: _n(float(m.group(0)) + sign * step * max(0.5, abs(float(m.group(0))) * 0.1)), answer)
            if w not in pool and not _same(w, answer):
                tags.setdefault(w, "near-miss")
                pool.append(w)
    below = [w for w in pool if _first(w) < a]
    above = [w for w in pool if _first(w) > a]
    k = rng.randint(0, 3)
    chosen = below[:k] + above[:3 - k]
    for w in pool:
        if len(chosen) < 3 and w not in chosen:
            chosen.append(w)
    return chosen[:3]


# ---------------------------------------------------------------- robotics

def _arm(rng):
    return rng.choice((2, 3, 4, 5)), rng.choice((1, 2, 3)), rng.choice((15, 30, 45, 60, 75)), rng.choice((30, 45, 60, 90, 120))


def rob_forward(rng):
    l1, l2, q1, q2 = _arm(rng)
    r = math.radians
    x, y = l1 * math.cos(r(q1)) + l2 * math.cos(r(q1 + q2)), l1 * math.sin(r(q1)) + l2 * math.sin(r(q1 + q2))
    wrong = [(_pair(l1 * math.cos(r(q1)) + l2 * math.cos(r(q2)), l1 * math.sin(r(q1)) + l2 * math.sin(r(q2)), 3), "forgot-turn"),
             (_pair(l1 * math.cos(q1) + l2 * math.cos(q1 + q2), l1 * math.sin(q1) + l2 * math.sin(q1 + q2), 3), "degree-radian"),
             (_pair(l1 * math.sin(r(q1)) + l2 * math.sin(r(q1 + q2)), l1 * math.cos(r(q1)) + l2 * math.cos(r(q1 + q2)), 3), "swap")]
    return _build("robotics", f"A planar arm has L1 = {l1} m and L2 = {l2} m. Joint 1 is {q1} degrees from the base x-axis and joint 2 is {q2} degrees relative to link 1. Where is the hand (x, y) in metres, to three decimals?",
                  _pair(x, y, 3), f"Absolute heading of link 2 is q1+q2 = {q1 + q2} degrees; add the two links' contributions. Using q2 alone forgets link 1's turn.", wrong, rng)


def rob_inverse(rng):
    l1, l2 = rng.choice((2, 3, 4)), rng.choice((1, 2, 3))
    q2 = rng.choice((30, 45, 60, 90, 120))
    x, y = round(l1 + l2 * math.cos(math.radians(q2)), 2), round(l2 * math.sin(math.radians(q2)), 2)
    c = (x * x + y * y - l1 * l1 - l2 * l2) / (2 * l1 * l2)
    got = math.degrees(math.acos(max(-1, min(1, c))))
    wrong = [(_n(180 - got, 1) + " degrees", "supplementary-angle"), (_n(math.degrees(math.atan2(y, x)), 1) + " degrees", "wrong-formula"),
             (_n(math.acos(max(-1, min(1, c))), 1) + " degrees", "degree-radian"), (_n(-got, 1) + " degrees", "sign")]
    return _build("robotics", f"A two-link planar arm (L1 = {l1} m, L2 = {l2} m) must put its hand at ({_n(x)}, {_n(y)}) m. Take the branch with q2 positive. What is the relative angle q2, in degrees to one decimal?",
                  _n(got, 1) + " degrees", f"cos q2 = (x^2 + y^2 - L1^2 - L2^2) / (2 L1 L2) = {_n(c, 3)}, so q2 = {_n(got, 1)} degrees. Pointing at the target (atan2) is the hand direction, not the elbow.", wrong, rng)


def rob_torque(rng):
    f, r, th = rng.choice((10, 20, 50, 80)), rng.choice((0.2, 0.4, 0.5, 0.8)), rng.choice((30, 45, 60))
    t = f * r * math.sin(math.radians(th))
    wrong = [(_n(f * r * math.cos(math.radians(th))) + " N m", "sin-cos"), (_n(f * r) + " N m", "forgot-angle"), (_n(f * math.sin(math.radians(th)) / r) + " N m", "wrong-formula")]
    return _build("robotics", f"A force of {f} N acts at the end of a {_n(r)} m arm, at {th} degrees to the arm. What torque does the joint carry?", _n(t) + " N m",
                  f"torque = r F sin(theta) = {_n(r)} x {f} x sin {th}. Only the part of the force perpendicular to the arm turns the joint.", wrong, rng)


def rob_power(rng):
    tq, rpm = rng.choice((5, 12, 20, 40)), rng.choice((30, 60, 120, 300))
    p = tq * rpm * 2 * math.pi / 60
    wrong = [(_n(tq * rpm) + " W", "unit"), (_n(tq * rpm / 60) + " W", "unit"), (_n(tq * rpm * 2 * math.pi) + " W", "unit")]
    return _build("robotics", f"A joint delivers {tq} N m at {rpm} revolutions per minute. What mechanical power is that, in watts?", _n(p) + " W",
                  f"omega = rpm x 2 pi / 60 = {_n(rpm * 2 * math.pi / 60)} rad/s, then P = torque x omega. Skipping the unit conversion is the usual loss of marks.", wrong, rng)


def rob_tool(rng):
    x, y, phi, d = rng.choice((1, 2, 3)), rng.choice((1, 2)), rng.choice((30, 45, 60, 90)), rng.choice((0.5, 1, 1.5))
    r = math.radians(phi)
    tip = _pair(x + d * math.cos(r), y + d * math.sin(r), 3)
    wrong = [(_pair(x + d, y, 3), "forgot-turn"), (_pair(x + d * math.sin(r), y + d * math.cos(r), 3), "swap"), (_pair(x - d * math.cos(r), y - d * math.sin(r), 3), "sign")]
    return _build("robotics", f"The hand origin is at ({x}, {y}) m and points {phi} degrees from the x-axis. A rigid tool extends {_n(d)} m along the hand axis. Where is the tool tip (m, three decimals)?",
                  tip, "tip = hand position + offset rotated by the hand angle. The tip depends on both the pose and the fixed offset.", wrong, rng)


def rob_dof(rng):
    n, j = rng.choice((4, 5, 6, 7, 8)), 0
    j = {4: 4, 5: 5, 6: 7, 7: 8, 8: 10}[n]
    dof = 3 * (n - 1) - 2 * j
    wrong = [(str(3 * n - 2 * j), "off-by-one"), (str(3 * (n - 1) - j), "wrong-formula"), (str(6 * (n - 1) - 5 * j), "wrong-formula")]
    return _build("robotics", f"A planar mechanism has {n} links (the ground counts as one) joined by {j} one-degree-of-freedom joints. By the planar mobility rule, how many degrees of freedom does it have?",
                  str(dof), f"DOF = 3(n - 1) - 2j = 3 x {n - 1} - 2 x {j} = {dof}. The ground link is counted in n but does not move.", wrong, rng)


def rob_branch(rng):
    """Unit 17 and 20 of the course: two inverse branches, one of them breaks a joint limit."""
    l1, l2, lim1, lim2 = 2, 1, (0, 120), (-120, 120)
    q1, q2 = rng.choice((10, 20, 30, 40, 60, 80, 100)), rng.choice((-110, -90, -60, -40, 40, 60, 90, 110))
    r = math.radians
    x, y = l1 * math.cos(r(q1)) + l2 * math.cos(r(q1 + q2)), l1 * math.sin(r(q1)) + l2 * math.sin(r(q1 + q2))
    q2b = -q2
    q1b = math.degrees(math.atan2(y, x) - math.atan2(l2 * math.sin(r(q2b)), l1 + l2 * math.cos(r(q2b))))
    ok = lambda a, b: lim1[0] <= a <= lim1[1] and lim2[0] <= b <= lim2[1]
    if ok(q1b, q2b):
        return None  # both branches allowed: not a question with one answer
    fmt = lambda a, b: f"({_n(a, 1)}, {_n(b, 1)}) degrees"
    wrong = [(fmt(q1b, q2b), "other-branch"), (fmt(q2, q1), "swap"), (fmt(-q1, -q2), "sign")]
    return _build("robotics", f"Arm L1 = 2 m, L2 = 1 m (relative q2) must reach ({_n(x, 3)}, {_n(y, 3)}) m. Limits: q1 0 to 120, q2 -120 to 120 degrees. The two branches use q2 = +/- arccos(c2). Which (q1, q2) is valid?",
                  fmt(q1, q2), f"Both branches reach the target, but the other one gives q1 = {_n(q1b, 1)} degrees, outside the limit. Check each branch against the limits before accepting it.", wrong, rng)


def rob_velocity(rng):
    l1, l2, q1, q2 = rng.choice((2, 3)), rng.choice((1, 2)), rng.choice((0, 30, 90)), rng.choice((30, 60, 90))
    w1, w2 = rng.choice((1, 2)), rng.choice((1, 2, 3))
    a, b = math.radians(q1), math.radians(q1 + q2)
    vx = -l1 * math.sin(a) * w1 - l2 * math.sin(b) * (w1 + w2)
    vy = l1 * math.cos(a) * w1 + l2 * math.cos(b) * (w1 + w2)
    sp = math.hypot(vx, vy)
    wx = -l1 * math.sin(a) * w1 - l2 * math.sin(b) * w2
    wy = l1 * math.cos(a) * w1 + l2 * math.cos(b) * w2
    wrong = [_n(math.hypot(wx, wy)) + " m/s", _n(abs(vx) + abs(vy)) + " m/s", _n(math.hypot(l1 * w1, l2 * w2)) + " m/s"]
    return _build("robotics", f"Two-link arm, L1 = {l1} m, L2 = {l2} m, at q1 = {q1} and q2 = {q2} degrees. Joint rates are {w1} and {w2} rad/s. What is the hand speed?", _n(sp) + " m/s",
                  f"Link 2 turns at q1' + q2' = {w1 + w2} rad/s in the world frame. Vx = {_n(vx)}, Vy = {_n(vy)}; speed = sqrt(Vx^2 + Vy^2).", wrong, rng)


# ---------------------------------------------------------------- database

def _db(rng, rows_e, rows_d):
    con = sqlite3.connect(":memory:")
    con.executescript("create table dept(id integer primary key, name text); create table emp(id integer primary key, dept_id integer, salary integer);")
    con.executemany("insert into dept values (?,?)", rows_d)
    con.executemany("insert into emp values (?,?,?)", rows_e)
    return con


def _tables(rng):
    depts = [(i, f"D{i}") for i in range(1, rng.choice((4, 5)) + 1)]
    emps = [(i, rng.choice([d[0] for d in depts[:-1]] + [None, None]), rng.choice((30, 40, 50, 60, 70))) for i in range(1, rng.randint(7, 11))]
    return emps, depts


def db_join(rng):
    emps, depts = _tables(rng)
    con = _db(rng, emps, depts)
    q = lambda s: con.execute(s).fetchone()[0]
    inner = q("select count(*) from emp join dept on emp.dept_id = dept.id")
    left = q("select count(*) from emp left join dept on emp.dept_id = dept.id")
    full = q("select count(*) from dept left join emp on emp.dept_id = dept.id")
    cross = len(emps) * len(depts)
    return _build("database", f"Table emp has {len(emps)} rows, {sum(e[1] is None for e in emps)} of them with dept_id NULL; dept has {len(depts)} rows. The data is: emp(dept_id) = {[e[1] for e in emps]}, dept(id) = {[d[0] for d in depts]}. How many rows does `SELECT * FROM dept LEFT JOIN emp ON emp.dept_id = dept.id` return?",
                  str(full), "A left join keeps every dept row once per matching emp, and one row with NULLs for a dept with no employees. NULL dept_id never matches.",
                  [(str(inner), "wrong-join"), (str(left), "wrong-join"), (str(cross), "wrong-join")], rng)


def db_group(rng):
    emps, depts = _tables(rng)
    con = _db(rng, emps, depts)
    k = rng.choice((1, 2))
    got = con.execute(f"select count(*) from (select dept_id from emp group by dept_id having count(*) > {k})").fetchone()[0]
    nn = con.execute(f"select count(*) from (select dept_id from emp where dept_id is not null group by dept_id having count(*) > {k})").fetchone()[0]
    c1 = con.execute("select count(distinct dept_id) from emp").fetchone()[0]
    return _build("database", f"emp rows (dept_id): {[e[1] for e in emps]}. How many rows does `SELECT dept_id FROM emp GROUP BY dept_id HAVING COUNT(*) > {k}` return?", str(got),
                  "GROUP BY puts all NULLs into one group of their own, and HAVING filters groups, not rows.", [str(nn), str(c1), str(len(emps))], rng)


def db_count(rng):
    emps, depts = _tables(rng)
    con = _db(rng, emps, depts)
    star = con.execute("select count(*) from emp").fetchone()[0]
    col = con.execute("select count(dept_id) from emp").fetchone()[0]
    dist = con.execute("select count(distinct dept_id) from emp").fetchone()[0]
    return _build("database", f"emp has dept_id values {[e[1] for e in emps]}. What does `SELECT COUNT(dept_id) FROM emp` return?", str(col),
                  "COUNT(column) skips NULLs; COUNT(*) counts rows; COUNT(DISTINCT column) counts different non-NULL values.", [(str(star), "count-star-vs-column"), (str(dist), "count-star-vs-column"), (str(star - 1), "off-by-one")], rng)


def _closure(attrs, fds):
    out = set(attrs)
    while True:
        add = {r for l, r in fds if set(l) <= out and r not in out}
        if not add:
            return out
        out |= add


def db_key(rng):
    allattrs = "ABCDE"
    fds = [("A", "B"), ("B", "C"), ("CD", "E")]
    rng.shuffle(fds)
    keys = []
    for size in range(1, 4):
        for c in itertools.combinations(allattrs, size):
            if _closure(c, fds) >= set(allattrs) and not any(set(k) < set(c) for k in keys):
                keys.append(c)
    key = "".join(keys[0])
    text = ", ".join(f"{l} -> {r}" for l, r in fds)
    wrong = ["A", "AB", "AC", "BCD", "CDE", "ABC"]
    wrong = [w for w in wrong if _closure(w, fds) < set(allattrs) or w == key]
    return _build("database", f"Relation R(A, B, C, D, E) has the functional dependencies {text}. Which attribute set is a candidate key?", key,
                  f"The closure of {key} is {''.join(sorted(_closure(key, fds)))}, all attributes, and no proper subset does it. D never appears on a right-hand side, so every key contains D.",
                  wrong, rng)


# ---------------------------------------------------------------- algorithms and data structures

def alg_loops(rng):
    n = rng.choice((6, 8, 10, 12))
    kind = rng.choice(("tri", "log", "mixed"))
    if kind == "tri":
        count, code = n * (n - 1) // 2, "for i in range(n): for j in range(i): work()"
        wrong = [n * n, n * (n + 1) // 2, n]
    elif kind == "log":
        count, code = int(math.log2(n)) + (0 if 2 ** int(math.log2(n)) == n else 1), "i = 1; while i < n: work(); i = i * 2"
        wrong = [n, n // 2, int(math.log2(n)) + 2]
    else:
        count, code = n * (int(math.log2(n)) + (0 if 2 ** int(math.log2(n)) == n else 1)), "for i in range(n): j = 1; while j < n: work(); j = j * 2"
        wrong = [n * n, n * (n // 2), n + int(math.log2(n))]
    return _build("adspl", f"With n = {n}, how many times does work() run in `{code}`?", str(count), "Count the inner executions exactly: a triangle gives n(n-1)/2, a doubling loop gives ceil(log2 n).", [str(w) for w in wrong], rng)


def alg_bsearch(rng):
    n = rng.choice((15, 31, 50, 100, 200, 1000))
    worst = math.floor(math.log2(n)) + 1
    return _build("adspl", f"Binary search on a sorted array of {n} elements. At most how many elements are compared in the worst case?", str(worst),
                  "Each comparison halves the range; the worst case is floor(log2 n) + 1 comparisons.", [str(math.ceil(math.log2(n)) + 1), str(n // 2), str(math.floor(math.log2(n)))], rng)


def alg_bst(rng):
    keys = rng.sample(range(1, 30), rng.choice((6, 7)))

    def insert(t, k):
        if t is None:
            return [k, None, None]
        t[1 if k < t[0] else 2] = insert(t[1 if k < t[0] else 2], k)
        return t

    def height(t):
        return 0 if t is None else 1 + max(height(t[1]), height(t[2]))
    root = None
    for k in keys:
        root = insert(root, k)
    h = height(root)
    s = sorted(keys)
    return _build("adspl", f"Keys {keys} are inserted, in this order, into an empty binary search tree. What is the height of the tree, counting the number of nodes on the longest root-to-leaf path?", str(h),
                  "Follow each key down: smaller goes left, larger goes right. The height depends on the insertion order, not on the set of keys.",
                  [str(h + 1), str(max(1, h - 1)), str(math.ceil(math.log2(len(keys) + 1)) if math.ceil(math.log2(len(keys) + 1)) != h else h + 2)], rng)


def alg_probe(rng):
    size = rng.choice((7, 11))
    keys = rng.sample(range(10, 60), 4)
    table, slots = [None] * size, []
    for k in keys:
        i = k % size
        while table[i] is not None:
            i = (i + 1) % size
        table[i] = k
        slots.append(i)
    chain = [(k % size + 1) % size for k in keys[-1:]]
    return _build("adspl", f"A hash table of size {size} uses h(k) = k mod {size} with linear probing. Keys {keys} are inserted in order. In which slot does the last key land?", str(slots[-1]),
                  "Hash, then step forward one slot at a time (wrapping round) until a free slot is found.", [str(keys[-1] % size), str(chain[0]), str((slots[-1] - 1) % size)], rng)


def alg_heap(rng):
    keys = rng.sample(range(1, 40), 5)
    heap = []
    for k in keys:
        heap.append(k)
        i = len(heap) - 1
        while i and heap[(i - 1) // 2] > heap[i]:
            heap[(i - 1) // 2], heap[i] = heap[i], heap[(i - 1) // 2]
            i = (i - 1) // 2
    plain = list(keys)
    return _build("adspl", f"Keys {keys} are inserted one by one into an empty min-heap stored as an array, each followed by sift-up. What is the array afterwards?", str(heap),
                  "Place the key at the end, then swap with its parent while it is smaller. The heap property only orders parents above children, not the whole array.",
                  [str(sorted(keys)), str(plain), str(sorted(keys, reverse=True))], rng)


# ---------------------------------------------------------------- neural nets and computer vision

def nn_neuron(rng):
    w, x, b = [rng.randint(-3, 3) for _ in range(3)], [rng.randint(-2, 3) for _ in range(3)], rng.randint(-4, 4)
    z = sum(a * c for a, c in zip(w, x)) + b
    return _build("nndl", f"A neuron has weights {w}, bias {b} and a ReLU activation. The input is {x}. What is its output?", str(max(0, z)),
                  f"z = w.x + b = {z}; ReLU(z) = max(0, z) = {max(0, z)}. Forgetting the bias or the clipping are the two usual slips.",
                  [(str(z if z < 0 else z + 1), "forgot-relu"), (str(sum(a * c for a, c in zip(w, x))), "forgot-bias"), (str(abs(z)), "wrong-formula")], rng)


def nn_gradient(rng):
    w, x, b, y = rng.randint(-2, 3), rng.randint(1, 4), rng.randint(-2, 2), rng.randint(-3, 5)
    pred = w * x + b
    g = 2 * (pred - y) * x
    lr = rng.choice((0.1, 0.05))
    return _build("nndl", f"A linear neuron predicts y_hat = w x + b with w = {w}, b = {b}. For x = {x}, target y = {y} and loss L = (y_hat - y)^2, what is dL/dw?", str(g),
                  f"y_hat = {pred}; dL/dw = 2 (y_hat - y) x = 2 x {pred - y} x {x} = {g}. Then one step of size {lr} moves w by {_n(-lr * g, 3)}.",
                  [(str((pred - y) * x), "forgot-factor-2"), (str(2 * (pred - y)), "forgot-input"), (str(2 * (y - pred) * x), "sign")], rng)


def nn_softmax(rng):
    z = rng.sample(range(0, 4), 3)
    e = [math.exp(v) for v in z]
    p = e[0] / sum(e)
    return _build("nndl", f"A network outputs logits {z}. What probability does softmax give the first class, to two decimals?", _n(p), "softmax_i = exp(z_i) / sum of exp(z_j). The probabilities sum to 1, and the largest logit gets the largest share but not all of it.",
                  [_n(z[0] / sum(z)), _n(1 / 3), _n(max(e) / sum(e) if e[0] != max(e) else e[0] / (sum(e) - min(e)))], rng)


def nn_params(rng):
    sizes = [rng.choice((4, 8, 10, 16)), rng.choice((5, 8, 12)), rng.choice((3, 4, 6)), rng.choice((2, 3))]
    total = sum(a * b + b for a, b in zip(sizes, sizes[1:]))
    return _build("nndl", f"A fully connected network has layers of sizes {sizes} (input, two hidden, output) with a bias in every non-input unit. How many trainable parameters does it have?", str(total),
                  "Each layer has (inputs x outputs) weights plus one bias per output unit; add the three layers.",
                  [str(sum(a * b for a, b in zip(sizes, sizes[1:]))), str(total + sizes[0]), str(sum(sizes))], rng)


def cv_conv(rng):
    n, k, p, s = rng.choice((28, 32, 64, 224)), rng.choice((3, 5, 7)), rng.choice((0, 1, 2)), rng.choice((1, 2))
    out = (n + 2 * p - k) // s + 1
    return _build("computer-vision", f"A convolution has input {n} x {n}, kernel {k} x {k}, padding {p} and stride {s}. What is the output width (floor division)?", str(out),
                  f"out = floor((n + 2p - k) / s) + 1 = floor(({n} + {2 * p} - {k}) / {s}) + 1 = {out}.", [(str((n - k) // s + 1), "forgot-padding"), (str((n + 2 * p - k) // s), "off-by-one"), (str((n + p - k) // s + 1), "padding-once")], rng)


def cv_params(rng):
    k, cin, cout = rng.choice((3, 5)), rng.choice((1, 3, 16)), rng.choice((8, 16, 32))
    total = (k * k * cin + 1) * cout
    return _build("computer-vision", f"A convolutional layer has {cout} filters of size {k} x {k}, on an input with {cin} channels, each filter with one bias. How many parameters does the layer have?", str(total),
                  f"Each filter has {k} x {k} x {cin} weights plus one bias; multiply by {cout} filters. The image size does not matter.",
                  [str(k * k * cin * cout), str((k * k + 1) * cout), str((k * k * cin + 1) * cout * cin)], rng)


def cv_field(rng):
    layers = rng.choice((2, 3, 4))
    k = rng.choice((3, 5))
    rf = 1 + layers * (k - 1)
    return _build("computer-vision", f"{layers} stacked convolutions, each {k} x {k} with stride 1 and no pooling. How wide is the receptive field of one output unit, in input pixels?", str(rf),
                  f"Each stride-1 layer adds k - 1 = {k - 1} pixels: 1 + {layers} x {k - 1} = {rf}.", [str(k * layers), str(k + layers), str(k ** layers)], rng)


def cv_patch(rng):
    patch = [[rng.randint(0, 5) for _ in range(3)] for _ in range(3)]
    kern = [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]
    val = sum(patch[i][j] * kern[i][j] for i in range(3) for j in range(3))
    flipped = sum(patch[i][j] * kern[2 - i][2 - j] for i in range(3) for j in range(3))
    return _build("computer-vision", f"Apply the Sobel x-kernel [[-1,0,1],[-2,0,2],[-1,0,1]] by element-wise product and sum (correlation) to the patch {patch}. What is the response?", str(val),
                  "Multiply each pixel by the kernel entry above it and add everything. A strong positive value means brightness rises from left to right.",
                  [str(flipped), str(sum(map(sum, patch))), str(abs(val) + 1)], rng)


# ---------------------------------------------------------------- cloud

def cloud_down(rng):
    nines, days = rng.choice(((99, "99%"), (99.9, "99.9%"), (99.99, "99.99%"))), rng.choice((30, 365))
    mins = days * 24 * 60 * (100 - nines[0]) / 100
    return _build("cloud", f"A service promises {nines[1]} availability. How many minutes of downtime per {days} days does that allow, to the nearest minute?", str(round(mins)),
                  f"Downtime = (1 - availability) x {days} x 24 x 60 minutes = {round(mins)}.", [(str(round(mins / 60)), "unit"), (str(round(mins * 10)), "wrong-formula"), (str(round(mins / 10)), "wrong-formula")], rng)


def cloud_serial(rng):
    a, b = rng.choice((0.99, 0.995, 0.999)), rng.choice((0.95, 0.98, 0.99))
    serial, parallel = a * b, 1 - (1 - a) * (1 - b)
    mode = rng.choice(("serial", "parallel"))
    ans = serial if mode == "serial" else parallel
    other = parallel if mode == "serial" else serial
    word = "both must work (in series)" if mode == "serial" else "either one is enough (redundant pair)"
    return _build("cloud", f"Two components have availability {_n(a * 100, 2)}% and {_n(b * 100, 2)}%. The system needs {word}. What is its availability, as a percentage to three decimals?", _n(ans * 100, 3) + "%",
                  "In series multiply the availabilities; for a redundant pair multiply the failure probabilities and subtract from 1.",
                  [(_n(other * 100, 3) + "%", "series-parallel"), (_n((a + b) / 2 * 100, 3) + "%", "wrong-formula"), (_n(min(a, b) * 100, 3) + "%", "wrong-formula")], rng)


def cloud_cost(rng):
    n, rate, hours, reserved = rng.choice((4, 6, 10)), rng.choice((0.1, 0.2, 0.5)), rng.choice((200, 400, 730)), rng.choice((0.4, 0.5, 0.6))
    demand = n * rate * hours
    res = demand * reserved
    return _build("cloud", f"{n} servers run {hours} hours a month at {_n(rate)} per server-hour on demand. A reserved commitment costs {int(reserved * 100)}% of the on-demand price. How much cheaper is reserved per month?", _n(demand - res),
                  f"On demand = {n} x {hours} x {_n(rate)} = {_n(demand)}; reserved = {_n(res)}; the saving is the difference, not the reserved price.", [_n(res), _n(demand), _n(demand * reserved / (1 - reserved))], rng)


# ---------------------------------------------------------------- software engineering

def _run(code):
    """Run one of our own tiny snippets and return what it printed (the truth comes from Python itself)."""
    import contextlib
    import io
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(code, {"__builtins__": {"print": print, "range": range, "len": len, "list": list, "Exception": Exception, "ValueError": ValueError, "KeyError": KeyError, "dict": dict}})
    return out.getvalue().strip().replace("\n", " ")


def se_default(rng):
    a, b, c = rng.sample(range(1, 9), 3)
    code = f"def add(x, acc=[]):\n    acc.append(x)\n    return acc\nadd({a})\nadd({b})\nprint(add({c}))"
    got = _run(code)
    return _build("dsse", f"What does this print?\n{code}", got, "The default list is created once, when the function is defined, so every call without `acc` shares it.",
                  [str([c]), str([a, b]), str([b, c])], rng)


def se_closure(rng):
    n = rng.choice((3, 4, 5))
    code = f"fs = [lambda: i for i in range({n})]\nprint([f() for f in fs])"
    got = _run(code)
    return _build("dsse", f"What does this print?\n{code}", got, "Closures capture the variable, not its value at creation; by the time they run, i has its last value.",
                  [str(list(range(n))), str([n] * n), str(list(range(1, n + 1)))], rng)


def se_finally(rng):
    fail = rng.choice(("inner", "none"))
    code = ("def go():\n    try:\n        print('a')\n        " + ("raise ValueError()\n" if fail == "inner" else "pass\n") +
            "    except ValueError:\n        print('b')\n        return 'r'\n    finally:\n        print('c')\n    print('d')\n    return 'e'\n"
            "print(go())")
    got = _run(code)
    shown = got
    return _build("dsse", f"What does this print (as one line, space separated)?\n{code}", shown,
                  ("`finally` always runs, even when the except block returns; a return inside except skips the code after the try statement." if fail == "inner" else "With no exception the except block is skipped; finally still runs before the code after the try statement."),
                  [shown.replace("c ", "").replace(" c", ""), " ".join(reversed(shown.split())), shown.replace("r", "e")], rng)


def se_git(rng):
    base, main, feat = rng.choice((2, 3, 5)), rng.choice((1, 2, 3)), rng.choice((2, 3, 4))
    return _build("dsse", f"A repository has {base} commits on main when branch feature is created. Then main gets {main} new commit(s) and feature gets {feat} of its own. How many commits does `git log main..feature` list?",
                  str(feat), "`A..B` lists commits reachable from B but not from A: only feature's own commits, not the shared history and not main's new ones.",
                  [str(feat + base), str(main), str(feat + main)], rng)


# ---------------------------------------------------------------- fact tables (conceptual items)

def facts_questions(topic, text, count, seed):
    """Conceptual multiple choice from a fact table: lines `group | member; member; member`.
    Asks "which belongs to G" and "which does NOT belong to G"; every option is a member of some group in your own table."""
    groups = {}
    for raw in text.splitlines():
        if "|" in raw and not raw.lstrip().startswith("#"):
            g, members = raw.split("|", 1)
            items = [m.strip() for m in members.split(";") if m.strip()]
            if g.strip() and len(items) >= 2:
                groups[g.strip().lstrip("- ")] = items
    rng, out, seen = random.Random(f"{topic}:facts:{seed}"), [], set()
    names = sorted(groups)
    for attempt in range(count * 8):
        if len(out) >= count or len(names) < 2:
            break
        g = rng.choice(names)
        inside = groups[g]
        outside = sorted({m for n in names if n != g for m in groups[n]} - set(inside))
        if rng.random() < 0.5 and len(outside) >= 3:
            q = _build(topic, f"Which of these belongs to: {g}?", rng.choice(inside), f"In your table, {g} = {', '.join(inside)}.", [(w, "concept-confusion") for w in rng.sample(outside, 3)], rng)
        elif len(inside) >= 3 and outside:
            q = _build(topic, f"Which of these does NOT belong to: {g}?", rng.choice(outside), f"In your table, {g} = {', '.join(inside)}; the others are its members.", [(w, "concept-confusion") for w in rng.sample(inside, 3)], rng)
        else:
            continue
        if q and q["question"] + q["answer"] not in seen:
            seen.add(q["question"] + q["answer"])
            out.append({**q, "skill": f"{topic}:facts"})
    return out


LEVEL = {"rob_power": 1, "rob_dof": 1, "db_count": 1, "alg_loops": 1, "nn_neuron": 1, "nn_params": 1, "cv_conv": 1, "cloud_down": 1,
         "rob_inverse": 3, "rob_branch": 3, "db_key": 3, "alg_bst": 3, "alg_heap": 3, "cv_field": 3, "cv_patch": 3, "se_finally": 3}  # steps and traps; the rest are 2


# Checked against the course material (robotics: position practice units 8, 17, 19, 20 and the practice exam); the rest are standard
# textbook rules not yet confirmed against the course's own convention.
VERIFIED = {"rob_forward": "robotics practice exam P3 and position practice P3/P10: relative q2, heading q1+q2, lengths to three decimals",
            "rob_inverse": "position practice unit 17: c2 = (x^2 + y^2 - L1^2 - L2^2)/(2 L1 L2), q2 = +/- arccos, angles to one decimal",
            "rob_branch": "position practice units 17 and 20: two branches, joint limits, accept the branch inside the limits",
            "rob_tool": "position practice units 8, 19, 20: tool offset l(cos phi, sin phi) added to the hand"}


def level(name):
    return LEVEL.get(name, 2)


GENERATORS = {
    "robotics": [rob_forward, rob_inverse, rob_torque, rob_power, rob_tool, rob_dof, rob_velocity, rob_branch],
    "database": [db_join, db_group, db_count, db_key],
    "adspl": [alg_loops, alg_bsearch, alg_bst, alg_probe, alg_heap],
    "nndl": [nn_neuron, nn_gradient, nn_softmax, nn_params],
    "computer-vision": [cv_conv, cv_params, cv_field, cv_patch],
    "cloud": [cloud_down, cloud_serial, cloud_cost],
    "dsse": [se_default, se_closure, se_finally, se_git],
}


def topics():
    return sorted(GENERATORS)


def make(topic, seed, which=None):
    """One question for the topic; `which` picks a generator by index, otherwise the seed does. None if the topic has no generator."""
    gens = GENERATORS.get(str(topic).lower())
    if not gens:
        return None
    rng = random.Random(f"{topic}:{seed}")
    gen = gens[which % len(gens)] if which is not None else rng.choice(gens)
    for _ in range(20):
        q = gen(rng)
        if q:
            return {**q, "skill": f"{q['topic']}:{gen.__name__}", "level": level(gen.__name__)}
    return None


def line(q):
    """The hourly.md line for a question: `topic | question | answer | explanation | wrong; wrong; wrong`."""
    clean = lambda s: str(s).replace("|", "/").replace(";", ",").replace("\n", " ⏎ ")
    return f"{q['topic']} | {clean(q['question'])} | {clean(q['answer'])} | {clean(q['explanation'])} | " + "; ".join(clean(w) for w in q["wrong"])
