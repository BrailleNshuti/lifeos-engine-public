"""Synthetic shared Life/Today day context, never owner data."""
import json
import shutil
import subprocess

import pytest

from lifeos import lifeui
from test_life_overview import plan

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node needed for Life JS")


def run(home, script, *, stale=False):
    data = plan(home)
    source = """
const DATA = """ + json.dumps({"life": data, "as_of_date": "2029-12-29" if stale else "2030-01-05"}) + """;
const RealDate=Date;let actual=new RealDate(2030,0,5,12);
global.Date=class extends RealDate{constructor(...a){super(...(a.length?a:[actual.getTime()]))}static now(){return actual.getTime()}};
const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
let writes=0, reads=0, blocked=false, tab='', cache={};
const localStorage={getItem:k=>{reads++;if(blocked)throw Error('blocked');return cache[k]||null},
 setItem:(k,v)=>{writes++;if(blocked)throw Error('blocked');cache[k]=v}};
function render(){} function setTab(t){tab=t}
""" + lifeui.LIFE_JS + lifeui.LIFE_OVERVIEW_JS + script
    result = subprocess.run(["node"], input=source, text=True, capture_output=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr[-2500:]
    return json.loads(result.stdout)


def test_saturday_shared_lead_refill_settle_undo_handoff(tmp_path):
    result = run(tmp_path, """
const l=DATA.life, initial=lifeDayLead(l,actual,actual), today=todayLifeCandidate(actual);
renderLife(actual);lifeOpenPanel('kitchen');lifeKitchenSelect('meals');
lifeOpenFromToday(today.panel,today.kitchenView);const handoff=renderLife(actual);
kitchenSet(0,'needed',actual);const needed=renderLife(actual);kitchenSet(0,'stock',actual);const settled=lifeDayLead(l,actual,actual), noToday=todayLifeCandidate(actual);
kitchenSet(0,'stock',actual);const undo=lifeDayLead(l,actual,actual);
lifeSelectDay(1);const sunday=renderLife(actual);lifeSelectDay(0);const back=renderLife(actual);
console.log(JSON.stringify({initial,today,settled,noToday,undo,handoff,needed,sunday,back,tab,writes}));
""")
    assert result["initial"]["title"] == result["today"]["title"] == "Saturday refill check"
    assert result["settled"]["suggest"] is False and "this device" in result["settled"]["reason"]
    assert result["noToday"] is None and result["undo"]["suggest"] is True
    assert "Need refill" in result["handoff"] and "Skip for now" not in result["handoff"]
    assert "Read-only" in result["sunday"] and "kitchenSet(" not in result["sunday"]
    assert "Need refill" in result["back"] and "Skip for now" not in result["back"]
    assert result["tab"] == "life" and result["writes"] == 3
    assert "Marked refill reference: <b>EUR 0.50 - 1.00" in result["needed"]


def test_preview_is_absolute_even_after_midnight_and_never_touches_actual_choices(tmp_path):
    result = run(tmp_path, """
const l=DATA.life;fitnessChoose('rest',actual);const before=JSON.stringify(fitnessState);
renderLife(actual);lifeSelectDay(1);lifeOpenPanel('overview');const counters=[reads,writes];
const preview=renderLife(actual);
actual=new RealDate(2030,0,6,12);const crossed=renderLife(actual);
lifeOpenPanel('fitness');const fit=renderLife(actual);
const after=JSON.stringify(fitnessState), countersAfter=[reads,writes];
lifeSelectDay(0);const current=renderLife(actual);
console.log(JSON.stringify({preview,crossed,fit,before,after,counters,countersAfter,current}));
""")
    assert "Sunday" in result["preview"] and "Read-only" in result["preview"]
    assert "Sunday" in result["crossed"] and "Read-only" in result["crossed"]
    assert "fitnessChoose(" not in result["fit"] and result["before"] == result["after"]
    assert result["counters"] == result["countersAfter"]
    assert "fitnessChoose(" in result["current"]


def test_sunday_skip_rest_and_unavailable_truthful(tmp_path):
    result = run(tmp_path, """
actual=new RealDate(2030,0,6,12);DATA.as_of_date='2030-01-06';const l=DATA.life;
const initial=lifeDayLead(l,actual,actual);kitchenPrepToggle();const hidden=lifeDayLead(l,actual,actual);
const noPrompt=todayLifeCandidate(actual);const html=renderLife(actual);
const invalid={fitness:{status:'invalid'},kitchen:{status:'invalid'}};
console.log(JSON.stringify({initial,hidden,noPrompt,html,integrated:lifeIntegrated(invalid),
  invalidLead:lifeDayLead(invalid,actual,actual),one:lifeIntegrated({kitchen:l.kitchen,fitness:invalid.fitness})}));
""")
    assert result["initial"]["suggest"] is True
    assert result["hidden"]["suggest"] is False and result["noPrompt"] is None
    assert "Guide hidden" in result["html"]
    assert result["integrated"] is False and result["one"] is False
    assert result["invalidLead"]["suggest"] is False


def test_blocked_storage_and_stale_device_label(tmp_path):
    result = run(tmp_path, """
blocked=true;const l=DATA.life;kitchenSet(0,'stock',actual);
const settled=lifeDayLead(l,actual,actual), markup=renderLife(actual), candidate=todayLifeCandidate(actual);
console.log(JSON.stringify({settled,markup,candidate}));
""", stale=True)
    assert result["settled"]["suggest"] is False and "temporary" in result["settled"]["reason"].lower()
    assert "Dates as of" in result["markup"] and "This device" in result["markup"]
    assert result["candidate"] is None


def test_actual_exported_entry_today_sat_sun_back(tmp_path, monkeypatch):
    """Run actual generated JS, route through existing nav, no remote or browser claim."""
    import datetime as dt
    import re
    from lifeos import clock, cockpit

    day = dt.date(2030, 1, 5)
    monkeypatch.setattr(clock, "today", lambda: day)
    plan(tmp_path)
    html = cockpit.render_cockpit_html(tmp_path)
    before, script = html.rsplit("<script>", 1)
    code = script.split("</script>", 1)[0]
    host = re.findall(r'\bid="([^"]+)"', before)
    prefix = "const hostIds=" + json.dumps(host) + ";" + """
const RealDate=Date;let actual=new RealDate(2030,0,5,12);
global.Date=class extends RealDate{constructor(...a){super(...(a.length?a:[actual.getTime()]))}static now(){return actual.getTime()}};
class FakeElement{
 constructor(id=''){this.id=id;this.tagName='DIV';this.innerHTML='';this.textContent='';this.dataset={};this.style={};
 this.className='';this.classList={toggle(){},add(){},remove(){},contains(){return false}}}
 addEventListener(){} setAttribute(k,v){this[k]=v} removeAttribute(k){delete this[k]}
 appendChild(){} append(){} remove(){} focus(){} scrollIntoView(){} matches(){return false}
 querySelectorAll(){return []} querySelector(){return null} contains(){return false}
 insertAdjacentHTML(where,html){this.innerHTML=where==='afterbegin'?html+this.innerHTML:this.innerHTML+html}
}
const nodes=new Map(hostIds.map(id=>[id,new FakeElement(id)]));
const document={getElementById:id=>nodes.get(id)||null,querySelectorAll:()=>[],querySelector:()=>null,
 body:new FakeElement('body'),head:new FakeElement('head'),documentElement:new FakeElement('html'),
 createElement:()=>new FakeElement(),addEventListener(){},activeElement:null};
const storage=new Map();let writes=0,posts=0;
const localStorage={getItem:k=>storage.get(k)||null,setItem:(k,v)=>{writes++;storage.set(k,v)},removeItem:k=>storage.delete(k)};
const sessionStorage={getItem:()=>null,setItem(){},removeItem(){}};
const location={hash:'#today',protocol:'file:'};const history={replaceState(){}};
const window={localStorage,location,matchMedia:()=>({matches:false,addEventListener(){}}),addEventListener(){},scrollTo(){},
 setTimeout,clearTimeout,setInterval:()=>0,clearInterval(){}};
const addEventListener=()=>{};const requestAnimationFrame=f=>f();
const fetch=async()=>{posts++;throw Error('network blocked in synthetic smoke')};
"""
    tail = """
DATA.tasks=[{id:'near',goal:'Recorded near deadline',due:'2030-01-08',status:'doing'}];
const near=todayContext().chosen.title;
DATA.tasks=[{id:'later',goal:'Recorded later deadline',due:'2030-01-09',status:'doing'}];
const later=todayContext().chosen.title;
DATA.tasks=[];state.checkin='low-energy';const gentle=todayContext().chosen;state.checkin='';
const beforeToday=renderToday(), chosen=todayContext().chosen;
lifeKitchenSelect('meals');todayActivate(chosen.key);
const sat=renderLife(), satPanel=lifePanel,satView=lifeKitchenView;
lifeSelectDate('2030-01-06');const sun=renderLife();
lifeSelectDate('2030-01-05');const back=renderLife();
const route=state.tab;
lifeOpenPanel('overview');const overview=renderLife();
console.log(JSON.stringify({title:chosen.title,primary:(beforeToday.match(/id="today-main-action"/g)||[]).length,
  sat: sat.includes('Need refill')&&!sat.includes('Skip for now'),
  sun:sun.includes('Read-only')&&!sun.includes('kitchenSet('),
  back:back.includes('Need refill')&&!back.includes('Skip for now'),
  agrees:overview.includes(chosen.title),satPanel,satView,route,writes,posts,near,later,gentle}));
"""
    result = subprocess.run(["node"], input=prefix + code + tail, text=True, capture_output=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr[-2500:]
    assert json.loads(result.stdout) == {
        "title": "Saturday refill check", "primary": 1, "sat": True, "sun": True,
        "back": True, "agrees": True, "satPanel": "kitchen", "satView": "shopping",
        "route": "life", "writes": 0, "posts": 0,
        "near": "Recorded near deadline", "later": "Saturday refill check", "gentle": None,
    }


def test_absolute_button_after_midnight_does_not_open_old_date_as_today(tmp_path):
    result = run(tmp_path, """
renderLife(actual);const oldDate=lifeDayKey(actual);
actual=new RealDate(2030,0,6,12);lifeSelectDate(oldDate);const old=renderLife(actual);
lifeSelectToday();const current=renderLife(actual);
console.log(JSON.stringify([old,current]));
""")
    assert "Saturday" in result[0] and "Read-only" in result[0]
    assert "Sunday" in result[1] and "Read-only" not in result[1]


def test_actual_legacy_one_usable_and_invalid_only_do_not_fake_integrated(tmp_path):
    result = run(tmp_path, """
const ready=DATA.life.kitchen;
DATA.life={kitchen:ready,fitness:{status:'invalid'}};
const single=renderLife(actual), integrated=lifeIntegrated(DATA.life);
DATA.life={kitchen:{status:'invalid'},fitness:{status:'invalid'}};
const invalid=renderLife(actual), noLead=todayLifeCandidate(actual);
console.log(JSON.stringify({single,integrated,invalid,noLead}));
""")
    assert result["integrated"] is False
    assert "Monthly shopping list" in result["single"] and "Fresh fruit" in result["single"]
    assert "unavailable" in result["invalid"].lower() and result["noLead"] is None
    assert "Leave today open" in result["invalid"]


def test_civil_shift_dst_new_year_and_365_bound(tmp_path, monkeypatch):
    monkeypatch.setenv("TZ", "Europe/Berlin")
    result = run(tmp_path, """
const spring=new RealDate(2030,2,30,12), autumn=new RealDate(2030,9,26,12), end=new RealDate(2030,11,31,12);
const diffs=[spring,autumn,end].map(d=>[lifeDayKey(lifeShift(d,1)),lifeCivilOffset(d,lifeShift(d,1))]);
renderLife(actual);lifeSelectDate(lifeDayKey(lifeShift(actual,365)));const before=lifeSelectedDate;
lifeSelectDate(lifeDayKey(lifeShift(actual,366)));const after=lifeSelectedDate;
console.log(JSON.stringify({diffs,before,after,markup:renderLife(actual)}));
""")
    assert result["diffs"] == [["2030-03-31", 1], ["2030-10-27", 1], ["2031-01-01", 1]]
    assert result["before"] == result["after"]
    assert 'aria-label="Next day" disabled' in result["markup"]


def test_stale_actual_controls_reject_midnight_before_any_local_mutation(tmp_path):
    result = run(tmp_path, """
actual=new RealDate(2030,0,4,23,59);renderLife(actual);
lifeOpenPanel('kitchen');lifeKitchenSelect('shopping');const old=renderLife(actual);
fitnessChoose('planned',actual);const before=JSON.stringify(fitnessState), exerciseBefore=JSON.stringify(exerciseState);
const homeBefore=JSON.stringify(homeMemory);const initialReads=reads,initialWrites=writes;
actual=new RealDate(2030,0,5,0,1);
kitchenSet(0,'bought');homeToggle('daily',0);fitnessChoose('rest');exerciseToggle(0);
fitnessUndo();kitchenPrepToggle();homeHide();
console.log(JSON.stringify({old,before,after:JSON.stringify(fitnessState),exerciseBefore,exerciseAfter:JSON.stringify(exerciseState),
 homeBefore,homeAfter:JSON.stringify(homeMemory),initialReads,reads,initialWrites,writes,cache,prep:kitchenPrepHidden,home:homeHidden}));
""")
    assert "Need refill" in result["old"]
    assert result["writes"] == result["initialWrites"] == 0 and result["cache"] == {}
    assert result["reads"] == result["initialReads"]
    assert result["before"] == result["after"] and result["exerciseBefore"] == result["exerciseAfter"]
    assert result["homeBefore"] == result["homeAfter"] and not result["prep"] and not result["home"]


def test_preview_same_selected_after_midnight_stays_readonly_and_handlers_reject(tmp_path):
    result = run(tmp_path, """
actual=new RealDate(2030,0,4,23,59);renderLife(actual);lifeSelectDate('2030-01-05');lifeOpenPanel('kitchen');
actual=new RealDate(2030,0,5,0,1);const crossed=renderLife(actual);
lifeSelectDate('2030-01-05');const same=renderLife(actual);
const before=JSON.stringify(fitnessState), initialReads=reads;
kitchenSet(0,'bought');homeToggle('daily',0);fitnessChoose('rest');exerciseToggle(0);fitnessUndo();kitchenPrepToggle();homeHide();
const after=JSON.stringify(fitnessState), blockedReads=reads, blockedWrites=writes;
lifeSelectToday();const current=renderLife(actual);kitchenSet(0,'stock');
console.log(JSON.stringify({crossed,same,current,before,after,initialReads,blockedReads,blockedWrites,writes,cache}));
""")
    assert "Read-only" in result["crossed"] and "Read-only" in result["same"]
    assert "kitchenSet(" not in result["same"] and result["before"] == result["after"]
    assert result["initialReads"] == result["blockedReads"] and result["blockedWrites"] == 0
    assert "Need refill" in result["current"] and result["writes"] == 1


def test_partial_ready_fitness_equipment_and_neutral_legacy_meal(tmp_path):
    result = run(tmp_path,"""
actual=new RealDate(2030,0,7,12);const l=DATA.life;
DATA.life={fitness:l.fitness,exercises:l.exercises,equipment:l.equipment,home_care:{status:'invalid'},
 meals:[{name:'Mon dinner (about 123 kcal, 3 g protein)',detail:'Example meal'}]};
const modern=renderLife(actual);
DATA.life={meals:[{name:'Mon dinner (about 123 kcal, 3 g protein)',detail:'Example meal'}]};
const legacy=renderLife(actual);
console.log(JSON.stringify({modern,legacy}));
""")
    assert "Find machine" in result["modern"] and "Back to exercise" in result["modern"]
    assert "equipment-step-0" in result["modern"] and "exercise-step-0" in result["modern"]
    assert "123 kcal" not in result["modern"] and "Example meal" in result["modern"]
    assert "123 kcal" in result["legacy"]


def test_preview_stays_readonly_when_ready_count_drops_after_midnight(tmp_path):
    result=run(tmp_path,"""
const l=DATA.life;fitnessChoose('rest',actual);const before=JSON.stringify(fitnessState);
renderLife(actual);lifeSelectDate('2030-01-06');lifeOpenPanel('fitness');
actual=new RealDate(2030,0,6,12);DATA.life={fitness:l.fitness,exercises:l.exercises,kitchen:{status:'invalid'}};
const counters=[reads,writes], html=renderLife(actual), after=JSON.stringify(fitnessState);
console.log(JSON.stringify({html,before,after,counters,afterCounts:[reads,writes]}));
""")
    assert "Read-only" in result["html"] and "fitnessChoose(" not in result["html"]
    assert result["before"]==result["after"] and result["counters"]==result["afterCounts"]


def test_home_only_pause_suppresses_actual_suggestion_but_not_preview(tmp_path):
    result=run(tmp_path,"""
actual=new RealDate(2030,0,7,12);DATA.as_of_date='2030-01-07';
DATA.life={home_care:DATA.life.home_care};renderLife(actual);const before=todayLifeCandidate(actual);
homeHide();const after=todayLifeCandidate(actual), preview=lifeDayLead(DATA.life,new Date(2030,0,8,12),actual);
console.log(JSON.stringify({before,after,preview}));
""")
    assert result["before"]["kind"]=="life" and result["after"] is None
    assert result["preview"]["panel"]=="home" and result["preview"]["readOnly"]


def test_bound_old_control_survives_rerender_without_writing_new_week(tmp_path):
    result=run(tmp_path,r"""
actual=new RealDate(2030,0,4,23,59);renderLife(actual);lifeOpenPanel('kitchen');lifeKitchenSelect('shopping');
const old=renderLife(actual);const bound=old.match(/kitchenSet\(0,'bought','([0-9-]+)'\)/)[1];
actual=new RealDate(2030,0,5,0,1);renderLife(actual);kitchenSet(0,'bought',bound);
console.log(JSON.stringify({bound,writes,cache}));
""")
    assert result=={"bound":"2030-01-04","writes":0,"cache":{}}


def test_old_explicit_sunday_preview_cta_crosses_midnight_readonly(tmp_path):
    result=run(tmp_path,r"""
actual=new RealDate(2030,0,5,23,59);renderLife(actual);lifeOpenPanel('kitchen');
lifeKitchenSelect('shopping');const old=renderLife(actual);
const link=old.match(/onclick="(life(?:Navigate|Select)Date)\('([0-9-]+)'(?:,'([0-9-]+)')?\)">Preview Sunday prep/);
actual=new RealDate(2030,0,6,0,1);
if(link[1]==='lifeNavigateDate')lifeNavigateDate(link[2],link[3]);else lifeSelectDate(link[2]);
const preview=renderLife(actual);
if(typeof lifeNavigateDate==='function')lifeNavigateDate('2030-01-06','2030-01-06');else lifeSelectDate('2030-01-06');
const still=renderLife(actual);lifeSelectToday();const current=renderLife(actual);
console.log(JSON.stringify({link:link.slice(1),preview,still,current,writes}));
""")
    assert result["link"] == ["lifeNavigateDate","2030-01-06","2030-01-05"]
    assert "Read-only" in result["preview"] and "Read-only" in result["still"]
    assert "kitchenPrepToggle(" not in result["preview"] and "Skip for now" in result["current"]
    assert result["writes"] == 0
