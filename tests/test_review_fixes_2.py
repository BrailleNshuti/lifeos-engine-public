"""Second review round: each test reproduces a failure found by running the bot. Made-up data only."""
import datetime as dt
import json

from lifeos import telegram, tgstyle
from tests.test_cockpit_mock import home  # noqa: F401
from tests.test_review_fixes import Fake, _bank, at, evs, Q1, Q2, Q3


def _fresh(tmp_path, *lines):
    _bank(tmp_path, *(lines or (Q1, Q2, Q3)))
    return Fake()


def test_a_list_of_all_options_is_not_right(tmp_path):
    api = _fresh(tmp_path, Q2)
    telegram.reply(tmp_path, api, "/round", at(9))
    telegram.reply(tmp_path, api, "order by, limit, where, having", at(9, 6))
    assert not [e for e in evs(tmp_path) if e["t"] == "answered"][0]["ok"]


def test_a_tap_on_a_long_or_colon_id_is_graded_by_its_own_question(tmp_path):
    long_q = "- sql | " + "Which clause sorts rows " * 3 + "? | order by | ORDER BY sorts. | group by; having; limit"
    api = Fake()
    _bank(tmp_path, long_q)
    sent = []
    api.send = lambda text, buttons=None: sent.append((text, buttons))
    telegram.reply(tmp_path, api, "/round", at(9))
    data = [b[1] for row in sent[-1][1] for b in row if b[1].startswith("pick:")]
    assert data and all(len(d) <= 64 for d in data)
    first = data[0]
    pend = [e for e in evs(tmp_path) if e["t"] == "asked"][-1]
    assert telegram._ref(pend["qid"]) in first
    # a tap through tick: stale and current both reach `_handle_reply` as "/pick <ref> <n>"
    api2 = Fake([{"update_id": 1, "callback_query": {"data": first, "message": {"chat": {"id": 5}}}}])
    telegram.tick(tmp_path, api2, 5, at(9, 7))
    assert [e for e in evs(tmp_path) if e["t"] == "answered"]


def test_slash_commands_are_never_marked_as_a_drill_answer(tmp_path):
    api = _fresh(tmp_path)
    telegram.reply(tmp_path, api, "/sql", at(7))
    telegram.reply(tmp_path, api, "/hint", at(7, 1))
    assert not [e for e in evs(tmp_path) if e["t"] == "sqlmark"]
    telegram.reply(tmp_path, api, "/skip", at(7, 2))
    assert [e for e in evs(tmp_path) if e["t"] == "sqlmark" and e.get("skipped")]


def test_an_old_drill_does_not_grab_a_later_note(tmp_path):
    api = _fresh(tmp_path)
    telegram.reply(tmp_path, api, "/sql", at(7))
    telegram.reply(tmp_path, api, "gym done, felt good", at(12))
    assert not [e for e in evs(tmp_path) if e["t"] == "sqlmark"]
    assert [e for e in evs(tmp_path) if e["t"] == "note"]


def test_a_skipped_question_is_closed(tmp_path):
    api = _fresh(tmp_path)
    telegram.reply(tmp_path, api, "/round", at(9))
    pend = telegram._pending(telegram.read_events(tmp_path))
    telegram._add(tmp_path, {"t": "skipped", "at": at(9, 3).isoformat(), "qid": pend["qid"]})
    assert telegram._pending(telegram.read_events(tmp_path)) is None


def test_a_skip_does_not_break_the_streak(tmp_path):
    api = _fresh(tmp_path)
    telegram.reply(tmp_path, api, "/round", at(9))
    telegram.reply(tmp_path, api, "/skip", at(9, 1))
    ev = telegram.read_events(tmp_path)
    assert telegram._streak(ev) == 0 and not [e for e in ev if e["t"] == "answered" and not e.get("skipped")]
    right = [e for e in ev if e["t"] == "answered"]
    assert right and right[0].get("skipped")


def test_long_messages_split_at_line_breaks():
    text = "\n".join(f"line {i} " + "x" * 60 for i in range(120))
    parts = tgstyle.split_message(text, 3500)
    assert len(parts) > 1 and all(len(p) <= 3500 for p in parts) and "\n".join(parts).replace(" (1/2)", "").count("line ") == 120


def test_the_live_stamp_says_when_the_running_code_is_stale(tmp_path, monkeypatch):
    from lifeos import livever
    monkeypatch.setattr(livever, "_BOOT", {"code": "000000000000"})
    assert livever.versions(tmp_path)["stale"] is True
    monkeypatch.setattr(livever, "_BOOT", {})
    assert livever.versions(tmp_path)["stale"] is False


def test_a_topic_with_capitals_or_spaces_builds(home):
    from tests.test_cockpit_mock import _server, _post
    (home / "plan" / "rubrics").mkdir(parents=True, exist_ok=True)
    (home / "plan" / "rubrics" / "Data Science.md").write_text("data science | 6 | Describe a mean. | average: average, mean\n", encoding="utf-8")
    server, handler = _server(home)
    try:
        topics = _post(server, handler, "/api/exam/topics", {})["topics"]
        name = next(t for t in topics if t.lower() == "data science")
        sheet = _post(server, handler, "/api/exam/new", {"topic": name.upper()})
        assert "items" in sheet, sheet
    finally:
        server.shutdown()
