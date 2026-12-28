"""Executable Beyond UI regression checks with invented records and no network."""
import datetime as dt
from pathlib import Path
import re
import shutil
import subprocess

import pytest

from lifeos import beyond, beyondui, cockpit, cockpit_page, guard


NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def _node(source, *args):
    return subprocess.run(
        ["node", *args], input=source, capture_output=True, text=True,
        encoding="utf-8", check=True, timeout=30,
    )


def _scripts(html):
    return re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html, flags=re.S | re.I)


def _escape_source():
    source = Path(cockpit_page.__file__).read_text(encoding="utf-8")
    match = re.search(r"function esc\(value\)\{.*?\n\}", source, flags=re.S)
    assert match
    return match.group()


@NODE
def test_component_and_generated_cockpit_scripts_parse(tmp_path, monkeypatch):
    monkeypatch.setattr(guard, "PRIVATE_PATTERNS", tmp_path / "synthetic-patterns.txt")
    _node(beyondui.BEYOND_JS, "--check")
    for nonce in ("", "invented-ui-check"):
        html = cockpit.render_cockpit_html(tmp_path, write_nonce=nonce)
        scripts = _scripts(html)
        assert any("function beyondPanel()" in script for script in scripts)
        for script in scripts:
            _node(script, "--check")


def test_private_listing_not_embedded_in_static_or_live_page(tmp_path, monkeypatch):
    monkeypatch.setattr(guard, "PRIVATE_PATTERNS", tmp_path / "synthetic-patterns.txt")
    now = dt.datetime.now(dt.timezone.utc)
    state = beyond.snapshot(tmp_path, now)
    beyond.apply(tmp_path, dict(action="enable", enabled=True, op="ui_on",
                                revision=state["revision"], week=state["week"]), now)
    state = beyond.snapshot(tmp_path, now)
    marker = "Fictional oatmeal celebration"
    card = dict(title=marker, venue="Imaginary hall", source_url="https://www.bonn.de/demo",
                starts_at=(now + dt.timedelta(hours=3)).isoformat(),
                checked_at=now.isoformat(), price_kind="free", price_minor=0,
                availability="listed")
    beyond.apply(tmp_path, dict(action="card_add", card=card, op="ui_card",
                                revision=state["revision"], week=state["week"]), now)
    assert beyond.snapshot(tmp_path, now)["cards"][0]["title"] == marker
    for nonce in ("", "invented-ui-check"):
        html = cockpit.render_cockpit_html(tmp_path, write_nonce=nonce)
        assert marker not in html and "Imaginary hall" not in html
        assert card["source_url"] not in html
        assert "function beyondPanel()" in html
        assert "Open the live private Cockpit" in html


@NODE
def test_structured_controls_private_fetch_and_closed_or_unavailable_state():
    script = r"""
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
let WRITE_NONCE = '';
assert.match(beyondPanel(), /Open the live private Cockpit/);
WRITE_NONCE = 'invented-ui-check';
const panel = {innerHTML:'', textContent:'', querySelectorAll:()=>[]};
const form = {title:'Walk', mode:'solo', capacity:'normal', minutes:'35',
              budget:'12.50', place:'Outdoors', when:'2027-01-05T15:00:00+01:00',
              event:'', step:'prepare', reflect:'enjoyed'};
const document = {contains:element=>element===panel,
  getElementById:id=>id==='bw-content'?panel:{value:form[id.slice(3)]}};
let state = {enabled:true, writable:true, week:'2027-01-04', revision:2,
             quest:null, cards:[], retained_prior_week:true};
const posts = [];
async function fetch(uri, options) {
  assert.equal(uri,'/api/beyond');
  assert.equal(options.cache,'no-store');
  return {ok:true,json:async()=>state};
}
async function apiPost(uri, body) {posts.push([uri,body]);return true;}
(async()=>{
  await mountBeyond();
  assert.match(panel.innerHTML,/Previous week data remains/);
  assert.match(panel.innerHTML,/<select[^>]+id="bw-title"/);
  assert.match(panel.innerHTML,/<select[^>]+id="bw-place"/);
  assert.match(panel.innerHTML,/Save draft/);
  bwSave('planned');
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(posts[0][0],'/api/beyond');
  const sent=posts[0][1];
  assert.equal(sent.action,'plan');
  assert.equal(sent.revision,2);
  assert.equal(sent.week,state.week);
  assert.match(sent.op,/^[a-f0-9]{32}$/);
  assert.deepEqual(sent.quest,{status:'planned',title:'Walk',mode:'solo',
    capacity:'normal',minutes:35,budget_minor:1250,place:'Outdoors',
    scheduled_at:form.when,reflection:'',event_id:'',next_step:'prepare'});
  state.quest={status:'done',title:'<img src=x onerror=alert(1)>',reflection:'enjoyed'};
  await mountBeyond();
  assert.match(panel.innerHTML,/&lt;img/);
  assert.doesNotMatch(panel.innerHTML,/<img/);
  assert.doesNotMatch(panel.innerHTML,/Save draft/);
  state={...state,enabled:false,quest:null,cards:[]};
  await mountBeyond();
  assert.match(panel.innerHTML,/Turn on/);
  assert.doesNotMatch(panel.innerHTML,/Save draft/);
  state={...state,unavailable:true};
  await mountBeyond();
  assert.match(panel.textContent,/nothing changed/);
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
    _node(_escape_source() + "\n" + beyondui.BEYOND_JS + script, "-")

@NODE
def test_discovery_choices_and_state_gates():
    script = r"""
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
let WRITE_NONCE='invented';
const posts=[];
let approved=false;
function confirm(){return approved;}
async function apiPost(uri,body){posts.push(body);return null;}
const cards=[
 {id:'free',title:'Fictional exhibit',venue:'Imaginary hall',starts_at:'2027-01-09T14:00:00+01:00',
  checked_at:'2027-01-08T14:00:00+01:00',state:'reviewed',price_kind:'free',price_minor:0,source_url:'https://www.bonn.de/demo'},
 {id:'stale',title:'Fictional concert',venue:'Imaginary hall',starts_at:'2027-01-10T14:00:00+01:00',
  checked_at:'2027-01-06T14:00:00+01:00',state:'stale',price_kind:'fixed',price_minor:700,source_url:'https://www.bonn.de/demo2'},
 {id:'unknown',title:'<b>Fictional</b>',venue:'Imaginary hall',starts_at:'2027-01-06T14:00:00+01:00',
  checked_at:'2027-01-08T14:00:00+01:00',state:'unknown_price',price_kind:'unknown',price_minor:null,source_url:'https://www.bonn.de/demo3'}
];
bwState={enabled:true,writable:true,week:'2027-01-04',revision:4,quest:null,cards};
(async()=>{
 let html=bwActive(bwState,{},false);
 assert.match(html,/Tentative plan/);assert.match(html,/Price unknown/);
 assert.match(html,/Needs a fresh check/);assert.match(html,/&lt;b&gt;Fictional/);
 assert.doesNotMatch(html,/data-bw-choose="stale"|data-bw-choose="unknown"/);
 assert(html.indexOf('Upcoming near you')<html.indexOf('Make my own plan'));
 bwFilter='free';assert.doesNotMatch(bwCards(cards,false),/Fictional concert|Price unknown/);
 bwFilter='weekend';assert.doesNotMatch(bwCards(cards,false),/Price unknown/);
 bwMode='with_friend';bwQuickEvent('free');await new Promise(r=>setImmediate(r));
 assert.equal(posts[0].quest.status,'planned');assert.equal(posts[0].quest.mode,'with_friend');
 assert.equal(posts[0].quest.scheduled_at,cards[0].starts_at);
 bwQuickEvent('stale');bwQuickEvent('unknown');assert.equal(posts.length,1);
 bwState.quest={status:'planned'};bwQuickIdea();assert.equal(posts.length,1);
 approved=true;bwQuickIdea();await new Promise(r=>setImmediate(r));
 assert.equal(posts[1].quest.status,'draft');assert.equal(posts[1].quest.budget_minor,0);
 bwState.quest={status:'done'};bwQuickIdea();assert.equal(posts.length,2);
 assert.doesNotMatch(bwActive(bwState,bwState.quest,true),/data-bw-choose|data-bw-idea/);
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
    _node(_escape_source() + "\n" + beyondui.BEYOND_JS + script, "-")

@NODE
def test_saved_listing_conflict_notice_and_tentative_duration():
    script = r"""
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
let WRITE_NONCE='invented';
const posts=[];
async function apiPost(uri,body){posts.push(body);return null;}
const base={id:'saved',title:'Fictional ceramics',venue:'Imaginary studio',
  starts_at:'2027-01-09T14:00:00+01:00',checked_at:'2027-01-08T14:00:00+01:00',
  state:'reviewed',price_kind:'free',price_minor:0,source_url:'https://www.bonn.de/demo',
  source_caveat:'Registration required',quick_minutes:180};
bwState={enabled:true,writable:true,week:'2027-01-04',revision:4,quest:null,cards:[base]};
(async()=>{
 assert.match(bwCards([base],false),/Tentative plan · 180 min/);
 assert.match(bwCards([base],false),/Registration required/);
 bwQuickEvent(base.id); await new Promise(r=>setImmediate(r));
 assert.equal(posts[0].quest.minutes,180);assert.equal(posts[0].quest.capacity,'stretch');
 const changed={...base,state:'source_changed',source_conflict:'Recheck source'};
 bwState.cards=[changed];
 assert.match(bwCards([changed],false),/Recheck source/);
 assert.doesNotMatch(bwCards([changed],false),/data-bw-choose/);
 bwQuickEvent(changed.id);assert.equal(posts.length,1);
 bwState.cards=[{...base,quick_minutes:null}];
 assert.doesNotMatch(bwCards(bwState.cards,false),/data-bw-choose/);
 bwQuickEvent(base.id);assert.equal(posts.length,1);
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
    _node(_escape_source() + "\n" + beyondui.BEYOND_JS + script, "-")

@NODE
def test_girlfriend_choice_uses_only_generic_optional_shared_mode():
    script = r"""
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
let WRITE_NONCE='invented';
const posts=[];
async function apiPost(uri,body){posts.push(body);return null;}
bwState={enabled:true,writable:true,week:'2027-01-04',revision:4,quest:null,cards:[]};
(async()=>{
 const html=bwDiscovery(bwState,false);
 assert.match(html,/data-bw-mode="optional_shared"[^>]*>\s*With my girlfriend/);
 assert.match(html,/Just me/);assert.match(html,/With a friend/);
 bwMode='optional_shared';bwQuickIdea();await new Promise(r=>setImmediate(r));
 assert.equal(posts[0].quest.mode,'optional_shared');
 assert.deepEqual(Object.keys(posts[0].quest).sort(),
  ['status','title','mode','capacity','minutes','budget_minor','place','scheduled_at','reflection','event_id','next_step'].sort());
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
    _node(_escape_source() + "\n" + beyondui.BEYOND_JS + script, "-")

@NODE
def test_life_default_overview_and_discover_are_independent_views():
    script = r"""
const assert = require('node:assert/strict');
let WRITE_NONCE='invented';
let rendered=0,mounted=0,focused='';
const el={innerHTML:''};
function renderLife(){return '<div class="lf">Existing routines, meals, groceries</div>';}
function render(){rendered++;bwRenderLife(el);}
const document={getElementById:id=>({focus:()=>{focused=id;}})};
mountBeyond=()=>{mounted++;};
bwRenderLife(el);
assert.match(el.innerHTML,/Existing routines, meals, groceries/);
assert.match(el.innerHTML,/id="bw-life-overview"[^>]+aria-pressed="true"/);
assert.doesNotMatch(el.innerHTML,/id="bw-content"/);
assert.equal(mounted,0);
bwShowLife('discover');
assert.match(el.innerHTML,/id="bw-content"/);
assert.match(el.innerHTML,/id="bw-life-discover"[^>]+aria-pressed="true"/);
assert.doesNotMatch(el.innerHTML,/Existing routines/);
assert.equal(mounted,1);assert.equal(rendered,1);assert.equal(focused,'bw-life-discover');
bwState={quest:{title:'Private synthetic plan'}};bwShowLife('overview');
assert.equal(bwState,null);
assert.match(el.innerHTML,/Existing routines, meals, groceries/);
assert.equal(mounted,1);assert.equal(rendered,2);assert.equal(focused,'bw-life-overview');
bwShowLife('invalid');assert.equal(rendered,2);
"""
    _node(_escape_source() + "\n" + beyondui.BEYOND_JS + script, "-")

@NODE
def test_pending_feed_recheck_cannot_save_after_leaving_discover():
    script = r"""
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
let WRITE_NONCE='invented';
let panel={name:'first'},pending,pendingJson,posts=[],toasts=[];
const item={id:'listing',state:'listed',save_card:{title:'Fictional ceramics'}};
const initial={enabled:true,writable:true,week:'2027-01-04',revision:4,quest:null,cards:[],discovery:{items:[item]}};
const document={contains:el=>el===panel,getElementById:id=>id==='bw-content'?panel:{focus(){}}};
function render(){panel=bwLifeView==='discover'?{name:'new'}:null;}
async function fetch(){return new Promise(resolve=>{pending=resolve;});}
async function apiPost(uri,body){posts.push(body);return null;}
function toast(message){toasts.push(message);}
(async()=>{
 bwLifeView='discover';bwState=initial;
 let saved=bwSaveFeed(item.id);await new Promise(r=>setImmediate(r));
 bwShowLife('overview');assert.equal(bwState,null);
 pending({ok:true,json:async()=>initial});await saved;
 assert.equal(bwState,null);assert.equal(posts.length,0);assert.equal(toasts.length,0);
 bwShowLife('discover');bwState=initial;
 saved=bwSaveFeed(item.id);await new Promise(r=>setImmediate(r));
 bwShowLife('overview');bwShowLife('discover');
 const current={...initial,revision:9};bwState=current;
 pending({ok:true,json:async()=>initial});await saved;
 assert.equal(bwState,current);assert.equal(posts.length,0);assert.equal(toasts.length,0);
 saved=bwSaveFeed(item.id);await new Promise(r=>setImmediate(r));
 pending({ok:true,json:()=>new Promise(resolve=>{pendingJson=resolve;})});
 await new Promise(r=>setImmediate(r));
 bwShowLife('overview');pendingJson(initial);await saved;
 assert.equal(bwState,null);assert.equal(posts.length,0);assert.equal(toasts.length,0);
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
    _node(_escape_source() + "\n" + beyondui.BEYOND_JS + script, "-")

@NODE
def test_event_week_boundaries_use_berlin_calendar_dates():
    script = r"""
const assert=require('node:assert/strict');
bwState={week:'2027-03-22'};
assert.equal(bwCurrentWeek({starts_at:'2027-03-21T23:00:00Z'}),true);
assert.equal(bwCurrentWeek({starts_at:'2027-03-28T21:59:59Z'}),true);
assert.equal(bwCurrentWeek({starts_at:'2027-03-28T22:00:00Z'}),false);
assert.equal(bwCurrentWeek({starts_at:'2027-03-21T22:59:59Z'}),false);
"""
    _node(_escape_source() + "\n" + beyondui.BEYOND_JS + script, "-")
