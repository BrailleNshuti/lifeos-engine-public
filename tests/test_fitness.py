"""Fitness is private opt-in. Test with fictional routine and clock values."""
import json
import shutil
import subprocess
import threading
import urllib.request
from http.server import HTTPServer

import pytest

from lifeos import cockpit, life, lifeui

PLAN = {
    "version": 1, "event_date": "2030-04-14",
    "routine": [{"time": "06:00", "what": "Get ready"},
                {"time": "07:00", "what": "Leave for class"}],
    "week": ["Strength", "Walk", "Strength", "Walk", "Flexible", "Flexible", "Recovery"],
}


def put_plan(home, plan=PLAN):
    folder = home / "life"
    folder.mkdir(exist_ok=True)
    (folder / "fitness.json").write_text(json.dumps(plan), encoding="utf-8")
    return life.load_life(home)


def test_opt_in_and_legacy(tmp_path):
    assert "fitness" not in life.load_life(tmp_path)
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "gym.md").write_text("- Mon: Walk")
    data = put_plan(tmp_path)
    assert data["fitness"]["status"] == "ready"
    assert data["fitness"]["week"] == PLAN["week"]
    assert data["gym"] == {"Mon": "Walk"}


@pytest.mark.parametrize("changes", [
    {"version": True}, {"routine": []}, {"week": ["Walk"]},
    {"routine": [{"time": "25:00", "what": "Walk"}]},
    {"routine": [{"time": "07:00", "what": "Walk"}, {"time": "06:00", "what": "Start"}]},
    {"week": [None] * 7}, {"event_date": "invalid"},
])
def test_bad_plan_fails_closed(tmp_path, changes):
    assert put_plan(tmp_path, dict(PLAN, **changes))["fitness"] == {"status": "invalid"}


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_choices_day_reset_and_undo(tmp_path):
    data = put_plan(tmp_path)
    code = """
const esc = s => String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
function render(){}
const DATA = """ + json.dumps({"life":data}) + ";" + lifeui.LIFE_JS + """
const mon = new Date(2027,0,4,12), tue = new Date(2027,0,5,12);
console.log(renderFitness(DATA.life.fitness,mon));
fitnessChoose('easy',mon);
console.log(renderFitness(DATA.life.fitness,mon));
fitnessChoose('finished',mon);
console.log(renderFitness(DATA.life.fitness,mon));
fitnessUndo();
console.log(renderFitness(DATA.life.fitness,mon));
console.log(renderFitness(DATA.life.fitness,tue));
"""
    out = subprocess.run(["node", "-"], input=code, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "Easy" in out and "As planned" in out and "Rest" in out
    assert "Enough for today" in out and "Undo" in out
    assert "No makeup session" in out and "Distance undecided" in out
    assert out.count('aria-pressed="true"') == 2


def test_http_entrypoint(demo, tmp_path):
    home = tmp_path / "home"
    shutil.copytree(demo, home)
    put_plan(home)
    server = HTTPServer(("127.0.0.1", 0), cockpit.make_cockpit_handler(home))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        request = urllib.request.Request(base + "/", headers={"User-Agent": "Mobile"})
        with urllib.request.urlopen(request, timeout=5) as response:
            page = response.read().decode("utf-8")
        assert "renderFitness" in page and "viewport" in page
        with urllib.request.urlopen(base + "/api/state", timeout=5) as response:
            data = json.loads(response.read())
        assert data["life"]["fitness"]["week"] == PLAN["week"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
