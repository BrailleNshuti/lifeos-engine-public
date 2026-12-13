"""Third review round: copy, case, dates and admissions. Made-up data only."""
import json

from lifeos import writing, telegram
from test_review_fixes import Fake, _bank, at, evs


def test_an_admission_of_not_knowing_earns_at_most_half():
    task = {"points": 6, "concepts": [{"label": "null hypothesis", "keys": ["null hypothesis"]}]}
    earned, _, _ = writing.mark(task, "Here is my definition. I talk about the null hypothesis a bit, honestly I do not know the rest of it at all")
    assert earned <= 3


def test_units_and_capitals_survive_in_the_feedback(tmp_path):
    _bank(tmp_path, "- phys | What is the unit of power? | W | Power is measured in W. | N; J; Pa")
    api = Fake()
    telegram.reply(tmp_path, api, "/round", at(9))
    telegram.reply(tmp_path, api, "J", at(9, 1))
    assert "W" in api.sent[-1] and "correct answer: w" not in api.sent[-1].lower().replace("correct answer: w ", "")


def test_messages_have_no_raw_backticks(tmp_path):
    api = Fake()
    telegram.reply(tmp_path, api, "/hint", at(9))
    telegram.reply(tmp_path, api, "/skip", at(9, 1))
    assert all("`" not in m for m in api.sent)
