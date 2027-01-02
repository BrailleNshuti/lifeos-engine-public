"""Projects and Knowledge map tabs, the live version stamp and the front rail. Made-up data."""
import json
import shutil
import subprocess

import pytest

from lifeos import buildui, cockpit, liveui, livever
from lifeos import clock


def test_live_stamp_advances_at_hour_rollover_even_without_file_changes(tmp_path, monkeypatch):
    import datetime as dt

    times = iter((dt.datetime(2030, 1, 1, 9, 59), dt.datetime(2030, 1, 1, 10, 0)))
    monkeypatch.setattr(clock, "now", lambda: next(times))
    assert livever.versions(tmp_path)["data"] != livever.versions(tmp_path)["data"]

CHAMBER = {"region": "Germany", "projects": [
    {"id": "F01", "title": "Toolkit <b>", "track": "Core", "stage": "Foundation", "scope": "1 week", "why": "w", "outcome": "o",
     "procedure": ["a", "b", "c", "d"], "proofs": ["ci"], "skills": ["x"], "interview_questions": ["q?"]},
    {"id": "F02", "title": "Kata", "track": "Core", "stage": "Foundation", "scope": "1 week", "why": "w", "outcome": "o",
     "procedure": ["a"], "proofs": [], "skills": [], "interview_questions": []}]}
SKILLS = [{"skill": "SQL", "level": 2, "target": 4, "proof": "", "next_proof": "join"}, {"skill": "Git", "level": 0, "target": 4, "next_proof": "pr"}]
DIRECTION = {"weakest_track": "ML Engineering", "tracks": [
    {"title": "Data Engineering", "evidence_pct": 75, "proved": 1, "total": 2, "next_skill": "SQL", "next_proof": "tune a query"},
    {"title": "ML Engineering", "evidence_pct": 50, "proved": 1, "total": 2, "next_skill": "Statistics", "next_proof": "closed-book exam"},
]}


def run(fn, shipped="[]", chamber=CHAMBER):
    code = ("const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\"/g,'&quot;');"
            f"const store={{lifeos_shipped_v1:{json.dumps(shipped)}}};const localStorage={{getItem:k=>k in store?store[k]:null,setItem:(k,v)=>{{store[k]=v}}}};"
            "const state={projectTrack:'all',projectStage:'all',interviewProject:0,interviewQuestion:0,pOpen:''};function render(){}"
            f"const DATA={{project_chamber:{json.dumps(chamber)},skills:{json.dumps(SKILLS)},career_direction:{json.dumps(DIRECTION)},learning:{{mastery_pct:7}},profile:{{targets:[]}}}};"
            f"{buildui.BUILD_JS}console.log({fn}());")
    return subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_projects_start_with_the_next_unshipped_project():
    assert "Start here · F01" in run("renderProjectChamber") and "0/2" in run("renderProjectChamber")
    out = run("renderProjectChamber", shipped='["F01"]')
    assert "Start here · F02" in out and "1/2" in out and "pj-row done" in out


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_empty_projects_has_a_setup_action_without_empty_widgets():
    out = run("renderProjectChamber", chamber={"projects": []})
    assert "Plan a project" in out and "0/0" not in out
    assert "Project catalogue" not in out and "Open Plan" in out


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_direction_keeps_role_evidence_next_to_the_project():
    out = run("renderProjectChamber")
    assert out.index("Toolkit") < out.index("Career evidence") < out.index("Project catalogue")
    assert "tune a query" in out and "closed-book exam" in out
    assert "1 of 2 skills at target" in out


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_review_priorities_can_be_carried_into_a_task_draft_without_a_write():
    script = """
      const DATA = {now: {top3: ['Record a demo']}, capture: {wins: [{text: 'Finished a test'}]}};
      const esc = String;
      console.log(weeklyDecisions());
    """
    out = subprocess.run(
        ["node", "-e", buildui.BUILD_JS + script],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    assert "Record a demo" in out and "Finished a test" in out
    assert "planEvidence(this.dataset.proof)" in out and "apiPost" not in out


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_project_text_is_escaped_and_knowledge_map_sorts_by_level():
    out = run("renderProjectChamber")
    assert "Toolkit &lt;b" in out and "Toolkit <b>" not in out
    km = run("renderCareer")
    assert km.index("SQL") < km.index("Git") and "1 of 2 skills started" in km
    assert "Role evidence coverage" in km and "Data Engineering" in km and "75%" in km
    assert "Weakest track: ML Engineering" in km and "Next proof: closed-book exam" in km


def test_projects_sit_in_the_front_rail_under_direction(demo):
    html = cockpit.render_cockpit_html(demo)
    assert 'data-tab="build" data-group="direction"' in html
    assert html.count("function renderProjectChamber") == 1 and html.count("function renderCareer") == 1


def test_live_script_is_wired_once_and_labels_file_exports(demo):
    html = cockpit.render_cockpit_html(demo)
    assert html.count("function liveRefresh") == 1
    assert "/api/version" in liveui.LIVE_JS
    assert "Read-only" in liveui.LIVE_JS and "Last reachable:" in liveui.LIVE_JS and "Data generated:" in liveui.LIVE_JS


def test_version_ignores_lock_and_temp_files_and_splits_code_from_data(tmp_path):
    (tmp_path / "a.md").write_text("one", encoding="utf-8")
    first = livever.versions(tmp_path)
    assert set(first) == {"code", "data", "v", "stale"} and all(len(first[k]) == 12 for k in ("code", "data", "v"))
    (tmp_path / ".store.lock").write_text("x", encoding="utf-8")       # touched by the cockpit itself, every few seconds
    (tmp_path / "x.tmp").write_text("x", encoding="utf-8")
    (tmp_path / "run.log").write_text("x", encoding="utf-8")
    assert livever.versions(tmp_path) == first
    (tmp_path / "a.md").write_text("two!", encoding="utf-8")
    changed = livever.versions(tmp_path)
    assert changed["data"] != first["data"] and changed["code"] == first["code"] and changed["v"] != first["v"]
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "x").write_text("ignored", encoding="utf-8")
    assert livever.versions(tmp_path) == changed


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_knowledge_map_without_evidence_does_not_rank_roles_or_show_mastery_zero():
    source = buildui.BUILD_JS + """
      const DATA={skills:[],career_direction:{weakest_track:'Data role',tracks:[
         {title:'Data role',evidence_pct:0,proved:0,total:2,next_skill:'SQL',next_proof:'Try a query'}]}};
      const esc=String, state={};
      const document={getElementById:()=>true};
      console.log(renderCareer());
    """
    out = subprocess.run(["node", "-"], input=source, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "No skill evidence recorded yet" in out and "Role targets" in out and "Choose a project proof" in out
    assert "Weakest track" not in out and "Mastery 0%" not in out
