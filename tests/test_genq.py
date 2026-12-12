import ast
import math
import re
from lifeos import forge, genq

SEEDS = range(120)


def _all():
    for topic in genq.topics():
        for which in range(len(genq.GENERATORS[topic])):
            for seed in SEEDS:
                yield topic, which, seed, genq.make(topic, seed, which=which)


def test_every_generator_gives_four_distinct_options_and_a_valid_hourly_line(tmp_path):
    for topic, which, seed, q in _all():
        assert q, (topic, which, seed)
        assert len({q["answer"], *q["wrong"]}) == 4, q
        good, bad = forge.check(tmp_path, [genq.line(q)])
        assert good and not bad, (q, bad)


def test_same_seed_same_question_and_different_seeds_vary():
    assert genq.make("robotics", 7) == genq.make("robotics", 7)
    assert len({genq.make("adspl", s)["question"] for s in range(40)}) > 20
    assert genq.make("history", 1) is None


def test_forward_kinematics_matches_an_independent_calculation():
    for seed in SEEDS:
        q = genq.make("robotics", seed, which=0)
        l1, l2, q1, q2 = map(float, re.findall(r"L1 = (\d+) m and L2 = (\d+) m. Joint 1 is (\d+) degrees.*?joint 2 is (\d+)", q["question"])[0])
        z = l1 * complex(math.cos(math.radians(q1)), math.sin(math.radians(q1))) + l2 * complex(math.cos(math.radians(q1 + q2)), math.sin(math.radians(q1 + q2)))
        assert q["answer"] == f"({genq._n(z.real, 3)}, {genq._n(z.imag, 3)})"


def test_inverse_kinematics_solution_reaches_the_target():
    for seed in SEEDS:
        q = genq.make("robotics", seed, which=1)
        l1, l2, x, y = map(float, re.findall(r"L1 = ([\d.]+) m, L2 = ([\d.]+) m\) must put its hand at \(([-\d.]+), ([-\d.]+)\)", q["question"])[0])
        q2 = math.radians(float(q["answer"].split()[0]))
        hx, hy = l1 + l2 * math.cos(q2), l2 * math.sin(q2)
        assert math.hypot(hx - x, hy - y) < 0.05  # the rounded target is reached by the answer


def test_gradient_agrees_with_a_finite_difference():
    for seed in SEEDS:
        q = genq.make("nndl", seed, which=1)
        w, b, x, y = map(int, re.findall(r"w = (-?\d+), b = (-?\d+)\. For x = (\d+), target y = (-?\d+)", q["question"])[0])
        loss = lambda ww: (ww * x + b - y) ** 2
        h = 1e-5
        assert abs((loss(w + h) - loss(w - h)) / (2 * h) - int(q["answer"])) < 1e-3


def test_sql_questions_agree_with_a_python_count():
    for seed in SEEDS:
        q = genq.make("database", seed, which=2)
        values = ast.literal_eval(re.search(r"values (\[.*?\])\.", q["question"]).group(1))
        assert int(q["answer"]) == sum(v is not None for v in values)
        q = genq.make("database", seed, which=0)
        emp = ast.literal_eval(re.search(r"emp\(dept_id\) = (\[.*?\]),", q["question"]).group(1))
        dept = ast.literal_eval(re.search(r"dept\(id\) = (\[.*?\])\.", q["question"]).group(1))
        assert int(q["answer"]) == sum(max(1, emp.count(d)) for d in dept)  # every dept once per match, or once with NULLs


def test_candidate_key_closure_and_heap_property():
    q = genq.make("database", 1, which=3)
    assert q["answer"] == "AD" and "AB" not in {q["answer"]}
    for seed in SEEDS:
        h = ast.literal_eval(genq.make("adspl", seed, which=4)["answer"])
        assert all(h[(i - 1) // 2] <= h[i] for i in range(1, len(h)))


def test_number_helpers():
    assert genq._n(-0.001) == "0" and genq._n(2.50) == "2.5" and genq._n(3.0) == "3"
    assert genq._same("5 W", "5.0 W") and not genq._same("5 W", "5 N m")


def test_every_question_fits_the_bot_limit():
    for topic in genq.topics():
        for seed in range(60):
            q = genq.make(topic, seed)
            assert q and len(q["question"]) <= 600, (topic, seed, len(q["question"]))
