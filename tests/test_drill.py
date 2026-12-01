import json

import pytest

from lifeos import drill, drillui  # noqa: F401


def test_kinds_have_fixed_sizes_and_hide_solutions(tmp_path):
    sizes = {k: len(drill.new_drill(tmp_path, k, "sql", seed=1)["questions"]) for k in ("quiz", "test", "midterm", "exam")}
    assert sizes == {"quiz": 5, "test": 8, "midterm": 12, "exam": 20}
    text = json.dumps(drill.new_drill(tmp_path, "exam", "mixed", seed=3))
    assert "solution" not in text and "expected" not in text


def test_same_seed_same_drill_and_new_seed_differs(tmp_path):
    a = drill.new_drill(tmp_path, "test", "python", seed=5)
    assert a == drill.new_drill(tmp_path, "test", "python", seed=5)
    assert a != drill.new_drill(tmp_path, "test", "python", seed=6)


def test_unknown_kind_or_subject_is_refused(tmp_path):
    with pytest.raises(ValueError):
        drill.new_drill(tmp_path, "final", "sql")
    with pytest.raises(ValueError):
        drill.new_drill(tmp_path, "quiz", "cobol")


def _full(kind, subject, seed):
    return drill.build(kind, subject, seed, weak=())


def test_reference_sql_answers_score_full_marks(tmp_path):
    qs = _full("test", "sql", 2)
    res = drill.grade(tmp_path, "test", "sql", 2, {q["id"]: q["solution"] for q in qs})
    assert res["score"] == res["total"] == 8


def test_wrong_and_destructive_sql_fail_with_correction(tmp_path):
    qs = _full("quiz", "sql", 4)
    answers = {qs[0]["id"]: "SELECT 1", qs[1]["id"]: "DROP TABLE sales"}
    res = drill.grade(tmp_path, "quiz", "sql", 4, answers)
    assert res["score"] == 0
    assert all(not i["ok"] and i["correction"] for i in res["items"])
    assert res["items"][0]["correction"].strip() == qs[0]["solution"].strip()


def test_reference_python_answers_pass_and_loops_time_out(tmp_path, monkeypatch):
    qs = _full("quiz", "python", 7)
    res = drill.grade(tmp_path, "quiz", "python", 7, {q["id"]: q["solution"] for q in qs})
    assert res["score"] == 5
    monkeypatch.setattr(drill, "PY_TIMEOUT", 1)
    loop = {qs[0]["id"]: f"def {qs[0]['func']}(*a):\n    while True: pass"}
    bad = drill.grade(tmp_path, "quiz", "python", 7, loop)
    assert bad["items"][0]["ok"] is False and "time" in bad["items"][0]["note"].lower()


def test_unanswered_counts_wrong_and_grade_is_logged(tmp_path):
    res = drill.grade(tmp_path, "quiz", "sql", 1, {})
    assert res["score"] == 0 and res["percent"] == 0
    line = json.loads((tmp_path / "logs" / "drill.jsonl").read_text().splitlines()[-1])
    assert line["kind"] == "quiz" and line["score"] == 0 and line["missed"]


def test_missed_topics_come_first_next_time(tmp_path):
    drill.grade(tmp_path, "quiz", "sql", 1, {})
    weak = drill.weak_topics(tmp_path)
    assert weak and drill.new_drill(tmp_path, "quiz", "sql", seed=9)["questions"][0]["topic"] == weak[0]


def test_cockpit_creates_and_grades_a_drill_on_request(tmp_path):
    import threading
    import urllib.request
    from http.server import HTTPServer

    from lifeos import cockpit

    handler = cockpit.make_cockpit_handler(tmp_path)
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def post(path, payload):
        req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce},
                                     method="POST")
        return json.loads(urllib.request.urlopen(req).read())

    try:
        made = post("/api/drill/new", {"kind": "quiz", "subject": "sql"})
        assert len(made["questions"]) == 5 and "solution" not in json.dumps(made)
        res = post("/api/drill/grade", {"kind": "quiz", "subject": "sql", "seed": made["seed"], "answers": {}})
        assert res["score"] == 0 and res["items"][0]["correction"]
        html = urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/").read().decode()
        assert "data-tab=\"drill\"" in html and "/api/drill/new" in html
    finally:
        server.shutdown()
        server.server_close()


def test_drill_command_prints_questions_without_solutions(tmp_path, capsys):
    from lifeos import cli

    assert cli.main(["--home", str(tmp_path), "drill", "quiz", "--subject", "python", "--seed", "3"]) == 0
    out = capsys.readouterr().out
    assert "quiz" in out and "q5" in out and "def " in out and "aeiouAEIOU')" not in out
