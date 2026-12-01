import datetime as dt
import json

from lifeos import telegram

TZ = dt.timezone.utc


class Fake:
    def __init__(self, incoming=()):
        self.sent, self.incoming, self.offsets = [], list(incoming), []

    def send(self, text):
        self.sent.append(text)

    def updates(self, offset):
        self.offsets.append(offset)
        return [u for u in self.incoming if u["update_id"] >= offset]


def msg(uid, text, chat=42):
    return {"update_id": uid, "message": {"chat": {"id": chat}, "text": text}}


def at(h, m=5, day=1):
    return dt.datetime(2026, 12, day, h, m)


def events(home):
    return [json.loads(x) for x in (home / "logs" / "hourly.jsonl").read_text().splitlines()]


def test_one_question_per_hour_and_none_outside_the_window(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    telegram.tick(tmp_path, api, 42, at(10, 40))
    assert len(api.sent) == 1 and "Question" in api.sent[0]
    telegram.tick(tmp_path, api, 42, at(3))
    assert len(api.sent) == 1


def test_a_right_answer_is_recorded_and_praised(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    q = telegram.find_question(tmp_path, [e for e in events(tmp_path) if e["t"] == "asked"][0]["qid"])
    api.incoming = [msg(1, q["answers"][0])]
    telegram.tick(tmp_path, api, 42, at(10, 30))
    assert [e["ok"] for e in events(tmp_path) if e["t"] == "answered"] == [True]
    assert "Right" in api.sent[-1]


def test_a_wrong_answer_gets_the_correction_and_comes_back(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    qid = [e for e in events(tmp_path) if e["t"] == "asked"][0]["qid"]
    api.incoming = [msg(1, "no idea")]
    telegram.tick(tmp_path, api, 42, at(10, 30))
    q = telegram.find_question(tmp_path, qid)
    assert "Not quite" in api.sent[-1] and q["answers"][0] in api.sent[-1]
    telegram.tick(tmp_path, api, 42, at(11))
    telegram.tick(tmp_path, api, 42, at(12))
    assert [e for e in events(tmp_path) if e["t"] == "asked"][-1]["qid"] == qid


def test_other_chats_are_ignored_and_updates_are_not_replayed(tmp_path):
    api = Fake([msg(5, "hello", chat=99)])
    telegram.tick(tmp_path, api, 42, at(10))
    telegram.tick(tmp_path, api, 42, at(11))
    assert not [e for e in events(tmp_path) if e["t"] == "answered"]
    assert api.offsets[-1] == 6


def test_private_looking_answers_are_not_stored(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(10))
    api.incoming = [msg(1, "my iban DE89370400440532013000")]  # lifeos-guard: allow
    telegram.tick(tmp_path, api, 42, at(10, 30))
    assert "DE89" not in (tmp_path / "logs" / "hourly.jsonl").read_text()
    assert "not saved" in api.sent[-1].lower()


def test_morning_plan_once_a_day_and_evening_summary(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "gym.md").write_text("- Tue: Back and biceps\n")
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(6))
    telegram.tick(tmp_path, api, 42, at(6, 50))
    assert sum("Good morning" in s for s in api.sent) == 1
    telegram.tick(tmp_path, api, 42, at(10))
    api.incoming = [msg(1, "no idea")]
    telegram.tick(tmp_path, api, 42, at(10, 30))
    telegram.tick(tmp_path, api, 42, at(22))
    last = api.sent[-1]
    assert "0/1" in last and "Correction" in last and "Quote" in last


def test_a_second_morning_message_lists_the_top_three(tmp_path):
    api = Fake()
    telegram.tick(tmp_path, api, 42, at(9))
    assert any("Top 3" in s for s in api.sent)
