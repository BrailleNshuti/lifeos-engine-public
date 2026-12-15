"""/lesson: read lessons again on demand without touching the plan. All lesson files here are made up at run time."""
import datetime as dt
import json

from lifeos import daily, hourlesson, telegram, tglesson, tgreceipt, tgstyle

NOW = dt.datetime(2030, 3, 4, 15, 20)
TODAY = NOW.date().isoformat()


class Api:
    def __init__(self):
        self.sent = []

    def send(self, text, buttons=None, **kw):
        self.sent.append(text)

    def updates(self, offset):
        return []


def write_lesson(home, track, stem, title, body="A short made-up body."):
    d = home / "learning" / "lessons" / track
    d.mkdir(parents=True, exist_ok=True)
    quiz = "- Q: What is the secret word? | A: zebrafruit | W: one; two; three\n"
    (d / f"{stem}.md").write_text(f"# {title}\n\n{body}\n\n## Quiz\n{quiz}", encoding="utf-8")


def make_home(home):
    write_lesson(home, "elective", "101-db-01-tables", "Tables and rows")
    write_lesson(home, "elective", "102-db-02-keys", "Keys")
    write_lesson(home, "elective", "103-de-01-pipes", "Pipelines")
    write_lesson(home, "elective", "104-de-02-batches", "Batches")
    write_lesson(home, "elective", "105-de-03-streams", "Streams")
    write_lesson(home, "class", "001-sample-sets", "Sample sets")
    write_lesson(home, "german", "001-greetings", "Greetings")
    logs = home / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    rows = ["date,track,lesson", "2030-03-03,elective,101-db-01-tables",
            f"{TODAY},class,001-sample-sets", f"{TODAY},elective,103-de-01-pipes"]
    (logs / "daily.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    events = [{"t": "lesson", "at": f"{TODAY}T09:07", "track": "class", "key": "class-001-sample-sets", "title": "Sample sets"}]
    (logs / "hourly.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")


def send(home, text):
    api = Api()
    telegram.reply(home, api, text, NOW)
    return api.sent


def test_lesson_resends_every_lesson_served_today_oldest_first_without_answers(tmp_path):
    make_home(tmp_path)
    sent = send(tmp_path, "/lesson")
    joined = "\n".join(sent)
    assert joined.index("Sample sets") < joined.index("Pipelines")
    assert "Tables and rows" not in joined  # served yesterday
    assert "A short made-up body." in joined
    assert "zebrafruit" not in joined and "secret word" not in joined and "Quiz" not in joined


def test_lesson_with_nothing_served_today_says_so_and_points_to_the_list(tmp_path):
    write_lesson(tmp_path, "elective", "101-db-01-tables", "Tables and rows")
    sent = send(tmp_path, "/lesson")
    assert len(sent) == 1 and "/lesson list" in sent[0] and "\n" not in sent[0]


def test_lesson_by_full_code(tmp_path):
    make_home(tmp_path)
    sent = send(tmp_path, "/lesson 102-db-02")
    assert "Keys" in "\n".join(sent) and "zebrafruit" not in "\n".join(sent)


def test_lesson_by_number_and_by_course_letters_forgiving_case_and_spaces(tmp_path):
    make_home(tmp_path)
    assert "Streams" in "\n".join(send(tmp_path, "/lesson 105"))
    assert "Tables and rows" in "\n".join(send(tmp_path, "/LESSON   DB 1"))
    assert "Streams" in "\n".join(send(tmp_path, "/lesson de 3"))
    assert "Greetings" in "\n".join(send(tmp_path, "/lesson german 001"))


def test_unknown_code_gives_a_short_hint_with_close_matches(tmp_path):
    make_home(tmp_path)
    sent = send(tmp_path, "/lesson 109-db-09")
    assert len(sent) == 1 and "/lesson list" in sent[0]
    assert "101-db-01" in sent[0] and sent[0].count("\n") <= 6
    vague = send(tmp_path, "/lesson de")  # three lessons match: ask which one
    assert len(vague) == 1 and "103-de-01" in vague[0] and "105-de-03" in vague[0]
    assert "Traceback" not in send(tmp_path, "/lesson ###")[0]


def test_lesson_list_marks_served_and_not_served(tmp_path):
    make_home(tmp_path)
    text = "\n".join(send(tmp_path, "/lesson list"))
    lines = {line.split(" ", 2)[1]: line for line in text.splitlines() if "-db-" in line or "-de-" in line}
    assert lines["101-db-01"].startswith("✅") and lines["103-de-01"].startswith("✅")
    assert not lines["102-db-02"].startswith("✅") and "Keys" in lines["102-db-02"]
    assert "Greetings" not in text  # elective by default
    assert "Greetings" in "\n".join(send(tmp_path, "/lesson list german"))
    assert "/lesson list" in send(tmp_path, "/lesson list nosuchtrack")[0]


def test_lesson_commands_change_no_log_and_not_what_the_next_tick_serves(tmp_path):
    make_home(tmp_path)
    files = [tmp_path / "logs" / "daily.csv", tmp_path / "logs" / "hourly.jsonl"]
    before = [f.read_bytes() for f in files]
    events = telegram.read_events(tmp_path)
    nxt = hourlesson.choose_track(tmp_path, NOW, events), [hourlesson.next_lesson(tmp_path, t) for t in daily.TRACKS]
    for text in ("/lesson", "/lesson 102", "/lesson db 1", "/lesson list", "/lesson list class", "/lesson nope"):
        send(tmp_path, text)
    assert [f.read_bytes() for f in files] == before
    assert sorted(p.name for p in (tmp_path / "logs").iterdir()) == ["daily.csv", "hourly.jsonl"]
    assert (hourlesson.choose_track(tmp_path, NOW, events), [hourlesson.next_lesson(tmp_path, t) for t in daily.TRACKS]) == nxt


def test_a_very_long_lesson_is_split_under_the_telegram_limit(tmp_path):
    body = "\n".join(f"Line {n} of a long made-up lesson body." for n in range(400))
    write_lesson(tmp_path, "elective", "101-db-01-long", "Long one", body)
    sent = send(tmp_path, "/lesson 101")
    assert len(sent) > 1 and all(len(part) <= 4096 for part in sent)
    assert "Line 399" in sent[-1]


def test_a_long_list_is_split_too(tmp_path):
    for n in range(1, 160):
        write_lesson(tmp_path, "elective", f"{n:03d}-db-{n:02d}-x", "A made-up title that is quite long " * 2)
    sent = send(tmp_path, "/lesson list")
    assert len(sent) > 1 and all(len(part) <= 4096 for part in sent)


def test_help_mentions_lesson(tmp_path):
    assert "/lesson" in send(tmp_path, "/help")[0]


def test_only_the_owner_chat_is_answered(tmp_path):
    make_home(tmp_path)
    seen = []
    updates = [{"update_id": 5, "message": {"chat": {"id": 999}, "text": "/lesson"}}]
    tgreceipt.poll_updates(updates, 0, 111, lambda d: d, lambda msg, uid: seen.append(msg))
    assert seen == []


def test_card_text_matches_the_hourly_card_title_and_body(tmp_path):
    make_home(tmp_path)
    card = tglesson.card_text(tmp_path, "elective", "102-db-02-keys", NOW)
    assert "Keys" in card and "A short made-up body." in card and "zebrafruit" not in card
    assert all(len(p) <= 4096 for p in tgstyle.split_message(card))
