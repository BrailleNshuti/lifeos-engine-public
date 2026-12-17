import datetime as dt
import json

from lifeos import coveredrecall, telegram, tgcovered


def setup(home):
    path = home / "life" / "covered-recall.json"
    path.parent.mkdir()
    path.write_text(json.dumps({"starts": "2030-01-05", "units": {"db": {"1": ["db-01", "db-02"], "2": ["db-03"]}},
                                "catalog": {"db": {"module": "MOD101"},
                                            "itm": {"name": "IT Project Management", "slide_sessions": 6, "aliases": ["itp"]},
                                            "cv": {"name": "Computer Vision"}}}))
    lesson = home / "learning" / "lessons" / "elective"
    lesson.mkdir(parents=True)
    for n in range(1, 4):
        (lesson / f"10{n}-db-0{n}-test.md").write_text(f"# Lesson {n}\n\n## Quiz\n- Q: Question {n}? | A: Answer {n}.\n")
    return dt.date(2030, 1, 5)


def test_confirmed_units_are_a_new_separate_lane(tmp_path):
    day = setup(tmp_path)
    event = {"t": "covered_unit", "at": day.isoformat(), "course": "db", "unit": "1"}
    assert coveredrecall.questions(tmp_path, day, []) == []
    assert coveredrecall.questions(tmp_path, day - dt.timedelta(days=1), [event]) == []
    assert [q["question"] for q in coveredrecall.questions(tmp_path, day, [event, event])] == ["Question 1?", "Question 2?"]
    assert coveredrecall.completion(tmp_path, day, [event], "/covered db 1")[0] is None
    assert coveredrecall.completion(tmp_path, day, [event], "/covered db 2")[0]["unit"] == "2"


def test_invalid_config_fails_closed(tmp_path):
    day = setup(tmp_path)
    (tmp_path / "life" / "covered-recall.json").write_text("bad")
    assert coveredrecall.enabled(tmp_path)
    assert coveredrecall.questions(tmp_path, day, []) == []

class FakeBot:
    def __init__(self):
        self.sent = []

    def send(self, message, buttons=None):
        self.sent.append(message)

    def updates(self, offset):
        return []


def test_bot_and_cockpit_share_the_same_explicit_unit_gate(tmp_path):
    day = setup(tmp_path)
    api = FakeBot()
    now = dt.datetime.combine(day, dt.time(8, 7))
    yesterday = now - dt.timedelta(days=1)
    telegram.reply(tmp_path, api, "/round", yesterday)
    assert not any(e["t"] == "asked" for e in telegram.read_events(tmp_path))
    telegram.tick(tmp_path, api, 42, now)
    assert not any(e["t"] == "asked" for e in telegram.read_events(tmp_path))
    telegram.reply(tmp_path, api, "/covered db 1", now)
    telegram.reply(tmp_path, api, "/round", now)
    q = telegram._pending(telegram.read_events(tmp_path))
    assert q["qid"].split(":")[1].startswith(("elective-101", "elective-102"))
    telegram.reply(tmp_path, api, "/resume", now)
    assert "Question" in api.sent[-1]
    bank = coveredrecall.questions(tmp_path, day, telegram.read_events(tmp_path))
    telegram.reply(tmp_path, api, next(x["shown"][0] for x in bank if x["qid"] == q["qid"]), now)
    assert any(e["t"] == "answered" and e["ok"] for e in telegram.read_events(tmp_path))
    assert [q["prompt"] for q in coveredrecall.display(tmp_path, day)["items"]] == ["Question 1?", "Question 2?"]
    telegram.reply(tmp_path, api, "/covered db 2", now)
    assert coveredrecall.display(tmp_path, day)["total"] == 3

def test_sync_only_fetches_the_tracking_ref(tmp_path, monkeypatch):
    setup(tmp_path)
    (tmp_path / ".git").mkdir()
    calls = []

    class InlineThread:
        def __init__(self, target, args, daemon):
            self.run = lambda: target(*args)

        def start(self):
            self.run()

    monkeypatch.setattr(coveredrecall.threading, "Thread", InlineThread)
    monkeypatch.setattr(coveredrecall.subprocess, "run", lambda args, **kw: calls.append(args))
    coveredrecall.sync(tmp_path)
    coveredrecall.sync(tmp_path)
    assert len(calls) == 1
    assert calls[0][-2:] == ["origin", "refs/heads/telegram-logs:refs/remotes/origin/telegram-logs"]

def test_unknown_unit_command_does_not_append_completion(tmp_path):
    day = setup(tmp_path)
    api, records = FakeBot(), []
    now = dt.datetime.combine(day, dt.time(8, 7))
    noop = lambda *args: None
    handled = tgcovered.handle(tmp_path, api, now, "/covered db 9", read_events=lambda h: [],
                               pending_question=noop, open_drill=noop, start_round=noop, hint=noop,
                               resume=noop, append=lambda h, row: records.append(row))
    assert handled and not records and "not mapped" in api.sent[-1]


def test_shorthand_and_module_id_share_one_completion(tmp_path):
    day = setup(tmp_path)
    api = FakeBot()
    now = dt.datetime.combine(day, dt.time(8, 7))
    telegram.reply(tmp_path, api, "  dB2  ", now, update_id=1)
    telegram.reply(tmp_path, api, "MOD101 2", now, update_id=2)
    telegram.reply(tmp_path, api, "/covered db 02", now, update_id=3)
    records = [e for e in telegram.read_events(tmp_path) if e["t"] == "covered_unit"]
    assert [(e["course"], e["unit"]) for e in records] == [("db", "2")]
    assert "already covered" in api.sent[-1]
    result = coveredrecall.display(tmp_path, day)
    assert [(u["command"], u["covered"]) for u in result["courses"][0]["units"]] == [
        ("db 1", False), ("db 2", True),
    ]


def test_itm_records_a_slide_session_without_unlocking_a_mixed_lesson(tmp_path):
    day = setup(tmp_path)
    api = FakeBot()
    now = dt.datetime.combine(day, dt.time(8, 7))
    telegram.reply(tmp_path, api, "ITM 1", now)
    telegram.reply(tmp_path, api, "/covered itp 01", now)
    records = [e for e in telegram.read_events(tmp_path) if e["t"] == "covered_unit"]
    assert [(e["course"], e["unit"]) for e in records] == [("itm", "1")]
    assert "Session 1" in api.sent[0] and "no recall questions" in api.sent[0]
    assert "already covered" in api.sent[-1]
    assert coveredrecall.questions(tmp_path, day, records) == []


def test_codes_help_and_unconfigured_course_do_not_unlock_questions(tmp_path):
    day = setup(tmp_path)
    api = FakeBot()
    now = dt.datetime.combine(day, dt.time(8, 7))
    telegram.reply(tmp_path, api, "/codes", now)
    assert "MOD101" in api.sent[-1] and "IT Project Management" in api.sent[-1]
    telegram.reply(tmp_path, api, "cv 1", now)
    assert "not mapped" in api.sent[-1]
    assert not any(e["t"] == "covered_unit" for e in telegram.read_events(tmp_path))


def test_coverage_counts_unique_mapped_units_and_separates_slides(tmp_path):
    day = setup(tmp_path)
    api = FakeBot()
    now = dt.datetime.combine(day, dt.time(8, 7))
    for msg in ("db 1", "db1", "itm 1", "/coverage"):
        telegram.reply(tmp_path, api, msg, now)
    text = api.sent[-1]
    assert "DB: 1/2 mapped textbook units (50%)" in text
    assert "ITM: 1/6 slide sessions (17%)" in text
    assert "CV: coverage unavailable" in text
    assert "not exam readiness" in text
    rows = {r["code"]: r for r in coveredrecall.display(tmp_path, day)["courses"]}
    assert rows["db"]["progress"] == {"done": 1, "total": 2, "percent": 50}
    assert rows["itm"]["progress"] == {"done": 1, "total": 6, "percent": 17}
    assert rows["cv"]["progress"] is None


def test_coverage_ignores_outside_records_and_preserves_known_zero(tmp_path):
    day = setup(tmp_path)
    event = {"t": "covered_unit", "at": day.isoformat(), "course": "db", "unit": "1"}
    events = [{**event, "at": (day + dt.timedelta(days=1)).isoformat()}, {**event, "unit": "9"},
              {**event, "at": (day - dt.timedelta(days=1)).isoformat()}]
    courses = coveredrecall.catalog(tmp_path, day, events)
    assert courses[0]["progress"] == {"done": 0, "total": 2, "percent": 0}


def test_verified_registration_only_book_tracks_exact_count_without_questions(tmp_path):
    day = setup(tmp_path)
    cfg = tmp_path / "life" / "covered-recall.json"
    data = json.loads(cfg.read_text())
    data["catalog"]["sw"] = {"name": "Software Systems", "textbook_units": 5, "module": "MOD505"}
    # Even an old or overlapping mapping must not accidentally unlock questions for the progress-only course.
    data["units"]["sw"] = {"1": ["db-01"]}
    cfg.write_text(json.dumps(data))
    api = FakeBot()
    now = dt.datetime.combine(day, dt.time(8, 7))
    telegram.reply(tmp_path, api, "MOD505 1", now)
    assert "Unit 1 marked covered" in api.sent[-1] and "no recall questions" in api.sent[-1]
    telegram.reply(tmp_path, api, "sw6", now)
    assert "not mapped" in api.sent[-1]
    telegram.reply(tmp_path, api, "/coverage", now)
    assert "SW: 1/5 verified textbook units (20%)" in api.sent[-1]
    rows = {r["code"]: r for r in coveredrecall.display(tmp_path, day)["courses"]}
    assert rows["sw"]["status"] == "textbook progress only; questions not mapped"
    assert rows["sw"]["progress"] == {"done": 1, "total": 5, "percent": 20}
    assert coveredrecall.questions(tmp_path, day, telegram.read_events(tmp_path)) == []
