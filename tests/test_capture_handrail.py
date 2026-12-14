"""Cross-tab capture triage and resumable focus handrail, synthetic records only."""
import datetime as dt
import json
import shutil
import subprocess

import pytest

from lifeos import captures, cockpit, navui


def test_capture_triage_reads_existing_inbox_and_proves_conversion(tmp_path):
    home = tmp_path
    for text in ("One idea", "Second idea", "Third idea"):
        captures.add(home, "idea", text, now=dt.datetime(2026, 12, 14, 9))
    before = captures.load(home)
    one, two, three = before["inbox"][::-1]
    task = captures.apply(home, {"action": "convert", "id": one["id"]})
    assert captures.apply(home, {"action": "convert", "id": one["id"]}) == task
    captures.apply(home, {"action": "clear", "id": two["id"]})
    rows = captures.load(home)
    assert rows["inbox"] == [three]
    assert [(r["id"], r["status"], r.get("task")) for r in rows["recent"]] == [
        (two["id"], "done", None), (one["id"], "converted", task),
    ]
    assert len(list((home / "tasks").glob("*-capture-*"))) == 1


def test_focus_handrail_only_points_at_real_and_resumable_work():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is not installed")
    source = navui.NAV_JS.split("function studioHandrailView", 1)
    assert len(source) == 2
    body = "function studioHandrailView" + source[1].split("function studioHandrailMarkup", 1)[0]
    test = """
    const base={tab:'projects',plannedMin:35,timerSec:2100};
    const active={id:'w1',title:'Finish proof',ends:4000};
    console.log(JSON.stringify([
      studioHandrailView(base,null,1000),
      studioHandrailView({...base,timerRunning:true},null,1000)?.kind,
      studioHandrailView({...base,timerSec:600},null,1000)?.label,
      studioHandrailView({...base,timerSec:0},null,1000)?.label,
      studioHandrailView({...base,tab:'learning',timerSec:600},null,1000),
      studioHandrailView(base,active,1000)?.kind,
      studioHandrailView(base,active,5000)?.kind,
      studioHandrailView({...base,tab:'today'},active,1000),
    ]));
    """
    result = subprocess.run([node, "-e", body + test], check=True, capture_output=True, text=True)
    assert json.loads(result.stdout) == [None, "study", "Study paused", "Study block finished", None,
                                        "weekly", "proof", None]


def test_cross_tab_capture_uses_native_modal_and_existing_actions(demo):
    html = cockpit.render_cockpit_html(demo)
    assert 'dialog.id=\'capture-inbox\'' in html and "dialog.showModal()" in html
    assert "captureDrawerRender()" in html and "captureDrawerAction" in html
    assert "openTask(button.dataset.task)" in html
