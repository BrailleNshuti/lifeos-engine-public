"""Saturday mock prep in the phone bot: a digest of the week, misses first, rounds from the week's lessons only, quiet from 13:00.
Made-up data only."""
import datetime as dt
import json

from lifeos import telegram, tgprep

SAT = dt.date(2030, 1, 5)  # a Saturday


class Api:
    def __init__(self):
        self.sent = []

    def send(self, text, buttons=None, **kw):
        self.sent.append(text)

    def updates(self, offset):
        return []


def _home(home):
    base = home / "learning" / "lessons" / "elective"
    base.mkdir(parents=True)
    rows = ["date,track,lesson"]
    for i in range(1, 7):
        stem = f"1{i:02d}-db-{i:02d}-topic"
        quiz = "\n".join(f"- Q: db{i} question {k}? | A: ans{k} | W: x{k}; y{k}; z{k}" for k in range(1, 4))
        (base / f"{stem}.md").write_text(f"# Database topic {i}\nBody {i}.\n- First point {i}.\n**Earns marks:** key point {i}.\n\n"
                                         f"## Quiz\n{quiz}\n", encoding="utf-8")
        if i <= 5:  # lesson 1 a week earlier, 2 to 5 this week, 6 not served yet
            rows.append(f"{'2029-12-27' if i == 1 else f'2030-01-0{i - 1}'},elective,{stem}")
    for i in range(1, 3):
        (home / "learning" / "lessons" / "elective" / f"2{i:02d}-de-{i:02d}-flow.md").write_text(
            f"# Flow {i}\nBody.\n\n## Quiz\n- Q: de{i}? | A: a | W: b; c; d\n", encoding="utf-8")
    (home / "logs").mkdir()
    (home / "logs" / "daily.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    (home / "life").mkdir()
    (home / "life" / "study-plan.md").write_text("- elective | 2030-02-01 | db, de | 2 a day\n- prep | 2030-01-01 | saturday\n",
                                                 encoding="utf-8")


def _wrong(home, qid, at="2030-01-03T10:07"):
    telegram._add(home, {"t": "asked", "at": at, "qid": qid, "topic": "database"})
    telegram._add(home, {"t": "answered", "at": at, "qid": qid, "topic": "database", "answer": "no", "ok": False})


def test_week_lessons_are_the_seven_days_before(tmp_path):
    _home(tmp_path)
    assert [s[:9] for s in tgprep.week_lessons(tmp_path, SAT)] == ["102-db-02", "103-db-03", "104-db-04", "105-db-05"]


def test_pack_has_coverage_misses_digest_and_checklist(tmp_path):
    _home(tmp_path)
    _wrong(tmp_path, "l:elective-103-db-03-topic:2")
    (tmp_path / "logs" / "misses.jsonl").write_text(
        json.dumps({"date": "2030-01-04", "topic": "database", "cause": "concept", "rule": "missing:keys"}) + "\n", encoding="utf-8")
    text = tgprep.pack_text(tmp_path, dt.datetime(2030, 1, 5, 7, 7), telegram.read_events(tmp_path))
    assert "Tomorrow's mock" in text and "Database: lessons 1-5 of 6" in text and "Data Engineering: not started" in text
    missed = text.index("db3 question 2? -> ans2")
    digest = text.index("Database topic 2")
    assert missed < digest and "keys" in text
    assert "key point 2" in text and "/lesson 102-db-02" in text and "Database topic 1" not in text[digest:]
    assert "Checklist" in text and "13:00" in text


def test_prep_question_comes_from_the_week_and_misses_first(tmp_path):
    _home(tmp_path)
    _wrong(tmp_path, "l:elective-104-db-04-topic:3")
    _wrong(tmp_path, "l:elective-101-db-01-topic:1")  # older lesson: not part of this week's practice
    events = telegram.read_events(tmp_path)
    q = tgprep.next_question(tmp_path, events, SAT)
    assert q["qid"] == "l:elective-104-db-04-topic:3" and "date" not in q
    seen = set()
    for _ in range(12):
        q = tgprep.next_question(tmp_path, events, SAT, exclude=seen)
        seen.add(q["qid"])
    assert all(any(f"10{i}-db-0{i}" in qid for i in range(2, 6)) for qid in seen)
    assert tgprep.next_question(tmp_path, events, SAT, exclude=seen) is None


def test_saturday_morning_tick_sends_the_pack_and_a_prep_round_without_a_new_lesson(tmp_path):
    _home(tmp_path)
    before = (tmp_path / "logs" / "daily.csv").read_text(encoding="utf-8")
    api = Api()
    telegram.tick(tmp_path, api, 1, dt.datetime(2030, 1, 5, 7, 7))
    text = "\n".join(api.sent)
    assert "Mock prep" in text and "Question (database)" in text and "Lesson ·" not in text
    asked = [e for e in telegram.read_events(tmp_path) if e["t"] == "asked"]
    assert asked[0]["qid"].split(":")[1][:18] in {f"elective-10{i}-db-0{i}" for i in range(2, 6)}
    assert (tmp_path / "logs" / "daily.csv").read_text(encoding="utf-8") == before
    api.sent.clear()
    telegram.tick(tmp_path, api, 1, dt.datetime(2030, 1, 5, 10, 7))
    assert "Checklist" not in "\n".join(api.sent) and any("Question (database)" in s for s in api.sent)


def test_saturday_afternoon_and_evening_are_quiet(tmp_path):
    _home(tmp_path)
    api = Api()
    for hour in (13, 15, 21, 22):
        telegram.tick(tmp_path, api, 1, dt.datetime(2030, 1, 5, hour, 7))
    assert api.sent == []


def test_prep_command_sends_the_pack_and_starts_a_round_any_day(tmp_path):
    _home(tmp_path)
    api = Api()
    telegram.reply(tmp_path, api, "/prep", dt.datetime(2030, 1, 3, 18, 0))
    text = "\n".join(api.sent)
    assert "Mock prep" in text and "Sunday's mock" in text and "Question (database)" in text
    assert telegram._round(telegram.read_events(tmp_path))["prep"] is True


def test_help_names_prep(tmp_path):
    api = Api()
    telegram.reply(tmp_path, api, "/help", dt.datetime(2030, 1, 3, 18, 0))
    assert "/prep" in api.sent[-1]


def test_normal_days_still_serve_lessons(tmp_path):
    _home(tmp_path)
    api = Api()
    telegram.tick(tmp_path, api, 1, dt.datetime(2030, 1, 6, 8, 7))
    assert any("Lesson · elective" in s for s in api.sent)
