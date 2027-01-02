"""Kitchen opt-in fixture: fictional goods and prices, not personal data."""
import json
import shutil
import subprocess
import threading
import urllib.request
from http.server import HTTPServer
from pathlib import Path

import pytest

from lifeos import cockpit, life, lifeui

PLAN = {
    "version": 1, "checked_on": "2027-01-01",
    "items": [
        {"id": "grain", "group": "Pantry", "name": "Grain", "pack": "2 bags",
         "min_cents": 190, "max_cents": 240},
        {"id": "fruit", "group": "Produce", "name": "Fruit <fresh>", "pack": "1 bag",
         "min_cents": 200, "max_cents": 300},
    ],
    "meals": ["Quick breakfast", "Portable lunch"],
    "steps": ["Wash produce", "Cool cooked food"],
    "sources": [{"label": "Price source", "url": "https://example.com/prices"}],
}


def put_plan(tmp_path, plan=PLAN):
    folder = tmp_path / "life"
    folder.mkdir(exist_ok=True)
    (folder / "kitchen.json").write_text(json.dumps(plan), encoding="utf-8")
    return life.load_life(tmp_path)


def test_kitchen_config_opt_in_and_total(tmp_path):
    assert "kitchen" not in life.load_life(tmp_path)
    data = put_plan(tmp_path)
    assert data["kitchen"]["min_cents"] == 390
    assert data["kitchen"]["max_cents"] == 540
    assert data["kitchen"]["items"][0]["id"] == "grain"
    assert "gym" in data and "groceries" in data


@pytest.mark.parametrize("changes", [
    {"items": []},
    {"items": [dict(PLAN["items"][0], min_cents=True)]},
    {"items": [dict(PLAN["items"][0], min_cents=500)]},
    {"items": PLAN["items"] + [PLAN["items"][0]]},
    {"sources": [{"label": "Bad", "url": "javascript:alert(1)"}]},
    {"checked_on": "2027-99-99"},
])
def test_bad_plan_fails_closed(tmp_path, changes):
    assert put_plan(tmp_path, dict(PLAN, **changes))["kitchen"] == {"status": "invalid"}


def test_invalid_json_does_not_break_other_life_features(tmp_path):
    folder = tmp_path / "life"
    folder.mkdir()
    (folder / "kitchen.json").write_text("{bad", encoding="utf-8")
    (folder / "week.md").write_text("- 10:00 Study", encoding="utf-8")
    data = life.load_life(tmp_path)
    assert data["kitchen"] == {"status": "invalid"}
    assert data["schedule"] == [{"time": "10:00", "what": "Study"}]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_saturday_cycle_toggles_and_escape(tmp_path):
    data = put_plan(tmp_path)
    code = ("""
const esc = s => String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
const store = {};
const localStorage = {getItem:k => store[k] || null,setItem:(k,v)=>{store[k]=v}};
function render() {}
const DATA = """ + json.dumps({"life":data}) + ";" + lifeui.LIFE_JS + """
const friday = new Date(2027,0,1,12);
const saturday = new Date(2027,0,2,12);
const sunday = new Date(2027,0,3,12);
let k = DATA.life.kitchen;
console.log(kitchenCycle(friday), kitchenCycle(saturday), kitchenCycle(sunday));
kitchenSet(0,'needed',saturday);
console.log(kitchenStatus(k.items[0],saturday), kitchenStatus(k.items[0],friday));
kitchenSet(0,'stock',sunday);
console.log(kitchenStatus(k.items[0],sunday));
kitchenSet(0,'stock',sunday);
console.log(kitchenStatus(k.items[0],sunday));
console.log(renderLife(saturday));
""")
    out = subprocess.run(["node", "-"], input=code, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert out.startswith("2026-12-26 2027-01-02 2027-01-02\nneeded unchecked\nstock\nunchecked\n")
    assert "Fruit &lt;fresh>" in out
    assert "Saturday refill" in out and "Sunday prep" in out
    assert "Price source" in out and "Quick breakfast" in out
    assert "3.90" in out and "5.40" in out
    assert "Your shopping list is empty" not in out

def test_real_cockpit_http_state_and_page(demo, tmp_path):
    home = tmp_path / "home"
    shutil.copytree(demo, home)
    put_plan(home)
    server = HTTPServer(("127.0.0.1", 0), cockpit.make_cockpit_handler(home))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        with urllib.request.urlopen(base + "/api/state", timeout=5) as response:
            state = json.loads(response.read())
        assert state["life"]["kitchen"]["min_cents"] == 390
        with urllib.request.urlopen(base + "/", timeout=5) as response:
            page = response.read().decode("utf-8")
        assert "function renderKitchen" in page and "Check at home" in page
        assert "function renderLife" in page and "Monthly shopping list" in page
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)

@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_filter_and_unavailable_browser_storage(tmp_path):
    data = put_plan(tmp_path)
    data["groceries"] = [{"item": "Legacy grocery", "done": False}]
    data["meals"] = [{"name": "Legacy meal", "detail": "Old detail"}]
    code = ("""
const esc = s => String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
const localStorage = {getItem:()=>{throw Error('disabled')},setItem:()=>{throw Error('disabled')}};
function render() {}
const DATA = """ + json.dumps({"life":data}) + ";" + lifeui.LIFE_JS + """
const day = new Date(2027,0,2,12);
kitchenSet(0,'needed',day);
kitchenView('needed');
console.log(renderLife(day));
kitchenPrepToggle();
console.log(kitchenPrep(DATA.life.kitchen));
kitchenPrepToggle();
console.log(kitchenPrep(DATA.life.kitchen));
""")
    out = subprocess.run(["node", "-"], input=code, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "Browser storage unavailable" in out
    assert "Grain" in out and "Fruit &lt;fresh>" not in out
    assert "Legacy grocery" not in out and "Legacy meal" not in out
    assert "Marked refill reference: <b>EUR 1.90 - 2.40" in out
    assert "Show prep guide" in out and "Skip for now" in out
    assert "nothing is marked missed" in out
