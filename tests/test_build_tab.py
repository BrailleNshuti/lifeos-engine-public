"""Projects and Knowledge map tabs, the live version stamp and the front rail. Made-up data."""
import json
import shutil
import subprocess

import pytest

from lifeos import buildui, cockpit, liveui, livever

CHAMBER = {"region": "Germany", "projects": [
    {"id": "F01", "title": "Toolkit <b>", "track": "Core", "stage": "Foundation", "scope": "1 week", "why": "w", "outcome": "o",
     "procedure": ["a", "b", "c", "d"], "proofs": ["ci"], "skills": ["x"], "interview_questions": ["q?"]},
    {"id": "F02", "title": "Kata", "track": "Core", "stage": "Foundation", "scope": "1 week", "why": "w", "outcome": "o",
     "procedure": ["a"], "proofs": [], "skills": [], "interview_questions": []}]}
SKILLS = [{"skill": "SQL", "level": 2, "target": 4, "proof": "", "next_proof": "join"}, {"skill": "Git", "level": 0, "target": 4, "next_proof": "pr"}]


def run(fn, shipped="[]"):
    code = ("const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\"/g,'&quot;');"
            f"const store={{lifeos_shipped_v1:{json.dumps(shipped)}}};const localStorage={{getItem:k=>k in store?store[k]:null,setItem:(k,v)=>{{store[k]=v}}}};"
            "const state={projectTrack:'all',projectStage:'all',interviewProject:0,interviewQuestion:0,pOpen:''};function render(){}"
            f"const DATA={{project_chamber:{json.dumps(CHAMBER)},skills:{json.dumps(SKILLS)},learning:{{mastery_pct:7}},profile:{{targets:[]}}}};"
            f"{buildui.BUILD_JS}console.log({fn}());")
    return subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_projects_start_with_the_next_unshipped_project():
    assert "Start here · F01" in run("renderProjectChamber") and "0/2" in run("renderProjectChamber")
    out = run("renderProjectChamber", shipped='["F01"]')
    assert "Start here · F02" in out and "1/2" in out and "pj-row done" in out


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_project_text_is_escaped_and_knowledge_map_sorts_by_level():
    out = run("renderProjectChamber")
    assert "Toolkit &lt;b" in out and "Toolkit <b>" not in out
    km = run("renderCareer")
    assert km.index("SQL") < km.index("Git") and "1 of 2 skills started" in km


def test_projects_sit_in_the_front_rail_before_more_tools(demo):
    html = cockpit.render_cockpit_html(demo)
    assert html.index('data-tab="build"') < html.index('<details class="more">')
    assert html.count("function renderProjectChamber") == 1 and html.count("function renderCareer") == 1


def test_live_script_is_wired_once_and_skips_file_exports(demo):
    html = cockpit.render_cockpit_html(demo)
    assert html.count("function liveRefresh") == 1 and "/api/version" in liveui.LIVE_JS and "file:" not in liveui.LIVE_JS
    assert "https?:" in liveui.LIVE_JS
    assert "'Live · '" in liveui.LIVE_JS  # the badge shows when it last checked


def test_version_changes_with_data_and_not_with_time(tmp_path):
    (tmp_path / "a.md").write_text("one", encoding="utf-8")
    first = livever.data_version(tmp_path)
    assert first == livever.data_version(tmp_path) and len(first) == 12
    (tmp_path / "a.md").write_text("two!", encoding="utf-8")
    assert livever.data_version(tmp_path) != first
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "x").write_text("ignored", encoding="utf-8")
    assert livever.data_version(tmp_path) == livever.data_version(tmp_path)
