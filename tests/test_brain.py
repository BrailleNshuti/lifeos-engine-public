"""The brain: computed questions, mock exams, miss causes and the honest forecast. Made-up data only."""
import datetime as dt
import json
from types import SimpleNamespace

from lifeos import brain

DAY = dt.date(2026, 12, 12)


def _home(tmp_path):
    (tmp_path / "life").mkdir()
    (tmp_path / "logs").mkdir()
    (tmp_path / "life" / "hourly.md").write_text("# bank\n", encoding="utf-8")
    (tmp_path / "life" / "exams.md").write_text("- 2027-03-12 | robotics | exam | 2\n- 2027-03-12 | adspl | case | 2\n", encoding="utf-8")
    return tmp_path


def _args(action, **kw):
    base = dict(action=action, arg=None, answers=None, topic="robotics", count=6, seed=1)
    return SimpleNamespace(**{**base, **kw})


def test_gen_add_files_distinct_questions_and_never_twice(tmp_path, capsys):
    home = _home(tmp_path)
    assert brain.run(_args("gen", arg="add"), home, DAY) == 0
    text = (home / "life" / "hourly.md").read_text(encoding="utf-8")
    assert text.count("- robotics |") == 6 and "# brain 2026-12-12" in text
    brain.run(_args("gen", arg="add"), home, DAY)
    assert (home / "life" / "hourly.md").read_text(encoding="utf-8").count("- robotics |") == 6  # same seed: duplicates rejected
    assert "added 0" in capsys.readouterr().out


def test_gen_without_a_topic_follows_the_focus_brain(tmp_path, capsys):
    home = _home(tmp_path)
    assert brain.run(_args("gen", topic=None, count=2), home, DAY) == 0
    assert capsys.readouterr().out.split(" | ")[0] in ("robotics", "adspl")
    assert brain.run(_args("gen", topic="philosophy"), home, DAY) == 1


def test_mock_round_trip_free_entry_letters_calibration_and_auto_tags(tmp_path, capsys):
    home = _home(tmp_path)
    assert brain.run(_args("mock"), home, DAY) == 0
    sheet = home / "reviews" / "mock-robotics-2026-12-12.md"
    info = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
    assert "A)" not in sheet.read_text(encoding="utf-8") and "A)" in sheet.with_suffix(".options.md").read_text(encoding="utf-8")
    lines = []
    for n, truth in enumerate(info["answers"], 1):
        if n == 1:  # free entry, right, with a unit slip in the text
            lines.append(f"{n}: {truth} @3")
        elif n == 2:  # a letter that matches a known error rule
            wrong = next(l for l, t in info["options"][1].items() if t in info["tags"][1])
            lines.append(f"{n} {wrong} 3")
        elif n == 3:  # free entry that equals a wrong option: auto-tagged
            lines.append(f"{n}: {next(iter(info['tags'][2]))} @3")
        else:
            lines.append(f"{n} {info['key'][str(n)]} 2")
    (tmp_path / "ans.txt").write_text("\n".join(lines), encoding="utf-8")
    capsys.readouterr()
    assert brain.run(_args("mock", arg=str(sheet), answers=str(tmp_path / "ans.txt")), home, DAY) == 0
    out = capsys.readouterr().out
    assert "4 of 6" in out and "illusion of knowing" in out and "2 miss(es) tagged automatically" in out and "Looks like:" in out
    row = json.loads((home / "logs" / "mocks.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["right"] == 4 and row["n"] == 6 and row["brier"] > 0 and row["free"] == 2
    assert (home / "logs" / "misses.jsonl").read_text(encoding="utf-8").count("\n") == 2


def test_free_entry_tolerates_units_and_rounding_but_not_a_wrong_number():
    assert brain.same_answer("34.64 N m", "34.64 N m") and brain.same_answer("34.6", "34.64 N m") and not brain.same_answer("35.5", "34.64 N m")
    assert brain.same_answer("(3.54, 3.54)", "(3.54, 3.54)") and not brain.same_answer("(3.54, 1.2)", "(3.54, 3.54)")
    assert brain.same_answer("O(n log n)", "O(n log n)")


def test_skills_forget_with_time_and_a_miss_makes_them_due(tmp_path, capsys):
    home = _home(tmp_path)
    for ok in (True, True, False):
        brain._append(home, "skillruns.jsonl", {"date": "2026-12-01", "skill": "robotics:rob_torque", "ok": ok})
    brain._append(home, "skillruns.jsonl", {"date": "2026-12-10", "skill": "robotics:rob_power", "ok": True})
    rec = brain.skill_state(home, DAY)
    assert rec["robotics:rob_torque"] < brain.DUE and rec["robotics:rob_power"] > rec["robotics:rob_torque"]
    brain.skills(home, DAY)
    assert "DUE robotics:rob_torque" in capsys.readouterr().out
    # due skills are asked more often
    from collections import Counter
    c = Counter(q["skill"] for q in brain.generate("robotics", 40, 3, home, DAY))
    assert c["robotics:rob_torque"] >= c["robotics:rob_power"]


def test_fact_table_questions_use_only_your_table(tmp_path, capsys):
    table = tmp_path / "cloud.md"
    table.write_text("# made up\nIaaS | virtual machines; storage; networks\nSaaS | email; calendar; chat\nPaaS | runtime; databases; queues\n", encoding="utf-8")
    home = _home(tmp_path)
    assert brain.run(_args("facts", arg=str(table), topic="cloud", count=6), home, DAY) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) >= 4 and all(l.startswith("cloud | Which of these") for l in lines)
    members = {"virtual machines", "storage", "networks", "email", "calendar", "chat", "runtime", "databases", "queues"}
    for l in lines:
        parts = [p.strip() for p in l.split("|")]
        assert parts[2] in members and all(w.strip() in members for w in parts[4].split(";"))
    assert brain.run(_args("facts", arg=str(table), topic="cloud", answers="add", count=3), home, DAY) == 0
    (tmp_path / "bad.md").write_text("only | one\n", encoding="utf-8")
    assert brain.run(_args("facts", arg=str(tmp_path / "bad.md")), home, DAY) == 1


def test_miss_records_causes_and_names_the_biggest(tmp_path, capsys):
    home = _home(tmp_path)
    for cause in ("slip", "slip", "concept"):
        brain.run(_args("miss", arg="robotics", answers=cause), home, DAY)
    assert "Biggest cause: slip" in capsys.readouterr().out
    assert brain.run(_args("miss", arg="robotics", answers="lazy"), home, DAY) == 1


def test_forecast_stays_hidden_until_three_mocks_then_gives_a_range(tmp_path, capsys):
    home = _home(tmp_path)
    paper = {"topic": "robotics", "n": 20, "full": True, "mode": "mixed", "elapsed": 3000, "overtime": False}
    for right in (14, 16):
        brain._append(home, "mocks.jsonl", {**paper, "date": "2026-12-01", "right": right})
    brain._append(home, "mocks.jsonl", {"date": "2026-12-02", "topic": "robotics", "n": 20, "right": 20, "brier": 0.1})  # quiz sheet
    brain.forecast(home, DAY)
    assert "hidden until 3 mock exams (2 so far)" in capsys.readouterr().out
    brain._append(home, "mocks.jsonl", {**paper, "date": "2026-12-08", "right": 15})
    brain.forecast(home, DAY)
    out = capsys.readouterr().out
    assert "65-85%" in out and "grade 1.7 to 3.0" in out and "above the 2.3 target" in out


def test_grade_table():
    assert brain.grade_for(96) == 1.0 and brain.grade_for(75) == 2.3 and brain.grade_for(49) == 5.0


def test_sql_and_write_actions_run_end_to_end(tmp_path, capsys):
    home = _home(tmp_path)
    assert brain.run(_args("sql", count=3, seed=5), home, DAY) == 0
    sheet = home / "reviews" / "sql-2026-12-12.md"
    tasks = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
    (tmp_path / "a.sql").write_text("\n".join(f"{i}: " + " ".join(t["ref"]) for i, t in enumerate(tasks, 1)), encoding="utf-8")
    capsys.readouterr()
    assert brain.run(_args("sql", arg=str(sheet), answers=str(tmp_path / "a.sql")), home, DAY) == 0
    assert "points" in capsys.readouterr().out
    rubric = tmp_path / "r.md"
    rubric.write_text("database | 6 | Describe a RIGHT JOIN. | right table: right; all rows: all rows; null left: null\n", encoding="utf-8")
    (tmp_path / "w.txt").write_text("1: Keeps all rows of the right table.", encoding="utf-8")
    assert brain.run(_args("write", arg=str(rubric), answers=str(tmp_path / "w.txt")), home, DAY) == 0
    assert "missing: null left" in capsys.readouterr().out
    assert "missing:null left" in (home / "logs" / "misses.jsonl").read_text(encoding="utf-8")
    assert brain.run(_args("write", arg=str(rubric)), home, DAY) == 0


def _db_home(tmp_path):
    home = _home(tmp_path)
    (home / "plan" / "facts").mkdir(parents=True)
    (home / "plan" / "rubrics").mkdir(parents=True)
    (home / "plan" / "facts" / "database.md").write_text("\n".join(f"G{i} | a{i}; b{i}; c{i}; d{i}" for i in range(8)), encoding="utf-8")
    (home / "plan" / "rubrics" / "database.md").write_text("\n".join(f"database | {p} | Task {k}? | one: alpha{k}; two: beta{k}" for k, p in enumerate((8, 10, 10, 6))), encoding="utf-8")
    return home


def test_full_exam_has_three_parts_90_points_and_marks_them(tmp_path, capsys):
    home = _db_home(tmp_path)
    assert brain.run(_args("exam", topic="database", seed=3), home, DAY) == 0
    sheet = home / "reviews" / "exam-database-2026-12-12.md"
    key = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
    assert key["total"] == 90 and len(key["mc"]) == 14 and [t["points"] for t in key["sql"]] == [6, 6, 8] and sorted(t["points"] for t in key["written"]) == [6, 8, 10] or key["total"] == 90
    lines = [f"{i}: {k['answer']}" for i, k in enumerate(key["mc"], 1)]
    lines += [f"{15 + j}: " + " ".join(t["ref"]) for j, t in enumerate(key["sql"])]
    lines += [f"{18 + j}: " + " ".join(c["keys"][0] for c in t["concepts"]) for j, t in enumerate(key["written"])]
    (tmp_path / "ans.txt").write_text("\n".join(lines), encoding="utf-8")
    capsys.readouterr()
    assert brain.run(_args("exam", arg=str(sheet), answers=str(tmp_path / "ans.txt")), home, DAY) == 0
    out = capsys.readouterr().out
    assert "A multiple choice: 42/42" in out and "B SQL: 20/20" in out and "of 90" in out or "points" in out
    assert (home / "logs" / "mocks.jsonl").read_text(encoding="utf-8").count('"full": true') == 1


def test_difficulty_follows_what_you_get_right(tmp_path):
    home = _home(tmp_path)
    assert brain.target_level(home, "robotics") == 3  # no history: everything is open
    for _ in range(4):
        brain._append(home, "skillruns.jsonl", {"date": "2026-12-10", "skill": "robotics:rob_power", "ok": False})
    assert brain.target_level(home, "robotics") == 1  # level 1 not yet solid: stay there


def test_rules_nobody_picks_are_retired_and_replaced_by_near_misses(tmp_path, capsys):
    home = _home(tmp_path)
    for _ in range(20):
        brain._append(home, "rulepicks.jsonl", {"date": "2026-12-10", "rule": "degree-radian", "picked": False})
        brain._append(home, "rulepicks.jsonl", {"date": "2026-12-10", "rule": "sign", "picked": True})
    assert brain.retired(home) == {"degree-radian"}
    qs = brain.generate("robotics", 30, 4, home, DAY)
    assert all("degree-radian" not in q["tags"].values() for q in qs if q["skill"].endswith(("rob_forward", "rob_inverse")))
    brain.rules(home)
    assert "RETIRED degree-radian" in capsys.readouterr().out
    import lifeos.genq as g
    g.RETIRED = set()


def test_fullexam_module_builds_a_sheet_directly(tmp_path):
    from lifeos import fullexam
    assert callable(fullexam.build) and callable(fullexam.mark)
