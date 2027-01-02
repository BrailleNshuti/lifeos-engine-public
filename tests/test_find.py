"""Ctrl+K finder: one box for pages, sources and tasks. Made-up data."""
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit, navui

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

DATA = {"study_engine": {"sources": [{"title": "Graph algorithms notes", "subject": "algorithms", "path": "learning/a.md"},
                                      {"title": "German articles", "subject": "german", "path": "learning/g.md"}]},
        "tasks": [{"id": "T-1", "goal": "Write the cloud report", "done_when": "Attach a replication log"}],
        "capture": {"inbox": [{"text": "Try a packet visualiser"}]},
        "goals": [{"title": "Ship a tool", "milestones": [{"text": "Tag a release"}]}]}


def run(js):
    code = navui.NAV_JS + js
    pre = f"const state={{tab:'today'}};const DATA={json.dumps(DATA)};const esc=x=>x;const document={{addEventListener(){{}}}};"
    return json.loads(subprocess.run(["node", "-"], input=pre + code, capture_output=True, text=True, encoding="utf-8", check=True).stdout)


def test_finds_pages_sources_and_tasks_by_any_word():
    out = run("console.log(JSON.stringify([findRun('cloud').map(r=>r.kind), findRun('graph').map(r=>r.kind), findRun('radar').map(r=>r.label)]))")
    assert out[0] == ["task"] and out[1] == ["source"] and out[2] == ["Radars"]


def test_empty_query_lists_pages_and_results_are_capped():
    out = run("console.log(JSON.stringify([findRun('').every(r=>r.kind==='page'), findRun('e').length<=10]))")
    assert out == [True, True]


def test_ranking_puts_prefix_matches_first_and_ignores_case():
    out = run("console.log(JSON.stringify(findRun('SOURCES').map(r=>r.label)))")
    assert out[0] == "Sources"


def test_finder_searches_task_criteria_captures_and_goal_milestones():
    out = run("console.log(JSON.stringify(['replication', 'visualiser', 'tag a release'].map(q => findRun(q)[0]?.key)))")
    assert out == ["T-1", "today", "goals"]


def test_page_has_dialog_ctrl_k_and_a_phone_find_button(demo):
    html = cockpit.render_cockpit_html(demo)
    assert html.count('onclick="findOpen(this)">Find') == 2 and "setAttribute('role', 'dialog')" in html and "aria-modal" in html
    assert "document.getElementById('source-search')" not in html
