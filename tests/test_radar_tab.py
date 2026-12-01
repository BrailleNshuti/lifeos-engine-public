"""The cockpit Radar tab: the four radars from logs/radar.csv, read-only, links only when they are http(s). Made-up rows."""
import datetime as dt
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit, radar, radarui

TODAY = dt.date.today()


@pytest.fixture
def home(tmp_path, demo):
    target = tmp_path / "home"
    shutil.copytree(demo, target)
    radar.add(target, "jobs", "Example Corp: Werkstudent Data", "asks Python, SQL", "https://example.com/job", TODAY)
    return target


def test_cockpit_data_carries_the_four_radars(home):
    data = cockpit.build_cockpit_data(home)["radar"]
    assert set(data) == set(radar.KINDS)
    assert data["jobs"]["count"] == 1 and data["jobs"]["items"][0]["link"] == "https://example.com/job"


def test_page_has_the_radar_tab_and_script(home):
    html = cockpit.render_cockpit_html(home)
    assert 'data-tab="radar"' in html and "function renderRadar" in html and "state.tab === 'radar'" in html


def test_script_only_links_http_and_escapes(home):
    assert "https?:" in radarui.RADAR_JS and "rel=\"noopener" in radarui.RADAR_JS


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_render_function_runs_on_real_data(home):
    groups = json.dumps(cockpit.build_cockpit_data(home)["radar"])
    code = ("const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\"/g,'&quot;');const state={};"
            f"const DATA={{radar:{groups}}};{radarui.RADAR_JS} console.log(renderRadar());")
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout
    assert "Example Corp: Werkstudent Data" in out and 'href="https://example.com/job"' in out and "jobs" in out
