"""Fictional local adventure plans, no real data or external services."""
import copy
import datetime as dt
import json
import pytest
from lifeos import adventures as a

NOW=dt.datetime(2027,1,1,10,tzinfo=dt.timezone.utc)
W="2027-01-02"
W2="2027-01-09"

def option(id,day=W,cost=250,category="games",status="manual",url=None,checked=None):
    return dict(id=id,date=day,category=category,title="Fictional "+id,venue="Example",time="17:00",
                status=status,sourceUrl=url,checkedAt=checked,caveat="Demo",
                cost=dict(admission=cost,fees=0,transit=0,extras=0))

def fixture():
    url="https://example.com/adventure"
    return dict(weeks=[dict(key=W,options=[option("one",cost=4000),option("walk",cost=0,category="outdoors")]),
                       dict(key=W2,options=[option("two",W2,cost=2100),option("sport",W2,cost=None,category="watch_sport",status="listed",url=url,checked=NOW.isoformat())])],
                trip=None,approvedSourceUrls=[url])

def act(action,id=None,week=W,**kw):
    return dict(action=action,week=week,**({} if id is None else dict(id=id)),**kw)

def test_transition_budget_and_actual():
    g=fixture();s=a.blank()
    for x in (act("accept","one"),act("confirm","one"),act("accept","two",W2)):
        s=a.transition(g,s,x,NOW)
    before=copy.deepcopy(s)
    with pytest.raises(ValueError,match="limit"):a.transition(g,s,act("confirm","two",W2),NOW)
    assert s==before
    s=a.transition(g,s,act("cancel","one"),NOW)
    with pytest.raises(ValueError,match="limit"):a.transition(g,s,act("confirm","two",W2),NOW)
    s=a.transition(g,s,act("actual","one",actual=100),NOW)
    s=a.transition(g,s,act("confirm","two",W2),NOW)
    s=a.transition(g,s,act("complete","two",W2),NOW)
    s=a.transition(g,s,act("actual","two",W2,actual=6500),NOW)
    assert [r["actualCents"] for r in s["records"]]==[100,6500]

def test_unknown_stale_and_source_change():
    g=fixture();s=a.transition(g,a.blank(),act("accept","sport",W2),NOW)
    with pytest.raises(ValueError,match="cost"):a.transition(g,s,act("confirm","sport",W2),NOW)
    s=a.transition(g,s,act("estimate","sport",W2,cost=dict(admission=1680,fees=0,transit=800,extras=0)),NOW)
    with pytest.raises(ValueError,match="Recheck"):a.transition(g,s,act("confirm","sport",W2),NOW+dt.timedelta(days=2))
    changed=copy.deepcopy(g);changed["weeks"][1]["options"][1]["time"]="18:00"
    with pytest.raises(ValueError,match="changed"):a.transition(changed,s,act("confirm","sport",W2),NOW)
    s=a.transition(g,s,act("confirm","sport",W2),NOW)
    assert s["records"][0]["estimateCents"]==2480

def test_decline_and_undo():
    g=fixture();s=a.blank()
    for x in (act("accept","one"),act("decline","one")):s=a.transition(g,s,x,NOW)
    assert s["records"]==[] and len(s["declines"])==1
    s=a.transition(g,s,act("undo"),NOW)
    assert s["records"][0]["status"]=="tentative" and s["declines"]==[]

@pytest.mark.parametrize("bad",[True,-1,1.3,"500"])
def test_invalid_amount(bad):
    g=fixture()
    with pytest.raises(ValueError):a.transition(g,a.blank(),act("estimate","one",cost=dict(admission=bad,fees=0,transit=0,extras=0)),NOW)

def test_durable_version_and_guide_change(tmp_path):
    folder=tmp_path/".lifeos-private";folder.mkdir()
    guide=folder/"adventures-guide.json";g=fixture();guide.write_text(json.dumps(g),encoding="utf-8")
    initial=a.snapshot(tmp_path)
    assert initial["revision"]==0 and not (folder/"adventures-state.json").exists()
    saved=a.apply(tmp_path,{"version":initial["version"],"action":act("accept","one")},NOW)
    assert saved==a.snapshot(tmp_path) and saved["revision"]==1
    state_bytes=(folder/"adventures-state.json").read_bytes()
    with pytest.raises(ValueError,match="changed"):a.apply(tmp_path,{"version":initial["version"],"action":act("decline","one")},NOW)
    assert (folder/"adventures-state.json").read_bytes()==state_bytes
    g["weeks"][0]["options"][0]["title"]="Fictional revised";guide.write_text(json.dumps(g),encoding="utf-8")
    changed=a.snapshot(tmp_path)
    assert changed["version"]!=saved["version"] and changed["state"]==saved["state"]
    with pytest.raises(ValueError,match="changed"):a.apply(tmp_path,{"version":saved["version"],"action":act("confirm","one")},NOW)
    assert (folder/"adventures-state.json").read_bytes()==state_bytes

def test_unconfigured_store_and_unexpected_action(tmp_path):
    with pytest.raises(ValueError,match="not configured"):a.snapshot(tmp_path)
    with pytest.raises(ValueError,match="Unexpected"):a.transition(fixture(),a.blank(),act("accept","one",state={}),NOW)

def test_cockpit_route_round_trip(tmp_path, monkeypatch):
    from http.server import HTTPServer
    import threading
    import urllib.request
    from lifeos import cockpit, guard
    monkeypatch.setattr(guard, "PRIVATE_PATTERNS", tmp_path/"fictional-patterns.txt")
    folder=tmp_path/".lifeos-private";folder.mkdir()
    today=a.beyond.berlin_now().date()
    saturday=today+dt.timedelta(days=(5-today.weekday())%7)
    guide=fixture()
    for i,w in enumerate(guide["weeks"]):
        day=(saturday+dt.timedelta(days=i*7)).isoformat()
        w["key"]=day
        for o in w["options"]:o["date"]=day
    (folder/"adventures-guide.json").write_text(json.dumps(guide),encoding="utf-8")
    handler=cockpit.make_cockpit_handler(tmp_path)
    server=HTTPServer(("127.0.0.1",0),handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base="http://127.0.0.1:"+str(server.server_address[1])
    try:
        # The ordinary Cockpit entry point never embeds a personal guide.
        with urllib.request.urlopen(base+"/",timeout=10) as r: html=r.read().decode()
        assert "Fictional one" not in html and "function adventuresPanel()" in html
        with urllib.request.urlopen(base+"/api/adventures",timeout=10) as r: before=json.load(r)
        req=urllib.request.Request(base+"/api/adventures",data=json.dumps({"version":before["version"],"action":act("accept","one",saturday.isoformat())}).encode(),
              headers={"Content-Type":"application/json","X-LifeOS-Nonce":handler.lifeos_write_nonce},method="POST")
        with urllib.request.urlopen(req,timeout=10) as r: after=json.load(r)
        with urllib.request.urlopen(base+"/api/adventures",timeout=10) as r: reloaded=json.load(r)
        assert after==reloaded and reloaded["state"]["records"][0]["status"]=="tentative"
        assert reloaded["revision"]==1
    finally:
        server.shutdown();server.server_close();thread.join(timeout=3)

def test_browser_component_dispatch_and_draft_without_private_data():
    import shutil
    import subprocess
    from lifeos.adventuresui import ADVENTURES_JS
    if not shutil.which("node"):pytest.skip("Node not installed")
    source=r"""
const assert=require('node:assert/strict');
const cost={admission:250,fees:0,transit:0,extras:0};
const key='2027-01-02';
const guide={weeks:[{key,options:[{id:'one',date:key,category:'games',title:'Fictional',venue:'Sample',time:'17:00',status:'manual',sourceUrl:null,checkedAt:null,caveat:'Demo',cost}]}],trip:null,approvedSourceUrls:[]};
const calendar=createAdventureCalendar(guide,{},()=>new Date('2027-01-01T10:00:00Z'));
let requests=[],finish,rendered=0;
const status={textContent:''},root={innerHTML:'',contains:()=>true,querySelector(q){return q==='[data-ac-status]'?status:null;}};
const adapter={browse(){},afterRender(){rendered++},dispatch(action){requests.push(action);return new Promise((resolve,reject)=>{finish={resolve,reject};});}};
calendar.mount(root,()=>{throw Error('Live handler must not write client snapshot')},adapter);
const choose={dataset:{acAction:'accept',acWeek:key,acId:'one'}};
const event={target:{closest:()=>choose}};
(async()=>{
 let pending=root.onclick(event);
 assert.deepEqual(requests,[{action:'accept',week:key,id:'one'}]);
 assert.equal(calendar.snapshot().records.length,0);
 await root.onclick(event);
 assert.equal(requests.length,1);
 finish.reject(Error('Refresh before retrying'));await pending;
 assert.equal(status.textContent,'Refresh before retrying');
 pending=root.onclick(event);assert.equal(requests.length,2);finish.resolve();await pending;
 assert.equal(calendar.snapshot().records.length,0);
 const detail={open:false};
 const card={dataset:{acCardWeek:key,acCardId:'one'},querySelectorAll:()=>[field]};
 const field={dataset:{acCost:'transit'},value:'4.50',disabled:false,closest:sel=>sel==='details'?detail:card};
 acCaptureDraft({target:{closest:()=>field}});field.value='';
 acRestoreDrafts({querySelectorAll:()=>[card]});
 assert.equal(field.value,'4.50');assert.equal(detail.open,true);assert.equal(rendered,1);
 assert.throws(()=>acBeforeDispatch('confirm',key,'one'),/unsaved cost/);
 acReviewRequired=true;assert.throws(()=>acBeforeDispatch('estimate',key,'one'),/Review/);
 acReviewRequired=false;acBeforeDispatch('estimate',key,'one');
 let prior={transit:'4.50'};field.value='8.00';acCaptureDraft({target:{closest:()=>field}});
 acClearSubmitted({action:'estimate',week:key,id:'one'},prior);
 assert.equal(acDrafts.get(key+'|one').transit,'8.00');
 acClearSubmitted({action:'estimate',week:key,id:'one'},{transit:'8.00'});
 assert.equal(acDrafts.has(key+'|one'),false);acBeforeDispatch('confirm',key,'one');
 console.log('typed dispatcher and cost draft check passed');
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
    r=subprocess.run(["node"], input=ADVENTURES_JS+source, encoding="utf-8", capture_output=True,timeout=20)
    assert r.returncode==0,r.stderr
    assert "typed dispatcher and cost draft check passed" in r.stdout

def test_material_change_reselection_requires_new_estimate():
    g=fixture();s=a.blank()
    for x in (act("accept","one"),act("estimate","one",cost=dict(admission=1000,fees=0,transit=0,extras=0)),
              act("decline","one")):
        s=a.transition(g,s,x,NOW)
    changed=copy.deepcopy(g);changed["weeks"][0]["options"][0]["cost"]["fees"]=2500
    s=a.transition(changed,s,act("undo"),NOW)
    assert s["records"][0]["estimateCents"] is None
    with pytest.raises(ValueError,match="cost"):a.transition(changed,s,act("confirm","one"),NOW)
    s=a.transition(changed,s,act("estimate","one",cost=dict(admission=4000,fees=2500,transit=0,extras=0)),NOW)
    with pytest.raises(ValueError,match="limit"):a.transition(changed,s,act("confirm","one"),NOW)

def test_past_occurrence_preserves_existing_history():
    g=fixture();past=NOW+dt.timedelta(days=3)
    with pytest.raises(ValueError,match="already passed"):a.transition(g,a.blank(),act("accept","one"),past)
    s=a.transition(g,a.blank(),act("accept","one"),NOW)
    with pytest.raises(ValueError,match="already passed"):a.transition(g,s,act("confirm","one"),past)
    s=a.transition(g,s,act("cancel","one"),past)
    s=a.transition(g,s,act("actual","one",actual=100),past)
    assert s["records"][0]["actualCents"]==100
