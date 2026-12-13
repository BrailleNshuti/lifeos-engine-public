"""Goals come from the owner's private goals.md (made-up example here); the engine only reads and counts."""
import datetime as dt

from lifeos import goals

TODAY = dt.date(2026, 12, 13)

SAMPLE = """# Goals
## Learn the language
why: So I can work and live here without translating in my head.
target: 2027-12-31
area: german
- [x] First 100 words | 2026-12-01
- [ ] Speak for ten minutes | 2027-03-01

## Finish the degree
why: A strong grade opens the next door.
target: 2028-03
area: study
status: proposed
"""


def _home(tmp_path, text=SAMPLE):
    (tmp_path / "goals.md").write_text(text, encoding="utf-8")
    return tmp_path


def test_goals_are_read_with_why_target_area_and_milestones(tmp_path):
    g = goals.load_goals(_home(tmp_path), TODAY)
    assert [x["title"] for x in g] == ["Learn the language", "Finish the degree"]
    first = g[0]
    assert first["why"].startswith("So I can work")
    assert first["target"] == "2027-12-31" and first["area"] == "german" and first["status"] == "active"
    assert [(m["text"], m["done"], m["date"]) for m in first["milestones"]] == [("First 100 words", True, "2026-12-01"), ("Speak for ten minutes", False, "2027-03-01")]
    assert (first["done"], first["total"]) == (1, 2)


def test_days_left_counts_to_the_target_and_month_only_targets_use_month_end(tmp_path):
    g = goals.load_goals(_home(tmp_path), TODAY)
    assert g[0]["days_left"] == (dt.date(2027, 12, 31) - TODAY).days
    assert g[1]["target"] == "2028-03" and g[1]["days_left"] == (dt.date(2028, 3, 31) - TODAY).days
    assert g[1]["status"] == "proposed"


def test_hours_this_week_come_from_the_hours_log_for_the_goals_area_only(tmp_path):
    home = _home(tmp_path)
    (home / "logs").mkdir()
    (home / "logs" / "hours.csv").write_text("date,area,hours,note\n2026-12-12,german,1.5,\n2026-12-08,german,0.5,\n2026-12-05,german,9,old\n2026-12-12,study,2,\n", encoding="utf-8")
    g = goals.load_goals(home, TODAY)
    assert g[0]["week_hours"] == 2.0 and g[1]["week_hours"] == 2.0


def test_no_file_means_no_goals_and_bad_dates_are_ignored(tmp_path):
    assert goals.load_goals(tmp_path, TODAY) == []
    g = goals.load_goals(_home(tmp_path, "## X\ntarget: someday\n- [ ] thing | nonsense\n"), TODAY)
    assert g[0]["target"] == "" and g[0]["days_left"] is None and g[0]["milestones"][0]["date"] == ""


def test_limits_keep_the_page_small(tmp_path):
    text = "".join(f"## G{i}\nwhy: {'w' * 500}\n" + "".join(f"- [ ] m{j}\n" for j in range(40)) for i in range(20))
    g = goals.load_goals(_home(tmp_path, text), TODAY)
    assert len(g) == 12 and len(g[0]["why"]) <= 300 and len(g[0]["milestones"]) == 20


def test_next_milestone_is_the_earliest_open_one(tmp_path):
    g = goals.load_goals(_home(tmp_path), TODAY)
    assert goals.next_milestone(g)["text"] == "Speak for ten minutes"


def test_a_goal_can_be_added_from_the_app_and_read_back(tmp_path):
    goals.add_goal(tmp_path, "Show my work", "People should know what I build.", "2027-06", "lab")
    g = goals.load_goals(tmp_path, TODAY)
    assert (g[0]["title"], g[0]["why"], g[0]["target"], g[0]["area"], g[0]["status"]) == ("Show my work", "People should know what I build.", "2027-06", "lab", "active")


def test_added_goal_input_is_cleaned_and_limited(tmp_path):
    goals.add_goal(tmp_path, "Line one\n## Injected", "why\n- [x] fake | 2026-01-01", "not a date", "")
    g = goals.load_goals(tmp_path, TODAY)
    assert len(g) == 1 and g[0]["target"] == "" and g[0]["milestones"] == []
    for bad in ("", "   "):
        try:
            goals.add_goal(tmp_path, bad, "", "", "")
        except ValueError:
            continue
        raise AssertionError("bad title accepted")


def test_a_milestone_can_be_checked_and_unchecked(tmp_path):
    home = _home(tmp_path)
    goals.set_milestone(home, 0, 1, True)
    assert goals.load_goals(home, TODAY)[0]["done"] == 2
    goals.set_milestone(home, 0, 0, False)
    assert goals.load_goals(home, TODAY)[0]["done"] == 1
    for args in ((5, 0), (0, 9)):
        try:
            goals.set_milestone(home, *args, True)
        except ValueError:
            continue
        raise AssertionError("bad index accepted")


def test_a_milestone_can_be_added_to_a_goal(tmp_path):
    home = _home(tmp_path)
    goals.add_milestone(home, 1, "Thesis topic agreed", "2027-09-01")
    g = goals.load_goals(home, TODAY)
    assert g[1]["milestones"] == [{"text": "Thesis topic agreed", "done": False, "date": "2027-09-01"}]
    assert g[0]["total"] == 2


def test_a_suggested_goal_can_be_kept(tmp_path):
    home = _home(tmp_path)
    goals.set_status(home, 1, "active")
    assert goals.load_goals(home, TODAY)[1]["status"] == "active"
    goals.set_status(home, 0, "proposed")
    assert goals.load_goals(home, TODAY)[0]["status"] == "proposed"


def test_apply_dispatches_the_four_app_actions_and_refuses_others(tmp_path):
    home = _home(tmp_path)
    goals.apply(home, {"action": "check", "goal": 0, "milestone": 1, "done": True})
    goals.apply(home, {"action": "milestone", "goal": 1, "text": "Pick a topic", "date": "2027-05-01"})
    goals.apply(home, {"action": "keep", "goal": 1})
    goals.apply(home, {"action": "add", "title": "New one", "why": "Because", "target": "2028-01", "area": "lab"})
    g = goals.load_goals(home, TODAY)
    assert g[0]["done"] == 2 and g[1]["total"] == 1 and g[1]["status"] == "active" and g[2]["title"] == "New one"
    try:
        goals.apply(home, {"action": "delete"})
    except ValueError:
        return
    raise AssertionError("unknown action accepted")
