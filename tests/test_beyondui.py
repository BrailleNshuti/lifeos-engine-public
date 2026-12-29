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
WRITE_NONCE = 'invented-ui-check';bwLifeView='discover';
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

@NODE
def test_discover_rerender_preserves_only_in_view_manual_edits():
    # A tiny ordinary DOM fixture models replacement of controls on innerHTML,
    # including browser select defaults and focus. No live Cockpit/network.
    script = r"""
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
let WRITE_NONCE='invented';
let posts=[],toasts=[],status={textContent:''},pending=null,fail=false;
const card={id:'saved',title:'Fictional ceramics',venue:'Imaginary studio',
  starts_at:'2027-01-09T14:00:00+01:00',checked_at:'2027-01-08T14:00:00+01:00',
  state:'reviewed',price_kind:'free',price_minor:0,source_url:'https://www.bonn.de/demo',quick_minutes:60};
let state={enabled:true,writable:true,week:'2027-01-04',revision:4,quest:null,cards:[card]};
let nodes=[],fields=[],details=[],buttons=[],html='',text='',notice=null;
function attr(markup,name){return markup.match(new RegExp(name+'="([^"]*)"'))?.[1]??'';}
function make(tag,attributes={}){
  const n={tagName:tag,id:attributes.id||'',disabled:false,
    hasAttribute:k=>Object.hasOwn(attributes,k),getAttribute:k=>attributes[k]??null,
    focus(){document.activeElement=n;}};
  nodes.push(n);return n;
}
const panel={
  get innerHTML(){return html;},
  set innerHTML(markup){
    html=markup;text='';nodes=[];fields=[];details=[];buttons=[];
    notice=markup.includes('id="bw-plan-conflict"')?{hidden:true}:null;
    document.activeElement=null;
    for(const m of markup.matchAll(/<input[^>]*id="([^"]+)"[^>]*>/g)){
      const n=make('INPUT',{id:m[1]});n.defaultValue=attr(m[0],'value');n.value=n.defaultValue;fields.push(n);
    }
    for(const m of markup.matchAll(/<select[^>]*id="([^"]+)"[^>]*>(.*?)<\/select>/gs)){
      const n=make('SELECT',{id:m[1]});
      n.options=Array.from(m[2].matchAll(/<option value="([^"]*)"([^>]*)>/g),o=>({
        value:o[1],defaultSelected:o[2].includes('selected'),disabled:o[2].includes('disabled')}));
      n.selectedIndex=n.options.findIndex(o=>o.defaultSelected);if(n.selectedIndex===-1)n.selectedIndex=0;
      Object.defineProperty(n,'value',{get(){return n.options[n.selectedIndex]?.value??'';},
        set(v){n.selectedIndex=n.options.findIndex(o=>o.value===v);}});
      fields.push(n);
    }
    for(const m of markup.matchAll(/<details[^>]*data-bw-detail="([^"]+)"[^>]*>/g)){
      const n=make('DETAILS',{'data-bw-detail':m[1]});n.open=false;details.push(n);
      make('SUMMARY').parentElement=n;
    }
    for(const m of markup.matchAll(/<button[^>]*>/g)){
      const attrs={};
      for(const a of m[0].matchAll(/(data-bw-[\w-]+)(?:="([^"]*)")?/g))attrs[a[1]]=a[2]??'';
      if(Object.keys(attrs).length)buttons.push(make('BUTTON',attrs));
    }
  },
  get textContent(){return text;},
  set textContent(value){this.innerHTML='';text=value;},
  contains:n=>nodes.includes(n),
  querySelector:s=>s==='[data-bw-rendered]'&&html.includes('data-bw-rendered')?{}:null,
  querySelectorAll(s){
    if(s===bwDraftSelector)return fields;
    if(s==='details[data-bw-detail][open]')return details.filter(n=>n.open);
    if(s==='details[data-bw-detail]')return details;
    if(s==='button,input,select,summary')return nodes.filter(n=>n.tagName!=='DETAILS');
    const key=s.match(/^\[(data-bw-[\w-]+)\]$/)?.[1];
    return key?buttons.filter(n=>n.hasAttribute(key)):[];
  }
};
let current=panel;
const document={activeElement:null,contains:n=>n===current,
  getElementById:id=>id==='bw-content'?current:id==='bw-guide-status'?status:id==='bw-plan-conflict'?notice:
    fields.find(n=>n.id===id)||{focus(){document.activeElement=null;}}};
function render(){current=bwLifeView==='discover'?panel:null;}
function toast(msg){toasts.push(msg);}
async function apiPost(uri,body){posts.push(body);return true;}
async function fetch(uri,opts){
  assert.equal(uri,'/api/beyond');assert.equal(opts.cache,'no-store');
  if(fail)return {ok:false};
  if(pending===true)return new Promise(resolve=>{pending=resolve;});
  return {ok:true,json:async()=>state};
}
const field=id=>fields.find(n=>n.id==='bw-'+id);
const detail=id=>details.find(n=>n.getAttribute('data-bw-detail')===id);
const button=(kind,value='')=>buttons.find(n=>n.getAttribute('data-bw-'+kind)===value);
const click=(kind,value)=>{const b=button(kind,value);b.focus();b.onclick();};
(async()=>{
  bwLifeView='discover';
  assert.doesNotMatch(beyondPanel(),/id="bw-content"[^>]*aria-live/);
  assert.match(beyondPanel(),/id="bw-guide-status" role="status"/);
  await mountBeyond();
  field('budget').value='12.50';field('minutes').value='35';field('when').value='2027-01-07T10:00:00+01:00';
  field('ctitle').value='Unsaved fictional listing';field('event').value='saved';detail('plan').open=true;detail('add-listing').open=true;
  click('filter','free');assert.equal(document.activeElement,button('filter','free'));
  click('mode','with_friend');assert.equal(document.activeElement,button('mode','with_friend'));
  click('surprise');assert.equal(document.activeElement,button('surprise'));
  assert.equal(field('budget').value,'12.50');assert.equal(field('minutes').value,'35');
  assert.equal(field('when').value,'2027-01-07T10:00:00+01:00');assert.equal(field('ctitle').value,'Unsaved fictional listing');
  assert.equal(field('event').value,'saved');assert(detail('plan').open);assert(detail('add-listing').open);
  assert.equal(posts.length,0);

  fail=true;const original=field('budget');await mountBeyond();assert.equal(field('budget'),original);
  assert.match(status.textContent,/unsaved edits/);assert.equal(posts.length,0);fail=false;
  pending=true;const refresh=mountBeyond();await new Promise(r=>setImmediate(r));
  field('minutes').value='51';field('minutes').focus();state={...state,revision:5,cards:[]};
  const resolve=pending;pending=null;resolve({ok:true,json:async()=>state});await refresh;
  assert.equal(field('minutes').value,'51');assert.equal(document.activeElement,field('minutes'));
  assert.equal(field('budget').value,'12.50');assert.equal(field('event').selectedIndex,-1);
  assert.match(status.textContent,/no longer available/);
  click('filter','all');assert.equal(field('event').selectedIndex,-1);
  bwSave('draft');assert.equal(posts.length,0);assert.match(toasts.at(-1),/Choose another listing/);
  field('event').value='';field('event').onchange();assert.doesNotMatch(status.textContent,/no longer available/);bwSave('draft');await new Promise(r=>setImmediate(r));
  assert.equal(posts.length,1);assert.equal(posts[0].quest.minutes,51);
  assert.equal(field('budget').value,'0');assert(!detail('plan').open);assert.equal(field('ctitle').value,'');

  field('budget').value='17';pending=true;const late=mountBeyond();await new Promise(r=>setImmediate(r));
  bwShowLife('overview');bwShowLife('discover');await new Promise(r=>setImmediate(r));
  const resolveLate=pending;pending=null;resolveLate({ok:true,json:async()=>state});await late;
  assert.equal(bwState,null); // stale refresh did not mount or restore
  await mountBeyond();assert.equal(field('budget').value,'0');
  field('budget').value='17';state={...state,enabled:false};await mountBeyond();
  assert.equal(field('budget'),undefined);state={...state,enabled:true};await mountBeyond();assert.equal(field('budget').value,'0');
  field('budget').value='23';state={...state,quest:{status:'done'}};await mountBeyond();
  assert.equal(field('budget'),undefined);state={...state,quest:null};await mountBeyond();assert.equal(field('budget').value,'0');
  field('budget').value='30';state={...state,unavailable:true};await mountBeyond();
  assert.equal(field('budget'),undefined);assert.equal(bwState,null);
  state={...state,unavailable:false};await mountBeyond();assert.equal(field('budget').value,'0');
  // Same-week feed-only update preserves edits with no conflict; plan update requires review.
  field('budget').value='29';field('minutes').value='47';
  state={...state,revision:6,discovery:{status:'empty',items:[]}};await mountBeyond();
  assert.equal(field('budget').value,'29');assert.equal(notice.hidden,true);
  state={...state,revision:7,quest:{status:'draft',title:'Coffee or tea',minutes:22,budget_minor:700}};
  await mountBeyond();
  assert.equal(field('title').value,'Coffee or tea');assert.equal(field('budget').value,'29');
  assert.equal(field('minutes').value,'47');assert.equal(notice.hidden,false);assert(detail('plan').open);
  assert.match(status.textContent,/saved plan changed/);
  bwSave('draft');bwFinish('skipped');assert.equal(posts.length,1);
  click('filter','free');assert.equal(notice.hidden,false);assert.equal(field('budget').value,'29');
  click('review');assert.equal(notice.hidden,true);
  bwSave('draft');await new Promise(r=>setImmediate(r));assert.equal(posts.length,2);
  assert.equal(posts.at(-1).revision,7);assert.equal(posts.at(-1).quest.budget_minor,2900);
  assert.equal(field('budget').value,'7');assert.equal(notice.hidden,true);
  // Overlapping refreshes: later response wins; older response cannot resurrect a draft.
  field('budget').value='31';pending=true;const older=mountBeyond();await new Promise(r=>setImmediate(r));
  const resolveOlder=pending;pending=null;
  state={...state,revision:8,quest:{status:'draft',title:'Walk',minutes:15,budget_minor:300}};
  await mountBeyond();assert.equal(notice.hidden,false);assert.equal(field('budget').value,'31');
  resolveOlder({ok:true,json:async()=>({...state,revision:7})});await older;
  assert.equal(bwState.revision,8);assert.equal(field('budget').value,'31');assert.equal(notice.hidden,false);
  // Rollover and read-only state discard in-view draft, as intended.
  state={...state,week:'2027-01-11',quest:null,revision:9};await mountBeyond();
  assert.equal(field('budget').value,'0');assert.equal(notice.hidden,true);
  field('budget').value='52';state={...state,writable:false};await mountBeyond();
  assert.equal(field('budget'),undefined);assert.equal(bwState,null);
  state={...state,writable:true};await mountBeyond();
  assert.equal(field('budget').value,'0');assert.equal(notice.hidden,true);
  assert.equal(posts.length,2);
})().catch(err=>{console.error(err);process.exitCode=1;});
"""
    _node(_escape_source() + "\n" + beyondui.BEYOND_JS + script, "-")
