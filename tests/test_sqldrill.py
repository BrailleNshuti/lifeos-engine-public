import json

from lifeos import sqldrill

KINDS = {t["id"] for t in sqldrill.TASKS}


def test_every_task_kind_builds_runs_its_reference_and_is_deterministic():
    for seed in range(1, 25):
        for t in sqldrill.make(6, seed):
            assert t["points"] in (6, 8, 10) and t["text"] and t["schema"]
            ok, why, _ = sqldrill.mark_one(t, "\n".join(t["ref"]))
            assert ok == t["points"], (t["id"], seed, why)
    assert sqldrill.make(5, 3) == sqldrill.make(5, 3)
    assert len({t["id"] for t in sqldrill.make(len(KINDS), 4)}) == len(KINDS)


def test_a_wrong_answer_gets_step_marks_and_a_reason():
    t = next(x for x in sqldrill.make(40, 1) if x["id"] == "select_where")
    earned, why, _ = sqldrill.mark_one(t, "SELECT * FROM car")
    assert 0 < earned < t["points"] and "rows" in why
    earned, why, _ = sqldrill.mark_one(t, "SELEKT nonsense")
    assert earned == 0 and "error" in why.lower()


def test_delete_in_the_wrong_order_is_blocked_by_the_foreign_key():
    t = next(x for x in sqldrill.make(40, 2) if x["id"] == "delete_consistent")
    parent = t["ref"][-1]
    earned, why, _ = sqldrill.mark_one(t, parent)
    assert earned < t["points"] and "foreign key" in why.lower()
    assert sqldrill.mark_one(t, "\n".join(t["ref"]))[0] == t["points"]


def test_sheet_round_trip(tmp_path):
    sheet, tasks = sqldrill.write_sheet(tmp_path, 3, 7, "2026-12-12", 1.0)
    assert sheet.is_file() and sheet.with_suffix(".key.json").is_file() and "Maximum" in sheet.read_text(encoding="utf-8")
    ans = tmp_path / "a.sql"
    ans.write_text("\n".join(f"{i}: " + "\n".join(t["ref"]) for i, t in enumerate(tasks, 1)), encoding="utf-8")
    lines, earned, total = sqldrill.mark_sheet(sheet, ans)
    assert earned == total and len(lines) == 3


def test_user_sql_cannot_attach_files_or_hang():
    t = sqldrill.make(1, 1)[0]
    assert sqldrill.mark_one(t, "ATTACH DATABASE '/tmp/x.db' AS x;")[0] == 0
    assert sqldrill.mark_one(t, "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT count(*) FROM c;")[0] == 0


def test_synthetic_join_grain_repair_fixture_reproduces_expected_regression():
    import sqlite3

    exercise = sqldrill.repair_exercise("join_order")
    with sqlite3.connect(":memory:") as con:
        con.executescript(exercise["setup"])
        assert con.execute("SELECT SUM(total) FROM orders").fetchone() == (50,)
        assert con.execute("SELECT SUM(total) FROM orders JOIN items ON items.order_id = orders.id").fetchone() == (80,)
    assert "50, not 80" in exercise["check"]
    assert sqldrill.repair_exercise("other") is None
