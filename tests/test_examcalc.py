"""Exam calculations made from a seed: fresh numbers each time, a worked solution, rounding tolerance. Generic formulas only."""
import pytest

from lifeos import examcalc


@pytest.mark.parametrize("name", sorted(examcalc.GENERATORS))
def test_every_generator_gives_a_task_its_own_answer_passes_and_a_far_answer_fails(name):
    for seed in range(40):
        q = examcalc.make(name, seed)
        assert q["prompt"] and q["solution"] and q["lesson"] and q["name"] == name
        assert examcalc.check(q, str(q["answer"]))
        assert not examcalc.check(q, str(q["answer"] * 3 + 7))


def test_two_seeds_give_different_numbers():
    assert len({examcalc.make("mtbf", s)["prompt"] for s in range(20)}) > 10


def test_known_values_from_the_lesson_examples():
    assert examcalc.mtbf(24, 2, 3) == pytest.approx(7.333, abs=1e-3)
    assert examcalc.network(3, 4, 2, 5, 3, 2) == (14, {"B": 0, "C": 4, "D": 0, "E": 4})
    assert examcalc.pert(4, 6, 14) == (8, 7, pytest.approx(10 / 6))
    assert examcalc.evm(100000, 40000, 30000, 36000) == {"CV": -6000, "SV": -10000, "CPI": pytest.approx(0.8333, abs=1e-4),
                                                          "SPI": 0.75, "EAC": 120000}
    assert examcalc.halstead(2, 4, 2, 3)[2] == pytest.approx(13.93, abs=0.01)
    assert examcalc.tables_for_inheritance(2) == {"single table": 1, "joined subclass": 3, "table per class": 2}


def test_answers_with_units_commas_and_rounding_are_read():
    q = {"answer": 120000, "dp": 0}
    assert examcalc.check(q, "EAC = 120,000 EUR") and examcalc.check(q, "120000") and not examcalc.check(q, "12,000")
    q = {"answer": 0.83, "dp": 2}
    assert examcalc.check(q, "0.83") and examcalc.check(q, "0,83") and examcalc.check(q, "0.833") and not examcalc.check(q, "0.9")
    q = {"answer": 17.3, "dp": 1}
    assert examcalc.check(q, "17.3 %") and examcalc.check(q, "about 17.31%") and not examcalc.check(q, "no idea")
