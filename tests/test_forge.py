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
    cand = tmp_path / "cand.txt"
    cand.write_text("alpha | Which lock admits one thread? | mutex | A mutex locks. | semaphore; deadlock; cache\njunk\n", encoding="utf-8")
    res = forge.file_candidates(home, cand, DAY)
    assert res["added"] == 1 and res["rejected"] == 1
    text = (home / "life" / "hourly.md").read_text(encoding="utf-8")
    assert "- alpha | Which lock admits one thread?" in text and "forge 2026-12-12" in text


def test_brief_targets_the_nearest_exam_and_the_weak_questions(tmp_path):
    bank = ["- alpha | Which lock admits one thread? | mutex | A mutex locks. | semaphore; deadlock; cache",
            "- beta | What is X? | y | z | a; b; c"]
    ans = [{"t": "asked", "at": "2026-12-10T09:00", "qid": "h0", "topic": "alpha"},
           {"t": "answered", "at": "2026-12-10T09:01", "qid": "h0", "topic": "alpha", "ok": False}]
    home = _home(tmp_path, bank=bank, exams=["- 2027-03-12 | alpha | exam | 2", "- 2027-05-30 | beta | exam | 1"], answers=ans)
    text = forge.brief(home, DAY, count=10)
    assert "alpha" in text.split("\n")[0]
    assert "Which lock admits one thread?" in text  # the missed question is named so a variant can be written
    assert "one correct" in text and "written" in text and "alpha | question | answer" in text
    assert "Which lock admits one thread?" in text and text.count("avoid repeating") >= 1


def test_mix_follows_the_exam_format():
    plan = forge.mix(10)
    assert plan == {"recall": 3, "apply": 4, "analyse": 3}
