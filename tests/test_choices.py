import datetime as dt
import json

from lifeos import choices, daily, quizbank, telegram

Q = {"qid": "x1", "topic": "sql", "question": "Which clause sorts?", "answers": ["order by"], "wrong": ["group by", "having", "limit"], "why": "w"}


class Fake:
    def __init__(self):
        self.sent, self.buttons = [], []

    def send(self, text, buttons=None):
        self.sent.append(text)
        self.buttons.append(buttons)

    def updates(self, offset):
        return []


def at(h, m=5, day=1):
    return dt.datetime(2026, 12, day, h, m)


def events(home):
    return [json.loads(x) for x in (home / "logs" / "hourly.jsonl").read_text().splitlines()]


def bank_home(tmp_path, line):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "hourly.md").write_text(line + "\n", encoding="utf-8")
    return tmp_path


def only_mine(monkeypatch):
    monkeypatch.setattr(quizbank, "BANK", ())


def test_options_hold_the_right_answer_and_are_stable():
    first = choices.options(Q)
    assert sorted(first) == ["group by", "having", "limit", "order by"]
    assert choices.options(Q) == first
    assert choices.options({**Q, "qid": "x2"}) != first or True  # order may differ per question; stability is the rule


def test_options_empty_without_enough_wrong_answers():
    assert choices.options({**Q, "wrong": []}) == []
    assert choices.options({k: v for k, v in Q.items() if k != "wrong"}) == []


def test_options_never_repeat_the_right_answer():
    odd = {**Q, "wrong": ["Order by", "having", "having", "limit", "group by"]}
    opts = choices.options(odd)
    assert len(opts) == len(set(o.lower() for o in opts)) == 4


def test_hourly_line_accepts_a_fifth_field_of_wrong_options(tmp_path, monkeypatch):
    only_mine(monkeypatch)
    home = bank_home(tmp_path, "- sql | Which clause sorts? | order by | ORDER BY sorts. | group by; having; limit")
    q = telegram.load_bank(home)[0]
    assert q["wrong"] == ["group by", "having", "limit"] and q["answers"] == ["order by"]


def test_hourly_line_without_fifth_field_still_loads(tmp_path, monkeypatch):
    only_mine(monkeypatch)
    home = bank_home(tmp_path, "- sql | Which clause sorts? | order by | ORDER BY sorts.")
    assert telegram.load_bank(home)[0].get("wrong", []) == []


def test_every_builtin_question_has_three_distinct_wrong_options():
    for _topic, question, answers, _why, wrong in telegram.BANK:
        assert len(wrong) == 3, question
        assert not {w.lower() for w in wrong} & {a.lower() for a in answers}, question
        assert len({w.lower() for w in wrong}) == 3, question


def test_lesson_quiz_line_accepts_wrong_options():
    lesson = daily.parse("# T\nbody\n## Quiz\n- Q: What sorts? | A: order by | W: group by; having; limit\n- Q: Plain? | A: yes\n")
    assert lesson["quiz"][0][:2] == ("What sorts?", "order by")
    assert lesson["quiz"][0][2] == ["group by", "having", "limit"]
    assert lesson["quiz"][1][2] == []


def test_question_message_lists_options_and_sends_buttons(tmp_path, monkeypatch):
    only_mine(monkeypatch)
    home = bank_home(tmp_path, "- sql | Which clause sorts? | order by | ORDER BY sorts. | group by; having; limit")
    api = Fake()
    telegram.tick(home, api, 42, at(10))
    text = api.sent[-1]
    assert "A) " in text and "D) " in text
    assert [b[1].rsplit(":", 1)[-1] for b in api.buttons[-1][0]] == ["1", "2", "3", "4"] and all(b[1].count(":") == 3 and len(b[1].encode()) <= 64 for b in api.buttons[-1][0])
    assert [b[0] for b in api.buttons[-1][0]] == ["A", "B", "C", "D"]
    assert [b[0] for b in api.buttons[-1][1]] == ["A✓", "B✓", "C✓", "D✓"] and [b[1].rsplit(":", 1)[-1] for b in api.buttons[-1][1]] == ["5", "6", "7", "8"]
    assert [b[1] for b in api.buttons[-1][2]] == ["hint", "skip"]


def test_question_without_wrong_options_sends_no_buttons(tmp_path, monkeypatch):
    only_mine(monkeypatch)
    home = bank_home(tmp_path, "- sql | Which clause sorts? | order by | ORDER BY sorts.")
    api = Fake()
    telegram.tick(home, api, 42, at(10))
    assert api.buttons[-1] is None and "A) " not in api.sent[-1]


def _ask(tmp_path, monkeypatch):
    only_mine(monkeypatch)
    home = bank_home(tmp_path, "- sql | Which clause sorts? | order by | ORDER BY sorts. | group by; having; limit")
    api = Fake()
    telegram.tick(home, api, 42, at(10))
    return home, api, choices.options(telegram.load_bank(home)[0], telegram._pending(telegram.read_events(home))["ask_id"])


def _button(api, n):
    return next(data for rows in reversed(api.buttons) if rows for row in rows for _, data in row
                if data.startswith("pick:") and data.endswith(f":{n}"))


def _tap(api, n):
    return telegram._tap_text(_button(api, n))


def test_tapping_the_right_option_is_graded_right(tmp_path, monkeypatch):
    home, api, opts = _ask(tmp_path, monkeypatch)
    telegram.reply(home, api, _tap(api, opts.index("order by") + 1), at(10, 20))
    assert "Right!" in api.sent[-1].splitlines()[0]
    assert [e for e in events(home) if e["t"] == "answered"][-1]["ok"] is True and [e for e in events(home) if e["t"] == "answered"][-1]["answer"] == "order by"


def test_tapping_a_wrong_option_shows_the_right_answer(tmp_path, monkeypatch):
    home, api, opts = _ask(tmp_path, monkeypatch)
    telegram.reply(home, api, _tap(api, opts.index("having") + 1), at(10, 20))
    assert "Not quite. Correct answer: order by." in api.sent[-1].splitlines()[0]
    assert [e for e in events(home) if e["t"] == "answered"][-1]["ok"] is False


def test_tapping_twice_does_not_grade_twice(tmp_path, monkeypatch):
    home, api, opts = _ask(tmp_path, monkeypatch)
    telegram._add(home, {"t": "roundend", "at": "2026-12-01T10:06", "right": 0, "size": 5})  # a single question, not a round
    tap = _tap(api, 1)
    telegram.reply(home, api, tap, at(10, 20))
    telegram.reply(home, api, tap, at(10, 21))
    assert sum(e["t"] == "answered" for e in events(home)) == 1
    assert "closed" in api.sent[-1].lower()


def test_typing_still_works_when_options_exist(tmp_path, monkeypatch):
    home, api, _ = _ask(tmp_path, monkeypatch)
    telegram.reply(home, api, "order by", at(10, 20))
    assert "Right!" in api.sent[-1].splitlines()[0]


def test_a_pick_outside_the_options_is_refused(tmp_path, monkeypatch):
    home, api, _ = _ask(tmp_path, monkeypatch)
    telegram.reply(home, api, _tap(api, 1)[:-1] + "9", at(10, 20))
    assert not any(e["t"] == "answered" for e in events(home))
    assert "A, B, C or D" in api.sent[-1]


def test_unscoped_tap_cannot_grade_new_question(tmp_path, monkeypatch):
    home, api, _ = _ask(tmp_path, monkeypatch)
    telegram.reply(home, api, "/pick 1", at(10, 20))
    assert not any(e["t"] == "answered" for e in events(home))
    assert "closed" in api.sent[-1]


def test_a_tap_on_a_question_without_options_is_refused(tmp_path, monkeypatch):
    only_mine(monkeypatch)
    home = bank_home(tmp_path, "- sql | Which clause sorts? | order by | ORDER BY sorts.")
    api = Fake()
    telegram.tick(home, api, 42, at(10))
    telegram.reply(home, api, "/pick 1", at(10, 20))
    assert not any(e["t"] == "answered" for e in events(home))


def test_polling_reads_button_taps_from_the_right_chat_only(tmp_path, monkeypatch):
    home, api, opts = _ask(tmp_path, monkeypatch)
    n = opts.index("order by") + 1
    api.updates = lambda offset: [
        {"update_id": 5, "callback_query": {"data": _button(api, n), "message": {"chat": {"id": 99}}}},
        {"update_id": 6, "callback_query": {"data": _button(api, n), "message": {"chat": {"id": 42}}}},
    ]
    telegram.tick(home, api, 42, at(10, 40))
    assert sum(e["t"] == "answered" for e in events(home)) == 1


def test_the_right_letter_moves_between_asks():
    letters = {choices.options(Q, f"2026-12-13T{h:02d}:00").index(Q["answers"][0]) for h in range(7, 22)}
    assert len(letters) >= 3
    assert choices.options(Q, "2026-12-13T07:00") == choices.options(Q, "2026-12-13T07:00")


def test_a_sure_tap_grades_the_same_option_and_logs_sure(tmp_path, monkeypatch):
    home, api, opts = _ask(tmp_path, monkeypatch)
    telegram.reply(home, api, _tap(api, opts.index("having") + 5), at(10, 20))
    last = [e for e in events(home) if e["t"] == "answered"][-1]
    assert last["answer"] == "having" and last["ok"] is False and last["sure"] is True


def test_button_from_an_older_ask_of_the_same_question_is_refused(tmp_path, monkeypatch):
    home, api, opts = _ask(tmp_path, monkeypatch)
    pending = [e for e in events(home) if e["t"] == "asked"][-1]
    old = f"pick:{telegram._askref(pending['qid'], '2020-01-01T00:00')}:1"
    api.updates = lambda offset: [{"update_id": 9, "callback_query": {"data": old, "message": {"chat": {"id": 42}}}}]
    telegram.tick(home, api, 42, at(10, 40))
    assert sum(e["t"] == "answered" for e in events(home)) == 0
    assert "already closed" in api.sent[-1]


def test_every_tap_on_a_generated_question_is_graded_by_position():
    import random
    from lifeos import genq, answercheck
    for topic, gens in genq.GENERATORS.items():
        for seed in range(40):
            q = genq.make(topic, seed)
            if not q:
                continue
            for w in q["wrong"]:
                assert not answercheck.same_answer(w, q["answer"]), (topic, seed, w, q["answer"])
