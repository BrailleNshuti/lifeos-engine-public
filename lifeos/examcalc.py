"""Exam calculations with fresh numbers: reliability, DevOps and code metrics, schedules, estimates, earned value, table counts.

Each generator takes a random.Random and returns {name, lesson, prompt, answer, dp, solution}: the numbers are new every time,
so the supply never runs out, and the worked solution is shown after the answer. The formulas are the standard ones the course
lessons teach (the `lesson` field names the lesson code); the lesson text, not this file, is the source to check them against.
Standard library only, no model, no network, imports nothing from the package."""
import math
import random
import re


def mtbf(window, downtime, failures):
    return (window - downtime) / failures


def network(a, b, c, d, e, f):
    """A; B and C after A; D after B; E after C; F after D and E: (duration, float of B, C, D, E)."""
    upper, lower = a + b + d + f, a + c + e + f
    dur = max(upper, lower)
    return dur, {"B": dur - upper, "C": dur - lower, "D": dur - upper, "E": dur - lower}


def pert(o, m, p):
    return (o + m + p) / 3, (o + 4 * m + p) / 6, (p - o) / 6


def evm(bac, pv, ev, ac):
    return {"CV": ev - ac, "SV": ev - pv, "CPI": ev / ac, "SPI": ev / pv, "EAC": round(bac * ac / ev, 6)}


def halstead(ops, operands, unique_ops, unique_operands):
    length, vocab = ops + operands, unique_ops + unique_operands
    return length, vocab, length * math.log2(vocab)


def tables_for_inheritance(subclasses):
    return {"single table": 1, "joined subclass": subclasses + 1, "table per class": subclasses}


def _q(name, lesson, prompt, answer, dp, solution):
    return {"name": name, "lesson": lesson, "prompt": prompt, "answer": round(answer, dp) if dp else int(round(answer)), "dp": dp,
            "solution": solution}


def _mtbf(r):
    window, down, fails = r.choice([24, 48, 72, 96, 168]), r.randint(1, 8), r.randint(2, 7)
    v = mtbf(window, down, fails)
    return _q("mtbf", "de-02", f"A pipeline is watched for {window} h. It is down for {down} h in total and fails {fails} times. "
              "What is the MTBF in hours? Round to 2 decimals.", v, 2,
              f"MTBF = operational time / failures = ({window} - {down}) / {fails} = {v:.2f} h. Higher is better.")


def _rocof(r):
    fails, hours = r.randint(2, 12), r.choice([100, 150, 200, 250, 400, 500])
    v = fails / hours
    return _q("rocof", "de-02", f"A workflow fails {fails} times in {hours} running hours. What is its ROCOF (failures per hour)? Round to 3 decimals.",
              v, 3, f"ROCOF = failures / running time = {fails} / {hours} = {v:.3f}, about {v * 100:.1f} failures per 100 h. Lower is better.")


def _pofod(r):
    fails, reqs = r.randint(1, 30), r.choice([500, 1000, 2000, 5000, 10000])
    v = fails / reqs
    return _q("pofod", "de-02", f"A service gets {reqs} requests and {fails} of them fail. What is the POFOD? Round to 4 decimals.",
              v, 4, f"POFOD = failed requests / requests = {fails} / {reqs} = {v:.4f}: it fails on about 1 in {round(1 / v)} requests.")


def _uptime(r):
    window, down = r.choice([24, 72, 168, 720]), r.randint(1, 12)
    v = 100 * (window - down) / window
    return _q("uptime", "de-03", f"In a window of {window} h a system was down for {down} h. What share of the time was it up, in %? Round to 2 decimals.",
              v, 2, f"Uptime = operational time / total time = ({window} - {down}) / {window} = {v:.2f} %.")


def _cfr(r):
    deploys = r.randint(20, 120)
    failed = r.randint(1, deploys // 3)
    v = 100 * failed / deploys
    band = "elite (0-15 %)" if v <= 15 else "not elite (elite is 0-15 %)"
    return _q("change failure rate", "de-18", f"{deploys} production deployments, {failed} of them needed a hotfix. What is the change failure rate in %? "
              "Round to 1 decimal.", v, 1, f"CFR = failed deployments / all deployments = {failed} / {deploys} = {v:.1f} %: {band}.")


def _coverage(r):
    total = r.choice([400, 800, 1200, 2500, 4000])
    run = r.randint(total // 4, total - 1)
    v = 100 * run / total
    return _q("code coverage", "de-18", f"Tests execute {run} of the {total} lines of a component. What is the code coverage in %? Round to 1 decimal.",
              v, 1, f"Coverage = lines executed in tests / lines in the component x 100 = {run} / {total} x 100 = {v:.1f} %.")


def _density(r):
    kloc, bugs = r.choice([4, 8, 12.5, 20, 40]), r.randint(3, 90)
    v = bugs / kloc
    return _q("defect density", "de-18", f"A release has {kloc * 1000:g} lines and {bugs} confirmed bugs. "
              "What is the defect density per KLOC? Round to 2 decimals.", v, 2,
              f"Defect density = bugs / size in KLOC = {bugs} / {kloc:g} = {v:.2f} per 1,000 lines.")


def _cc(r):
    nodes = r.randint(5, 14)
    edges = nodes - 1 + r.randint(1, 6)
    v = edges - nodes + 2
    return _q("cyclomatic complexity", "de-18", f"A flow graph has {edges} edges and {nodes} nodes. What is the cyclomatic complexity?",
              v, 0, f"CC = E - N + 2 = {edges} - {nodes} + 2 = {v}; you need {v} tests for full branch coverage.")


def _halstead(r):
    uo, ud = r.randint(2, 6), r.randint(2, 8)
    o, d = uo + r.randint(0, 6), ud + r.randint(0, 8)
    length, vocab, v = halstead(o, d, uo, ud)
    return _q("halstead volume", "de-18", f"Code has {o} operators ({uo} unique) and {d} operands ({ud} unique). What is the Halstead volume? "
              "Round to 1 decimal.", v, 1, f"Length = {o} + {d} = {length}; vocabulary = {uo} + {ud} = {vocab}; HV = {length} x log2({vocab}) = {v:.1f}.")


def _durations(r):
    while True:
        a, b, c, d, e, f = (r.randint(1, 9) for _ in range(6))
        if a + b + d != a + c + e:
            return a, b, c, d, e, f


def _net_text(a, b, c, d, e, f):
    return f"A {a} days; B {b} after A; C {c} after A; D {d} after B; E {e} after C; F {f} after D and E (all finish-to-start)."


def _duration(r):
    x = _durations(r)
    dur, _ = network(*x)
    a, b, c, d, e, f = x
    return _q("project duration", "itp-04", f"{_net_text(*x)} What is the shortest project duration in days?", dur, 0,
              f"Paths: A-B-D-F = {a + b + d + f}, A-C-E-F = {a + c + e + f}. The longest is the critical path: {dur} days.")


def _float(r):
    x = _durations(r)
    dur, fl = network(*x)
    name = r.choice([k for k, v in fl.items() if v > 0])
    a, b, c, d, e, f = x
    return _q("float", "itp-04", f"{_net_text(*x)} How many days of float does activity {name} have?", fl[name], 0,
              f"Paths: A-B-D-F = {a + b + d + f}, A-C-E-F = {a + c + e + f}; project {dur} days. {name} is on the shorter path, "
              f"so its float = {dur} - {dur - fl[name]} = {fl[name]} days (latest start - earliest start).")


def _ompv(r):
    o = r.randint(1, 8)
    m = o + r.randint(1, 6)
    return o, m, m + r.randint(2, 15)


def _triangular(r):
    o, m, p = _ompv(r)
    v = pert(o, m, p)[0]
    return _q("triangular estimate", "itp-05", f"O {o}, M {m}, P {p} days. What is the triangular three-point estimate? Round to 2 decimals.",
              v, 2, f"E = (O + M + P) / 3 = ({o} + {m} + {p}) / 3 = {v:.2f} days.")


def _beta(r):
    o, m, p = _ompv(r)
    v = pert(o, m, p)[1]
    return _q("beta estimate", "itp-05", f"O {o}, M {m}, P {p} days. What is the beta (PERT) estimate? Round to 2 decimals.",
              v, 2, f"E = (O + 4M + P) / 6 = ({o} + {4 * m} + {p}) / 6 = {v:.2f} days.")


def _sd(r):
    o, m, p = _ompv(r)
    v = pert(o, m, p)[2]
    return _q("pert deviation", "itp-05", f"O {o}, M {m}, P {p} days. What is the PERT standard deviation? Round to 2 decimals.",
              v, 2, f"SD = (P - O) / 6 = ({p} - {o}) / 6 = {v:.2f} days.")


def _evm_numbers(r):
    bac = r.choice([80, 100, 120, 150, 200, 250]) * 1000
    pv = round(bac * r.choice([0.3, 0.4, 0.5, 0.6]))
    return bac, pv, round(pv * r.choice([0.7, 0.75, 0.8, 0.9, 1.1, 1.2])), round(pv * r.choice([0.6, 0.8, 0.9, 1.0, 1.2]))


def _evm(r, which):
    bac, pv, ev, ac = _evm_numbers(r)
    m = evm(bac, pv, ev, ac)
    dp = 2 if which in ("CPI", "SPI") else 0
    how = {"CV": f"CV = EV - AC = {ev:,} - {ac:,} = {m['CV']:,}", "SV": f"SV = EV - PV = {ev:,} - {pv:,} = {m['SV']:,}",
           "CPI": f"CPI = EV / AC = {ev:,} / {ac:,} = {m['CPI']:.2f}", "SPI": f"SPI = EV / PV = {ev:,} / {pv:,} = {m['SPI']:.2f}",
           "EAC": f"EAC = BAC / CPI = {bac:,} / ({ev:,} / {ac:,}) = {m['EAC']:,.0f}"}[which]
    tail = " Below 1 or negative is bad." if which != "EAC" else ""
    return _q(f"evm {which.lower()}", "itp-06", f"BAC {bac:,}, PV {pv:,}, EV {ev:,}, AC {ac:,}. What is the {which}?"
              + (" Round to 2 decimals." if dp else " Round to a whole number."), m[which], dp, how + "." + tail)


def _inheritance(r):
    k = r.randint(2, 5)
    strategy = r.choice(["single table", "joined subclass", "table per class"])
    v = tables_for_inheritance(k)[strategy]
    return _q("inheritance tables", "db-09", f"An abstract superclass has {k} concrete subclasses. How many tables does the {strategy} strategy need?",
              v, 0, f"Single table = 1; joined subclass = superclass table + one per subclass = {k + 1}; table per class = one per concrete class = {k}. "
              f"So {strategy}: {v}.")


def _nm_tables(r):
    entities, nm, one_n = r.randint(2, 6), r.randint(1, 3), r.randint(0, 3)
    v = entities + nm
    return _q("tables after mapping", "db-08", f"An ER model has {entities} entity types, {nm} N:M relationships and {one_n} 1:N relationships. "
              "How many tables does the relational model need?", v, 0,
              f"One table per entity type ({entities}) plus one link table per N:M relationship ({nm}); a 1:N becomes a foreign key, "
              f"no table: {v}.")


def _cross(r):
    a, b = r.randint(3, 40), r.randint(3, 40)
    return _q("cartesian product", "db-11", f"Table A has {a} rows and table B has {b}. How many rows does FROM A, B return when the WHERE "
              "condition is forgotten?", a * b, 0, f"Without a join condition every row of A meets every row of B: {a} x {b} = {a * b}.")


GENERATORS = {g(random.Random(0))["name"]: g for g in (
    _mtbf, _rocof, _pofod, _uptime, _cfr, _coverage, _density, _cc, _halstead, _duration, _float, _triangular, _beta, _sd,
    lambda r: _evm(r, "CV"), lambda r: _evm(r, "SV"), lambda r: _evm(r, "CPI"), lambda r: _evm(r, "SPI"), lambda r: _evm(r, "EAC"),
    _inheritance, _nm_tables, _cross)}
COURSE = {"db": "database", "de": "data-engineering", "itp": "it-project-mgmt", "ita": "it-architecture"}


def make(name, seed):
    return GENERATORS[name](random.Random(f"calc:{name}:{seed}"))


def course_of(q):
    return COURSE.get(q["lesson"].split("-")[0])


def number(text):
    """The first number in a reply: `120,000` and `120000` are the same, `0,83` is 0.83; None when there is none."""
    m = re.search(r"-?\d[\d,.]*", str(text))
    if not m:
        return None
    raw = m.group(0).rstrip(".,")
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", raw):
        raw = raw.replace(",", "")
    raw = raw.replace(",", ".")
    try:
        return float(raw)
    except ValueError:
        return None


def check(q, text):
    """Right when within one unit of the last decimal asked for, or within 0.5 % of the exact value."""
    got = number(text)
    if got is None:
        return False
    target = float(q["answer"])
    return abs(got - target) <= 10 ** -q["dp"] + 1e-9 or (target and abs(got - target) / abs(target) <= 0.005)
