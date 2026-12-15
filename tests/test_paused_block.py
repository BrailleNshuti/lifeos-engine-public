"""A low-priority block set to `off` is paused: its track serves no lesson, its questions stay out of the rounds, and no plan
text names it, until a later line restarts it. Made-up data only."""
import datetime as dt

from lifeos import hourlesson, lowblock, telegram, tgtext

D = dt.date
PAUSE, BACK = D(2030, 1, 9), D(2030, 2, 7)  # a Wednesday in the pause, the restart day
PLAN = ("- elective | 2030-03-01 | db | 2 a day\n- prep | 2030-01-01 | saturday\n"
        "- low-priority | 2030-01-01 | Flute | 20 min after everything else\n"
        "- low-priority | 2030-01-05 | Flute | off\n"
        "- low-priority | 2030-02-07 | Flute | 20 min after everything else\n")


class Api:
    def __init__(self):
        self.sent = []

    def send(self, text, buttons=None, **kw):
        self.sent.append(text)

    def updates(self, offset):
        return []


def _home(home):
    (home / "life").mkdir()
    (home / "life" / "study-plan.md").write_text(PLAN, encoding="utf-8")
    (home / "life" / "hourly.md").write_text(
        "- flute | Which note is this? | c | It is C. | d; e; f\n- flute | And this one? | g | It is G. | a; b; f\n", encoding="utf-8")
    for track, code in (("flute", "001-breath"), ("flute", "002-scales")):
        base = home / "learning" / "lessons" / track
        base.mkdir(parents=True, exist_ok=True)
        (base / f"{code}.md").write_text("# A flute topic\nBody.\n\n## Quiz\n- Q: flute q? | A: r | W: a; b; c\n", encoding="utf-8")
    base = home / "learning" / "lessons" / "elective"
    base.mkdir(parents=True)
    (base / "101-db-01-topic.md").write_text("# db 1\nBody.\n\n## Quiz\n- Q: db q? | A: r | W: a; b; c\n", encoding="utf-8")
    (home / "logs").mkdir()
    (home / "logs" / "daily.csv").write_text("date,track,lesson\n2030-01-02,flute,001-breath\n2030-01-02,elective,101-db-01-topic\n", encoding="utf-8")


def test_paused_is_the_set_of_labels_whose_latest_line_is_off(tmp_path):
    _home(tmp_path)
    assert lowblock.paused(tmp_path, D(2030, 1, 4)) == set()
    assert lowblock.paused(tmp_path, PAUSE) == {"flute"}
    assert lowblock.paused(tmp_path, BACK) == set()


def test_a_paused_track_serves_no_lesson(tmp_path, monkeypatch):
    _home(tmp_path)
    monkeypatch.setattr("lifeos.daily.TRACKS", ("class", "career", "flute", "elective"))
    monkeypatch.setattr(hourlesson, "TIME_WEIGHT", {(0, 24): {"flute": 100.0, "elective": 0.1}})
    track, _ = hourlesson.choose_track(tmp_path, dt.datetime(2030, 1, 9, 20, 7), [])
    assert track != "flute"
    assert hourlesson.choose_track(tmp_path, dt.datetime(2030, 2, 7, 20, 7), [])[0] == "flute"


def test_round_questions_skip_a_paused_topic(tmp_path, monkeypatch):
    _home(tmp_path)
    monkeypatch.setattr("lifeos.daily.TRACKS", ("class", "career", "flute", "elective"))
    events = [{"t": "lesson", "at": "2030-01-08T20:07", "track": "flute", "key": "flute-001-breath", "title": "A flute topic"},
              {"t": "round", "kind": "mc", "size": 5, "at": "2030-01-09T07:07"}]
    assert hourlesson.round_question(tmp_path, events, PAUSE) is None
    assert hourlesson.round_question(tmp_path, events, BACK) is not None
    for _ in range(5):
        q = telegram._next_question(tmp_path, [], None, PAUSE, mc=True)
        assert q is None or q["topic"] != "flute"
    assert telegram._focus_topic(tmp_path, PAUSE) != "flute"
    topics = {telegram._next_question(tmp_path, [], "flute", BACK, mc=True)["topic"]}
    assert topics == {"flute"}


def test_no_plan_text_names_a_paused_block(tmp_path):
    _home(tmp_path)
    for day in (PAUSE, D(2030, 1, 12)):  # a weekday and a prep Saturday
        text = tgtext.plan_text(tmp_path, dt.datetime.combine(day, dt.time(6)))
        assert "Flute" not in text and "flute" not in text.lower()
    assert lowblock.evening_lines(tmp_path, PAUSE) == []
    saturday = tgtext.plan_text(tmp_path, dt.datetime(2030, 2, 9, 6, 0))
    assert "Flute, if at all, before 13:00" in saturday


def test_the_hourly_tick_in_the_pause_sends_no_paused_lesson_or_question(tmp_path, monkeypatch):
    _home(tmp_path)
    monkeypatch.setattr("lifeos.daily.TRACKS", ("class", "career", "flute", "elective"))
    api = Api()
    for hour in (7, 12, 19, 20, 21):
        telegram.tick(tmp_path, api, 1, dt.datetime(2030, 1, 9, hour, 7))
    sent = "\n".join(api.sent)
    assert "flute" not in sent.lower()
