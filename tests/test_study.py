"""Tests for the local-first source → question → practice → exam pipeline."""
import json
import shutil

import pytest

from lifeos import study, studyevidence
from lifeos.cli import main


@pytest.fixture
def home(tmp_path, demo):
    target = tmp_path / "home"
    shutil.copytree(demo, target)
    return target


def seed_source(home):
    source = home / "learning" / "sources" / "python-basics.md"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(
        """---
title: Python Basics
subject: Python
---
# Python Basics

## Functions
Functions package reusable behavior. Parameters are inputs and return values are outputs.

## Exceptions
Exceptions separate the normal path from error handling. Catch only errors you can handle.

Q: What does a return statement do?
A: It ends the function call and sends a value to the caller.
Key points: ends the function call | sends a value | caller
""",
        encoding="utf-8",
    )
    key = home / "learning" / "sources" / "python-basics-key.md"
    key.write_text("# Hidden answer key\n", encoding="utf-8")
    return source


def test_note_library_excludes_keys_and_saves_guarded_note(home):
    seed_source(home)
    note = study.save_note(home, "Joins", "SQL", "## Inner join\nAn inner join keeps matching rows.")
    assert note.relative_to(home).as_posix() == "learning/sources/sql--joins.md"
    sources = study.list_sources(home, include_content=True)
    paths = {row["path"] for row in sources}
    assert "learning/sources/python-basics.md" in paths
    assert "learning/sources/python-basics-key.md" not in paths
    assert "learning/sources/sql--joins.md" in paths
    assert next(row for row in sources if row["path"].endswith("sql--joins.md"))["content"].startswith("# Joins")

    with pytest.raises(study.StudyError, match="privacy guard"):
        study.save_note(home, "Secret", "test", "synthetic token: " + "ghp_" + ("A" * 36))
    with pytest.raises(study.StudyError, match="already exists"):
        study.save_note(home, "Joins", "SQL", "duplicate")


def test_grounded_bank_requires_human_verification_before_practice(home):
    source = seed_source(home)
    target = study.write_question_bank(home, source.relative_to(home).as_posix())
    bank = json.loads(target.read_text(encoding="utf-8"))
    assert bank["questions"]
    assert {q["trust"] for q in bank["questions"]} == {"grounded"}
    first = bank["questions"][0]
    assert first["citation"].startswith("learning/sources/python-basics.md:L")
    assert ":L13-L14" in first["citation"]

    snapshot = study.study_snapshot(home)
    assert snapshot["due_count"] == 0
    assert all("answer" not in q for row in snapshot["banks"] for q in row["questions"])
    with pytest.raises(study.StudyError, match="verified or trusted"):
        study.record_attempt(home, first["id"], "good")

    review = study.get_question_for_review(home, first["id"])
    assert review["trust"] == "grounded" and review["answer"]

    verified = study.set_question_trust(home, target.relative_to(home).as_posix(), first["id"], "verified")
    assert verified["trust"] == "verified"
    answer = study.get_question_answer(home, first["id"])
    assert answer["answer"] and answer["citation"]
    attempt = study.record_attempt(home, first["id"], "good", elapsed_seconds=42)
    assert attempt["interval_days"] == 4 and attempt["elapsed_seconds"] == 42
    assert study.study_snapshot(home)["due_count"] == 0


def test_verification_refuses_stale_source_and_exam_writes_separate_key(home):
    source = seed_source(home)
    target = study.write_question_bank(home, source.relative_to(home).as_posix())
    bank = json.loads(target.read_text(encoding="utf-8"))
    source.write_text(source.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8")
    with pytest.raises(study.StudyError, match="Source changed"):
        study.set_question_trust(home, target.relative_to(home).as_posix(), bank["questions"][0]["id"], "verified")

    target.unlink()
    target = study.write_question_bank(home, source.relative_to(home).as_posix())
    bank = json.loads(target.read_text(encoding="utf-8"))
    for question in bank["questions"][:2]:
        study.set_question_trust(home, target.relative_to(home).as_posix(), question["id"], "verified")
    result = study.compose_exam(home, title="Python Check", subject="python", count=2, minutes=20)
    exam = result["exam_path"].read_text(encoding="utf-8")
    key = result["key_path"].read_text(encoding="utf-8")
    assert "Your answer:" in exam and "Functions package" not in exam
    assert "answer key" in key.lower() and result["question_count"] == 2
    assert result["exam_path"].parent.name == "reviews"
    assert result["key_path"].parent.name == "exam-keys"


def test_study_paths_and_ratings_are_strict(home):
    with pytest.raises(study.StudyError, match="allowed"):
        study.build_question_candidates(home, "../rules.md")
    with pytest.raises(study.StudyError, match="integers"):
        study.compose_exam(home, count="many")
    with pytest.raises(study.StudyError, match="Rating"):
        study.record_attempt(home, "missing", "perfect")


def test_study_cli_lists_sources_and_builds_bank(home, capsys):
    source = seed_source(home)
    assert main(["--home", str(home), "study", "sources"]) == 0
    assert "python-basics.md" in capsys.readouterr().out
    assert main(["--home", str(home), "study", "bank", source.relative_to(home).as_posix()]) == 0
    assert "learning/question-banks/" in capsys.readouterr().out.replace("\\", "/")


def test_curriculum_refresh_answer_scoring_gaps_and_streak(home):
    source = seed_source(home)
    curriculum_dir = home / "learning" / "curricula"
    curriculum_dir.mkdir(parents=True, exist_ok=True)
    (curriculum_dir / "python.json").write_text(json.dumps({
        "schema_version": 1, "id": "python", "title": "Python", "skill": "Python engineering",
        "steps": [{"id": "py-01", "title": "Functions", "source_path": source.relative_to(home).as_posix(),
                   "outcomes": ["Explain return values"]}],
    }), encoding="utf-8")

    curricula = study.list_curricula(home)
    assert curricula[0]["steps"][0]["source_path"] == "learning/sources/python-basics.md"
    refreshed = study.refresh_question_banks(home, "python")
    assert refreshed["created"] == 1 and refreshed["needs_verification"] >= 1
    bank_path = home / refreshed["paths"][0]
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    question = next(q for q in bank["questions"] if q.get("key_points"))
    study.set_question_trust(home, refreshed["paths"][0], question["id"], "verified")

    result = study.submit_answer(home, question["id"], "It ends the function call and sends a value back to the caller.", 18)
    assert result["recorded"] is True
    assert result["evaluation"]["score"] == 1.0
    snapshot = study.study_snapshot(home)
    assert snapshot["attempt_count"] == 1 and snapshot["streak"]["current"] == 1
    assert snapshot["curricula"][0]["progress_pct"] == 100
    assert all("response" not in gap for gap in snapshot["gaps"])


def test_submit_answer_records_missing_concepts_without_exporting_response(home):
    source = seed_source(home)
    bank_path = study.write_question_bank(home, source.relative_to(home).as_posix())
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    question = next(q for q in bank["questions"] if q.get("key_points"))
    study.set_question_trust(home, bank_path.relative_to(home).as_posix(), question["id"], "verified")
    result = study.submit_answer(home, question["id"], "It only sends something somewhere.")
    assert result["recorded"] is True and result["evaluation"]["missing_concepts"]
    assert result["source_path"] == source.relative_to(home).as_posix()
    assert result["answer"] in result["source_excerpt"]
    next_review = study.study_snapshot(home)["upcoming_reviews"][0]
    assert next_review["date"] == result["attempt"]["due"] and next_review["count"] == 1
    raw = (home / "logs" / "study-attempts.jsonl").read_text(encoding="utf-8")
    assert "It only sends" in raw
    snapshot_text = json.dumps(study.study_snapshot(home))
    assert "It only sends" not in snapshot_text


def test_evidence_audit_detects_stale_sources_and_tracks_verified_concepts(home):
    source = seed_source(home)
    curriculum_dir = home / "learning" / "curricula"
    curriculum_dir.mkdir(parents=True, exist_ok=True)
    (curriculum_dir / "python.json").write_text(json.dumps({
        "schema_version": 1, "id": "python", "title": "Python",
        "steps": [{"id": "py-01", "title": "Python basics",
                   "source_path": source.relative_to(home).as_posix(),
                   "outcomes": ["Explain functions and exceptions"]}],
    }), encoding="utf-8")
    bank_path = study.write_question_bank(home, source.relative_to(home).as_posix())
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    function_question = next(q for q in bank["questions"] if "Functions" in q["prompt"])
    assert function_question["tags"] == ["functions"]
    study.set_question_trust(home, bank_path.relative_to(home).as_posix(), function_question["id"], "verified")
    legacy = json.loads(bank_path.read_text(encoding="utf-8"))
    next(q for q in legacy["questions"] if q["id"] == function_question["id"])["tags"] = []
    bank_path.write_text(json.dumps(legacy), encoding="utf-8")  # old banks had no concept tags

    audit = study.evidence_audit(home)
    assert audit["status"] == "ready"
    assert audit["verified_questions"] == 1
    course = audit["curricula"][0]
    assert course["concept_count"] == 2
    assert course["verified_concepts"] == 1
    assert course["missing_concepts"] == ["exceptions"]

    source.write_text(source.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8")
    stale = study.evidence_audit(home)
    assert stale["status"] == "blocked"
    assert stale["stale_banks"] == [bank_path.relative_to(home).as_posix()]
    assert stale["ready_for_exam"] is False
    with pytest.raises(study.StudyError, match="Source changed"):
        study.get_question_answer(home, function_question["id"])
    with pytest.raises(study.StudyError, match="Source changed"):
        study.submit_answer(home, function_question["id"], "A real recall attempt.")
    assert study.study_snapshot(home)["due_count"] == 0
    with pytest.raises(study.StudyError, match="Only 0 verified"):
        study.compose_exam(home, title="Blocked exam", count=1)
    refreshed = study.refresh_question_banks(home, "python")
    assert refreshed["created"] == 1
    assert study.refresh_question_banks(home, "python")["skipped"] == 1
    current = home / refreshed["paths"][0]
    question = json.loads(current.read_text(encoding="utf-8"))["questions"][0]
    study.set_question_trust(home, refreshed["paths"][0], question["id"], "verified")
    assert study.compose_exam(home, title="Current exam", count=1)["question_count"] == 1


def test_evidence_audit_rejects_a_citation_that_does_not_support_the_answer(home):
    source = seed_source(home)
    bank_path = study.write_question_bank(home, source.relative_to(home).as_posix())
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    bank["questions"][0]["answer"] = "A fabricated answer absent from the source."
    bank["questions"][0]["trust"] = "verified"
    bank_path.write_text(json.dumps(bank), encoding="utf-8")

    audit = study.evidence_audit(home)
    assert audit["status"] == "blocked"
    assert audit["unsupported_answers"] == [bank["questions"][0]["id"]]
    assert audit["verified_questions"] == 0
    assert any("not supported" in problem for problem in audit["problems"])
    with pytest.raises(ValueError, match="not supported"):
        studyevidence.assert_question(home, bank["questions"][0])


def test_study_audit_cli_returns_nonzero_only_when_evidence_is_broken(home, capsys):
    source = seed_source(home)
    study.write_question_bank(home, source.relative_to(home).as_posix())
    assert main(["--home", str(home), "study", "audit"]) == 0
    assert "evidence audit: ready" in capsys.readouterr().out
    source.write_text(source.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8")
    assert main(["--home", str(home), "study", "audit"]) == 1
    assert "stale bank" in capsys.readouterr().out


@pytest.mark.parametrize("original,edited", [("-1", "1"), ("x > 0", "x < 0"), ("deadlock", "lock"), ("value", "")])
def test_evidence_preserves_operators_and_answer_boundaries(home, original, edited):
    source = study.save_note(home, "Example", "Example", f"Q: What is the recorded value?\nA: {original}")
    question = study.build_question_candidates(home, source.relative_to(home).as_posix())["questions"][0]
    question["answer"] = edited
    with pytest.raises(ValueError, match="not supported"):
        studyevidence.assert_question(home, question)


def test_evidence_rejects_an_edited_rubric(home):
    source = seed_source(home)
    question = study.build_question_candidates(home, source.relative_to(home).as_posix())["questions"][0]
    question["key_points"] = ["invented criterion"]
    with pytest.raises(ValueError, match="rubric"):
        studyevidence.assert_question(home, question)


def test_missing_course_source_stays_visible(home):
    root = home / "learning" / "curricula"
    root.mkdir(parents=True, exist_ok=True)
    (root / "alpha.json").write_text(json.dumps({
        "schema_version": 1, "id": "alpha",
        "steps": [{"title": "Missing lesson", "source_path": "learning/sources/missing.md",
                   "concepts": ["functions"]}],
    }), encoding="utf-8")
    snapshot = study.study_snapshot(home)
    assert snapshot["curricula"][0]["steps"][0]["status"] == "blocked"
    assert snapshot["evidence_audit"]["curricula"][0]["missing_concepts"] == ["functions"]
    assert study.refresh_question_banks(home, "alpha")["missing_sources"] == 1


def test_mixed_curriculum_counts_missing_steps_without_blocking_available_banks(home):
    source = seed_source(home)
    root = home / "learning" / "curricula"
    root.mkdir(parents=True, exist_ok=True)
    (root / "mixed.json").write_text(json.dumps({
        "schema_version": 1, "id": "mixed", "steps": [
            {"title": "Unavailable", "source_path": "learning/sources/missing.md", "concepts": ["loops"]},
            {"title": "Available", "source_path": source.relative_to(home).as_posix()},
        ],
    }), encoding="utf-8")
    result = study.refresh_question_banks(home, "mixed")
    assert result["sources"] == result["created"] == result["missing_sources"] == 1
    snapshot = study.study_snapshot(home)
    assert [step["status"] for step in snapshot["curricula"][0]["steps"]] == ["blocked", "current"]
    assert "loops" in snapshot["evidence_audit"]["curricula"][0]["missing_concepts"]
    bank = json.loads((home / result["paths"][0]).read_text(encoding="utf-8"))
    question = next(q for q in bank["questions"] if q.get("key_points"))
    study.set_question_trust(home, result["paths"][0], question["id"], "verified")
    study.record_attempt(home, question["id"], "good")
    assert study.study_snapshot(home)["curricula"][0]["progress_pct"] == 50
