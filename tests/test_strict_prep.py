"""Strict exam preparation: rounds of a planned size from taught elective items only, half of them reviews; mastery counts;
pool questions of taught lessons; no re-served lessons of an exhausted track; `on` ends a pause. Made-up data only."""
import datetime as dt
import json

from lifeos import daily, hourlesson, lessonplan, lowblock, mastery, quizbank, telegram, tgstyle

D = dt.date
PLAN = ("- elective | 2030-01-20 | db, de | 3 a day\n- prep | 2030-01-01 | saturday\n"
        "- round | 2030-01-07 | 10 | electives\n- round | 2030-02-01 | 6 | all\n"
        "- low-priority | 2030-01-01 | Flute | off\n- low-priority | 2030-02-01 | Flute | on\n")
POOL = ("- Q: Pool one? | A: right one | W: w1; w2; w3 | L: db-01\n"
        "- Q: Pool two? | A: right two | W: w1; w2; w3 | L: db-01\n"
        "- Q: Pool later? | A: right later | W: w1; w2; w3 | L: db-02\n")


class Api:
    def __init__(self):
        self.sent = []

    def send(self, text, buttons=None, **kw):
        self.sent.append(text)

    def updates(self, offset):
        return []


def _home(home, served="2030-01-07,elective,101-db-01-a\n"):
    (home / "life").mkdir(parents=True, exist_ok=True)
    (home / "life" / "study-plan.md").write_text(PLAN, encoding="utf-8")
    (home / "life" / "hourly.md").write_text("- python | What is a list? | a sequence | It is. | a map; a set; a tuple\n"
                                            "- database | Untagged bank question? | yes | Yes. | no; maybe; never\n", encoding="utf-8")
    base = home / "learning" / "lessons" / "elective"
    base.mkdir(parents=True, exist_ok=True)
    for stem in ("101-db-01-a", "102-db-02-b", "201-de-01-c"):
        quiz = "\n".join(f"- Q: {stem} question {n}? | A: r{n} | W: a; b; c" for n in (1, 2, 3))
        (base / f"{stem}.md").write_text(f"# {stem}\nBody.\n\n## Quiz\n{quiz}\n", encoding="utf-8")
    flute = home / "learning" / "lessons" / "flute"
    flute.mkdir(parents=True, exist_ok=True)
    (flute / "001-breath.md").write_text("# Breath\nBody.\n", encoding="utf-8")
    (home / "learning" / "mocks").mkdir(parents=True, exist_ok=True)
    (home / "learning" / "mocks" / "database-pool.md").write_text(POOL, encoding="utf-8")
    (home / "logs").mkdir(exist_ok=True)
    (home / "logs" / "daily.csv").write_text("date,track,lesson\n" + served, encoding="utf-8")
    return home


def _log(home, rows):
    (home / "logs" / "hourly.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_round_size_and_scope_come_from_the_plan_with_ten_by_default(tmp_path):
    home = _home(tmp_path)
    assert tgstyle.ROUND_SIZE == 10
    assert lessonplan.round_size(home, D(2030, 1, 6)) == 10 and lessonplan.round_scope(home, D(2030, 1, 6)) == "all"
    assert lessonplan.round_size(home, D(2030, 1, 8)) == 10 and lessonplan.round_scope(home, D(2030, 1, 8)) == "electives"
    assert lessonplan.round_size(home, D(2030, 2, 2)) == 6 and lessonplan.round_scope(home, D(2030, 2, 2)) == "all"
    assert set(lessonplan.read_plan(home)) == {"elective"}


def test_pool_questions_of_taught_lessons_join_the_bank_and_later_ones_do_not(tmp_path):
    home = _home(tmp_path)
    texts = {q["question"] for q in quizbank.load_bank(home)}
    assert {"Pool one?", "Pool two?"} <= texts and "Pool later?" not in texts
    pool = [q for q in daily.questions(home) if q["qid"].startswith("p:")]
    assert all(q["qid"].split(":")[1] == "elective-101-db-01-a" and q["topic"] == "database" for q in pool)
    assert quizbank.find_question(home, pool[0]["qid"])["answers"] == [pool[0]["answers"][0]]


def test_strict_rounds_draw_only_taught_elective_items(tmp_path):
    home = _home(tmp_path)
    taught = {q["qid"] for q in mastery.items(home, D(2030, 1, 8))}
    assert len(taught) == 5  # three lesson questions and two pool questions of db-01
    seen = []
    for _ in range(5):
        q = mastery.pick(home, [], D(2030, 1, 8), seen)
        seen.append(q["qid"])
    assert set(seen) == taught
    assert mastery.pick(home, [], D(2030, 1, 8), seen) is None


def test_half_of_a_round_comes_from_misses_and_reviews(tmp_path):
    home = _home(tmp_path)
    wrong = "l:elective-101-db-01-a:2"
    events = [{"t": "asked", "at": "2030-01-07T09:00", "qid": wrong, "topic": "database"},
              {"t": "answered", "at": "2030-01-07T09:01", "qid": wrong, "topic": "database", "ok": False}]
    assert mastery.pick(home, events, D(2030, 1, 8), [])["qid"] == wrong  # first slot: a review
    assert mastery.pick(home, events, D(2030, 1, 8), ["x"])["qid"] != wrong  # second slot: something new


def test_mastered_means_right_on_two_different_days(tmp_path):
    home = _home(tmp_path)
    q = "l:elective-101-db-01-a:1"
    once = [{"t": "answered", "at": "2030-01-07T09:01", "qid": q, "topic": "database", "ok": True},
            {"t": "answered", "at": "2030-01-07T10:01", "qid": q, "topic": "database", "ok": True}]
    twice = once + [{"t": "answered", "at": "2030-01-08T09:01", "qid": q, "topic": "database", "ok": True}]
    _log(home, once)
    assert mastery.course_stats(home, D(2030, 1, 8))["database"]["mastered"] == 0
    _log(home, twice)
    stats = mastery.course_stats(home, D(2030, 1, 8))["database"]
    assert (stats["taught"], stats["seen"], stats["right"], stats["mastered"], stats["all"]) == (5, 1, 1, 1, 9)


def test_the_evening_and_coverage_texts_name_what_is_not_yet_mastered(tmp_path):
    home = _home(tmp_path)
    line = " ".join(mastery.evening_lines(home, D(2030, 1, 8)))
    assert "Database" in line and "0/5 mastered" in line and "5 not yet seen" in line
    text = mastery.coverage_text(home, D(2030, 1, 8))
    assert "Database" in text and "Not yet seen" in text and len(text) < 1500


def test_a_strict_round_has_the_planned_size_and_asks_only_taught_items(tmp_path):
    home = _home(tmp_path)
    api = Api()
    telegram._start_round(home, api, dt.datetime(2030, 1, 8, 9, 0))
    events = [json.loads(x) for x in (home / "logs" / "hourly.jsonl").read_text(encoding="utf-8").splitlines()]
    assert next(e for e in events if e["t"] == "round")["size"] == 10
    asked = [e for e in events if e["t"] == "asked"]
    assert asked and asked[0]["qid"] in {q["qid"] for q in mastery.items(home, D(2030, 1, 8))}


def test_an_exhausted_track_is_not_served_again(tmp_path, monkeypatch):
    home = _home(tmp_path, served="2030-01-07,elective,101-db-01-a\n2030-01-07,flute,001-breath\n")
    monkeypatch.setattr("lifeos.daily.TRACKS", ("class", "career", "flute", "elective"))
    monkeypatch.setattr(hourlesson, "TIME_WEIGHT", {(0, 24): {"flute": 100.0, "elective": 0.1}})
    assert hourlesson.choose_track(home, dt.datetime(2030, 2, 4, 9, 0), [])[0] != "flute"
    assert hourlesson.next_lesson(home, "flute") is None


def test_on_ends_a_pause_without_making_it_a_low_priority_block(tmp_path):
    home = _home(tmp_path)
    assert lowblock.paused(home, D(2030, 1, 8)) == {"flute"}
    assert lowblock.paused(home, D(2030, 2, 2)) == set()
    assert lowblock.active(home, D(2030, 2, 2)) == {} and lowblock.tracks(home, D(2030, 2, 2)) == set()


def test_the_lesson_card_and_plan_name_the_planned_round_size(tmp_path):
    home = _home(tmp_path)
    card = hourlesson.card(home, "elective", "elective-101-db-01-a", "", dt.datetime(2030, 2, 2, 9, 0))
    assert "6 questions on this" in card
    lines = lessonplan.brief_lines(home, D(2030, 1, 8), daily.load(home))
    assert any("followed by 10 questions" in line for line in lines)


def test_pool_lines_need_a_lesson_tag_and_three_distinct_wrong_options(tmp_path):
    from lifeos import poolbank
    home = _home(tmp_path)
    (home / "learning" / "mocks" / "database-pool.md").write_text(
        POOL + "- Q: No tag? | A: x | W: a; b; c\n- Q: Same options? | A: a | W: a; b; c | L: db-01\n", encoding="utf-8")
    assert [i["tag"] for i in poolbank.read(home, "database")] == ["db-01", "db-01", "db-02"]
    assert poolbank.qid("elective-101-db-01-a", "Pool one?").startswith("p:elective-101-db-01-a:")


def test_new_items_start_with_the_latest_lesson_of_the_day(tmp_path):
    home = _home(tmp_path, served="2030-01-07,elective,101-db-01-a\n2030-01-07,elective,102-db-02-b\n")
    assert mastery.pick(home, [], D(2030, 1, 8), [])["qid"] == "l:elective-102-db-02-b:1"
