"""The goals horizon and cards on Today. Made-up goals; runs the page script in node."""
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit, goalsui

NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
ESC = "const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');"


def run(goals, js):
    pre = (ESC + "const isoLocal=d=>d.toISOString().slice(0,10);const emptyState=(l,f)=>`<div class=\"empty-state\">${l}${f||''}</div>`;"
           "const toasts=[],posts=[];const toast=m=>toasts.push(m);const refreshState=()=>{};const apiPost=async(p,b)=>{posts.push([p,b]);return {ok:true}};"
           f"const DATA={{goals:{json.dumps(goals)}}};")
    p = subprocess.run(["node", "-e", pre + goalsui.GOALS_JS + js], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr[:500]
    return p.stdout


def goal(**kw):
    base = {"title": "Learn the language", "why": "To work here freely.", "target": "2099-01-01", "area": "german", "status": "active",
            "days_left": 400, "milestones": [{"text": "First 100 words", "done": True, "date": ""}, {"text": "Speak ten minutes", "done": False, "date": "2099-01-01"}],
            "done": 1, "total": 2, "week_hours": 2.5}
    base.update(kw)
    return base


@NODE
def test_empty_goals_shows_an_add_box_not_a_file_path():
    out = run([], "console.log(renderGoals())")
    assert "Your goals will live here" in out and "goalAdd" in out and ".md" not in out


@NODE
def test_one_tick_per_active_goal_with_a_target_and_none_for_suggested_ones():
    goals = [goal(), goal(title="Suggested one", status="proposed"), goal(title="No date", target="", days_left=None, milestones=[], total=0, done=0)]
    out = run(goals, "console.log(horizonSvg(hzItems(DATA.goals)))")
    assert out.count('class="hz-goal"') == 1 and "Learn the language" in out and "Suggested one" not in out


@NODE
def test_card_shows_why_progress_hours_and_real_numbers_only():
    out = run([goal()], "console.log(goalCard(DATA.goals[0],0))")
    assert "To work here freely." in out and "1 of 2 milestones" in out and "This week: 2.5 h german" in out


@NODE
def test_suggested_goal_offers_keep_and_titles_are_escaped():
    out = run([goal(status="proposed", title="<img src=x onerror=alert(1)>")], "console.log(goalCard(DATA.goals[0],0))")
    assert "Keep this goal" in out and "<img" not in out and "&lt;img" in out


@NODE
def test_ticking_a_milestone_posts_to_the_goals_endpoint():
    out = run([goal()], "goalCheck(0,1,true);setTimeout(()=>console.log(JSON.stringify(posts)),10)")
    assert json.loads(out) == [["/api/goals/edit", {"action": "check", "goal": 0, "milestone": 1, "done": True}]]


@NODE
def test_the_page_includes_the_goals_card_on_today(tmp_path):
    html = cockpit.render_cockpit_html(tmp_path)
    assert "goalsHorizon()" in html and "goalsWall()" in html and ".hz-list" in html
