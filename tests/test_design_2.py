"""Design PR B: nothing typed is lost, saving does not reload, gentle day changes Today, notes render safely."""
import json
import re
import subprocess

import pytest

from lifeos import cockpit, liveui, navui

ESC = "const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;').replace(/'/g,'&#39;');"
DOC = "const document={addEventListener(){},getElementById(){return null},querySelector(){return null},querySelectorAll(){return []}};"


def node(js):
    p = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr[:500]
    return p.stdout


def nav(js, pre=""):
    base = ("const state={tab:'today',drafts:{}};const DATA={a:1,old:2};" + ESC + DOC +
            "const setTab=()=>{};const toast=()=>{};let rendered=0;function render(){rendered++}" + pre)
    return node(base + navui.NAV_JS + js)


# ------------------------------------------------------------ safe markdown

def test_markdown_escapes_html_before_anything_else():
    out = json.loads(nav("console.log(JSON.stringify(mdSafe('<script>alert(1)</script> <img src=x onerror=alert(1)>')))"))
    assert "<script" not in out and "<img" not in out and "&lt;script&gt;" in out


def test_markdown_basics_and_only_http_links():
    src = "# Title\\n\\nSome **bold** and *soft* and `code`.\\n\\n- one\\n- two\\n\\n[ok](https://example.com/a?b=1&c=2) [bad](javascript:alert(1))"
    out = json.loads(nav(f"console.log(JSON.stringify(mdSafe('{src}')))"))
    assert "<h2>Title</h2>" in out or "<h3>Title</h3>" in out
    assert "<strong>bold</strong>" in out and "<em>soft</em>" in out and "<code>code</code>" in out
    assert out.count("<li>") == 2 and "<ul>" in out
    assert 'href="https://example.com/a?b=1&amp;c=2"' in out and 'rel="noopener noreferrer"' in out
    assert "javascript:" not in out.replace("[bad](javascript:alert(1))", "")
    assert 'href="javascript' not in out


def test_markdown_does_not_let_a_quote_break_out_of_an_attribute():
    out = json.loads(nav("""console.log(JSON.stringify(mdSafe('[x](https://a.com/" onmouseover="alert(1))')))"""))
    assert 'onmouseover="' not in out


def test_source_view_uses_the_safe_renderer():
    from lifeos import learnui

    text = "## Example\n\n<script>bad()</script> [link](https://example.com/)"
    source = json.dumps({"title": "Synthetic note", "subject": "SQL", "excerpt": text})
    out = json.loads(nav(learnui.LEARN_JS + "console.log(JSON.stringify(studySourcePanel(" + source + ")))"))
    assert "&lt;script&gt;" in out and "<script>" not in out
    assert 'href="https://example.com/"' in out


# ------------------------------------------------------------ refresh without reload

def cockpit_page_text():
    from lifeos import cockpit_page
    return cockpit_page.COCKPIT_HTML_TEMPLATE


def test_page_and_badge_never_hard_reload_for_data():
    assert "location.reload" not in cockpit_page_text()
    assert "refreshState" in liveui.LIVE_JS


def test_refresh_state_swaps_data_in_place_and_rerenders():
    pre = ("const location={protocol:'http:'};"
           "globalThis.fetch=async()=>({ok:true,json:async()=>({a:5,fresh:true})});")
    out = nav("refreshState().then(()=>console.log(JSON.stringify({d:DATA,r:rendered})))", pre)
    got = json.loads(out)
    assert got["d"] == {"a": 5, "fresh": True} and got["r"] == 1


def test_background_refresh_defers_if_editing_starts_before_the_response():
    pre = ("const location={protocol:'http:'};let blocking=false,finish;"
           "globalThis.fetch=()=>new Promise(resolve=>{finish=resolve});")
    out = nav("""
      (async()=>{
        const request=refreshState({canApply:()=>!blocking,quiet:true});
        blocking=true; finish({ok:true,json:async()=>({a:5})});
        console.log(JSON.stringify({ok:await request,value:DATA.a,renders:rendered}));
      })();
    """, pre)
    assert json.loads(out) == {"ok": False, "value": 1, "renders": 0}


def test_an_old_refresh_cannot_overwrite_a_newer_response():
    pre = ("const location={protocol:'http:'};const pending=[];"
           "globalThis.fetch=()=>new Promise(resolve=>pending.push(resolve));")
    out = nav("""
      (async()=>{
        const first=refreshState(), second=refreshState();
        pending[1]({ok:true,json:async()=>({a:8})}); await second;
        pending[0]({ok:true,json:async()=>({a:5})}); await first;
        console.log(JSON.stringify({value:DATA.a,renders:rendered}));
      })();
    """, pre)
    assert json.loads(out) == {"value": 8, "renders": 1}


def test_refresh_state_keeps_old_data_when_the_server_fails():
    pre = ("const location={protocol:'http:'};globalThis.fetch=async()=>{throw new Error('down')};")
    got = json.loads(nav("refreshState().then(()=>console.log(JSON.stringify({d:DATA,r:rendered})))", pre))
    assert got["d"] == {"a": 1, "old": 2} and got["r"] == 0


# ------------------------------------------------------------ drafts

def test_any_field_with_an_id_is_drafted_and_a_sent_value_is_cleared():
    out = nav("""
draftSave({id:'free-note',value:'half a thought',tagName:'TEXTAREA',type:'textarea'});
draftSave({id:'pw',value:'secret',tagName:'INPUT',type:'password'});
draftSave({id:'nothing',value:'',tagName:'INPUT',type:'text'});
const before = JSON.stringify(state.drafts);
draftsSent([{id:'free-note',key:'free-note',value:'half a thought'}]);
console.log(JSON.stringify({before:JSON.parse(before), after:state.drafts}));""")
    got = json.loads(out)
    assert got["before"] == {"free-note": "half a thought"} and got["after"] == {}


def test_drafts_survive_a_page_reload_through_session_storage_only():
    pre = "const store={};globalThis.sessionStorage={getItem:k=>k in store?store[k]:null,setItem:(k,v)=>{store[k]=v}};"
    out = nav("draftSave({id:'a-note',value:'kept',tagName:'TEXTAREA',type:'textarea'});"
              "state.drafts={};draftsLoad();console.log(JSON.stringify(state.drafts))", pre)
    assert json.loads(out) == {"a-note": "kept"}
    assert "localStorage" not in navui.NAV_JS.split("draftSave")[1][:900]


# ------------------------------------------------------------ timer counts real time

def toggle_timer_source():
    page = cockpit_page_text()
    start = page.index("function toggleTimer(){")
    depth, i = 0, page.index("{", start)
    while True:
        depth += 1 if page[i] == "{" else -1 if page[i] == "}" else 0
        if depth == 0:
            return page[start:i + 1]
        i += 1


def test_timer_follows_the_clock_not_the_number_of_ticks():
    js = ("let now=1000000;Date.now=()=>now;let tick=null;globalThis.setInterval=f=>{tick=f;return 1};globalThis.clearInterval=()=>{};"
          "const window={};const document={getElementById(){return null}};const toast=()=>{};const state={timerRunning:false,timerSec:600};"
          + "const DATA={};document.addEventListener=()=>{};" + navui.NAV_JS + toggle_timer_source() +
          "toggleTimer();now+=90000;tick();console.log(state.timerSec);now+=600000;tick();console.log(state.timerSec+','+state.timerRunning);")
    assert node(js).split() == ["510", "0,false"]


# ------------------------------------------------------------ gentle day

def test_gentle_day_shrinks_today_to_one_move():
    assert json.loads(nav("console.log(JSON.stringify(todayShape('low-energy')))")) == {
        "gentle": True, "moves": 1, "week": False, "score": False, "extras": False}
    assert json.loads(nav("console.log(JSON.stringify(todayShape('100%')))"))["moves"] == 3
    assert json.loads(nav("console.log(JSON.stringify(todayShape('')))"))["gentle"] is False


def test_today_uses_the_shape_and_offers_a_way_back():
    page = cockpit_page_text()
    from lifeos.priorityui import PRIORITY_JS
    assert "todayShape(state.checkin)" in PRIORITY_JS and "todayMain(ctx)" in page
    assert "Gentle day" in page and "saveCheckin(this.dataset.mode)" in page
    assert "shape.moves" not in page and "shape.week" not in page

def test_beyond_fields_never_enter_shared_drafts_and_only_legacy_prefix_is_purged():
    pre = """
const store={'lifeos_drafts_v1':JSON.stringify({'bw-when':'old time','bw-title':'old title','study-note':'keep me'}),
             'unrelated-key':'preserve'};
globalThis.sessionStorage={getItem:k=>k in store?store[k]:null,setItem:(k,v)=>{store[k]=v}};
"""
    out = nav("""
const loaded={...state.drafts};
draftSave({id:'bw-place',value:'new private text',tagName:'INPUT',type:'text'});
draftSave({id:'free-note',dataset:{draftKey:'bw-alias'},value:'private alias',tagName:'TEXTAREA',type:'textarea'});
draftSave({id:'life-note',value:'new overview draft',tagName:'INPUT',type:'text'});
state.drafts['bw-legacy']='private synthetic';
clearBeyondDrafts();
console.log(JSON.stringify({loaded,state:state.drafts,stored:JSON.parse(store['lifeos_drafts_v1']),other:store['unrelated-key']}));
""", pre)
    got = json.loads(out)
    assert got["loaded"] == {"study-note": "keep me"}
    assert got["state"] == got["stored"] == {"study-note": "keep me", "life-note": "new overview draft"}
    assert got["other"] == "preserve"
