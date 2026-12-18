import datetime as dt
import json

from lifeos import coveredrecall, telegram


DAY = dt.date(2030, 1, 5)
NOW = dt.datetime.combine(DAY, dt.time(8, 7))


class Bot:
    def __init__(self):
        self.sent = []

    def send(self, message, buttons=None):
        self.sent.append(message)

    def updates(self, offset):
        return []


def _setup(home, active=True):
    p = home / "life" / "covered-recall.json"
    p.parent.mkdir()
    p.write_text(json.dumps({
        "starts": "2030-01-05", "checkpoint_db_unit1": active,
        "units": {"db": {"1": ["db-01", "db-02"], "2": ["db-03"]}, "de": {"1": ["de-01"]}},
    }), encoding="utf-8")
    lessons = home / "learning" / "lessons" / "elective"
    lessons.mkdir(parents=True)
    for n, key in enumerate(("db-01", "db-02", "db-03", "de-01"), 101):
        (lessons / f"{n}-{key}-fixture.md").write_text(f"# {key}\n\n## Quiz\n- Q: Check {key}? | A: Answer.\n", encoding="utf-8")


def _topics(home):
    return {q["question"] for q in coveredrecall.questions(home, DAY, telegram.read_events(home))}


def test_studied_unit_two_stays_locked_and_others_are_unchanged(tmp_path):
    _setup(tmp_path)
    api = Bot()
    for word in ("db2", "de1", "db1"):
        telegram.reply(tmp_path, api, word, NOW)
    assert _topics(tmp_path) == {"Check db-01?", "Check db-02?", "Check de-01?"}
    study = coveredrecall.display(tmp_path, DAY)
    db = next(c for c in study["courses"] if c["code"] == "db")
    assert db["units"][1]["covered"] and not db["units"][1]["recall_eligible"]
    assert study["checkpoint"]["state"] == "ready"


def test_valid_90_unlocks_once_and_only_after_fresh_issued_paper(tmp_path):
    from lifeos import dbcheckpoint
    _setup(tmp_path)
    api = Bot()
    for word in ("db2", "db1", "/checkpoint"):
        telegram.reply(tmp_path, api, word, NOW)
    assert "db1-a" in api.sent[-1] and "100 points" in api.sent[-1]
    telegram.reply(tmp_path, api, "/checkpoint", NOW)
    assert api.sent[-1].count("db1-a") == 2
    key = dbcheckpoint.answer_key("db1-a")
    wrong = lambda n: next(ch for ch in "abcd" if ch != key[n])
    answers = wrong(0) + wrong(1) + key[2:]
    telegram.reply(tmp_path, api, "/checkpoint-submit db1-a " + answers, NOW)
    assert "80/100" in api.sent[-1] and "Repair" in api.sent[-1]
    telegram.reply(tmp_path, api, "/checkpoint", NOW)
    assert "db1-b" in api.sent[-1]
    passed = dbcheckpoint.answer_key("db1-b")
    passed = next(ch for ch in "abcd" if ch != passed[0]) + passed[1:]
    for _ in range(2):
        telegram.reply(tmp_path, api, "/checkpoint-submit db1-b " + passed, NOW)
    assert "90/100" in api.sent[-1] and "already saved" in api.sent[-1]
    events = telegram.read_events(tmp_path)
    assert len([e for e in events if e["t"] == "db_checkpoint_scored"]) == 2
    assert "Check db-03?" in _topics(tmp_path)


def test_disabled_pilot_keeps_old_behavior(tmp_path):
    _setup(tmp_path, active=False)
    telegram.reply(tmp_path, Bot(), "db2", NOW)
    assert "Check db-03?" in _topics(tmp_path)


def test_papers_independently_key_three_different_dependency_patterns():
    from lifeos import dbcheckpoint
    targets = ("(2, 10), (2, 11)", "(5, 4)", "(8, 7), (8, 8)")
    unreferenced = ("10", "None", "7, 8")
    outcomes = ("Duplicate composite primary key", "Valid new link", "Referenced place does not exist")
    for (paper_id, *_), links, cleanup, outcome in zip(dbcheckpoint.FORMS, targets, unreferenced, outcomes):
        items = dbcheckpoint.paper(paper_id)
        assert len(items) == 12 and sum(q.points for q in items) == 100
        assert all(len(q.options) == len(set(q.options)) == 4 for q in items)
        assert items[1].answer == links and items[2].answer == cleanup and items[5].answer == outcome
        assert len(dbcheckpoint.prompt(paper_id)) < 4096


def test_exhaustion_and_unissued_submissions_never_award_pass(tmp_path):
    from lifeos import dbcheckpoint
    _setup(tmp_path)
    api = Bot()
    telegram.reply(tmp_path, api, "db1", NOW)
    telegram.reply(tmp_path, api, "db2", NOW)
    telegram.reply(tmp_path, api, "/checkpoint-submit db1-c " + dbcheckpoint.answer_key("db1-c"), NOW)
    assert "No matching open checkpoint" in api.sent[-1]
    for paper_id, *_ in dbcheckpoint.FORMS:
        telegram.reply(tmp_path, api, "/checkpoint", NOW)
        assert paper_id in api.sent[-1]
        wrong = "".join(next(ch for ch in "abcd" if ch != a) for a in dbcheckpoint.answer_key(paper_id))
        telegram.reply(tmp_path, api, f"/checkpoint-submit {paper_id} {wrong}", NOW)
        assert "0/100" in api.sent[-1]
    fresh_process = Bot()
    telegram.reply(tmp_path, fresh_process, "/checkpoint", NOW)
    assert "Fresh form needed" in fresh_process.sent[-1]
    assert "Check db-03?" not in _topics(tmp_path)
    assert coveredrecall.display(tmp_path, DAY)["checkpoint"]["state"] == "fresh form needed"


def test_legacy_unit2_prompt_does_not_grade_under_new_gate(tmp_path):
    _setup(tmp_path)
    api = Bot()
    telegram.reply(tmp_path, api, "db2", NOW)
    telegram._add(tmp_path, {"t": "asked", "qid": "l:elective-103-db-03-fixture:1",
                             "at": NOW.isoformat(), "topic": "database"})
    telegram.reply(tmp_path, api, "Answer.", NOW)
    assert "Nothing scored" in api.sent[-1]
    assert not any(e["t"] == "answered" for e in telegram.read_events(tmp_path))


def test_pending_gate_hourly_is_due_only_and_limits_notices_not_questions(tmp_path):
    _setup(tmp_path)
    api = Bot()
    telegram.reply(tmp_path, api, "db2", NOW)
    telegram.reply(tmp_path, api, "db1", NOW)
    telegram.tick(tmp_path, api, 1, NOW)
    telegram.tick(tmp_path, api, 1, NOW + dt.timedelta(hours=1))
    assert not any(e["t"] == "asked" for e in telegram.read_events(tmp_path))
    for hours in (24, 25, 26):
        telegram.tick(tmp_path, api, 1, NOW + dt.timedelta(hours=hours))
    events = telegram.read_events(tmp_path)
    reviewed = [e["qid"] for e in events if e["t"] == "asked"]
    assert len(reviewed) == len(set(reviewed)) == 2  # both due Unit 1 items can return that day
    assert all("-db-03-" not in qid for qid in reviewed)
    assert len([e for e in events if e["t"] == "db_checkpoint_notice" and e["at"][:10] == DAY.isoformat()]) == 1
    assert all(e["t"] != "db_checkpoint_issued" for e in events)


def test_db_hourly_normal_before_db2_is_studied_and_after_pass(tmp_path):
    from lifeos import dbcheckpoint, tgcovered
    _setup(tmp_path)
    api = Bot()
    telegram.reply(tmp_path, api, "db1", NOW)
    telegram.tick(tmp_path, api, 1, NOW)
    assert any(e["t"] == "asked" for e in telegram.read_events(tmp_path))
    for msg in ("db2", "/checkpoint", "/checkpoint-submit db1-a " + dbcheckpoint.answer_key("db1-a")):
        telegram.reply(tmp_path, api, msg, NOW)
    qids = {q["qid"] for q in tgcovered.hourly_questions(tmp_path, DAY, telegram.read_events(tmp_path))}
    assert len(qids) == 3 and any("-db-03-" in qid for qid in qids)


def test_prelaunch_coverage_does_not_send_checkpoint_notice_or_paper(tmp_path):
    _setup(tmp_path)
    cfg = tmp_path / "life" / "covered-recall.json"
    data = json.loads(cfg.read_text())
    data["record_from"] = (DAY - dt.timedelta(days=1)).isoformat()
    cfg.write_text(json.dumps(data))
    prior = NOW - dt.timedelta(days=1)
    api = Bot()
    for msg in ("db1", "db2", "/checkpoint"):
        telegram.reply(tmp_path, api, msg, prior)
    assert "wait for covered recall" in api.sent[-1]
    telegram.tick(tmp_path, api, 1, prior)
    assert not any(e["t"] in ("db_checkpoint_issued", "db_checkpoint_notice", "asked") for e in telegram.read_events(tmp_path))


def test_hourly_does_not_delay_other_covered_courses(tmp_path):
    _setup(tmp_path)
    api = Bot()
    for text in ("db1", "db2", "de1"):
        telegram.reply(tmp_path, api, text, NOW)
    telegram.tick(tmp_path, api, 1, NOW)
    questions = [e for e in telegram.read_events(tmp_path) if e["t"] == "asked"]
    assert len(questions) == 1 and "-de-01-" in questions[0]["qid"]
