"""Bot ideas: exam countdown in the plan, error-cause commands, pause. Made-up data only."""
import datetime as dt

from lifeos import telegram
from test_review_fixes import Fake, _bank, at, evs, Q1


def test_the_morning_plan_names_the_nearest_exam(tmp_path):
    _bank(tmp_path, Q1)
    (tmp_path / "life").mkdir(exist_ok=True)
    (tmp_path / "life" / "exams.md").write_text("- 2026-12-11 | sql | exam | 2\n- 2026-12-20 | sql | exam | 2\n- 2027-03-02 | alpha | exam | 1\n", encoding="utf-8")
    text = telegram._plan_text(tmp_path, dt.datetime(2026, 12, 1, 7, 5))
    assert "10 days" in text and "sql" in text


def test_a_wrong_answer_offers_cause_commands_and_logs_the_choice(tmp_path):
    _bank(tmp_path, Q1)
    api = Fake()
    telegram.reply(tmp_path, api, "/round", at(9))
    telegram.reply(tmp_path, api, "limit", at(9, 1))
    assert "/slip" in api.sent[-1] and "/concept" in api.sent[-1]
    telegram.reply(tmp_path, api, "/concept", at(9, 2))
    causes = [e for e in evs(tmp_path) if e["t"] == "cause"]
    assert causes and causes[0]["cause"] == "concept"
    telegram.reply(tmp_path, api, "/concept", at(9, 3))  # nothing new to tag
    assert len([e for e in evs(tmp_path) if e["t"] == "cause"]) == 1


def test_pause_silences_the_hourly_round_until_it_ends(tmp_path):
    _bank(tmp_path, Q1)
    api = Fake()
    telegram.reply(tmp_path, api, "/pause 2h", at(9))
    n = len(api.sent)
    telegram.tick(tmp_path, api, 5, at(10))
    assert len(api.sent) == n
    telegram.tick(tmp_path, api, 5, at(12))
    assert len(api.sent) > n
    telegram.reply(tmp_path, api, "/pause 5h", at(13))
    telegram.reply(tmp_path, api, "/pause off", at(13, 1))
    telegram.tick(tmp_path, api, 5, at(14))
    assert len(api.sent) > n + 1
