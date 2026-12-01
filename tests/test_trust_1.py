"""Learning-trust fixes: mixed drills use every slot once, the Python grader needs one real result per case,
and the mastery figure never goes over 100 or lets one skill hide the gap in another."""
import json

import pytest

from lifeos import cockpit, drill


@pytest.mark.parametrize("kind", ["quiz", "test", "midterm", "exam"])
@pytest.mark.parametrize("seed", [1, 2, 3, 7])
def test_mixed_drill_uses_every_slot_exactly_once(kind, seed):
    count = drill.KINDS[kind]
    n_sql = count // 2 + count % 2
    mixed = drill.build(kind, "mixed", seed)
    want_sql = [q["prompt"] for q in drill.build(kind, "sql", seed)[:n_sql]]
    want_py = [q["prompt"] for q in drill.build(kind, "python", seed)[: count - n_sql]]
    assert len(mixed) == count
    assert sorted(q["prompt"] for q in mixed) == sorted(want_sql + want_py)
    assert [q["id"] for q in mixed] == [f"q{i}" for i in range(1, count + 1)]
    assert sum(q["type"] == "sql" for q in mixed) == n_sql


class _Done:
    def __init__(self, out, code=0):
        self.stdout, self.returncode, self.stderr = out, code, ""


def _grade_with(monkeypatch, out, code=0):
    q = drill.build("quiz", "python", 1)[0]
    monkeypatch.setattr(drill.subprocess, "run", lambda *a, **k: _Done(out, code))
    return q, drill._grade_python(q, "def anything(): pass")


def test_empty_result_list_does_not_pass(monkeypatch):
    ok, why = _grade_with(monkeypatch, "[]")[1]
    assert ok is False and why


def test_short_and_long_result_lists_do_not_pass(monkeypatch):
    q = drill.build("quiz", "python", 1)[0]
    right = [{"v": json.loads(json.dumps(w))} for w in q["expected"]]
    for got in (right[:-1], right + [{"v": 0}]):
        monkeypatch.setattr(drill.subprocess, "run", lambda *a, _o=json.dumps(got), **k: _Done(_o))
        assert drill._grade_python(q, "def f(): pass")[0] is False


def test_error_entry_never_matches_an_expected_none(monkeypatch):
    q = drill.build("quiz", "python", 1)[0]
    q = {**q, "expected": [None] * len(q["cases"])}
    got = json.dumps([{"e": "ValueError"}] * len(q["cases"]))
    monkeypatch.setattr(drill.subprocess, "run", lambda *a, **k: _Done(got))
    ok, why = drill._grade_python(q, "def f(): pass")
    assert ok is False and "ValueError" in why


def test_malformed_entries_and_bad_exit_code_do_not_pass(monkeypatch):
    q = drill.build("quiz", "python", 1)[0]
    n = len(q["cases"])
    for out, code in ((json.dumps([1] * n), 0), (json.dumps([{}] * n), 0), (json.dumps([{"v": 1}] * n), 1)):
        monkeypatch.setattr(drill.subprocess, "run", lambda *a, _o=out, _c=code, **k: _Done(_o, _c))
        assert drill._grade_python(q, "def f(): pass")[0] is False


def test_reference_python_answers_still_pass(tmp_path):
    qs = drill.build("test", "python", 2)
    res = drill.grade(tmp_path, "test", "python", 2, {q["id"]: q["solution"] for q in qs})
    assert res["score"] == res["total"] == 8


def _mastery(tmp_path, skills):
    return cockpit._learning_profile(tmp_path, [], [], skills, {})["mastery_pct"]


def test_mastery_is_capped_per_skill(tmp_path):
    skills = [{"skill": "A", "level": 5, "target": 3}, {"skill": "B", "level": 0, "target": 3}]
    assert _mastery(tmp_path, skills) == 50


def test_mastery_never_exceeds_100_and_handles_no_skills(tmp_path):
    assert _mastery(tmp_path, [{"skill": "A", "level": 9, "target": 3}]) == 100
    assert _mastery(tmp_path, []) == 0
    assert _mastery(tmp_path, [{"skill": "A", "level": 2, "target": 4}, {"skill": "B", "level": 4, "target": 4}]) == 75
