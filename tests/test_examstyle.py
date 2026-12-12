import datetime as dt
import json
from types import SimpleNamespace

from lifeos import brain, examstyle

DAY = dt.date(2026, 12, 12)
SAMPLE = """Robotics: short practice examination
Time: 24 minutes. Maximum: 24 practice points.
Permitted aids: a scientific calculator and a two-page formula sheet. Select DEG for degrees.
Select exactly one answer in Task P1. A correct selection earns 3 points; an incorrect, missing or multiple selection earns 0 points.
Show calculation steps and units in P3. Report lengths to three decimal places.

TASK P1 — SINGLE CHOICE: HAND AND TOOL
3 points; suggested time: 3 minutes.
Which statement is correct? Select one answer only.
 ☐ A. The hand origin and the tool tip must always have identical coordinates.
 ☐ B. The fixed tool offset creates an additional independently moving joint.
 ☐ C. The tool tip position depends on both the hand pose and the fixed offset.
 ☐ D. Changing the hand orientation cannot change the tool tip position.

TASK P2 — SHORT ANSWER: TWO POSITION QUESTIONS
6 points; suggested time: 6 minutes.
(a) 3 points. Describe forward position analysis. State the given quantities.
(b) 3 points. Describe inverse position analysis. State the joint quantities to calculate.

TASK P3 — GUIDED CALCULATION: A PLACEMENT
15 points; suggested time: 15 minutes.
(a) 2 points. Calculate the absolute heading of link 2.
(b) 4 points. Calculate the four link contributions.
(c) 4 points. Calculate the hand coordinates. Show both sums and include units.
(d) 5 points. Calculate the hand coordinates. Explain why the hand is closer to the base.
"""


def test_learn_reads_formats_points_verbs_and_conventions():
    p = examstyle.learn(SAMPLE, {})
    assert p["formats"]["single choice"] == {"n": 1, "points": [3]}
    assert p["formats"]["guided calculation"]["points"] == [15]
    assert p["parts"] == [3, 3, 2, 4, 4, 5]
    assert p["verbs"]["calculate"] == 4 and p["verbs"]["describe"] == 2 and p["verbs"]["explain"] == 1
    assert p["minutes_per_point"] == 1.0 and p["options"] == 4
    assert p["wrong_is_zero"] is True and p["conventions"]["units"] and p["conventions"]["decimals"] == 3
    assert p["absolutes"] >= 3 and "text" not in json.dumps(p).lower()


def test_learning_twice_adds_up_and_keeps_no_exam_text():
    p = examstyle.learn(SAMPLE, examstyle.learn(SAMPLE, {}))
    assert p["verbs"]["calculate"] == 8 and p["sources"] == 2
    assert "Which statement is correct" not in json.dumps(p)


def test_frame_adds_points_and_style_without_changing_the_answer():
    p = examstyle.learn(SAMPLE, {})
    q = {"question": "A joint turns 30 degrees. What is x?", "answer": "3.46", "wrong": ["1", "2", "3"], "explanation": "e", "skill": "t:x", "tags": {}}
    f = examstyle.frame(q, p, numeric=True)
    assert f["answer"] == "3.46" and f["question"].startswith("A joint") and "(4 points)" in f["question"]
    c = examstyle.frame({**q, "answer": "x"}, p, numeric=False)
    assert "(3 points)" in c["question"] and "Select one answer only" in c["question"]
    assert examstyle.frame(q, {}, numeric=True) == q


def test_plan_scales_time_by_points():
    p = examstyle.learn(SAMPLE, {})
    assert examstyle.minutes(p, 30) == 30 and examstyle.minutes({}, 30) == 30 * 1


def test_mock_uses_the_learned_style_in_every_course(tmp_path):
    home = tmp_path
    (home / "life").mkdir()
    (home / "life" / "exam-style.json").write_text(json.dumps(examstyle.learn(SAMPLE, {})), encoding="utf-8")
    (home / "life" / "exams.md").write_text("- cloud | 2027-03-05 | 2\n- robotics | 2027-03-03 | 2\n", encoding="utf-8")
    for topic in ("database", "cloud"):
        a = SimpleNamespace(action="mock", arg=None, answers=None, topic=topic, count=4, seed=1, only=None, cause=None)
        assert brain.run(a, home, DAY) == 0
        sheet = (home / "reviews" / f"mock-{topic}-2026-12-12.md").read_text(encoding="utf-8")
        assert "points)" in sheet and "wrong, missing or multiple" in sheet and "Maximum:" in sheet


def test_units_and_rounding_rules_only_for_physical_topics():
    p = examstyle.learn(SAMPLE, {})
    assert any("decimal" in r for r in examstyle.rules(p, "robotics"))
    assert not any("decimal" in r or "units" in r for r in examstyle.rules(p, "database"))


MOODLE = """MASTERSOLUTION
QUESTION 1 OF 3
Marked out of 3.00
What are identifiers?
Select one:
Relations used to uniquely identify a database
Tables that always identify a database
Attributes of relations whose values are assigned only once
A record that occurs only once across an entire database
The correct answer is: Attributes of relations whose values are assigned only once
QUESTION 2 OF 3
Marked out of 3.00
Which statement is incorrect?
Select one:
The model is the basis for tables.
The model does not contain any keys.
The model takes constraints into account.
The model is used for design.
The correct answer is: The model does not contain any keys.
QUESTION 3 OF 3
Marked out of 8.00
Describe how a RIGHT JOIN works.
Merges all records and fills the left columns with NULL.
"""


def test_learns_the_moodle_exam_layout_with_written_tasks():
    p = examstyle.learn(MOODLE, {})
    assert p["formats"]["multiple choice"] == {"n": 2, "points": [3, 3]}
    assert p["formats"]["written"] == {"n": 1, "points": [8]}
    assert p["stems"]["what"] == 1 and p["stems"]["which"] == 1 and p["stems"]["describe"] == 1
    assert p["stem_negative"] == 1 and p["mc_n"] == 2
    assert p["abs_wrong"] >= 1 and "uniquely identify" not in json.dumps(p)
    assert examstyle.points(p, numeric=False) == 3
