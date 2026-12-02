import json

import pytest

from lifeos import drill, drillui, numdrill


def test_subjects_include_neural_and_vision_but_mixed_stays_sql_python():
    assert "neural" in drill.SUBJECTS and "vision" in drill.SUBJECTS
    kinds = {q["type"] for q in drill.build("exam", "mixed", 3)}
    assert kinds == {"sql", "python"}


@pytest.mark.parametrize("subject", ["neural", "vision", "robotics", "cloud"])
def test_numeric_drill_has_fixed_size_hides_answers_and_is_seeded(tmp_path, subject):
    a = drill.new_drill(tmp_path, "test", subject, seed=11)
    assert len(a["questions"]) == 8 and {q["type"] for q in a["questions"]} == {"num"}
    text = json.dumps(a)
    assert "answer" not in text and "solution" not in text
    assert a == drill.new_drill(tmp_path, "test", subject, seed=11)
    assert a != drill.new_drill(tmp_path, "test", subject, seed=12)


@pytest.mark.parametrize("subject", ["neural", "vision", "robotics", "cloud"])
def test_reference_numbers_score_full_marks_for_many_seeds(tmp_path, subject):
    for seed in range(1, 25):
        qs = drill.build("exam", subject, seed)
        res = drill.grade(tmp_path, "exam", subject, seed, {q["id"]: str(q["answer"]) for q in qs})
        assert res["score"] == res["total"] == 20, (seed, [i for i in res["items"] if not i["ok"]])


def test_every_topic_appears_in_a_large_drill():
    topics = {q["topic"] for q in drill.build("exam", "vision", 1)}
    assert len(topics) >= 7
    assert len({q["topic"] for q in drill.build("exam", "neural", 1)}) >= 7


def test_formulas_against_hand_worked_values():
    assert numdrill.conv_out(32, 3, 1, 1) == 32 and numdrill.conv_out(28, 5, 2, 0) == 12
    assert numdrill.conv_params(3, 3, 16) == 448
    assert numdrill.receptive_field(3, 3) == 7
    assert numdrill.iou((0, 0, 4, 4), (2, 2, 6, 6)) == pytest.approx(4 / 28)
    assert numdrill.f1(8, 2, 4) == pytest.approx(16 / 22)
    assert numdrill.dense_params(784, 128) == 100480
    assert numdrill.softmax_p([1, 2, 3], 2) == pytest.approx(0.6652409557748219)
    assert numdrill.sigmoid(0) == 0.5


def test_grader_accepts_rounding_but_not_a_different_number(tmp_path):
    qs = drill.build("quiz", "neural", 4)
    q = next(x for x in qs if x["dp"] > 0)
    want = q["answer"]
    ok, _ = drill._grade_num(q, f"{want:.{q['dp']}f}")
    assert ok
    ok, note = drill._grade_num(q, str(want + 10 ** -(q["dp"] - 1) * 3 + 1))
    assert not ok and note


def test_integer_answers_are_exact_and_junk_is_explained():
    q = {"answer": 100480, "dp": 0}
    assert drill._grade_num(q, "100480")[0] and drill._grade_num(q, " 100,480 ".replace(",", ""))[0]
    assert not drill._grade_num(q, "100481")[0]
    ok, note = drill._grade_num(q, "about a lot")
    assert not ok and "number" in note
    assert not drill._grade_num(q, "nan")[0] and not drill._grade_num(q, "inf")[0]
    assert drill._grade_num(q, "")[1] == "No answer."


def test_wrong_numeric_answer_returns_worked_solution_and_logs_topic(tmp_path):
    qs = drill.build("quiz", "vision", 2)
    res = drill.grade(tmp_path, "quiz", "vision", 2, {qs[0]["id"]: "-999"})
    first = res["items"][0]
    assert not first["ok"] and first["correction"] == qs[0]["solution"] and qs[0]["solution"].strip()
    assert qs[0]["topic"] in drill.weak_topics(tmp_path)


def test_missed_numeric_topics_come_first_next_time(tmp_path):
    missed = {q["topic"] for q in drill.build("quiz", "neural", 5)}
    res = drill.grade(tmp_path, "quiz", "neural", 5, {})
    assert res["score"] == 0
    again = drill.new_drill(tmp_path, "quiz", "neural", seed=6)["questions"]
    assert {q["topic"] for q in again} == missed


def test_cockpit_ui_offers_both_subjects_and_a_single_line_number_box():
    js = drillui.DRILL_JS
    assert "'neural'" in js and "'vision'" in js
    assert "type=\"text\"" in js and "inputmode=\"decimal\"" in js


def test_robotics_and_cloud_are_offered_and_mixed_stays_sql_python():
    assert "robotics" in drill.SUBJECTS and "cloud" in drill.SUBJECTS
    js = drillui.DRILL_JS
    assert "'robotics'" in js and "'cloud'" in js
    assert {q["type"] for q in drill.build("exam", "mixed", 3)} == {"sql", "python"}


def test_robotics_and_cloud_cover_many_topics():
    for subject in ("robotics", "cloud"):
        assert len({q["topic"] for q in drill.build("exam", subject, 1)}) >= 7, subject


def test_robotics_formulas_against_hand_worked_values():
    assert numdrill.fk_x(2, 1, 0, 90) == pytest.approx(2.0)
    assert numdrill.fk_x(1, 1, 90, 90) == pytest.approx(-1.0)
    assert numdrill.diff_drive(0.4, 0.6, 0.5) == pytest.approx((0.5, 0.4))
    assert numdrill.pid(2, 1, 3, 4, 5, -2) == 2 * 4 + 1 * 5 + 3 * -2
    assert numdrill.rotate_x(1, 0, 90) == pytest.approx(0, abs=1e-9)
    assert numdrill.kalman_gain(2, 2) == pytest.approx(0.5)


def test_cloud_formulas_against_hand_worked_values():
    assert numdrill.monthly_cost(3, 0.1) == pytest.approx(219.0)
    assert numdrill.series_availability([99.9, 99.9]) == pytest.approx(99.8001)
    assert numdrill.parallel_availability(99.0, 2) == pytest.approx(99.99)
    assert numdrill.downtime_minutes(99.9) == pytest.approx(43.2)
    assert numdrill.transfer_seconds(10, 1000) == pytest.approx(80.0)
    assert numdrill.instances_needed(950, 200) == 5
    assert numdrill.subnet_hosts(24) == 251
