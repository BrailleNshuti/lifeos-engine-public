"""Fictional integrated Life overview and equipment lookup."""
import json
import shutil
import subprocess
from pathlib import Path
import pytest
from lifeos import life, lifeui, cockpit


def write(home, name, data):
    folder = home / "life"
    folder.mkdir(exist_ok=True)
    (folder / name).write_text(json.dumps(data), encoding="utf-8")


def plan(home):
    write(home, "fitness.json", {"version":1,"week":["Flexible"]*7,
                                 "routine":[{"time":"07:00","what":"Get ready"}]})
    write(home, "fitness-exercises.json", {"version":1, "days":[
        {"title":name,"steps":[name+" movement"]} for name in ("Mon","Tue","Wed","Thu","Fri","Sat","Sun")]})
    write(home, "home-care.json", {"version":1,"daily":[{"id":"daily","name":"Tidy"}],
                                  "weekly":[{"id":"weekly","name":"Laundry"}],"optional":[]})
    write(home, "kitchen.json", {"version":1,"checked_on":"2030-01-01",
          "items":[{"id":"fruit","name":"Fresh fruit","group":"Food","pack":"1 bag","min_cents":50,"max_cents":100}],
          "meals":["Prep meals"],"steps":["Chill food"],"sources":[]})
    write(home,"fitness-equipment.json", {"version":1,"days":[
        [{"name":"Machine <A>","german":"Example","cue":"Seat and handle","alternative":"Ask staff","step":0}]]+[[]]*6})
    return life.load_life(home)


def test_equipment_is_optional_and_validated(tmp_path):
    assert "equipment" not in life.load_life(tmp_path)
    assert plan(tmp_path)["equipment"]["days"][0][0]["name"] == "Machine <A>"
    write(tmp_path,"fitness-equipment.json",{"version":1,"days":[[]]})
    assert life.load_life(tmp_path)["equipment"] == {"status":"invalid"}


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_overview_day_navigation_and_no_future_mutation(tmp_path):
    data = plan(tmp_path)
    js = """
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
const localStorage={getItem:()=>null,setItem:()=>{throw Error('no write allowed')}};
function render(){}
const DATA = """ + json.dumps({"life":data}) + ";" + lifeui.LIFE_JS + lifeui.LIFE_OVERVIEW_JS + """
const mon=new Date(2030,0,7,12), tue=lifeShift(mon,1);
console.log(renderLife(mon));
lifeSelectDay(1);
lifeOpenPanel('fitness');
console.log(renderLife(mon));
lifeSelectDay(0);
console.log(renderLife(mon));
lifeOpenPanel('kitchen');
lifeKitchenSelect('shopping');
console.log(renderLife(mon));
lifeSelectDay(5);
console.log(renderLife(mon));
lifeSelectDay(6);
console.log(renderLife(mon));
lifeSelectDay(0);
lifeOpenPanel('overview');
console.log(renderLife(mon));
"""
    out = subprocess.run(["node"],input=js,capture_output=True,encoding="utf-8",text=True,check=True).stdout.splitlines()
    overview,past,current,kitchen,sat,sun,back=out
    assert "Life overview" in overview and "Mon" in overview and "Fresh fruit" not in overview
    assert "Tue movement" in past and "Read-only" in past and "fitnessChoose(" not in past
    assert "Mon movement" in current and "Machine &lt;A>" in current and "fitnessChoose(" in current
    assert "Find machine" in current and "Back to exercise" in current
    assert "equipment-step-0" in current and "exercise-step-0" in current
    assert "Fresh fruit" in kitchen and "Need refill" in kitchen
    assert "Machine &lt;A>" not in kitchen
    assert "Saturday refill check" in sat and "Read-only" in sat and "Fresh fruit" in sat
    assert "kitchenSet(" not in sat
    assert "Sunday meal prep" in sun and "Chill food" in sun and "Read-only" in sun
    assert "Life overview" in back and "Read-only" not in back


def test_generated_page_includes_overview(tmp_path, demo):
    home=tmp_path/"home"
    shutil.copytree(demo,home)
    plan(home)
    html=cockpit.render_cockpit_html(home)
    assert "function renderLifeOverview" in html and "function renderLifeTodaySummary" in html
    assert "Machine" in html and "viewport" in html
