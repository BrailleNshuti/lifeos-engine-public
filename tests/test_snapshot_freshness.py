"""The emitted Cockpit distinguishes applied data from server reachability (synthetic only)."""
import datetime as dt
import json
import re
import subprocess

import pytest

from lifeos import clock, cockpit
from test_backend_flow import request, served


def embedded(html):
    return json.loads(re.search(r"const DATA = (.*?);\n", html).group(1))


@pytest.mark.parametrize("instant,day", [
    ("2027-01-01T23:55:59.000Z", "2027-01-02"),
    ("2027-03-28T00:55:59.000Z", "2027-03-28"),
    ("2027-03-28T01:05:00.000Z", "2027-03-28"),
    ("2027-10-31T00:20:00.000Z", "2027-10-31"),
    ("2027-10-31T01:20:00.000Z", "2027-10-31"),
])
def test_static_and_served_snapshot_time_is_observed_not_browser_time(tmp_path, monkeypatch, instant, day):
    moment = dt.datetime.fromisoformat(instant.replace("Z", "+00:00"))
    monkeypatch.setattr(clock, "_utc_now", lambda: moment)
    monkeypatch.setenv("LIFEOS_TZ", "Europe/Berlin")
    saved = embedded(cockpit.render_cockpit_html(tmp_path))
    assert saved["as_of_date"] == day
    assert saved["snapshot"] == {"kind": "saved", "generated_at": instant, "source_revision": None,
                                 "as_of_zone": "Europe/Berlin"}
    assert "live_version" not in saved
    with served(tmp_path) as base:
        code, html = request(base, "/")
        assert code == 200
        initial = embedded(html)
        status, following = request(base, "/api/state")
        assert status == 200
        for row in (initial, following):
            assert row["as_of_date"] == day
            assert row["snapshot"] == {"kind": "live", "generated_at": instant,
                                       "source_revision": row["live_version"]["data"], "as_of_zone": "Europe/Berlin"}


def emitted_js(html):
    # Execute the actual two emitted entrypoint fragments, with only a tiny DOM double.
    start = html.index("function openPanelStates(){")
    refresh = html[start:html.index("function practiceView", start)]
    start = html.index("['submitPulse', 'submitNewTask', 'newDrill']")
    live = html[start:html.index("</script>", start)]
    return refresh + live


BOOT = """
const window={}, state={drafts:{note:'keep'}}, elements=[];
const location={protocol:'https:',reload(){reloads++;}};
let studioPending=0,reloads=0,renders=0,poll,down=false,answer=null,waiter=null;
const addEventListener=()=>{}, setInterval=f=>{poll=f;};
const document={hidden:false,body:{append(...els){elements.push(...els);}},addEventListener(){},
  createElement(){return {style:{},setAttribute(k,v){this[k]=v;}};},getElementById(){return null;},querySelectorAll(){return [];}};
const toast=()=>{};function render(){renders++;}
const stamp=s=>s.repeat(12);
const snap=(source,time='2027-01-01T23:55:59.000Z',kind='live')=>({kind,generated_at:time,source_revision:source===null?null:stamp(source)});
const ver=(data,code='a')=>({code,data:stamp(data),stale:false});
const DATA={value:1,as_of_date:'2027-01-02',live_version:ver('a'),snapshot:snap('a')};
let version=ver('a');
const fetch=async path=>{
  if(down) throw Error('offline');
  if(path==='/api/version') return {ok:true,json:async()=>({...version})};
  return new Promise(resolve=>{waiter=v=>resolve({ok:true,json:async()=>v});});
};
const pause=()=>new Promise(resolve=>setImmediate(resolve));
"""


def node(js):
    p = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def test_applied_snapshot_does_not_change_with_reachability_or_delayed_and_failed_updates(tmp_path):
    script = emitted_js(cockpit.render_cockpit_html(tmp_path))
    got = node(BOOT + script + """
(async()=>{
  await pause();const chip=elements[0], initial=chip.title;
  version.data=stamp('b');const pending=poll();await pause();
  state.timerRunning=true;
  waiter({value:2,as_of_date:'2027-01-02',live_version:ver('b'),snapshot:snap('b','2027-01-02T00:01:00.000Z')});
  await pending;const blocked=[DATA.value,chip.title,state.drafts.note,renders];
  state.timerRunning=false;const retry=poll();await pause();
  waiter({value:3,as_of_date:'2027-01-02',live_version:ver('c'),snapshot:snap('c','2027-01-02T00:02:00.000Z')});
  await retry;const applied=[DATA.value,chip.title,renders];
  down=true;await poll();await poll();const offline=chip.title;
  down=false;version.data=stamp('c');await poll();const online=chip.title;
  version.code='b';Date.now=()=>9999999999999;await poll();
  console.log(JSON.stringify({initial,blocked,applied,offline,online,reloads,label:chip.textContent}));
})();
""")
    assert "2027-01-01 23:55 UTC" in got["initial"] and "As of 2027-01-02" in got["initial"]
    assert got["blocked"][0] == 1 and "2027-01-01 23:55 UTC" in got["blocked"][1] and got["blocked"][2:] == ["keep", 0]
    assert got["applied"][0] == 3 and "2027-01-02 00:02 UTC" in got["applied"][1] and got["applied"][2] == 1
    assert "2027-01-02 00:02 UTC" in got["offline"] and "2027-01-02 00:02 UTC" in got["online"]
    assert got["reloads"] == 0 and "Reload Cockpit" in got["label"]


def test_static_even_when_hosted_has_dated_read_only_badge_and_no_poll(tmp_path):
    script = emitted_js(cockpit.render_cockpit_html(tmp_path))
    got = node(BOOT + "DATA.snapshot=snap(null,'2027-01-01T23:55:59.000Z','saved');" + script + """
(async()=>{await pause();console.log(JSON.stringify({label:elements[0].textContent,title:elements[0].title,poll:!!poll}));})();
""")
    assert "Read-only" in got["label"] and "2027-01-02" in got["label"] and not got["poll"]
    assert "2027-01-01 23:55 UTC" in got["title"] and "unknown" in got["title"].lower()


def test_older_generation_and_bad_or_failed_render_never_acknowledge_snapshot(tmp_path):
    script = emitted_js(cockpit.render_cockpit_html(tmp_path))
    got = node(BOOT + script + """
(async()=>{
  await pause();const chip=elements[0], row=(value,letter,time)=>({value,as_of_date:'2027-01-02',
    live_version:ver(letter),snapshot:snap(letter,time)});
  const first=refreshState(), resolveFirst=waiter, second=refreshState();
  waiter(row(3,'c','2027-01-02T00:03:00.000Z'));const newer=await second;
  resolveFirst(row(2,'b','2027-01-02T00:02:00.000Z'));const older=await first;
  const stale=refreshState();waiter(row(4,'d','2027-01-02T00:01:00.000Z'));const staleOk=await stale;
  const malformed=refreshState();waiter({...row(5,'e','2027-01-02T00:05:00.000Z'),snapshot:{kind:'live'}});
  const malformedOk=await malformed;
  const wrongCode=refreshState();waiter({...row(5,'e','2027-01-02T00:05:00.000Z'),live_version:ver('e','different')});
  const codeOk=await wrongCode;
  const missing=refreshState();const short=row(5,'e','2027-01-02T00:05:00.000Z');delete short.value;
  waiter(short);const missingOk=await missing;
  render=()=>{renders++;if(DATA.value===6)throw Error('render failure');};
  const failed=refreshState();waiter(row(6,'f','2027-01-02T00:06:00.000Z'));const renderOk=await failed;
  console.log(JSON.stringify({newer,older,staleOk,malformedOk,codeOk,missingOk,renderOk,
    data:DATA.value,draft:state.drafts.note,title:chip.title}));
})();
""")
    assert got == {"newer": True, "older": False, "staleOk": False, "malformedOk": False,
                   "codeOk": False, "missingOk": False, "renderOk": False, "data": 3, "draft": "keep",
                   "title": got["title"]}
    assert "2027-01-02 00:03 UTC" in got["title"] and "00:06" not in got["title"]


def test_legacy_or_unknown_generation_is_not_fabricated(tmp_path):
    script = emitted_js(cockpit.render_cockpit_html(tmp_path))
    got = node(BOOT + "DATA.snapshot={kind:'saved'};delete DATA.as_of_date;" + script + """
    console.log(JSON.stringify({title:elements[0].title,poll:!!poll}));
""")
    assert not got["poll"] and "Data generated: unknown. As of unknown." in got["title"]


def test_practice_and_mission_block_background_render(tmp_path):
    script = emitted_js(cockpit.render_cockpit_html(tmp_path))
    got = node(BOOT + script + """
(async()=>{await pause();const situations=[{drill:{choice:{}}},{drill:{made:{}}},{mock:{busy:true}},
  {revealedAnswer:{}},{committedResponse:'draft'},{sessionMission:{}},{examSession:{questions:[{}],index:0}}];
  const out=[];version.data=stamp('b');for(const s of situations){Object.assign(state,s);await poll();
  out.push(elements[0].textContent);for(const k of Object.keys(s))delete state[k];}
  console.log(JSON.stringify({out,renders,requested:!!waiter,draft:state.drafts.note}));})();
""")
    assert got == {"out": ["Updates paused · 2027-01-02"] * 7, "renders": 0, "requested": False, "draft": "keep"}


def test_late_manual_reply_cannot_clear_new_code_notice_or_interrupt_new_practice(tmp_path):
    script = emitted_js(cockpit.render_cockpit_html(tmp_path))
    got = node(BOOT + script + """
(async()=>{await pause();const chip=elements[0], row={value:2,as_of_date:'2027-01-02',
  live_version:ver('b'),snapshot:snap('b','2027-01-02T00:02:00.000Z')};
  const first=refreshState();state.drill={choice:{}};waiter(row);const active=await first;
  delete state.drill;
  const second=refreshState();version.code='new';await poll();waiter(row);const old=await second;
  console.log(JSON.stringify({active,old,label:chip.textContent,value:DATA.value,renders,draft:state.drafts.note}));
})();
""")
    assert got == {"active": False, "old": False, "label": "Reload Cockpit · 2027-01-02",
                   "value": 1, "renders": 0, "draft": "keep"}


def test_invalid_configured_zone_is_not_mislabeled(tmp_path, monkeypatch):
    monkeypatch.setenv("LIFEOS_TZ", "Invalid/Fictional")
    row = embedded(cockpit.render_cockpit_html(tmp_path))
    assert row["snapshot"]["as_of_zone"] == "server local"


def test_code_update_waits_without_promising_automatic_reload(tmp_path):
    script = emitted_js(cockpit.render_cockpit_html(tmp_path))
    got = node(BOOT + script + """
(async()=>{await pause();const chip=elements[0];version.code='new';state.timerRunning=true;
  await poll();const paused=[chip.textContent,chip.title,reloads];
  state.timerRunning=false;await poll();const ready=[chip.textContent,reloads];await chip.onclick();
  console.log(JSON.stringify({paused,ready,reloads}));})();
""")
    assert got["paused"][0] == "Reload paused · 2027-01-02" and "automatically" not in got["paused"][1]
    assert got["paused"][2] == 0 and got["ready"] == ["Reload Cockpit · 2027-01-02", 0] and got["reloads"] == 1


def test_busy_post_save_reply_cannot_replace_new_recall_question_and_draft(tmp_path):
    script = emitted_js(cockpit.render_cockpit_html(tmp_path))
    got = node(BOOT + script + """
(async()=>{await pause();state.tab='learning';state.studioSaving=true;
  DATA.study_engine={due:[{id:'q1'}]};const first=refreshState();
  state.studioSaving=false;state.tab='practice';state.drafts['recall-draft-q1']='new answer';
  waiter({value:2,as_of_date:'2027-01-02',live_version:ver('b'),snapshot:snap('b','2027-01-02T00:02:00.000Z'),
    study_engine:{due:[{id:'q2'}]}});const changed=await first;
  const blocked=[changed,DATA.study_engine.due[0].id,state.drafts['recall-draft-q1'],renders];
  delete state.drafts['recall-draft-q1'];state.revealedAnswer={recorded:true};state.recallBusy=true;const finish=refreshState();
  waiter({value:2,as_of_date:'2027-01-02',live_version:ver('b'),snapshot:snap('b','2027-01-02T00:02:00.000Z'),
    study_engine:{due:[{id:'q2'}]}});const same=await finish;
  console.log(JSON.stringify({blocked,same,question:DATA.study_engine.due[0].id}));})();
""")
    assert got == {"blocked": [False, "q1", "new answer", 0], "same": True, "question": "q2"}


def test_changed_select_defers_background_refresh_without_focus_and_default_does_not(tmp_path):
    script = emitted_js(cockpit.render_cockpit_html(tmp_path))
    got = node(BOOT + """
const options=[{selected:false,defaultSelected:true},{selected:true,defaultSelected:false}];
const field={tagName:'SELECT',id:'topic',options,selectedIndex:1,value:'new',readOnly:false};
document.querySelectorAll=selector=>selector.includes('select')?[field]:[];
""" + script + """
(async()=>{await pause();version.data=stamp('b');const first=poll();await pause();
  if(waiter)waiter({value:2,as_of_date:'2027-01-02',live_version:ver('b'),snapshot:snap('b','2027-01-02T00:02:00.000Z')});
  await first;const blocked=[DATA.value,renders,elements[0].textContent];
  options[0].selected=true;options[0].defaultSelected=false;options[1].selected=false;field.selectedIndex=0;field.value='old';waiter=null;
  const second=poll();await pause();if(waiter)waiter({value:3,as_of_date:'2027-01-02',live_version:ver('b'),
    snapshot:snap('b','2027-01-02T00:03:00.000Z')});await second;
  console.log(JSON.stringify({blocked,after:DATA.value,renders}));})();
""")
    assert got == {"blocked": [1, 0, "Updates paused · 2027-01-02"], "after": 3, "renders": 1}


def test_application_view_filter_does_not_leave_refresh_paused_after_blur(tmp_path):
    from lifeos.radarui import RADAR_JS

    html = cockpit.render_cockpit_html(tmp_path)
    assert RADAR_JS in html
    got = node(BOOT + """
const search={id:'job-query',tagName:'INPUT',value:'fictional',defaultValue:'',type:'search'};
const options=[{value:'all',selected:false,defaultSelected:true},{value:'offer',selected:true,defaultSelected:false}];
const filter={id:'job-filter',tagName:'SELECT',value:'offer',selectedIndex:1,options};
document.getElementById=id=>id==='job-query'?search:id==='job-filter'?filter:null;
document.querySelectorAll=selector=>selector.includes('select')?[search,filter]:[];
""" + RADAR_JS + emitted_js(html) + """
(async()=>{await pause();state.tab='applications';document.activeElement=search;
  jobFind(search.value);jobFilter(filter.value);version.data=stamp('b');await poll();
  const focused=[renders,elements[0].textContent];document.activeElement=null;
  const next=poll();await pause();if(waiter)waiter({value:2,as_of_date:'2027-01-02',live_version:ver('b'),
    snapshot:snap('b','2027-01-02T00:02:00.000Z')});await next;
  console.log(JSON.stringify({focused,value:DATA.value,renders,query:state.jobQuery,filter:state.jobStatus,draft:state.drafts.note}));})();
""")
    assert got == {"focused": [0, "Updates paused · 2027-01-02"], "value": 2, "renders": 1,
                   "query": "fictional", "filter": "offer", "draft": "keep"}


def test_hosted_saved_day_and_practice_never_contact_live_server(tmp_path):
    from lifeos import drillui, mockui

    html = cockpit.render_cockpit_html(tmp_path)
    start = html.index("let todayDayRequest=")
    day = html[start:html.index("function dayPanel()", start)]
    assert drillui.DRILL_JS in html and mockui.MOCK_JS in html
    prefix = """
const state={tab:'today'}, DATA={snapshot:{kind:'saved'}}, location={protocol:'https:'}, WRITE_NONCE='';
const esc=s=>String(s), document={getElementById:()=>null};let reads=0,loads=0,restores=0;const render=()=>{};
const fetch=async()=>{reads++;return {ok:true,json:async()=>({date:'2027-01-03', marker:'live-only'})};};
"""
    got = node(prefix + day + drillui.DRILL_JS + mockui.MOCK_JS + """
drillStyle=()=>{};mockStyle=()=>{};mockLoad=()=>loads++;mockRestore=()=>restores++;mockRebuildShelf=()=>"";
(async()=>{await showDay('2027-01-03');console.log(JSON.stringify({reads,day:state.day,
  drill:renderDrill(),mock:renderMock(),loads,restores}));})();
""")
    assert got["reads"] == got["loads"] == got["restores"] == 0
    assert "saved copy" in got["day"]["error"].lower() and "live-only" not in str(got["day"])
    assert "needs the live Cockpit" in got["drill"] and "saved copy cannot start a mock" in got["mock"]


def test_existing_unsaved_recall_is_not_replaced_by_a_new_due_queue(tmp_path):
    script = emitted_js(cockpit.render_cockpit_html(tmp_path))
    got = node(BOOT + script + """
(async()=>{await pause();state.tab='practice';state.recallId='q1';
  DATA.study_engine={due:[{id:'q1'}]};state.drafts['recall-draft-q1']='keep this';
  const row=due=>({value:2,as_of_date:'2027-01-02',live_version:ver('b'),
    snapshot:snap('b','2027-01-02T00:02:00.000Z'),study_engine:{due}});
  const first=refreshState();waiter(row([{id:'q2'}]));const blocked=await first;
  const second=refreshState();waiter(row([{id:'q2'},{id:'q1'}]));const retained=await second;
  console.log(JSON.stringify({blocked,retained,recall:state.recallId,draft:state.drafts['recall-draft-q1'],renders}));})();
""")
    assert got == {"blocked": False, "retained": True, "recall": "q1", "draft": "keep this", "renders": 1}
