import json
import threading
import urllib.request
from http.server import HTTPServer

from lifeos import choices, cockpit, drillui, quizbank, telegram


def home_with(tmp_path, *lines):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "hourly.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tmp_path


Q1 = "- sql | Which clause sorts? | order by | ORDER BY sorts. | group by; having; limit"
Q2 = "- python | Which keyword defines a function? | def | def defines it. | func; function; define"
Q3 = "- python | Typed only? | yes | It has no wrong options."


def test_telegram_still_exposes_the_bank_it_moved_out():
    assert telegram.load_bank is quizbank.load_bank and telegram.find_question is quizbank.find_question


def test_make_quiz_only_uses_questions_with_options_and_hides_the_key(tmp_path, monkeypatch):
    monkeypatch.setattr(quizbank, "BANK", ())
    home = home_with(tmp_path, Q1, Q2, Q3)
    quiz = quizbank.make_quiz(home, "quiz", seed=3)
    assert quiz["kind"] == "choice" and len(quiz["questions"]) == 2
    for q in quiz["questions"]:
        assert q["type"] == "choice" and len(q["options"]) == 4 and q["qid"] and q["prompt"]
        assert "answers" not in q and "why" not in q and "wrong" not in q


def test_make_quiz_can_be_limited_to_one_topic(tmp_path, monkeypatch):
    monkeypatch.setattr(quizbank, "BANK", ())
    home = home_with(tmp_path, Q1, Q2)
    quiz = quizbank.make_quiz(home, "quiz", topic="python", seed=1)
    assert [q["topic"] for q in quiz["questions"]] == ["python"]


def test_make_quiz_same_seed_same_order(tmp_path):
    a = quizbank.make_quiz(tmp_path, "test", seed=5)
    b = quizbank.make_quiz(tmp_path, "test", seed=5)
    strip = lambda q: [{k: v for k, v in x.items() if k != "proof"} for x in q["questions"]]  # proofs differ per serve
    assert strip(a) == strip(b) and len(a["questions"]) == 8


def test_grade_quiz_scores_taps_and_logs_it(tmp_path, monkeypatch):
    monkeypatch.setattr(quizbank, "BANK", ())
    home = home_with(tmp_path, Q1, Q2)
    quiz = quizbank.make_quiz(home, "quiz", seed=2)
    ids = {q["topic"]: q["qid"] for q in quiz["questions"]}
    res = quizbank.grade_quiz(home, {ids["sql"]: "order by", ids["python"]: "func"}, {k: quizbank._proof(k) for k in ids.values()})
    assert (res["score"], res["total"], res["percent"]) == (1, 2, 50)
    wrong = next(i for i in res["items"] if not i["ok"])
    assert wrong["correction"] == "def" and wrong["why"] == "def defines it." and wrong["your"] == "func"
    line = json.loads((home / "logs" / "drill.jsonl").read_text().splitlines()[-1])
    assert line["kind"] == "choice" and line["score"] == 1 and line["total"] == 2 and line["missed"] == ["python"]


def test_grade_quiz_refuses_text_that_is_not_one_of_the_options(tmp_path, monkeypatch):
    monkeypatch.setattr(quizbank, "BANK", ())
    home = home_with(tmp_path, Q1)
    qid = quizbank.make_quiz(home, "quiz")["questions"][0]["qid"]
    res = quizbank.grade_quiz(home, {qid: "ORDER   BY"}, {qid: quizbank._proof(qid)})
    assert res["score"] == 0 and res["items"][0]["ok"] is False


def test_grade_quiz_ignores_unknown_ids_and_blank_answers(tmp_path, monkeypatch):
    monkeypatch.setattr(quizbank, "BANK", ())
    home = home_with(tmp_path, Q1)
    qid = quizbank.make_quiz(home, "quiz")["questions"][0]["qid"]
    res = quizbank.grade_quiz(home, {"nope": "x", qid: ""}, {"nope": quizbank._proof("nope"), qid: quizbank._proof(qid)})
    assert res["total"] == 1 and res["score"] == 0


def test_cockpit_serves_choice_quizzes(tmp_path):
    handler = cockpit.make_cockpit_handler(tmp_path)
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def post(path, payload):
        req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce}, method="POST")
        return json.loads(urllib.request.urlopen(req).read())

    try:
        made = post("/api/choice/new", {"kind": "quiz", "topic": "sql"})
        assert 1 <= len(made["questions"]) <= 5 and "answers" not in json.dumps(made)
        q = made["questions"][0]
        res = post("/api/choice/grade", {"answers": {q["qid"]: q["options"][0]}, "proofs": {q["qid"]: q["proof"]}})
        assert res["total"] == 1
        html = urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/").read().decode()
        assert "/api/choice/new" in html and "pickChoice" in html
    finally:
        server.shutdown()
        server.server_close()


def test_practice_lab_offers_a_choose_format():
    js = drillui.DRILL_JS
    assert "newChoice" in js and "gradeChoice" in js and "'choose'" in js
