"""The question forge: makes, checks and files questions on its own. Made-up notes and courses only."""
import datetime as dt
import json

from lifeos import forge

DAY = dt.date(2026, 12, 12)
NOTES = """# Alpha course
A cache is a small fast memory that keeps recently used data close to the processor.
A mutex is a lock that lets only one thread enter a critical section at a time.
A deadlock is a state in which threads wait for each other forever.
A semaphore is a counter that limits how many threads may use a resource.
Throughput means the amount of work finished per unit of time.
"""


def _home(tmp_path, bank=(), exams=(), answers=()):
    (tmp_path / "life").mkdir()
    (tmp_path / "logs").mkdir()
    (tmp_path / "life" / "hourly.md").write_text("\n".join(bank) + "\n", encoding="utf-8")
    (tmp_path / "life" / "exams.md").write_text("\n".join(exams) + "\n", encoding="utf-8")
    (tmp_path / "logs" / "hourly.jsonl").write_text("\n".join(json.dumps(a) for a in answers) + "\n", encoding="utf-8")
    return tmp_path


def test_makes_definition_questions_with_three_wrong_options_from_the_notes():
    qs = forge.from_notes(NOTES, "alpha")
    assert len(qs) == 5
    q = next(x for x in qs if "critical section" in x["question"])
    assert q["answer"] == "mutex" and len(q["wrong"]) == 3 and "mutex" not in q["wrong"]
    assert set(q["wrong"]) <= {"cache", "deadlock", "semaphore", "throughput"}


def test_too_few_terms_make_nothing():
    assert forge.from_notes("A cache is a small fast memory.\nA mutex is a lock.", "alpha") == []


def test_check_rejects_weak_and_duplicate_lines(tmp_path):
    home = _home(tmp_path, bank=["- alpha | What is a cache? | memory | It is a memory. | disk; cpu; bus"])
    lines = [
        "alpha | What is a cache? | memory | dup of the bank | disk; cpu; bus",
        "alpha | Which lock admits one thread? | mutex | A mutex locks. | semaphore; deadlock; cache",
        "alpha | Pick one | all of the above | x | a; b; c",
        "alpha | Which lock admits one thread? | mutex | twice in this batch | semaphore; deadlock; cache",
        "alpha | Which is it? | mutex | Because. | mutex; cache; bus",
        "alpha | Only two wrong | mutex | Because. | cache; bus",
        "no bars at all",
    ]
    ok, bad = forge.check(home, lines)
    assert [l.split("|")[1].strip() for l in ok] == ["Which lock admits one thread?"]
    reasons = " ".join(r for _, r in bad)
    for word in ("duplicate", "all of the above", "wrong options", "format"):
        assert word in reasons


def test_file_appends_only_good_lines_and_dates_them(tmp_path):
    home = _home(tmp_path)
    (home / "now.md").write_text("# now\n", encoding="utf-8")
    cand = tmp_path / "cand.txt"
    cand.write_text("alpha | Which lock admits one thread? | mutex | A mutex locks. | semaphore; deadlock; cache\njunk\n", encoding="utf-8")
    res = forge.file_candidates(home, cand, DAY)
    assert res["added"] == 1 and res["rejected"] == 1
    text = (home / "life" / "hourly.md").read_text(encoding="utf-8")
    assert "- alpha | Which lock admits one thread?" in text and "forge 2026-12-12" in text


def test_brief_targets_the_nearest_exam_and_the_weak_questions(tmp_path):
    bank = ["- alpha | Which lock admits one thread? | mutex | A mutex locks. | semaphore; deadlock; cache",
            "- beta | What is X? | y | z | a; b; c"]
    ans = [{"t": "asked", "at": "2026-12-10T09:00", "qid": "h92fc0612", "topic": "alpha"},
           {"t": "answered", "at": "2026-12-10T09:01", "qid": "h92fc0612", "topic": "alpha", "ok": False}]
    home = _home(tmp_path, bank=bank, exams=["- 2027-03-12 | alpha | exam | 2", "- 2027-05-30 | beta | exam | 1"], answers=ans)
    text = forge.brief(home, DAY, count=10)
    assert "alpha" in text.split("\n")[0]
    assert "Which lock admits one thread?" in text  # the missed question is named so a variant can be written
    assert "one correct" in text and "written" in text and "alpha | question | answer" in text
    assert "Which lock admits one thread?" in text and text.count("avoid repeating") >= 1


def test_mix_follows_the_exam_format():
    plan = forge.mix(10)
    assert plan == {"recall": 3, "apply": 4, "analyse": 3}


def test_grounding_flags_answers_the_notes_do_not_support(tmp_path):
    home = _home(tmp_path)
    ok_line = "alpha | Which lock admits one thread? | mutex | A mutex locks. | semaphore; deadlock; cache"
    odd = "alpha | Which lock admits one thread? | spinlock | x | semaphore; deadlock; cache"
    good, bad = forge.check(home, [ok_line], notes=NOTES)
    assert good and not bad
    good, bad = forge.check(home, [odd], notes=NOTES)
    assert not good and "not found in the notes" in bad[0][1]


def test_blind_sheet_hides_the_key_and_compare_finds_disagreements():
    lines = ["alpha | Which lock admits one thread? | mutex | w | semaphore; deadlock; cache",
             "alpha | Which state waits forever? | deadlock | w | mutex; semaphore; cache"]
    sheet, key = forge.blind(lines, seed=3)
    assert "mutex" in sheet and "Answer:" not in sheet and set(key) == {"1", "2"}
    given = "\n".join(f"{n} {letter}" for n, letter in key.items())
    assert forge.compare(key, given) == {"agree": ["1", "2"], "disagree": [], "missing": []}
    other = "1 " + ("A" if key["1"] != "A" else "B")
    res = forge.compare(key, other)
    assert res["disagree"] == [("1", key["1"], other[2])] and res["missing"] == ["2"]


def test_map_lists_concepts_and_coverage_shows_gaps_and_weak_ones(tmp_path):
    bank = ["- alpha | Which lock admits one thread? | mutex | A mutex locks. | semaphore; deadlock; cache"]
    ans = [{"t": "answered", "at": "2026-12-10T09:01", "qid": "h92fc0612", "topic": "alpha", "ok": False}]
    home = _home(tmp_path, bank=bank, answers=ans)
    path = forge.write_map(home, "alpha", NOTES)
    assert path.name == "alpha.md" and "mutex" in path.read_text(encoding="utf-8")
    rows = {r["concept"]: r for r in forge.coverage(home, "alpha")}
    assert rows["mutex"]["questions"] == 1 and rows["mutex"]["right"] == 0 and rows["mutex"]["answers"] == 1
    assert rows["deadlock"]["questions"] == 0
    text = forge.brief(home, DAY, topic="alpha", count=10)
    assert "no questions yet" in text and "deadlock" in text and "Which lock admits one thread?" in text


def test_cli_blind_compare_round_trip(tmp_path, capsys):
    import sys
    from lifeos import cli
    home = _home(tmp_path)
    (home / "now.md").write_text("# now\n", encoding="utf-8")
    cand = tmp_path / "cand.txt"
    cand.write_text("alpha | Which lock admits one thread? | mutex | w | semaphore; deadlock; cache\n", encoding="utf-8")
    assert cli.main(["--home", str(home), "forge", "blind", str(cand)]) == 0
    key = json.loads((tmp_path / "cand.key.json").read_text())
    ans = tmp_path / "ans.txt"
    ans.write_text(f"1 {key['1']}\n", encoding="utf-8")
    assert cli.main(["--home", str(home), "forge", "compare", str(tmp_path / "cand.key.json"), str(ans)]) == 0
    ans.write_text("1 " + ("A" if key["1"] != "A" else "B") + "\n", encoding="utf-8")
    assert cli.main(["--home", str(home), "forge", "compare", str(tmp_path / "cand.key.json"), str(ans)]) == 1


def test_file_refuses_while_the_study_evidence_audit_is_blocked(tmp_path, monkeypatch):
    home = _home(tmp_path)
    cand = tmp_path / "cand.txt"
    cand.write_text("alpha | Which lock admits one thread? | mutex | A mutex locks. | semaphore; deadlock; cache\n", encoding="utf-8")
    monkeypatch.setattr(forge.study, "evidence_audit", lambda h: {"status": "blocked", "problems": ["stale bank x"]})
    res = forge.file_candidates(home, cand, DAY)
    assert res["added"] == 0 and "evidence audit" in res["reasons"][0][1]
    assert not (home / "life" / "hourly.md").read_text(encoding="utf-8").count("forge 2026-12-12")


def test_a_minus_sign_makes_a_different_answer():
    good, bad = forge.check("/nonexistent", ["alpha | Result of the sobel patch? | -6 | Sum with signs. | 6; 20; 7"])
    assert good and not bad
