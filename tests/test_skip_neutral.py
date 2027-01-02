"""A skipped question is neither right nor wrong for focus, the scorecard or the evening score."""
import json

from lifeos import eventlog, focus


def _write(home, rows):
    (home / "logs").mkdir(parents=True, exist_ok=True)
    (home / "logs" / "hourly.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_event_reader_drops_skip_answers(tmp_path):
    _write(tmp_path, [{"t": "answered", "at": "2026-12-12T10:00", "qid": "a", "topic": "sql", "ok": False, "skipped": True},
                      {"t": "answered", "at": "2026-12-12T10:01", "qid": "b", "topic": "sql", "ok": True}])
    rows = [json.loads(x) for x in eventlog.lines(tmp_path)]
    assert [r["qid"] for r in rows] == ["b"]


def test_skips_do_not_lower_focus_accuracy(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "exams.md").write_text("- 2027-03-02 | sql | exam\n", encoding="utf-8")
    import datetime as dt
    _write(tmp_path, [{"t": "answered", "at": "2026-12-12T10:00", "qid": f"s{i}", "topic": "sql", "ok": False, "skipped": True} for i in range(3)])
    row = focus.ranked(tmp_path, dt.date(2026, 12, 13))[0]
    assert row["answers"] == 0


def test_drill_start_next_opens_the_drill_tab_with_the_topic():
    from lifeos import drillui
    body = drillui.DRILL_JS.split("function startNext(", 1)[1].split("\nasync function ", 1)[0]
    assert "setTab('drill')" in body and "d.topic" in body


def test_quiz_topic_match_ignores_case(tmp_path):
    from lifeos import quizbank
    q = quizbank.make_quiz(tmp_path, "quiz", topic="SQL", seed=1)
    assert all(x["topic"].lower() == "sql" for x in q["questions"])


def test_marking_a_sheet_twice_at_once_counts_once(tmp_path):
    import datetime as dt
    import threading
    from lifeos import fullexam
    (tmp_path / "logs").mkdir()
    sheet, _ = fullexam.build(tmp_path, "robotics", 3, "2026-12-01", None, name="exam-robotics-2026-12-01-s3")
    ts = [threading.Thread(target=fullexam.finish, args=(tmp_path, sheet, {1: "A"}, dt.date(2026, 12, 1))) for _ in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    rows = (tmp_path / "logs" / "mocks.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(rows) == 1


def test_overtime_uses_the_minutes_stored_in_the_key(tmp_path):
    import datetime as dt
    import json
    from lifeos import fullexam
    (tmp_path / "logs").mkdir()
    sheet, total = fullexam.build(tmp_path, "robotics", 3, "2026-12-01", {"minutes_per_point": 0.5}, name="exam-x")
    key = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
    assert key["minutes"] == round(total * 0.5)
    res = fullexam.finish(tmp_path, sheet, {1: "A"}, dt.date(2026, 12, 1), meta={"elapsed": (key["minutes"] + 1) * 60})
    assert res["overtime"] is True


def test_mock_screen_labels_and_safe_topic_buttons():
    from lifeos import mockui
    js = mockui.MOCK_JS
    assert 'aria-label="Answer to question ${it.n}"' in js and "aria-pressed" in js
    assert "mockPick('${esc(t)}')" not in js


def test_only_served_questions_are_graded(tmp_path):
    from lifeos import quizbank
    quiz = quizbank.make_quiz(tmp_path, "quiz", seed=2)
    qs = quiz["questions"]
    answers = {q["qid"]: q["options"][0] for q in qs}
    proofs = {q["qid"]: q["proof"] for q in qs}
    assert quizbank.grade_quiz(tmp_path, answers, proofs)["total"] == len(qs)
    assert quizbank.grade_quiz(tmp_path, answers, {})["total"] == 0
    assert quizbank.grade_quiz(tmp_path, answers, {k: "0" * 20 for k in proofs})["total"] == 0
def test_a_missed_question_waits_three_asks_before_it_returns(tmp_path, monkeypatch):
    import datetime as dt
    from lifeos import quizbank, telegram
    monkeypatch.setattr(quizbank, "BANK", ())
    (tmp_path / "life").mkdir()
    lines = [f"- sql | Question number {i}? | answer{i} | why | w1; w2; w3" for i in range(1, 6)]
    (tmp_path / "life" / "hourly.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    qids = [q["qid"] for q in telegram.load_bank(tmp_path)]
    ev = [{"t": "asked", "at": "2026-12-13T09:00", "qid": qids[0], "topic": "sql"},
          {"t": "answered", "at": "2026-12-13T09:01", "qid": qids[0], "topic": "sql", "ok": False}]
    for n, q in enumerate(qids[1:3]):
        ev.append({"t": "asked", "at": f"2026-12-13T09:0{n + 2}", "qid": q, "topic": "sql"})
    nxt = telegram._next_question(tmp_path, ev, today=dt.date(2026, 12, 13))
    assert nxt["qid"] != qids[0]
    ev.append({"t": "asked", "at": "2026-12-13T09:10", "qid": qids[3], "topic": "sql"})
    assert telegram._next_question(tmp_path, ev, today=dt.date(2026, 12, 13))["qid"] == qids[0]


def test_topic_quiz_never_holds_questions_without_options_and_flags_a_fallback(tmp_path, monkeypatch):
    from lifeos import quizbank
    monkeypatch.setattr(quizbank, "BANK", ())
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "hourly.md").write_text("- sql | With options? | A1 | why | w1; w2; w3\n- sql | Typed only? | a2 | why\n- python | Other? | a3 | why | x; y; z\n", encoding="utf-8")
    q = quizbank.make_quiz(tmp_path, "quiz", topic="sql", seed=1)
    assert q["fallback"] is False and all(len(x["options"]) == 4 for x in q["questions"]) and len(q["questions"]) == 1
    assert quizbank.make_quiz(tmp_path, "quiz", topic="nndl", seed=1)["fallback"] is True


def test_wrong_options_keep_their_case_so_capitals_do_not_give_the_answer_away(tmp_path, monkeypatch):
    from lifeos import choices, quizbank
    monkeypatch.setattr(quizbank, "BANK", ())
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "hourly.md").write_text("- physics | Unit of power? | Watt | why | Newton; Joule; Pascal\n", encoding="utf-8")
    opts = choices.options(quizbank.load_bank(tmp_path)[0])
    assert sorted(opts) == ["Joule", "Newton", "Pascal", "Watt"]


def test_resending_an_open_question_keeps_the_option_order(tmp_path, monkeypatch):
    import datetime as dt
    from lifeos import quizbank, telegram

    class Api:
        def __init__(self):
            self.sent = []

        def send(self, text, buttons=None):
            self.sent.append(text)

    monkeypatch.setattr(quizbank, "BANK", ())
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "hourly.md").write_text("- sql | Which clause sorts? | order by | why | group by; having; limit\n", encoding="utf-8")
    api = Api()
    telegram.reply(tmp_path, api, "next", dt.datetime(2026, 12, 13, 10, 0))
    telegram.reply(tmp_path, api, "next", dt.datetime(2026, 12, 13, 10, 3))
    assert api.sent[0] == api.sent[1]


def test_a_proof_works_once(tmp_path):
    from lifeos import quizbank
    qs = quizbank.make_quiz(tmp_path, "quiz", seed=4)["questions"]
    answers = {q["qid"]: q["options"][0] for q in qs}
    proofs = {q["qid"]: q["proof"] for q in qs}
    assert quizbank.grade_quiz(tmp_path, answers, proofs)["total"] == len(qs)
    assert quizbank.grade_quiz(tmp_path, answers, proofs)["total"] == 0


def test_best_hour_button_routes_by_part():
    from lifeos import drillui, cockpit_page
    assert "startNext(topic, part)" in drillui.DRILL_JS if hasattr(drillui, "DRILL_JS") else True
    page = cockpit_page.PAGE if hasattr(cockpit_page, "PAGE") else ""
    src = open(cockpit_page.__file__, encoding="utf-8").read() + open(drillui.__file__, encoding="utf-8").read()
    assert "part === 'C'" in src and "setTab('mock')" in src and "b.part" in src
    assert "startNext(this.dataset.topic,this.dataset.part)" in src and "${optionalPractice()}" in src


def test_finish_creates_logs_folder_for_the_lock(tmp_path):
    from lifeos import fullexam
    assert not (tmp_path / "logs").exists()
    try:
        fullexam.finish(tmp_path, tmp_path / "nope.md", {}, __import__("datetime").date(2026, 12, 13))
    except (OSError, ValueError):
        pass
    assert (tmp_path / "logs").is_dir()


def test_unanswered_served_questions_count_as_wrong_and_expiry_is_reported(tmp_path):
    from lifeos import quizbank
    qs = quizbank.make_quiz(tmp_path, "quiz", seed=4)["questions"]
    proofs = {q["qid"]: q["proof"] for q in qs}
    one = {qs[0]["qid"]: qs[0]["options"][0]}
    res = quizbank.grade_quiz(tmp_path, one, proofs)
    assert res["total"] == len(qs) and res["score"] <= 1
    again = quizbank.grade_quiz(tmp_path, one, proofs)
    assert again["total"] == 0 and "expired" in again["error"]


def test_best_hour_carries_a_part_code(tmp_path):
    from lifeos import yieldplan
    src = open(yieldplan.__file__, encoding="utf-8").read()
    assert "part_code" in src


def test_an_interrupted_marking_is_closed_not_counted_twice(tmp_path):
    import json
    from lifeos import fullexam
    sheet = tmp_path / "s.md"
    sheet.write_text("x", encoding="utf-8")
    sheet.with_suffix(".key.json").write_text(json.dumps({"topic": "t", "mc": [], "sql": [], "written": [], "total": 1, "marking": True}), encoding="utf-8")
    import datetime as dt
    try:
        fullexam.finish(tmp_path, sheet, {}, dt.date(2026, 12, 13))
        raised = False
    except ValueError as err:
        raised = "interrupted" in str(err)
    assert raised
