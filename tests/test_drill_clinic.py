"""Mistake clinic: a wrong answer shows yours beside the reference, and can be retried at once without touching the log."""
import json
import threading
import urllib.request
from http.server import HTTPServer

import pytest

from lifeos import cockpit, drill, drillui


def _missed_first(tmp_path, subject="neural", seed=7):
    qs = drill.build("quiz", subject, seed)
    res = drill.grade(tmp_path, "quiz", subject, seed, {qs[0]["id"]: "-12345"})
    return qs, res


def test_grade_returns_what_you_typed_and_the_weak_list_used(tmp_path):
    qs, res = _missed_first(tmp_path)
    assert res["items"][0]["your"] == "-12345" and res["items"][1]["your"] == ""
    assert res["weak"] == []


def test_retry_uses_the_same_question_even_after_the_log_changed(tmp_path):
    qs, res = _missed_first(tmp_path)
    assert drill.weak_topics(tmp_path)          # the log now reorders topics for the next drill
    first = qs[0]
    ok, note = drill.retry(tmp_path, "quiz", "neural", 7, first["id"], str(first["answer"]), weak=res["weak"])
    assert ok is True and note == ""
    ok, note = drill.retry(tmp_path, "quiz", "neural", 7, first["id"], "-12345", weak=res["weak"])
    assert ok is False and note


def test_retry_writes_nothing_to_the_log(tmp_path):
    qs, res = _missed_first(tmp_path)
    log = tmp_path / "logs" / "drill.jsonl"
    before = log.read_text(encoding="utf-8")
    drill.retry(tmp_path, "quiz", "neural", 7, qs[0]["id"], str(qs[0]["answer"]), weak=res["weak"])
    assert log.read_text(encoding="utf-8") == before


def test_retry_refuses_an_unknown_question_or_bad_weak_list(tmp_path):
    with pytest.raises(ValueError):
        drill.retry(tmp_path, "quiz", "neural", 7, "q99", "1", weak=[])
    with pytest.raises(ValueError):
        drill.retry(tmp_path, "quiz", "neural", 7, "q1", "1", weak="not a list")


def test_retry_works_for_sql_questions_too(tmp_path):
    qs = drill.build("quiz", "sql", 3)
    res = drill.grade(tmp_path, "quiz", "sql", 3, {})
    ok, _ = drill.retry(tmp_path, "quiz", "sql", 3, qs[0]["id"], qs[0]["solution"], weak=res["weak"])
    assert ok is True


def test_cockpit_retry_endpoint(tmp_path):
    handler = cockpit.make_cockpit_handler(tmp_path)
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def post(path, payload):
        req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce}, method="POST")
        return json.loads(urllib.request.urlopen(req).read())

    try:
        res = post("/api/drill/grade", {"kind": "quiz", "subject": "vision", "seed": 4, "answers": {}})
        q = drill.build("quiz", "vision", 4, weak=tuple(res["weak"]))[0]
        out = post("/api/drill/retry", {"kind": "quiz", "subject": "vision", "seed": 4, "qid": q["id"], "answer": str(q["answer"]), "weak": res["weak"]})
        assert out == {"ok": True, "note": ""}
    finally:
        server.shutdown()
        server.server_close()


def test_ui_has_a_mistake_clinic_with_retry_and_both_answers():
    js = drillui.DRILL_JS
    assert "Mistake clinic" in js and "retryDrill" in js and "/api/drill/retry" in js
    assert "Your answer" in js and "Reference" in js
