import datetime as dt
import json

from lifeos import hourlesson, telegram


class Api:
    def __init__(self):
        self.sent = []

    def send(self, text, buttons=None, **kw):
        self.sent.append(text)

    def updates(self, offset):
        return []


def make_lessons(home, track, n=3):
    d = home / "learning" / "lessons" / track
    d.mkdir(parents=True)
    for i in range(1, n + 1):
        quiz = "\n".join(f"- Q: {track}{i} question {k}? | A: ans{k} | W: x{k}; y{k}; z{k}" for k in range(1, 6))
        (d / f"{i:03d}-{track}-topic-{i}.md").write_text(f"# {track.title()} lesson {i}\n\nThe body of lesson {i}.\n\n## Quiz\n{quiz}\n", encoding="utf-8")


def at(h, d=14):
    return dt.datetime(2026, 12, d, h, 7)


def test_morning_prefers_class_and_evening_german_when_nothing_is_weak(tmp_path):
    for t in ("class", "career", "german"):
        make_lessons(tmp_path, t)
    assert hourlesson.choose_track(tmp_path, at(8), [])[0] == "class"
    assert hourlesson.choose_track(tmp_path, at(20), [])[0] == "german"


def test_a_weak_track_is_chosen_even_in_its_off_hour(tmp_path):
    for t in ("class", "career", "german"):
        make_lessons(tmp_path, t)
    log = tmp_path / "logs"
    log.mkdir()
    rows = [{"t": "answered", "topic": "career", "ok": False, "at": "2026-12-13T10:00"} for _ in range(12)]
    rows += [{"t": "answered", "topic": "class", "ok": True, "at": "2026-12-13T10:00"} for _ in range(12)]
    (log / "hourly.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    track, why = hourlesson.choose_track(tmp_path, at(8), [])
    assert track == "career" and "weak" in why.lower()


def test_the_same_track_does_not_come_three_times_in_a_row(tmp_path):
    for t in ("class", "career", "german"):
        make_lessons(tmp_path, t)
    last = [{"t": "lesson", "track": "class"}, {"t": "lesson", "track": "class"}]
    assert hourlesson.choose_track(tmp_path, at(8), last)[0] != "class"


def test_the_card_has_title_body_and_what_comes_next(tmp_path):
    make_lessons(tmp_path, "class")
    card = hourlesson.card(tmp_path, "class", "class-001-class-topic-1", "weakest track", at(9))
    assert "Class lesson 1" in card and "The body of lesson 1." in card and "10 questions" in card and "weakest track" in card


def test_a_lesson_is_served_once_then_its_questions_come_next_hour(tmp_path):
    make_lessons(tmp_path, "class")
    api = Api()
    telegram.tick(tmp_path, api, 1, at(8))      # lesson 1 goes out; no earlier lesson, so a normal round
    assert any("Class lesson 1" in s for s in api.sent)
    api.sent.clear()
    telegram.tick(tmp_path, api, 1, at(9))      # round about lesson 1, then lesson 2
    assert any("Class lesson 2" in s for s in api.sent)
    assert any("class1 question" in s for s in api.sent)
    assert not any("class2 question" in s for s in api.sent)


def test_round_questions_stay_on_the_lesson_even_after_the_next_lesson_is_logged(tmp_path):
    make_lessons(tmp_path, "class")
    api = Api()
    telegram.tick(tmp_path, api, 1, at(8))
    telegram.tick(tmp_path, api, 1, at(9))
    events = telegram.read_events(tmp_path)
    q = hourlesson.round_question(tmp_path, events)
    assert q is not None and "class1" in q["question"]


def test_summary_counts_lessons_today_and_names_the_last(tmp_path):
    make_lessons(tmp_path, "class")
    telegram.tick(tmp_path, Api(), 1, at(8))
    s = hourlesson.summary(tmp_path, dt.date(2026, 12, 14))
    assert s["today"] == 1 and s["last"]["title"] == "Class lesson 1"


def test_summary_uses_raw_answers_for_display(tmp_path):
    log = tmp_path / "logs"
    log.mkdir()
    (log / "hourly.jsonl").write_text(
        '{"t":"answered","topic":"career","at":"2026-12-14T09:00","ok":false}\n', encoding="utf-8"
    )
    row = next(r for r in hourlesson.summary(tmp_path, dt.date(2026, 12, 14))["tracks"] if r["track"] == "career")
    assert (row["right"], row["answers"], row["accuracy"]) == (0, 1, 0)
    assert hourlesson.accuracy(tmp_path)["career"] == (1 / 3, 1)
