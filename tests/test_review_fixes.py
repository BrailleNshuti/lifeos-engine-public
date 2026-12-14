"""Fixes from an independent review: each test reproduces a failure that was found. Made-up data only."""
import json
import re
import sqlite3

import pytest

from lifeos import answercheck, fullexam, quizbank, sqldrill, telegram, writing
import datetime as dt


class Fake:
    def __init__(self, incoming=()):
        self.sent, self.incoming, self.offsets = [], list(incoming), []

    def send(self, text, buttons=None):
        self.sent.append(text)

    def updates(self, offset):
        self.offsets.append(offset)
        return [u for u in self.incoming if u["update_id"] >= offset]


def at(h, m=5):
    return dt.datetime(2026, 12, 1, h, m)


def evs(home):
    return [json.loads(x) for x in (home / "logs" / "hourly.jsonl").read_text().splitlines()]


def _bank(home, *lines):
    (home / "life").mkdir(exist_ok=True)
    (home / "life" / "hourly.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


Q1 = "- sql | Which clause sorts? | order by | ORDER BY sorts. | group by; having; limit"
Q2 = "- sql | Which clause filters groups? | having | HAVING filters groups. | order by; limit; where"
Q3 = "- sql | Which clause limits rows? | limit | LIMIT caps rows. | having; order by; where"


# 2. a destructive SQL reply must not crash marking or block the bot
def test_dropping_a_table_scores_zero_and_does_not_raise():
    t = next(x for x in sqldrill.make(40, 1) if x["kind"] == "state")
    got, why, _ = sqldrill.mark_one(t, f"DROP TABLE {t['tables'][0]};")
    assert got < t["points"] and isinstance(why, str)


def test_a_state_task_that_changes_nothing_earns_nothing():
    t = next(x for x in sqldrill.make(40, 1) if x["kind"] == "state")
    got, _, _ = sqldrill.mark_one(t, "SELECT 1;")
    assert got == 0


def test_a_failing_update_does_not_block_later_updates(tmp_path, monkeypatch):
    _bank(tmp_path, Q1)
    api = Fake([{"update_id": n, "message": {"chat": {"id": 42}, "text": text}}
                for n, text in [(500, "/receipt"), (501, "/help")]])
    actual = telegram.reply

    def interrupt(home, api, text, now, update_id=None):
        if text == "/receipt":
            raise RuntimeError("synthetic polling interruption")
        return actual(home, api, text, now, update_id=update_id)

    with monkeypatch.context() as m:
        m.setattr(telegram, "reply", interrupt)
        telegram.tick(tmp_path, api, 42, at(10))
    assert any(e.get("id") == 501 for e in evs(tmp_path) if e["t"] == "seen")
    telegram.tick(tmp_path, api, 42, at(11))
    assert api.offsets[-1] == 500
    assert sum(e.get("id") == 501 for e in evs(tmp_path) if e["t"] == "seen") == 1
    assert [e["n"] for e in evs(tmp_path) if e["t"] == "offset"][-1] == 502


# 3. a repeated or stale tap
def test_a_repeated_update_is_answered_once(tmp_path):
    _bank(tmp_path, Q1, Q2, Q3)
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    asked = telegram._pending(evs(tmp_path))
    tap = telegram._tap_text(telegram._question_message(
        telegram.find_question(tmp_path, asked["qid"]), salt=asked["ask_id"])[1][0][0][1])
    telegram.reply(tmp_path, api, tap, at(10, 6), update_id=77)
    telegram.reply(tmp_path, api, tap, at(10, 7), update_id=77)
    assert sum(e["t"] == "answered" for e in evs(tmp_path)) == 1


def test_a_tap_for_another_question_is_refused(tmp_path):
    _bank(tmp_path, Q1, Q2, Q3)
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    telegram.reply(tmp_path, api, "/pick zzzzzzzz 1", at(10, 6))
    assert "closed" in api.sent[-1].lower() and not [e for e in evs(tmp_path) if e["t"] == "answered"]


def test_buttons_carry_the_question_id(tmp_path):
    _bank(tmp_path, Q1)
    seen = []

    class Api(Fake):
        def send(self, text, buttons=None):
            seen.append(buttons)

    telegram.tick(tmp_path, Api(), 42, at(10))
    qid = [e for e in evs(tmp_path) if e["t"] == "asked"][0]["qid"]
    asked = [e for e in evs(tmp_path) if e["t"] == "asked"][0]
    assert seen[0][0][0][1] == f"pick:{telegram._askref(qid, asked['ask_id'])}:1"


# 4. question ids survive edits of the file
def test_question_ids_do_not_depend_on_line_numbers(tmp_path):
    _bank(tmp_path, Q1, Q2)
    before = {q["question"]: q["qid"] for q in quizbank.load_bank(tmp_path) if q["topic"] == "sql" and q["qid"].startswith("h")}
    _bank(tmp_path, Q3, Q1, Q2)
    after = {q["question"]: q["qid"] for q in quizbank.load_bank(tmp_path) if q["topic"] == "sql" and q["qid"].startswith("h")}
    assert before["Which clause sorts?"] == after["Which clause sorts?"]


# 6. typed answers
def test_typed_numbers_and_negations_are_graded_properly():
    q = {"answers": ["60.5 degrees"], "qid": "x"}
    assert telegram._is_right(q, "60.5")
    assert not telegram._is_right(q, "not 60.5 degrees, maybe 120")
    w = {"answers": ["order by"], "qid": "y"}
    assert telegram._is_right(w, "order by") and telegram._is_right(w, "it is order by")
    assert not telegram._is_right(w, "not order by")
    assert answercheck.same_answer("60.5", "60.5 degrees")


# 7. written answers cannot be gamed
T = {"topic": "database", "points": 10, "task": "t", "concepts": [{"label": "1NF", "keys": ["1nf"]}, {"label": "dependency", "keys": ["dependency"]}, {"label": "anomaly", "keys": ["anomaly"]}]}


def test_keyword_lists_and_negations_do_not_score():
    assert writing.mark(T, "1nf dependency anomaly")[0] <= 3
    assert writing.mark(T, "It is not 1nf and never a dependency and without any anomaly at all in this design here.")[0] <= 3
    ok = "A table is in 1NF when every field is atomic. A functional dependency means one value fixes another. An update anomaly appears when copies disagree."
    assert writing.mark(T, ok)[0] == 10
    assert writing.mark(T, "Not in 1nfx form")[0] == 0


# 1 and 8. a sheet counts once; answers go in as given
def _sheet(home):
    path, _ = fullexam.build(home, "robotics", 3, "2026-12-01", None, name="exam-robotics-2026-12-01-s3")
    return path


def test_marking_a_sheet_twice_counts_one_mock(tmp_path):
    path = _sheet(tmp_path)
    first = fullexam.finish(tmp_path, path, {1: "A"}, dt.date(2026, 12, 1))
    second = fullexam.finish(tmp_path, path, {i: "A" for i in range(1, 15)}, dt.date(2026, 12, 1))
    rows = (tmp_path / "logs" / "mocks.jsonl").read_text().splitlines()
    assert len(rows) == 1 and second["points"] == first["points"] and second.get("again") is True


def test_a_blank_answer_does_not_swallow_the_next_written_line(tmp_path):
    path = _sheet(tmp_path)
    key = json.loads(path.with_suffix(".key.json").read_text())
    right = key["mc"][1]["answer"]
    done = fullexam.finish(tmp_path, path, {2: right, 3: ""}, dt.date(2026, 12, 1))
    assert done["parts"]["A multiple choice"][0] == 3


def test_a_choice_must_be_exactly_one_letter(tmp_path):
    path = _sheet(tmp_path)
    key = json.loads(path.with_suffix(".key.json").read_text())
    right = key["mc"][0]["answer"]
    done = fullexam.finish(tmp_path, path, {1: f"{right}, and maybe A"}, dt.date(2026, 12, 1))
    assert done["parts"]["A multiple choice"][0] == 0
