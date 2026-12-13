import json

from lifeos import skillproof


def test_evidence_keeps_overlapping_sources_separate(tmp_path):
    logs = tmp_path / "logs"
    logs.mkdir()
    fixtures = {
        "drill.jsonl": [{"at": "2030-01-02T18:00", "subject": "sql", "score": 5, "total": 6}],
        "mocks.jsonl": [{"date": "2030-01-03", "topic": "sql", "right": 8, "n": 10, "full": True}],
        "skillruns.jsonl": [{"date": "2030-01-04", "skill": "sql:joins", "ok": True}],
        "hourly.jsonl": [{"at": "2030-01-05T18:00", "topic": "sql", "t": "answered", "ok": False}],
    }
    for name, rows in fixtures.items():
        (logs / name).write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    assert skillproof.lines(tmp_path) == [
        "SQL · drills: 5/6 correct (83%) across 1 record, last on 2030-01-02.",
        "SQL · mocks: 8/10 points (80%) across 1 record, last on 2030-01-03.",
        "SQL:JOINS · skill practice: 1/1 correct (100%) across 1 record, last on 2030-01-04.",
        "SQL · Telegram: 0/1 correct (0%) across 1 record, last on 2030-01-05.",
    ]


def test_teachback_uses_most_missed_available_concept(tmp_path):
    logs = tmp_path / "logs"
    logs.mkdir()
    rows = [{"rule": "missing:" + word, "topic": "alpha"} for word in ["X", "Y", "X", "X"]]
    (logs / "misses.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    tasks = [{"topic": "alpha", "concepts": [{"label": label, "keys": [label.lower()]}]} for label in ["Y", "X"]]
    index, concept = skillproof.teachback(tmp_path, tasks)
    assert index == 1 and concept["label"] == "X"
