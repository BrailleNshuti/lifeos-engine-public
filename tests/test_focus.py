"""The focus brain: which course the next question should come from. Made-up courses and dates only."""
import datetime as dt
import json

from lifeos import focus

DAY = dt.date(2026, 12, 12)


def _home(tmp_path, exams, answers=()):
    (tmp_path / "life").mkdir()
    (tmp_path / "logs").mkdir()
    (tmp_path / "life" / "exams.md").write_text("# Exams\n" + "\n".join(exams) + "\n", encoding="utf-8")
    lines = [json.dumps({"t": "answered", "at": f"{d}T09:00", "qid": f"q{i}", "topic": t, "ok": ok}) for i, (t, d, ok) in enumerate(answers)]
    (tmp_path / "logs" / "hourly.jsonl").write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return tmp_path


def test_reads_dates_months_and_skips_bad_or_past_lines(tmp_path):
    home = _home(tmp_path, ["- 2027-03-02 | alpha | exam", "- 2027-05 | beta | case | 2", "- soon | gamma | exam", "- 2026-11-01 | old | exam", "- 2027-02-30 | impossible | exam"])
    rows = {r["topic"]: r for r in focus.read_exams(home, DAY)}
    assert set(rows) == {"alpha", "beta"}
    assert rows["alpha"]["date"] == dt.date(2027, 3, 2) and not rows["alpha"]["approx"]
    assert rows["beta"]["date"] == dt.date(2027, 5, 15) and rows["beta"]["approx"] and rows["beta"]["weight"] == 2


def test_nearer_exam_ranks_first_when_nothing_is_known(tmp_path):
    home = _home(tmp_path, ["- 2027-08-10 | far | exam", "- 2027-02-01 | near | exam"])
    assert [r["topic"] for r in focus.ranked(home, DAY)] == ["near", "far"]


def test_weak_topic_beats_strong_topic_on_the_same_date(tmp_path):
    answers = [("strong", "2026-12-11", True)] * 8 + [("weak", "2026-12-11", False)] * 8
    home = _home(tmp_path, ["- 2027-03-02 | strong | exam", "- 2027-03-02 | weak | exam"], answers)
    rows = focus.ranked(home, DAY)
    assert rows[0]["topic"] == "weak" and rows[0]["accuracy"] < rows[1]["accuracy"]


def test_a_topic_not_practised_for_long_beats_one_done_today(tmp_path):
    answers = [("fresh", "2026-12-12", True)] * 4 + [("stale", "2026-11-20", True)] * 4
    home = _home(tmp_path, ["- 2027-03-02 | fresh | exam", "- 2027-03-02 | stale | exam"], answers)
    assert focus.ranked(home, DAY)[0]["topic"] == "stale"


def test_topics_without_an_exam_stay_in_the_list_but_last(tmp_path):
    home = _home(tmp_path, ["- 2027-03-02 | alpha | exam"])
    rows = focus.ranked(home, DAY, extra_topics=("german",))
    assert [r["topic"] for r in rows] == ["alpha", "german"] and rows[1]["days_left"] is None


def test_pick_topic_is_repeatable_and_none_without_a_file(tmp_path):
    home = _home(tmp_path, ["- 2027-03-02 | alpha | exam", "- 2027-08-10 | beta | exam"])
    assert focus.pick_topic(home, DAY, seed=3) == focus.pick_topic(home, DAY, seed=3)
    assert focus.pick_topic(tmp_path / "nowhere", DAY, seed=3) is None
    picks = {focus.pick_topic(home, DAY, seed=s) for s in range(200)}
    assert picks == {"alpha", "beta"}


def test_text_gives_a_reason_for_each_topic(tmp_path):
    answers = [("alpha", "2026-12-11", False)] * 6
    home = _home(tmp_path, ["- 2027-03-02 | alpha | exam"], answers)
    out = focus.text(home, DAY)
    assert "alpha" in out and "days" in out and "0 of 6 right" in out
    assert "No exams.md" in focus.text(tmp_path / "nowhere", DAY)


def test_telegram_asks_from_the_focus_topic_only_when_the_bank_has_it(tmp_path):
    from lifeos import telegram
    home = _home(tmp_path, ["- 2027-03-02 | sql | exam", "- 2027-03-03 | no-such-topic | exam"])
    topics = {focus.pick_topic(home, DAY, extra_topics=("sql",), seed=s) for s in range(50)}
    assert topics == {"sql", "no-such-topic"}
    picked = {telegram._focus_topic(home, DAY) for _ in range(80)}
    assert "no-such-topic" not in picked and None not in picked and "sql" in picked
    assert telegram._focus_topic(tmp_path / "nowhere", DAY) is None


def test_focus_command_in_telegram_shows_the_ranking(tmp_path):
    from lifeos import telegram
    home = _home(tmp_path, ["- 2027-03-02 | sql | exam"])
    sent = []
    api = type("Api", (), {"send": lambda self, t, buttons=None: sent.append(t)})()
    telegram.reply(home, api, "/focus", dt.datetime(2026, 12, 12, 10, 0))
    assert "sql" in sent[0] and "Focus now" in sent[0]


def test_exam_eve_sprint_takes_over_the_last_three_days(tmp_path):
    import datetime as dt
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "exams.md").write_text("- 2026-12-15 | networks | written-exam | 1 | booked\n- 2026-12-20 | database | exam | 3\n- 2027-01 | robotics | exam | 3\n", encoding="utf-8")
    today = dt.date(2026, 12, 13)
    assert focus.sprint(tmp_path, today) == {"topic": "networks", "days_left": 2, "date": "2026-12-15"}
    assert all(focus.pick_topic(tmp_path, today, extra_topics=["database"], seed=s) == "networks" for s in range(10))
    assert focus.sprint(tmp_path, dt.date(2026, 12, 1)) is None


def test_only_confirmed_written_sittings_override_not_targets_or_cases(tmp_path):
    today = dt.date(2026, 12, 12)
    home = _home(tmp_path, [
        "- 2026-12-12 | old-style | exam | 3",
        "- 2026-12-12 | case | case | 3 | confirmed",
        "- 2026-12-13 | placeholder | written-exam | 3 | target",
        "- 2026-12-14 | verified | written-exam | scheduled-on-demand",
        "- 2026-12 | month | written-exam | 2 | booked",
    ])
    rows = {r["topic"]: r for r in focus.ranked(home, today)}
    assert rows["old-style"]["status"] == "unverified"
    assert rows["placeholder"]["status"] == "target"
    assert rows["case"]["status"] == "confirmed"
    assert rows["month"]["approx"]
    assert focus.sprint(home, today, only={"case", "placeholder", "old-style", "month"}) is None
    assert focus.sprint(home, today, only={"verified"}) == {
        "topic": "verified", "days_left": 2, "date": "2026-12-14",
    }


def test_target_does_not_hide_later_confirmed_sitting_for_same_topic(tmp_path):
    home = _home(tmp_path, [
        "- 2026-12-12 | sql | written-exam | 3 | planned",
        "- 2026-12-14 | sql | written-exam | 1 | confirmed",
    ])
    assert focus.read_exams(home, DAY)[0]["status"] == "planned"
    assert focus.sprint(home, DAY, only={"sql"})["date"] == "2026-12-14"
