"""Fictional home and exercise plans; private opt-in extensions."""
import json
import shutil
import subprocess
import threading
import urllib.request
from http.server import HTTPServer

import pytest

from lifeos import cockpit, life, lifeui

HOME = {"version": 1, "daily": [{"id": "tidy", "name": "Clear a <surface>"}],
        "weekly": [{"id": "linen", "name": "Change linen"}],
        "optional": ["Book a service if needed"]}
EXERCISES = {"version": 1, "days": [{"title": "Movement idea", "steps": ["First movement", "Second movement"]}] * 6
             + [{"title": "Recovery", "steps": []}]}
FITNESS = {"version": 1, "week": ["Flexible"] * 7,
           "routine": [{"time": "07:00", "what": "Get ready"}]}


def put(home, file, value):
    folder = home / "life"
    folder.mkdir(exist_ok=True)
    (folder / file).write_text(json.dumps(value), encoding="utf-8")
    return life.load_life(home)


def test_absent_and_ready(tmp_path):
    assert "home_care" not in life.load_life(tmp_path)
    assert "exercises" not in life.load_life(tmp_path)
    data = put(tmp_path, "home-care.json", HOME)
    assert data["home_care"]["daily"] == HOME["daily"]
    put(tmp_path, "fitness.json", FITNESS)
    data = put(tmp_path, "fitness-exercises.json", EXERCISES)
    assert data["exercises"]["days"] == EXERCISES["days"]
    assert data["fitness"]["status"] == "ready"


@pytest.mark.parametrize("changes", [{"daily": []}, {"daily": [{"id": "bad id", "name": "x"}]},
                                      {"weekly": HOME["daily"]}, {"version": True}])
def test_bad_home(tmp_path, changes):
    assert put(tmp_path, "home-care.json", dict(HOME, **changes))["home_care"] == {"status": "invalid"}


@pytest.mark.parametrize("changes", [{"days": []}, {"days": [{"title": "x", "steps": [None]}] * 7},
                                      {"version": True}])
def test_bad_exercises(tmp_path, changes):
    assert put(tmp_path, "fitness-exercises.json", dict(EXERCISES, **changes))["exercises"] == {"status": "invalid"}


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_choices_reset_rest_and_escape(tmp_path):
    put(tmp_path, "home-care.json", HOME)
    put(tmp_path, "fitness.json", FITNESS)
    data = put(tmp_path, "fitness-exercises.json", EXERCISES)
    code = """
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
const store={}; const localStorage={getItem:k=>store[k]||null,setItem:(k,v)=>{store[k]=v}};
function render(){}
const DATA = """ + json.dumps({"life":data}) + ";" + lifeui.LIFE_JS + """
const mon=new Date(2030,0,7,12), tue=new Date(2030,0,8,12), sun=new Date(2030,0,13,12);
console.log(renderHomeCare(DATA.life.home_care,mon));
homeToggle('daily',0,mon);
homeToggle('weekly',0,mon);
console.log(renderHomeCare(DATA.life.home_care,tue));
homeToggle('weekly',0,tue);
console.log(renderHomeCare(DATA.life.home_care,tue));
fitnessChoose('planned',mon);
exerciseToggle(0,mon);
console.log(renderExerciseGuide(DATA.life.exercises,mon));
fitnessChoose('rest',mon);
console.log(renderExerciseGuide(DATA.life.exercises,mon));
console.log(renderExerciseGuide(DATA.life.exercises,sun));
homeHide();
console.log(renderHomeCare(DATA.life.home_care,tue));
homeHide();
console.log(renderHomeCare(DATA.life.home_care,tue));
const following=new Date(2030,0,14,12);
console.log(renderHomeCare(DATA.life.home_care,following));
"""
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "Clear a &lt;surface>" in out
    assert out.count('type="checkbox" checked') == 2
    assert out.count("First movement") == 1
    assert "Recovery" in out
    assert "Paused for now. Nothing is missed." in out and "Show guide" in out


def test_http_entrypoint(demo, tmp_path):
    home = tmp_path / "home"
    shutil.copytree(demo, home)
    put(home, "home-care.json", HOME)
    put(home, "fitness.json", FITNESS)
    put(home, "fitness-exercises.json", EXERCISES)
    server = HTTPServer(("127.0.0.1", 0), cockpit.make_cockpit_handler(home))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        req = urllib.request.Request(base + "/", headers={"User-Agent": "Mobile"})
        with urllib.request.urlopen(req, timeout=5) as response:
            page = response.read().decode("utf-8")
        assert "renderHomeCare" in page and "renderExerciseGuide" in page and "viewport" in page
        with urllib.request.urlopen(base + "/api/state", timeout=5) as response:
            data = json.loads(response.read())
        assert data["life"]["home_care"]["status"] == "ready"
        assert data["life"]["exercises"]["status"] == "ready"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
