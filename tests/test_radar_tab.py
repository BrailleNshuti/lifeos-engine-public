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


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_direction_applications_keep_open_deadlines_and_history_distinct():
    data = {"applications": {"rows": [
        {"item": "Programme <A>", "date": "2027-01-15", "kind": "masters", "status": "in progress", "next": "Request record", "days_left": 10},
        {"item": "Completed placement", "date": "2026-01-15", "kind": "job", "status": "submitted", "days_left": -100},
    ]}}
    code = (
        "const esc=s=>String(s).replace(/</g,'&lt;').replace(/>/g,'&gt;');"
        f"const DATA={json.dumps(data)};const state={{}};"
        "const deadlineLabel=d=>d+' days';const applicationOpen=s=>s!=='submitted';"
        f"{radarui.RADAR_JS} console.log(renderApplications());"
    )
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "Programme &lt;A&gt;" in out and "Request record" in out and "10 days" in out
    assert out.index("Programme &lt;A&gt;") < out.index("<summary>Application history") < out.index("Completed placement")


def test_script_only_links_http_and_escapes(home):
    assert "https?:" in radarui.RADAR_JS and "rel=\"noopener" in radarui.RADAR_JS


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_render_function_runs_on_real_data(home):
    groups = json.dumps(cockpit.build_cockpit_data(home)["radar"])
    code = ("const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\"/g,'&quot;');const state={};"
            f"const DATA={{radar:{groups}}};{radarui.RADAR_JS} console.log(renderRadar());")
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout
    assert "Example Corp: Werkstudent Data" in out and 'href="https://example.com/job"' in out and "jobs" in out


def _run_radar(home, extra_js="", state="{}"):
    groups = json.dumps(cockpit.build_cockpit_data(home)["radar"])
    code = ("const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\"/g,'&quot;');"
            f"const state={state};const DATA={{radar:{groups}}};{radarui.RADAR_JS} {extra_js} console.log(renderRadar());")
    return subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_one_radar_at_a_time_with_counts_in_the_chips(home):
    radar.add(home, "masters", "Example Uni MSc Data Science", "needs 30 ECTS stats", "https://example.com/msc", TODAY)
    out = _run_radar(home, state="{radarKind:'masters'}")
    assert "Example Uni MSc Data Science" in out and "Example Corp: Werkstudent Data" not in out
    assert "Masters" in out and "Jobs" in out and "Projects" in out and "Ideas" in out
    assert "Werkstudent" in _run_radar(home, state="{radarKind:'jobs'}")


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_default_radar_is_the_first_one_that_has_rows(home):
    assert "Example Corp: Werkstudent Data" in _run_radar(home)          # only jobs has a row
    assert "Nothing here yet." in _run_radar(home, state="{radarKind:'ideas'}")


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_rows_fold_their_detail_and_the_filter_narrows_the_list(home):
    radar.add(home, "jobs", "Second Corp: ML Intern", "asks PyTorch", "https://example.com/two", TODAY)
    out = _run_radar(home, state="{radarKind:'jobs'}")
    assert out.count("<details") == 2 and "asks Python, SQL" in out
    narrowed = _run_radar(home, state="{radarKind:'jobs',radarQuery:'pytorch'}")
    assert "Second Corp" in narrowed and "Example Corp" not in narrowed


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_stale_rows_come_first_and_unsafe_links_are_not_clickable():
    rows = [{"item": "Fresh one", "detail": "d", "link": "javascript:alert(1)", "date": "2026-12-01"},
            {"item": "Old one", "detail": "d", "link": "https://example.com/o", "date": "2026-10-01"}]
    data = {"jobs": {"count": 2, "items": rows, "stale": [rows[1]]}}
    code = ("const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\"/g,'&quot;');const state={};"
            f"const DATA={{radar:{json.dumps(data)}}};{radarui.RADAR_JS} console.log(renderRadar());")
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert out.index("Old one") < out.index("Fresh one") and "javascript:" not in out and 'href="https://example.com/o"' in out
