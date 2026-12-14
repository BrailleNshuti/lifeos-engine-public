"""Finder grouping and conservative Cockpit connection status."""
import json
import shutil
import subprocess

import pytest

from lifeos import liveui, navui


def js(source):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    return json.loads(subprocess.run([node, "-"], input=source, capture_output=True, check=True, text=True).stdout)


def test_finder_matches_words_across_fields_and_filters_before_limit():
    script = """
    const state={}, window={}, document={addEventListener(){}};
    const DATA={tasks:Array.from({length:12},(_,i)=>({id:'job-'+i,goal:'Joins grain '+i})),
      study_engine:{sources:[{title:'Join grain',path:'module/topic',subject:'SQL'}]}};
    """
    assert js(script + navui.NAV_JS + """
      console.log(JSON.stringify([
       findRun('sql grain','source').map(r=>r.key),
       findRun('grain joins','task').length,
       findRun('grain','page').length,
       findRun('','source').map(r=>r.key)
      ]));
    """) == [["module/topic"], 10, 0, ["module/topic"]]


def test_finder_groups_options_and_keeps_stable_keyboard_order():
    script = """
    const DATA={}, state={}, window={}, document={addEventListener(){}};
    const esc=s=>s;
    """
    assert js(script + navui.NAV_JS + """
      const groups=findGroupRows([{kind:'source',key:'A'},{kind:'task',key:'B'},{kind:'source',key:'C'}]);
      console.log(JSON.stringify(groups.map(g=>g.rows.map(r=>r.key))));
    """) == [["A","C"],["B"]]


def test_connection_states_never_describe_paused_or_offline_as_live():
    part = liveui.LIVE_JS.split("function livePresentation", 1)
    assert len(part) == 2
    assert js("function livePresentation" + part[1].split("(function liveRefresh", 1)[0] + """
      console.log(JSON.stringify(['snapshot','checking','live','paused','offline','data','code','restart'].map(k=>{
       const ui=livePresentation(k,'08:41'); return [ui.label,ui.action,ui.detail.includes('08:41')];
      })));
    """) == [
        ["Read-only", "", False], ["Connecting", "", True], ["Live", "", True],
        ["Updates paused", "", True], ["Retry connection", "retry", True],
        ["Refresh data", "data", True], ["Reload Cockpit", "code", True],
        ["Restart needed", "", True],
    ]


def test_connection_policy_never_refreshes_through_active_work():
    part = liveui.LIVE_JS.split("function liveWorkBlocks", 1)
    assert len(part) == 2
    assert js("function liveWorkBlocks" + part[1].split("(function liveRefresh", 1)[0] + """
      console.log(JSON.stringify([
       liveWorkBlocks({}, 0, false),
       liveWorkBlocks({}, 1, false),
       liveWorkBlocks({timerRunning:true}, 0, false),
       liveWorkBlocks({weeklyFocus:{}}, 0, false),
       liveWorkBlocks({mock:{sheet:{}}}, 0, false),
       liveWorkBlocks({mock:{sheet:{},result:{}}}, 0, false),
       liveWorkBlocks({}, 0, true)
      ]));
    """) == [False, True, True, True, True, False, True]


def test_connection_chip_retries_and_refreshes_without_interrupting_work():
    script = """
    const window={}, state={}, elements=[], listeners={};
    const location={protocol:'https:',reload(){reloads++;}};
    let studioPending=0, reloads=0, refreshes=0, version={code:'a',data:'a'}, poll, down=false;
    const addEventListener=()=>{};
    const setInterval=f=>{poll=f;};
    const document={
      addEventListener(k,f){listeners[k]=f;}, body:{append(...els){elements.push(...els);}},
      createElement(){return {style:{},setAttribute(){}};}, getElementById(){return null;},
      querySelectorAll(){return [];}
    };
    const fetch=async()=>{if(down) throw new Error('offline'); const stamp={...version}; return {ok:true,json:async()=>stamp};};
    const refreshState=async()=>{refreshes++;window.liveAck();return true;};
    """
    assert js(script + liveui.LIVE_JS + """
      (async()=>{
        await new Promise(resolve=>setImmediate(resolve));
        const [chip]=elements, labels=[chip.textContent];
        version.data='b'; state.timerRunning=true;
        await poll(); labels.push(chip.textContent);
        await chip.onclick();
        labels.push(refreshes);
        state.timerRunning=false;
        await poll(); labels.push(chip.textContent);
        await chip.onclick(); labels.push(chip.textContent,refreshes,reloads);
        await new Promise(resolve=>setImmediate(resolve));
        down=true; await poll(); await poll(); labels.push(chip.textContent);
        down=false; await chip.onclick(); labels.push(chip.textContent);
        version.stale=true; await poll(); labels.push(chip.textContent,reloads);
        version.stale=false; version.code='b'; await poll(); labels.push(chip.textContent,reloads);
        await chip.onclick(); labels.push(reloads);
        console.log(JSON.stringify(labels));
      })();
    """) == ["Live", "Updates paused", 0, "Refresh data", "Live", 1, 0,
            "Retry connection", "Live", "Restart needed", 0, "Reload Cockpit", 0, 1]


def test_snapshot_status_does_not_call_server():
    script = """
    const window={}, elements=[];
    const location={protocol:['file',''].join(':')};
    const document={body:{append(...els){elements.push(...els);}},
      createElement(){return {style:{},setAttribute(){}};}};
    """
    assert js(script + liveui.LIVE_JS + """
      console.log(JSON.stringify(elements[0].textContent));
    """) == "Read-only"
