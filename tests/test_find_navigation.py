"""Exercise the emitted Find and route handlers with a deterministic DOM double, not a browser."""
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def emitted(tmp_path):
    html = cockpit.render_cockpit_html(tmp_path)
    finder = html[html.index("const FIND_KINDS"):html.index("const TAB_ALIAS")]
    routes = html[html.index("function studioRoute("):html.index("const studioMemory")]
    nav = html[html.index("function showTab("):html.index("function toggleTheme(")]
    keys_start = html.index("document.addEventListener('keydown', event =>")
    keys = html[keys_start:html.index("(function(){ const w = DATA.week", keys_start)]
    source = html[html.index("function firstAvailableCurriculumSource("):html.index("function renderStudy(")]
    return html, finder + routes + nav + keys + source


BOOT = r"""
const nodes=new Map(), listeners={}, windowListeners={}, focusLog=[], toasts=[];
class Element{
  constructor(id,tagName='DIV'){this.id=id;this.tagName=tagName;this.attrs={};this.handlers={};this.isConnected=true;
    this.value='';this.classes=new Set();this.classList={toggle:(k,on)=>on?this.classes.add(k):this.classes.delete(k),
      remove:k=>this.classes.delete(k),contains:k=>this.classes.has(k)};}
  setAttribute(k,v){this.attrs[k]=String(v)} removeAttribute(k){delete this.attrs[k]}
  addEventListener(k,f){this.handlers[k]=f}
  focus(){if(this.isConnected){document.activeElement=this;focusLog.push(this.id);listeners.focusin?.({target:this})}}
  contains(el){return this.id==='find'&&el?.id.startsWith('find')}
  scrollIntoView(){} querySelector(s){return s==='.find-x'?nodes.get('find-close'):null}
  remove(){for(const [id,n] of [...nodes])if(id.startsWith('find')){n.isConnected=false;nodes.delete(id)}
    if(document.activeElement?.id.startsWith('find'))document.activeElement=document.body;}
  set innerHTML(v){this.html=v;if(this.id==='find-list'){
    for(const id of [...nodes.keys()])if(id.startsWith('find-opt-'))nodes.delete(id);
    for(const m of v.matchAll(/id="(find-opt-\d+)"/g))add(m[1],'BUTTON');}}
  get innerHTML(){return this.html||''}
}
function add(id,tagName){const el=new Element(id,tagName);nodes.set(id,el);return el;}
const body=add('body','BODY'), opener=add('phone-find','BUTTON');
body.appendChild=box=>{nodes.set(box.id,box);add('find-q','INPUT');add('find-close','BUTTON');
  add('find-kind','SELECT').value='all';add('find-list');add('find-status');};
const document={body,activeElement:body,createElement:()=>new Element(''),getElementById:id=>nodes.get(id)||null,
  querySelector:s=>s==='#view h1'?nodes.get('heading'):null,
  querySelectorAll:s=>s==='#find-list .find-row'?[...nodes.values()].filter(n=>n.id.startsWith('find-opt-')):[],
  addEventListener:(k,f)=>listeners[k]=f,removeEventListener:(k,f)=>{if(listeners[k]===f)delete listeners[k];}};
const location={hash:'#today'},window={addEventListener:(k,f)=>windowListeners[k]=f,scrollTo(){}};
const esc=s=>String(s),toast=m=>toasts.push(m),state={tab:'today',lane:'work',status:'done'},DATA={tasks:[
  {id:'T-a',goal:'Synthetic task alpha',status:'open'},{id:'T-b',goal:'Synthetic task beta',status:'open'}],
  study_engine:{sources:[{title:'Synthetic source alpha',path:'notes/a & b.md'},{title:'Synthetic source beta',path:'notes/other.md'}],curricula:[]}};
let renders=0,todayDayRequest=0;
function bwResetLife(){}
function render(){renders++;for(const id of ['heading','studio-exit','task-T-a','task-T-b']){
  const old=nodes.get(id);if(old)old.isConnected=false;nodes.delete(id);}
  add('heading','H1');if(state.focusMode)add('studio-exit','BUTTON');
  if(state.tab==='projects'){add('task-T-a','ARTICLE');add('task-T-b','ARTICLE');}}
function event(key,extra={}){return {key,defaultPrevented:false,stopped:false,preventDefault(){this.defaultPrevented=true;},
 stopPropagation(){this.stopped=true;},...extra};}
function key(target,key,extra={}){const e=event(key,extra);target.handlers.keydown?.(e);
  if(target.id!=='find'&&!e.stopped&&nodes.has('find'))nodes.get('find').handlers.keydown?.(e);
  if(!e.stopped)listeners.keydown?.(e);return e;}
function hash(value){location.hash=value;windowListeners.hashchange();}
function openTyped(query, kind='all'){
  findOpen(opener);const input=nodes.get('find-q');input.value=query;nodes.get('find-kind').value=kind;
  input.handlers.input(event('input'));return input;}
render();applyStudioRoute(location.hash);
"""


def node(js):
    p = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=10)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def test_keyboard_trap_escape_and_focus_mode_are_independent(tmp_path):
    _, script = emitted(tmp_path)
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + """
render();applyStudioRoute(location.hash);opener.focus();toggleFocus(opener);
const exit=nodes.get('studio-exit');key(exit,'k',{ctrlKey:true});
const box=nodes.get('find'), input=nodes.get('find-q'), initial=document.activeElement.id;
const first=key(input,'Tab');const close=document.activeElement.id;key(document.activeElement,'Tab');const kind=document.activeElement.id;
key(document.activeElement,'Tab');const wrap=document.activeElement.id;key(input,'Tab',{shiftKey:true});const reverse=document.activeElement.id;
const escaped=key(document.activeElement,'Escape');const after=[document.activeElement.id,state.focusMode,nodes.has('find')];
listeners.keydown(event('Escape'));console.log(JSON.stringify({initial,close,kind,wrap,reverse,first:first.defaultPrevented,
  role:box.attrs.role,modal:box.attrs['aria-modal'],escaped:escaped.stopped,after,focus:document.activeElement.id,mode:state.focusMode}));
""")
    assert got == {"initial": "find-q", "close": "find-close", "kind": "find-kind", "wrap": "find-q", "reverse": "find-kind",
                   "first": True, "role": "dialog", "modal": "true", "escaped": True,
                   "after": ["studio-exit", True, False], "focus": "phone-find", "mode": False}


def test_touch_find_restores_the_explicit_opener_even_if_browser_did_not_focus_it(tmp_path):
    html, script = emitted(tmp_path)
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + """
render();applyStudioRoute(location.hash);document.activeElement=body;findOpen(opener);
const box=nodes.get('find');box.handlers.click({target:box});const touch=document.activeElement.id;
findOpen(opener);opener.isConnected=false;key(nodes.get('find-q'),'Escape');
console.log(JSON.stringify({touch,fallback:document.activeElement.id,dialog:nodes.has('find')}));
""")
    assert html.count('onclick="findOpen(this)">Find') == 2
    assert got == {"touch": "phone-find", "fallback": "heading", "dialog": False}


def test_exact_deep_links_back_and_find_keyboard_selection(tmp_path):
    _, script = emitted(tmp_path)
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + """
render();applyStudioRoute(location.hash);
const input=openTyped('synthetic source','source');key(input,'ArrowDown');const selected=input.attrs['aria-activedescendant'];
const before=renders;key(input,'Enter');const target=[state.tab,state.selectedSource,state.soloSource,location.hash,document.activeElement.id];
windowListeners.hashchange();const duplicate=renders-before;
setTab('life');findOpen(opener);hash('#study?source=notes%2Fa+%26+b.md');const back=[state.tab,state.selectedSource,state.soloSource,
 document.activeElement.id,nodes.has('find')];
console.log(JSON.stringify({selected,target,duplicate,back}));
""")
    assert got == {"selected": "find-opt-1", "target": ["study", 1, "notes/other.md", "#study?source=notes%2Fother.md", "heading"],
                   "duplicate": 1, "back": ["study", 0, "notes/a & b.md", "heading", False]}


def test_missing_deep_link_is_not_silently_reported_as_the_previous_item(tmp_path):
    _, script = emitted(tmp_path)
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + """
render();applyStudioRoute(location.hash);hash('#projects?task=T-a');const task=[state.highlightTask,document.activeElement.id];
hash('#projects?task=T-missing');const missingTask=[state.highlightTask,document.activeElement.id,toasts.at(-1)];
hash('#study?source=notes%2Fother.md');hash('#study?source=notes%2Fmissing.md');
console.log(JSON.stringify({task,missingTask,missingSource:toasts.at(-1),focus:document.activeElement.id,
  selection:[state.selectedSource,state.soloSource,state.studyReading]}));
""")
    assert got["task"] == ["T-a", "task-T-a"]
    assert got["missingTask"][:2] == ["", "heading"] and "not available" in got["missingTask"][2]
    assert "not available" in got["missingSource"] and got["focus"] == "heading"
    assert got["selection"] == [-1, "", False]


def test_delayed_existing_weekly_save_cannot_pull_focus_behind_open_finder(tmp_path):
    html, script = emitted(tmp_path)
    start = html.index("async function postWeekly(")
    post = html[start:html.index("function weeklySubmit(", start)]
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + post + """
render();applyStudioRoute(location.hash);setTab('reflection');const week=add('review-week','BUTTON'), control=add('save','BUTTON');
const apiPost=async()=>({ok:true});let resolve;const refreshState=()=>new Promise(r=>resolve=r);
(async()=>{const saving=postWeekly({action:'add'},control);await Promise.resolve();
  findOpen(opener);resolve(true);await saving;const contained=document.activeElement.id;
  key(nodes.get('find-q'),'Escape');week.focus();console.log(JSON.stringify({contained,after:document.activeElement.id,dialog:nodes.has('find')}));})();
""")
    assert got == {"contained": "find-q", "after": "review-week", "dialog": False}


def test_opener_still_connected_but_unfocusable_returns_to_page_heading(tmp_path):
    _, script = emitted(tmp_path)
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + """
render();applyStudioRoute(location.hash);findOpen(opener);opener.focus=()=>{};
key(nodes.get('find-q'),'Escape');console.log(JSON.stringify({focus:document.activeElement.id,modal:nodes.has('find')}));
""")
    assert got == {"focus": "heading", "modal": False}


def test_filtered_empty_results_and_ime_enter_keep_modal_and_selection_correct(tmp_path):
    _, script = emitted(tmp_path)
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + """
render();applyStudioRoute(location.hash);const input=openTyped('not a matching phrase','task');
key(input,'Enter');const empty=[nodes.has('find'),input.attrs['aria-activedescendant']??null,nodes.get('find-status').textContent];
input.value='synthetic task';input.handlers.input(event('input'));key(input,'ArrowUp');key(input,'ArrowDown');key(input,'ArrowDown');
const second=[input.attrs['aria-activedescendant'],nodes.get('find-opt-0').attrs['aria-selected'],nodes.get('find-opt-1').attrs['aria-selected']];
key(input,'Enter',{isComposing:true});const composed=nodes.has('find');findGo(1);
console.log(JSON.stringify({empty,second,composed,chosen:[state.tab,state.highlightTask,document.activeElement.id,nodes.has('find')]}));
""")
    assert got["empty"][:2] == [True, None] and "Nothing matches" in got["empty"][2]
    assert got["second"] == ["find-opt-1", "false", "true"] and got["composed"] is True
    assert got["chosen"] == ["projects", "T-b", "task-T-b", False]


def test_focus_mode_exit_has_heading_fallback_when_touch_opener_is_unfocusable(tmp_path):
    _, script = emitted(tmp_path)
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + """
render();applyStudioRoute(location.hash);toggleFocus(opener);opener.focus=()=>{};
listeners.keydown(event('Escape'));console.log(JSON.stringify({focus:document.activeElement.id,mode:state.focusMode}));
""")
    assert got == {"focus": "heading", "mode": False}


def test_selecting_already_open_deep_link_does_not_drop_keyboard_focus(tmp_path):
    _, script = emitted(tmp_path)
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + """
render();applyStudioRoute(location.hash);hash('#study?source=notes%2Fother.md');
const input=openTyped('synthetic source beta','source');key(input,'Enter');
console.log(JSON.stringify({focus:document.activeElement.id,dialog:nodes.has('find'),source:state.soloSource}));
""")
    assert got == {"focus": "phone-find", "dialog": False, "source": "notes/other.md"}


def test_finder_reapplies_same_url_when_real_source_picker_moves_to_another_source(tmp_path):
    html, script = emitted(tmp_path)
    picker = html[html.index("function chooseStudySource("):html.index("function studySourcePanel(")]
    select = html[html.index("function selectRecallSource("):html.index("function studyReaderKey(")]
    study = html[html.index("function renderStudy("):html.index("function quickExamReport(")]
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + picker + select + study + """
DATA.study_engine.sources.forEach(s=>s.sha256='a'.repeat(64));
DATA.study_engine.curricula=[{title:'Synthetic path',steps:DATA.study_engine.sources.map(s=>({source_path:s.path,title:s.title,status:'open'}))}];
const studySourcePanel=source=>`<h2>${source?.path}</h2>`;
render();applyStudioRoute(location.hash);hash('#study?source=notes%2Fother.md');
const handler=renderStudy().match(/onsubmit="([^"]+)"/)[1];new Function('event',handler).call({elements:{source:{value:'0'}}},{preventDefault(){}});
const before=[state.selectedSource,state.soloSource,renderStudy().includes('<h2>notes/a & b.md</h2>')];
const input=openTyped('synthetic source beta','source'), count=renders;key(input,'Enter');windowListeners.hashchange();
const after=[state.selectedSource,state.soloSource,renderStudy().includes('<h2>notes/other.md</h2>'),renders-count,location.hash];
const again=openTyped('synthetic source beta','source'),last=renders;key(again,'Enter');
console.log(JSON.stringify({before,after,already:[renders-last,document.activeElement.id]}));
""")
    assert got == {"before": [0, "", True], "after": [1, "", True, 1, "#study?source=notes%2Fother.md"],
                   "already": [0, "phone-find"]}


def test_finder_reapplies_same_task_url_when_real_task_filter_hides_the_target(tmp_path):
    html, script = emitted(tmp_path)
    tasks = html[html.index("function renderTasks("):html.index("function firstAvailableCurriculumSource(")]
    got = node(BOOT.replace("render();applyStudioRoute(location.hash);", "") + script + tasks + """
DATA.tasks[0].lane='study';DATA.tasks[1].lane='work';const projectRead=()=>({stage:'draft'}),projectStages=['draft'],projectFocusForm=()=>'';
const originalRender=render;render=()=>{originalRender();if(state.tab==='projects'){
  const markup=renderTasks();for(const id of ['task-T-a','task-T-b'])if(!markup.includes('id="'+id+'"')){
    nodes.get(id).isConnected=false;nodes.delete(id);}}};
render();applyStudioRoute(location.hash);hash('#projects?task=T-a');
const handler=renderTasks().match(/onchange="([^"]+)" data-filter="lane"/)[1];new Function(handler).call({dataset:{filter:'lane'},value:'work'});
const hidden=!nodes.has('task-T-a');const input=openTyped('synthetic task alpha','task'),count=renders;key(input,'Enter');windowListeners.hashchange();
const after=[state.lane,state.status,nodes.has('task-T-a'),document.activeElement.id,renders-count];
const again=openTyped('synthetic task alpha','task'),last=renders;key(again,'Enter');
console.log(JSON.stringify({hidden,after,already:[renders-last,document.activeElement.id]}));
""")
    assert got == {"hidden": True, "after": ["all", "all", True, "task-T-a", 1], "already": [0, "phone-find"]}
