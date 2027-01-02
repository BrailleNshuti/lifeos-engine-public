"""Six-item navigation for the cockpit, kept out of cockpit_page.py (size budget).

Today, Plan, Learn, Life, Direction, Review. The older tabs stay reachable as modes inside their group (a strip under the page top),
so nothing is lost but the rail stops showing how the engine is built. On a phone the rail becomes a bottom bar.
The module also gives every field an accessible name and keeps unsent text when you switch tabs."""

NAV_HTML = """    <nav class="workspace-nav" aria-label="Workspace">
    <button class="nav on gnav" data-tab="today" data-group="today"><svg class="nav-ic" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4"/></svg><span>Today</span></button>
    <button class="nav gnav" data-tab="projects" data-group="plan"><svg class="nav-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6h11M9 12h11M9 18h11"/><path d="m3.5 6 1.5 1.5L7 5M3.5 12l1.5 1.5L7 11M3.5 18l1.5 1.5L7 17"/></svg><span>Plan</span></button>
    <button class="nav gnav" data-tab="learning" data-group="learn"><svg class="nav-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5.5C7 4.5 9.5 5 12 7c2.5-2 5-2.5 8-1.5v13c-3-1-5.5-.5-8 1.5-2.5-2-5-2.5-8-1.5z"/><path d="M12 7v13"/></svg><span>Learn</span></button>
    <button class="nav gnav" data-tab="life" data-group="life"><svg class="nav-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.4A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg><span>Life</span></button>
    <button class="nav gnav" data-tab="build" data-group="direction"><svg class="nav-ic" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/></svg><span>Direction</span></button>
    <button class="nav gnav" data-tab="reflection" data-group="review"><svg class="nav-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20h16M7 17v-5M12 17V6M17 17v-8"/></svg><span>Review</span></button>
    </nav>"""

NAV_CSS = """
#find{position:fixed;inset:0;z-index:300;background:rgba(10,12,18,.45);display:flex;align-items:flex-start;justify-content:center;padding:12vh 12px 0}
.find-card{width:min(560px,100%);background:var(--paper);color:var(--text);border:1px solid var(--line-strong);border-radius:16px;padding:12px;box-shadow:0 18px 50px rgba(0,0,0,.3)}
.find-card .input{width:100%;margin-bottom:8px}.find-row{display:flex;justify-content:space-between;gap:12px;width:100%;min-height:44px;align-items:center;text-align:left;background:none;border:0;border-radius:10px;padding:8px 10px;color:inherit;font:inherit;cursor:pointer}
.find-row.on,.find-row:hover{background:var(--blue);color:#fff}body.night .find-row.on,body.night .find-row:hover{color:#0A0C12}.find-row small{opacity:.8;white-space:nowrap}.find-top{display:flex;gap:8px;align-items:center;margin-bottom:8px}.find-top .input{margin:0}.find-x{flex:none;min-height:44px;min-width:44px;border:1px solid var(--line-strong);background:transparent;color:var(--text);border-radius:var(--r-s);cursor:pointer;font:600 .72rem var(--font-mono)}
#find-list{max-height:min(52dvh,460px);overflow-y:auto;overscroll-behavior:contain}
.find-tools{display:flex;align-items:center;gap:8px;margin-bottom:6px;color:var(--muted);font-size:.875rem}
.find-tools .input{width:auto;max-width:100%;margin:0;min-height:44px}
.find-heading{padding:9px 10px 3px;color:var(--muted);font:600 .72rem var(--font-mono)}
.find-row span{min-width:0;overflow-wrap:anywhere}.find-row small{max-width:36%;overflow:hidden;text-overflow:ellipsis}
#find-status:empty{display:none}
@media(max-width:759px){#find{padding:calc(10px + env(safe-area-inset-top,0px)) 10px 0}.find-top .input,.find-tools .input{font-size:16px}}
.skip{position:absolute;left:-999px;top:8px;z-index:200;background:var(--paper);color:var(--text);padding:10px 14px;border-radius:10px;border:1px solid var(--line-strong)}.skip:focus{left:8px}
.subnav{display:flex;gap:4px;flex-wrap:wrap;margin:0 0 20px;border-bottom:1px solid var(--line)}.subnav .chip{min-height:44px;border-radius:6px 6px 0 0;border-bottom:2px solid transparent}.subnav .chip.on{background:var(--accent-soft);color:var(--ink);border-color:transparent;border-bottom-color:var(--blue)}.subnav .chip .mono{margin-left:6px;opacity:.75}.subnav .chip.on .mono{color:inherit;opacity:.88}
#live-badge{min-height:40px}#live-badge.hot{background:var(--blue)!important;color:#fff!important}
body.night .subnav .chip.on{color:var(--ink)!important}body.night .dot.done,body.night #live-badge.hot{color:#0A0C12!important}
@media(max-width:759px){.subnav{overflow-x:auto;flex-wrap:nowrap;padding:3px 3px 8px}.subnav .chip{flex:none}}
.studio-bar{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin:0 0 16px}.studio-bar .btn{min-height:44px}
.studio-bar-actions{display:flex;flex-wrap:wrap;gap:8px}.studio-bar-actions .capture-inline-trigger{margin:0}
.studio-handrail{display:flex;align-items:center;justify-content:space-between;gap:8px 12px;flex-wrap:wrap;margin:0 0 12px;padding:8px 12px;border:1px solid var(--line);border-radius:var(--r-s);background:var(--paper);color:var(--ink)}
.studio-handrail[hidden]{display:none}.studio-handrail span{flex:1;min-width:0;font-size:var(--fs-2);overflow-wrap:anywhere}.studio-handrail small{display:block;color:var(--muted)}
.studio-handrail .btn{flex:none;min-height:44px}.studio-handrail .btn:focus-visible{outline:2px solid var(--blue);outline-offset:3px}
@media(max-width:390px){.studio-handrail{display:grid}.studio-handrail .btn{max-width:100%;justify-content:center;text-align:center;white-space:normal}}
.studio-sync{position:fixed;right:14px;top:14px;z-index:102;background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:8px 12px;color:var(--text);font-size:.82rem}
.studio-sync:empty{display:none}.studio-proof{display:grid;gap:6px;padding:10px 0}.studio-proof p{margin:0}
.focus-mode #view>.subnav,.focus-mode .phone-tools,.focus-mode .focus-card .radar-box,.focus-mode .compass .col-side,.focus-mode .compass .col-main>div:not(.t-o0){display:none!important}
.focus-mode .compass .today-cols{display:block}.focus-mode .work-surface{width:100%;margin-inline:auto}
@media(max-width:759px){.studio-sync{top:auto;bottom:72px;max-width:85vw}}
.page-heading{display:flex;align-items:end;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:0 0 12px}
.page-heading h1{font-size:clamp(1.85rem,3vw,2.7rem);letter-spacing:-.04em}
.page-heading p{margin:0 0 4px}.compass>.page-heading{margin-bottom:0}
.today-primary{display:grid;gap:10px}
.today-primary p,.today-primary .next-card{margin:0}
.today-grid .recommendation{grid-template-columns:1fr}
.study-first .session-clock{font-size:clamp(2.7rem,6vw,4.2rem);line-height:1.1;margin:8px 0}
.study-first .focus-card label{display:block;color:var(--muted);font-size:.875rem;margin-top:12px}
@media(min-width:760px){.study-first{grid-template-columns:minmax(0,2fr) minmax(0,1fr)}.study-first .evidence-margin{grid-column:2}.study-first .work-surface{grid-row:span 2}}
@media(min-width:1120px){.study-first{grid-template-columns:minmax(0,2fr) minmax(0,1fr) minmax(0,1fr)}.study-first .evidence-margin{grid-column:auto}.study-first .work-surface{grid-row:auto}}
.focus-mode .study-first{display:block}
.phone-tools{display:none}
.nav-ic{width:16px;height:16px;flex:none;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}.gnav{justify-content:flex-start!important;gap:10px}
.hl{outline:3px solid var(--blue);outline-offset:3px;transition:outline-color .3s}
html,body{max-width:100%;overflow-x:hidden}
.compass>*,.today-grid>*,.grid>*,.atelier>*,.card,.hero{min-width:0;max-width:100%}
.dots{flex-wrap:wrap}
@media (max-width:759px){
.rail{position:fixed!important;left:0;right:0;bottom:0;top:auto;height:auto!important;width:100vw;padding:4px 4px calc(4px + env(safe-area-inset-bottom))!important;display:flex;z-index:90;overflow:visible!important;box-shadow:0 -6px 24px rgba(0,0,0,.18)}
.rail .brand,.rail .grp{display:none}.rail-in{display:flex;width:100%;padding:0!important}
body::before{content:'';position:fixed;top:0;left:0;right:0;height:calc(env(safe-area-inset-top,0px) + 54px);background:color-mix(in srgb,var(--desk) 88%,transparent);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);border-bottom:1px solid var(--line);z-index:95;pointer-events:none}
.toast{bottom:calc(84px + env(safe-area-inset-bottom,0px));left:12px;right:12px;max-width:none}
.rail .gnav{flex:1;flex-direction:column;gap:3px;min-width:0;justify-content:center!important;text-align:center;border-bottom:3px solid transparent;border-radius:10px;font-size:.7rem;padding:6px 2px;min-height:50px}
.rail .gnav.on{border-bottom-color:var(--blue)}
.main{width:100%!important;max-width:100%!important;padding-bottom:96px!important;padding-top:56px!important}
.shell{width:100%!important;max-width:100%!important}.rail{width:100%!important}
.phone-tools{display:flex;gap:8px;position:fixed;top:calc(env(safe-area-inset-top,0px) + 6px);left:10px;z-index:96}.phone-tools .rail-tool{min-height:40px;background:var(--paper);color:var(--text);border:1px solid var(--line-strong);border-radius:99px;padding:6px 12px;font:600 .72rem var(--font-mono)}
#live-badge{top:calc(env(safe-area-inset-top,0px) + 6px)!important;right:10px!important;left:auto!important;bottom:auto!important;padding:6px 12px!important}
.rail .nav-ic{width:20px;height:20px}
.dots{gap:6px}.dot{width:40px!important;height:40px!important;min-width:40px!important;min-height:40px!important}}
@media (min-width:760px) and (max-width:919px){.shell{grid-template-columns:200px minmax(0,1fr)!important}.rail{position:sticky;top:0;height:100dvh}}
/* One perimeter for the study workspace; content keeps its own layout. */
.workspace-nav{display:grid;gap:4px;min-width:0}
.rail .brand{margin-bottom:20px;padding-bottom:14px;border-bottom:1px solid color-mix(in srgb,var(--rail-text) 18%,transparent)}
.rail .brand>b{display:block;font-size:1.28rem;letter-spacing:-.03em}
.rail .brand>#week-badge{display:block;margin-top:3px;opacity:.72}
.rail .rail-tools{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));margin-top:16px;padding-top:12px;gap:4px;border-top:1px solid color-mix(in srgb,var(--rail-text) 18%,transparent)}
.rail .rail-tool{margin:0;min-height:44px;text-align:start;background:transparent;border-color:transparent;padding:4px 8px;color:var(--rail-text);opacity:.84}
.rail .rail-tool:hover,.rail .rail-tool:focus-visible{opacity:1;background:color-mix(in srgb,var(--rail-text) 13%,transparent)}
.rail .gnav{min-height:44px;border:0;border-radius:var(--r-s);font-weight:550;padding:8px 11px;background:transparent}
.rail .gnav.on{font-weight:700;background:color-mix(in srgb,var(--rail-text) 15%,transparent);box-shadow:inset 2px 0 var(--accent)}
.rail .gnav:hover{background:color-mix(in srgb,var(--rail-text) 11%,transparent)}
.rail :is(.gnav,.rail-tool):focus-visible{outline:2px solid var(--rail-text);outline-offset:-3px}
.subnav{scrollbar-width:thin;scroll-padding-inline:6px;overscroll-behavior-inline:contain}
.subnav .chip{flex:none;white-space:nowrap;min-height:44px}
.subnav .chip:focus-visible{outline:2px solid var(--accent);outline-offset:-3px}
.workspace-context{display:flex;align-items:center;gap:8px;color:var(--muted);font:600 var(--fs-1)/1.2 var(--font-sans);flex:none;padding-inline-end:var(--sp-3);border-inline-end:1px solid var(--line);margin-block:8px}
.studio-controls{margin-block:0 var(--sp-4)}
.studio-controls .studio-bar{margin:0;gap:8px 14px;padding:8px 12px;border:1px solid var(--line);border-radius:var(--r-s);background:var(--surface)}
.studio-controls .studio-bar span{min-width:0}
.studio-controls .studio-bar small{display:block;color:var(--muted);font-weight:400}
.studio-controls .studio-bar-actions{justify-content:flex-end}
.studio-controls #studio-exit{min-width:44px;color:var(--ink);border-color:var(--line-strong);background:var(--paper)}
.studio-controls .studio-handrail:not([hidden]){margin:-1px 0 0;border-radius:0 0 var(--r-s) var(--r-s);border-inline-start:3px solid var(--accent)}
.studio-controls:has(.studio-handrail:not([hidden])) .studio-bar{border-end-start-radius:0;border-end-end-radius:0}
@media(min-width:760px){.main{padding-top:clamp(24px,4vw,60px)}}
@media(max-width:759px){
  .workspace-nav{width:100%;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:2px}
  .rail .gnav{min-height:52px;padding:5px 1px;border-radius:var(--r-s);box-shadow:none;font-size:clamp(.65rem,2.1vw,.77rem)}
  .rail .gnav.on{box-shadow:inset 0 -2px var(--accent)}
  .rail .gnav:hover{background:color-mix(in srgb,var(--rail-text) 12%,transparent)}
  .workspace-context{display:none}
  .rail .rail-tools{display:none}
  .phone-tools{display:grid;grid-template-columns:repeat(4,minmax(44px,1fr));gap:3px;left:max(8px,env(safe-area-inset-left,0px));right:calc(clamp(94px,27vw,168px) + max(12px,env(safe-area-inset-right,0px)));align-items:center}
  .phone-tools .rail-tool{min-height:44px;min-width:44px;padding:4px 2px;font:600 clamp(.66rem,2.5vw,.82rem)/1.12 var(--font-sans);color:var(--ink);background:var(--surface);border-color:var(--line)}
  body::before{height:calc(56px + env(safe-area-inset-top,0px))}
  body #live-badge{top:calc(env(safe-area-inset-top,0px) + 6px)!important;bottom:auto!important;right:max(8px,env(safe-area-inset-right,0px))!important;max-width:clamp(94px,27vw,168px)!important;width:clamp(94px,27vw,168px);height:44px;line-height:1.1;white-space:normal!important;text-wrap:balance;padding:4px 3px!important;font-size:clamp(.68rem,2.7vw,.82rem)}
  .main{padding-top:calc(64px + env(safe-area-inset-top,0px))!important}
  .focus-mode::before{display:none}
  body.focus-mode .main{padding-top:calc(14px + env(safe-area-inset-top,0px))!important}
  body.focus-mode #live-badge:not(.hot){display:none}
  body.focus-mode #live-badge.hot{top:auto!important;bottom:calc(14px + env(safe-area-inset-bottom,0px))!important}
}
"""

NAV_JS = r"""

const FIND_KINDS = {page:'Pages', task:'Tasks', source:'Sources', goal:'Goals', capture:'Captures'};
function findRun(q, kind='all'){
  const needle=String(q || '').trim().toLowerCase();
  const words=needle.split(/\s+/).filter(Boolean);
  const items=[];
  GROUPS.forEach(g=>g.tabs.forEach(t=>items.push({kind:'page',label:t[1],key:t[0],hint:'page'})));
  if(needle || kind!=='all'){
    const se=DATA.study_engine || {};
    (se.sources || []).forEach(x=>items.push({kind:'source',label:x.title || x.path,key:x.path || x.title,hint:x.subject || 'source',extra:[x.subject,x.path].filter(Boolean).join(' ')}));
    (DATA.tasks || []).forEach(t=>items.push({kind:'task',label:t.goal || t.id,key:t.id,hint:t.status || 'task',extra:[t.id,t.done_when,...(t.checklist || []).map(c=>c.text)].filter(Boolean).join(' ')}));
    ((DATA.capture || {}).inbox || []).forEach(x=>items.push({kind:'capture',label:x.text,key:'today',hint:'captured idea'}));
    ((DATA.capture || {}).wins || []).forEach(x=>items.push({kind:'capture',label:x.text,key:'today',hint:'win'}));
    (DATA.goals || []).forEach(g=>items.push({kind:'goal',label:g.title,key:'goals',hint:'goal',extra:[g.why,...(g.milestones || []).map(m=>m.text)].filter(Boolean).join(' ')}));
  }
  const score=it=>{
    if((kind!=='all' && kind!==it.kind) || !it.label || !it.key) return -1;
    const label=String(it.label).toLowerCase(), hay=label+' '+String(it.extra || '').toLowerCase();
    if(!needle) return 1;
    if(label===needle) return 6;
    if(label.startsWith(needle)) return 5;
    if(label.includes(needle)) return 4;
    if(words.every(w=>label.includes(w))) return 3;
    return words.every(w=>hay.includes(w)) ? 2 : -1;
  };
  return items.map((it,i)=>({it,s:score(it),i})).filter(x=>x.s>0).sort((a,b)=>b.s-a.s || a.i-b.i).slice(0,10).map(x=>x.it);
}
function findGroupRows(rows){
  const groups=new Map();
  rows.forEach(row=>{ if(!groups.has(row.kind)) groups.set(row.kind,[]); groups.get(row.kind).push(row); });
  return [...groups].map(([kind,rows])=>({kind,rows}));
}
let findFrom=null, findPick=0, findList=[], findFocusGuard=null;
function findClose(restore=true){
  const box=document.getElementById('find');if(!box)return;
  if(findFocusGuard)document.removeEventListener('focusin',findFocusGuard);
  findFocusGuard=null;box.remove();
  const from=findFrom;findFrom=null;
  if(!restore)return;
  if(from?.isConnected&&from!==document.body&&from.focus){
    from.focus({preventScroll:true});if(document.activeElement===from)return;
  }
  const heading=document.querySelector('#view h1');
  if(heading){heading.setAttribute('tabindex','-1');heading.focus({preventScroll:true});}
}
function openTask(id){
  if(typeof navigateStudio==='function' && typeof location!=='undefined'){
    navigateStudio('projects','task',id); return;
  }
  state.lane='all'; state.status='all'; state.highlightTask=id; setTab('projects'); focusTaskCard(id);
}
function focusTaskCard(id){
  const el=document.getElementById('task-'+id);
  if(el){ el.scrollIntoView({block:'center'}); el.setAttribute('tabindex','-1'); el.focus({preventScroll:true}); }
  const timer=setTimeout(()=>{
    if(state.highlightTask===id) state.highlightTask='';
    document.getElementById('task-'+id)?.classList.remove('hl');
  },2500);
  if(timer && timer.unref) timer.unref();
}
function selectExactSource(path){
  const se=DATA.study_engine || {}, idx=(se.sources || []).findIndex(x=>x.path===path);
  if(idx<0) return false;
  const ci=(se.curricula || []).findIndex(c=>(c.steps || []).some(r=>r.source_path===path));
  state.selectedSource=idx;
  if(ci>=0) state.selectedCurriculum=ci;
  state.soloSource=ci>=0 ? '' : path;
  return true;
}
function findGo(i){
  const r=findList[i]; if(!r) return; findClose();
  if(r.kind==='source'){
    if(typeof navigateStudio==='function' && typeof location!=='undefined') navigateStudio('study','source',r.key);
    else { selectExactSource(r.key); setTab('study'); }
  } else if(r.kind==='task') openTask(r.key);
  else setTab(r.key);
}
function findPaint(){
  const input=document.getElementById('find-q'), list=document.getElementById('find-list');
  const groups=findGroupRows(findRun(input.value,document.getElementById('find-kind').value));
  findList=groups.flatMap(g=>g.rows);
  findPick=Math.min(findPick,Math.max(0,findList.length-1));
  let i=0;
  list.innerHTML=groups.map(g=>`<div class="find-group" role="group" aria-labelledby="find-group-${g.kind}"><div class="find-heading" id="find-group-${g.kind}">${FIND_KINDS[g.kind]}</div>${g.rows.map(r=>`<button class="find-row" role="option" tabindex="-1" id="find-opt-${i}" onclick="findGo(${i++})"><span>${esc(r.label)}</span><small>${esc(r.hint)}</small></button>`).join('')}</div>`).join('');
  list.scrollTop=0;
  document.getElementById('find-status').textContent=findList.length ? '' : 'Nothing matches. Try fewer words or choose another type.';
  findMark();
}
function findMark(scroll=false){
  const input=document.getElementById('find-q');
  if(!findList.length){ input.removeAttribute('aria-activedescendant'); return; }
  document.querySelectorAll('#find-list .find-row').forEach((row,i)=>{
    row.classList.toggle('on',i===findPick); row.setAttribute('aria-selected',String(i===findPick));
  });
  const id='find-opt-'+findPick;
  input.setAttribute('aria-activedescendant',id);
  if(scroll) document.getElementById(id)?.scrollIntoView({block:'nearest'});
}
function findOpen(from){
  if(document.getElementById('find')){document.getElementById('find-q')?.focus();return;}
  findFrom=from||document.activeElement;findPick=0;
  const box = document.createElement('div');
  box.id = 'find'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', 'Find');
  box.innerHTML = '<div class="find-card"><div class="find-top"><input id="find-q" class="input" placeholder="Find tasks, goals, captures or sources" autocomplete="off" aria-label="Find" role="combobox" aria-expanded="true" aria-controls="find-list" aria-autocomplete="list"><button class="find-x" type="button" aria-label="Close finder" onclick="findClose()">Close</button></div><div class="find-tools"><label for="find-kind">Show</label><select class="input" id="find-kind"><option value="all">Everything</option>' + Object.entries(FIND_KINDS).map(([id,label])=>'<option value="'+id+'">'+label+'</option>').join('') + '</select></div><div id="find-list" role="listbox" aria-label="Search results"></div><p id="find-status" class="empty" role="status"></p></div>';
  box.addEventListener('click', e => { if(e.target === box) findClose(); });
  document.body.appendChild(box);
  const input = document.getElementById('find-q');
  const close = box.querySelector('.find-x'), kind=document.getElementById('find-kind');
  const cycle=[input,close,kind];
  findFocusGuard=e=>{if(!box.contains(e.target))input.focus({preventScroll:true});};
  document.addEventListener('focusin',findFocusGuard);
  kind.addEventListener('change',()=>{findPick=0;findPaint();});
  box.addEventListener('keydown', e => {
    if(e.key === 'Escape'){ e.preventDefault(); e.stopPropagation(); findClose(); }
    if(e.key === 'Tab'){
      e.preventDefault();
      const index=cycle.indexOf(document.activeElement);
      cycle[(index+(e.shiftKey ? -1 : 1)+cycle.length)%cycle.length].focus();
    }
  });
  input.addEventListener('input', e => { e.stopPropagation(); findPick = 0; findPaint(); });
  input.addEventListener('keydown', e => {
    if(e.isComposing || e.keyCode===229) return;
    if(e.key === 'ArrowDown'){ e.preventDefault(); findPick = Math.min(findPick + 1, Math.max(0, findList.length - 1)); findMark(true); }
    else if(e.key === 'ArrowUp'){ e.preventDefault(); findPick = Math.max(findPick - 1, 0); findMark(true); }
    else if(e.key === 'Enter'){ e.preventDefault(); findGo(findPick); }
  });
  findPaint(); input.focus();
}
const GROUPS = [
  {id:'today', tabs:[['today','Today']]},
  {id:'plan', tabs:[['projects','Tasks']]},
  {id:'learn', tabs:[['learning','Study desk'],['study','Sources'],['practice','Recall'],['drill','Practice lab'],['exam','Exams'],['mock','Mock exam'],['mastery','Knowledge map']]},
  {id:'life', tabs:[['life','Life']]},
  {id:'direction', tabs:[['goals','Goals'],['build','Projects'],['applications','Applications'],['radar','Radars']]},
  {id:'review', tabs:[['reflection','Weekly review'],['system','System health'],['communications','Replies']]}
];
const TAB_ALIAS = {tasks:'projects', recall:'practice', career:'mastery', loops:'reflection', agents:'system', reply:'communications'};
function groupOf(tab){ const t = TAB_ALIAS[tab] || tab; const g = GROUPS.find(x => x.tabs.some(p => p[0] === t)); return g ? g.id : 'today'; }
function tabCount(tab){
  const se = DATA.study_engine || {};
  return {practice:se.due_count, study:se.source_count, exam:(se.exams || []).length}[tab];
}
function subnavHtml(tab){
  const t = TAB_ALIAS[tab] || tab, g = GROUPS.find(x => x.id === groupOf(tab));
  if(!g || g.tabs.length < 2) return '';
  const label={learn:'Learn',direction:'Direction',review:'Review'}[g.id] || g.id;
  return '<nav class="subnav" aria-label="' + esc(label) + ' views"><span class="workspace-context" aria-hidden="true">' + esc(label) + '</span>' + g.tabs.map(p => '<button class="chip' + (p[0] === t ? ' on' : '') + '"' + (p[0] === t ? ' aria-current="page"' : '') + ' onclick="setTab(\'' + p[0] + '\')">' + esc(p[1]) + (tabCount(p[0]) ? '<span class="mono">' + esc(tabCount(p[0])) + '</span>' : '') + '</button>').join('') + '</nav>';
}
function readLocal(key){
  if(deviceFallback.has(key)) return deviceFallback.get(key);
  try{return localStorage.getItem(key);}catch(e){return null;}
}
function writeLocal(key,value){
  try{if(value===null)localStorage.removeItem(key);else localStorage.setItem(key,value);deviceFallback.delete(key);return true;}
  catch(e){deviceFallback.set(key,value);return false;}
}
function localArray(key){try{const rows=JSON.parse(readLocal(key)||'[]');return Array.isArray(rows)?rows:[];}catch(e){return [];}}
function localAttemptId(){return Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,10);}
const pendingPosts=new Set();
function postKey(path,body){
  if(path==='/api/log')return path+':'+body.action;
  if(['/api/study/submit','/api/study/attempt'].includes(path))return path+':'+body.question_id;
  if(['/api/task','/api/study/note','/api/study/exam','/api/study/bank','/api/study/refresh',
      '/api/drill/grade','/api/choice/grade','/api/life/add'].includes(path))return path;
  return '';
}
function postNeedsAck(path,fields){
  return fields.length||path.startsWith('/api/study/')||['/api/task','/api/log','/api/capture','/api/weekly',
    '/api/goals/edit','/api/life/add','/api/beyond','/api/drill/grade','/api/choice/grade'].includes(path);
}
function postAcknowledged(path,body,d){
  const text=v=>typeof v==='string'&&v.trim().length>0;
  const object=v=>!!v&&typeof v==='object'&&!Array.isArray(v);
  if(['/api/drill/grade','/api/choice/grade'].includes(path)){
    const shape=Array.isArray(d.items)&&Number.isInteger(d.score)&&d.total===d.items.length&&d.score>=0&&d.score<=d.total;
    if(path==='/api/choice/grade')return shape&&d.kind==='choice'&&(d.total>0||text(d.error));
    return shape&&d.seed===body.seed&&d.items.length===Object.keys(body.answers||{}).length&&
      new Set(d.items.map(it=>it?.id)).size===d.items.length&&d.items.every(it=>Object.hasOwn(body.answers||{},it?.id));
  }
  if(d.ok!==true)return false;
  if(['/api/task','/api/study/note','/api/study/bank'].includes(path))return text(d.path);
  if(path==='/api/log')return text(d.line);
  if(path==='/api/study/exam')return text(d.exam_id)&&text(d.exam_path)&&text(d.key_path);
  if(path==='/api/study/submit')return d.question_id===body.question_id&&typeof d.recorded==='boolean'&&object(d.evaluation)&&
    typeof d.answer==='string'&&(!d.recorded||(object(d.attempt)&&d.attempt.question_id===body.question_id));
  if(path==='/api/study/attempt')return d.question_id===body.question_id&&d.rating===body.rating&&text(d.due);
  if(path==='/api/study/trust')return d.question_id===body.question_id&&d.trust===body.trust;
  if(path==='/api/study/refresh')return Number.isInteger(d.created)&&Array.isArray(d.paths);
  if(['/api/study/answer','/api/study/review-answer'].includes(path))return d.question_id===body.question_id&&typeof d.answer==='string';
  if(path==='/api/capture')return ['clear','remind_done'].includes(body.action)?d.result===null:text(d.result);
  if(path==='/api/weekly')return object(d.result)&&text(d.result.id)&&(!body.id||d.result.id===body.id);
  if(path==='/api/life/add')return text(d.result);
  if(path==='/api/goals/edit')return d.result===null;
  if(path==='/api/beyond')return object(d.result)&&Number.isInteger(d.result.revision);
  return true;
}
state.drafts = state.drafts || {};
const DRAFT_KEY = 'lifeos_drafts_v1';
function draftOk(f){ return !!(f && f.id && !f.dataset?.noDraft && !f.id.startsWith('bw-') && !String(draftKey(f)).startsWith('bw-') &&
  (f.tagName === 'TEXTAREA' || f.tagName === 'INPUT') && !['password','hidden','checkbox','radio','button','file','submit'].includes(f.type)); }
let draftTemporary=false;
function draftStore(){try{return typeof sessionStorage!=='undefined'?sessionStorage:null;}catch(e){return null;}}
function dropBeyondDraftKeys(){
  let removed=false;
  for(const key of Object.keys(state.drafts)){if(key.startsWith('bw-')){delete state.drafts[key];removed=true;}}
  return removed;
}
function draftScope(){
  return Object.keys(state.drafts).length?(draftTemporary?'Temporary draft in this tab · not recorded':'Draft in this tab · not recorded'):'';
}
function draftPersist(){
  dropBeyondDraftKeys();const box=draftStore();
  try{if(!box)throw Error('Storage unavailable');box.setItem(DRAFT_KEY,JSON.stringify(state.drafts));draftTemporary=false;}
  catch(e){draftTemporary=true;}
}
function clearBeyondDrafts(){if(dropBeyondDraftKeys())draftPersist();}
function draftsLoad(){
  const box=draftStore();
  try{
    if(!box)throw Error('Storage unavailable');
    const data=JSON.parse(box.getItem(DRAFT_KEY)||'{}');
    if(!data || typeof data!=='object' || Array.isArray(data))throw Error('Invalid drafts');
    for(const [key,value] of Object.entries(data)){
      if(typeof value==='string'&&!['__proto__','constructor','prototype'].includes(key)) state.drafts[key]=value;
    }
  }catch(e){draftTemporary=true;}
  clearBeyondDrafts();
}
function draftKey(f){ return f.dataset?.draftKey || f.id; }
function draftSave(f){
  if(!draftOk(f))return;
  const scope=draftScope(),k=draftKey(f);
  if(['reply-draft','reply-context'].includes(k))state.replyDraftSession={...state.replyDraftSession,[k]:f.value};
  if(f.value)state.drafts[k]=f.value;else delete state.drafts[k];
  draftPersist();
  if(scope!==draftScope()&&!studioPending)studioSaveStatus(draftScope());
}
function clearDraft(id){
  delete state.drafts[id];draftPersist();
  if(draftTemporary&&!studioPending)studioSaveStatus('Draft cleared in this tab · older draft may remain on reload');
}
function draftReceipt(ids){
  return ids.map(id=>document.getElementById(id)).filter(draftOk)
    .map(f=>({id:f.id,key:draftKey(f),value:f.value}));
}
function draftsSent(records){
  let cleared=false;
  for(const {id,key,value} of records){
    if(Object.hasOwn(state.drafts,key)&&state.drafts[key]!==value)continue;
    const field=document.getElementById(id);
    if(field&&draftKey(field)===key&&field.value!==value)continue;
    if(field&&draftKey(field)===key)field.value='';
    delete state.drafts[key];cleared=true;
  }
  if(cleared)draftPersist();
  return cleared&&draftTemporary;
}
draftsLoad();
function scrollActiveSubnav(el){
  const strip=el.querySelector('.subnav'), active=el.querySelector('.subnav [aria-current="page"]');
  if(!strip || !active) return;
  const outer=strip.getBoundingClientRect(), item=active.getBoundingClientRect();
  if(item.left<outer.left) strip.scrollLeft+=item.left-outer.left;
  else if(item.right>outer.right) strip.scrollLeft+=item.right-outer.right;
}
function afterRender(el){
  el.insertAdjacentHTML('afterbegin', studioFocusBar() + subnavHtml(state.tab));
  scrollActiveSubnav(el);
  const handrail=el.querySelector('#studio-handrail');
  if(handrail) handrail.dataset.last=handrail.innerHTML;
  if(typeof captureDrawerTools==='function'){ captureDrawerTools(el); captureDrawerRender(); }
  el.querySelectorAll('input,select,textarea').forEach(f => {
    if(draftOk(f) && !f.value && state.drafts[draftKey(f)]) f.value = state.drafts[draftKey(f)];
    if(f.type === 'hidden' || f.getAttribute('aria-label') || f.getAttribute('aria-labelledby') || (f.id && el.querySelector('label[for="' + f.id + '"]'))) return;
    const name = f.getAttribute('placeholder') || f.getAttribute('title') || (f.previousElementSibling && f.previousElementSibling.textContent) || f.id || 'field';
    f.setAttribute('aria-label', String(name).trim().slice(0, 80));
  });
}
document.addEventListener('input', e => draftSave(e.target));
function openPanelStates(){
  const counts=new Map();
  return [...document.querySelectorAll('#view details')].map(el=>{
    const label=el.id || el.querySelector('summary')?.textContent.trim() || '';
    const n=counts.get(label)||0; counts.set(label,n+1);
    return [JSON.stringify([label,n]),el];
  });
}
let refreshRequest=0;
function validSnapshotUpdate(current,next){
  if(!next || typeof next!=='object' || Array.isArray(next)) return false;
  if(!current.snapshot) return true; // legacy pages never infer a generation time
  const a=current.snapshot, b=next.snapshot, version=next.live_version;
  if(a.kind!=='live' || b?.kind!=='live' || !version || version.stale!==false || version.code!==current.live_version?.code) return false;
  if(!Object.keys(current).every(key=>Object.prototype.hasOwnProperty.call(next,key))) return false;
  if(typeof version.data!=='string' || !/^[a-f0-9]{12}$/.test(version.data) || b.source_revision!==version.data) return false;
  const generated=t=>typeof t==='string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(t) &&
    Number.isFinite(Date.parse(t)) && new Date(t).toISOString()===t;
  if(typeof next.as_of_date!=='string' || !generated(next.as_of_date+'T00:00:00.000Z')) return false;
  return generated(b.generated_at) && (!generated(a.generated_at) || b.generated_at>=a.generated_at);
}
function replaceSnapshot(next){
  Object.keys(DATA).forEach(k => { delete DATA[k]; });
  Object.assign(DATA,next);
}
async function refreshState({canApply=()=>true,quiet=false,preservePanels=false}={}){
  if(typeof location==='undefined'||!/^https?:$/.test(location.protocol)||DATA.snapshot?.kind==='saved'||
    (typeof WRITE_NONCE!=='undefined'&&!WRITE_NONCE)) return false;
  const request=++refreshRequest;
  try{
    const ticket=typeof window!=='undefined' && window.liveRequestStart?.();
    const r = await fetch('/api/state', {cache:'no-store'});
    if(!r.ok) throw new Error('state ' + r.status);
    const next = await r.json();
    if(request!==refreshRequest || !canApply()) return false;
    if(!validSnapshotUpdate(DATA,next)) throw Error('Invalid or older snapshot');
    if(typeof window!=='undefined' && window.liveCanApply && !window.liveCanApply(next.live_version,ticket,next)) return false;
    const panels=preservePanels ? new Map(openPanelStates().map(([key,el])=>[key,el.open])) : null;
    const previous={...DATA};
    replaceSnapshot(next);
    const restorePanels=()=>{if(panels) openPanelStates().forEach(([key,el])=>{if(panels.has(key)) el.open=panels.get(key);});};
    try{ render(); restorePanels(); }
    catch(e){ replaceSnapshot(previous); try{render(); restorePanels();}catch(ignored){} throw e; }
    if(typeof window!=='undefined' && window.liveAck) window.liveAck(next.live_version);
    return true;
  }catch(e){ if(!quiet) toast('Could not refresh. Your previous data is kept.'); return false; }
}
function practiceView(s, want){
  const due = (s.due || []).length; let verify = 0;
  (s.banks || []).forEach(b => (b.questions || []).forEach(q => { if(q.trust === 'grounded') verify++; }));
  const mode = want === 'recall' || want === 'verify' ? want : (due || !verify ? 'recall' : 'verify');
  return {mode, due, verify};
}
function practiceSwitch(v){
  const b = (m, label) => '<button class="chip' + (v.mode === m ? ' on' : '') + '" aria-pressed="' + (v.mode === m) + '" onclick="setPracticeMode(\'' + m + '\')">' + label + '</button>';
  return '<div class="chips" role="group" aria-label="Practice mode">' + b('recall', 'Recall · ' + v.due + ' due') + b('verify', 'Verify · ' + v.verify + ' to check') + '</div>';
}
function setPracticeMode(m){ state.practiceMode = m === 'verify' ? 'verify' : 'recall'; render(); }
function verifyDesk(s, v){
  const grounded = [];
  (s.banks || []).forEach(b => (b.questions || []).forEach(q => { if(q.trust === 'grounded') grounded.push({...q, bank_path: b.path}); }));
  if(!grounded.length) return '<section class="hero"><div class="eyebrow">Verify · check before you trust</div><h1>Verify</h1><p class="lead">Nothing waits to be checked.</p><p>Every grounded draft has been checked. Open a source and make a question bank to get more.</p>' + (v.due ? '<button class="btn primary" onclick="setPracticeMode(\'recall\')">Back to recall · ' + v.due + ' due</button>' : '') + '</section>';
  const list = grounded.slice(0, 20).map((x, i) => '<button class="book-spine" onclick="reviewGrounded(' + esc(JSON.stringify(x.bank_path)) + ',' + esc(JSON.stringify(x.id)) + ',' + i + ')">' + esc(x.prompt) + '</button>').join('');
  return '<section class="hero"><div class="eyebrow">Verify · check before you trust</div><h1>Verify</h1><p class="lead">Check each draft against its source.</p><p>Only verified questions enter your recall schedule. Compare the prompt, the answer and the citation word by word.</p></section>'
    + '<div class="atelier"><aside class="syllabus" aria-label="Queue and sources"><span class="eyebrow">To check · ' + grounded.length + '</span>' + list + '</aside>'
    + '<section class="desk-paper work-surface" id="grounded-review"><h2>Pick a draft.</h2><p>Its answer and citation open here. Mark it verified only when all three agree.</p></section>'
    + '<aside class="evidence-margin" aria-label="Evidence notes"><div class="margin-note"><b>Draft</b>Unusable for scoring</div><div class="margin-note"><b>Grounded</b>Exact source span exists</div><div class="margin-note"><b>Verified</b>You checked prompt and answer</div><div class="margin-note"><b>Trusted</b>Clean practice history</div></aside></div>';
}
function todayShape(checkin){ const gentle = checkin === 'low-energy'; return {gentle, moves: gentle ? 1 : 3, week: !gentle, score: !gentle, extras: !gentle}; }
function mdInline(t){
  return t.replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/\*([^*]+)\*/g, '<em>$1</em>')
    .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)"'<>]+)\)/g, (m, a, u) => '<a href="' + u + '" target="_blank" rel="noopener noreferrer">' + a + '</a>');
}
function mdSafe(src){
  const out = []; let list = false, para = [];
  const flush = () => { if(para.length){ out.push('<p>' + mdInline(para.join(' ')) + '</p>'); para = []; } };
  const close = () => { if(list){ out.push('</ul>'); list = false; } };
  String(esc(src || '')).split('\n').forEach(ln => {
    let m;
    if(!ln.trim()){ flush(); close(); }
    else if((m = ln.match(/^(#{1,3})\s+(.*)$/))){ flush(); close(); const lv = m[1].length + 1; out.push('<h' + lv + '>' + mdInline(m[2]) + '</h' + lv + '>'); }
    else if((m = ln.match(/^\s*[-*]\s+(.*)$/))){ flush(); if(!list){ out.push('<ul>'); list = true; } out.push('<li>' + mdInline(m[1]) + '</li>'); }
    else { close(); para.push(ln.trim()); }
  });
  flush(); close();
  return out.join('');
}
function studioRoute(hash){
  const [tab,query='']=String(hash||'').replace(/^#/,'').split('?');
  const args=new URLSearchParams(query);
  return {tab:tab||'today',task:tab==='projects' ? args.get('task')||'' : '',source:tab==='study' ? args.get('source')||'' : ''};
}
function loadStudioRoute(hash){
  const route=studioRoute(hash);
  if(route.tab==='projects') state.highlightTask='';
  if(route.task){
    if((DATA.tasks||[]).some(t=>t.id===route.task)){
      state.lane='all';state.status='all';state.highlightTask=route.task;
    }else route.unavailable='task';
  }
  if(route.source&&!selectExactSource(route.source)){
    state.selectedSource=-1;state.soloSource='';state.studyReading=false;route.unavailable='source';
  }
  return route;
}
function navigateStudio(tab,param,value){
  const hash='#'+tab+'?'+new URLSearchParams([[param,value]]).toString();
  const same=location.hash===hash;
  const sourceMoved=same&&tab==='study'&&param==='source'&&typeof currentStudySource==='function'&&currentStudySource()?.path!==value;
  const taskHidden=same&&tab==='projects'&&param==='task'&&!document.getElementById('task-'+value);
  if(!same)location.hash=hash;
  applyStudioRoute(hash,same&&(sourceMoved||taskHidden));
}
const studioMemory=new Map();
function readStudioRecord(key){
  if(studioMemory.has(key)) return studioMemory.get(key);
  try{const row=JSON.parse(window.localStorage.getItem('lifeos_studio_'+key)||'null');
    return row&&typeof row==='object'&&!Array.isArray(row)?row:null;}catch(e){return null;}
}
function writeStudioRecord(key,row){
  try{
    const storage=window.localStorage,k='lifeos_studio_'+key;
    if(row)storage.setItem(k,JSON.stringify(row));else storage.removeItem(k);
    studioMemory.delete(key);
  }catch(e){
    if(!studioMemory.has(key)&&!studioPending)studioSaveStatus('Session changes temporary in this tab.');
    studioMemory.set(key,row);
  }
}
function studioRemaining(row, now=Date.now()){
  return Math.max(0, Math.ceil(Number.isFinite(row.ends) ? (row.ends-now)/1000 : (Number(row.seconds)||0)));
}
function studioUpdateClock(){
  const n=state.timerSec;
  studioHandrailSync();
  const clock=document.getElementById('session-clock');
  if(clock) clock.textContent=String(Math.floor(n/60)).padStart(2,'0')+':'+String(n%60).padStart(2,'0');
  const button=document.getElementById('timer-toggle');
  if(button) button.textContent=state.timerRunning ? 'Pause' : (n>0 && n<state.plannedMin*60 ? 'Resume study session' : 'Start study session');
}
function studioSave(){
  writeStudioRecord('study',{
    ends:state.timerEnds,seconds:state.timerSec,minutes:state.plannedMin,task:state.studioTask||'',
    topic:state.sessionTopic||'',mission:state.sessionMission||null,updated:Date.now()
  });
}
function studioTick(){
  state.timerSec=studioRemaining({ends:state.timerEnds,seconds:state.timerSec});
  if(!state.timerSec){ state.timerRunning=false; state.timerEnds=null; clearInterval(window._timerInt); studioSave(); }
  studioUpdateClock();
}
function studioTask(id){ return (DATA.tasks || []).find(t=>t.id===id); }
function openStudyTask(id){
  if(!studioTask(id) || state.timerRunning || state.sessionMission) return;
  state.studioTask=id; state.sessionTopic=''; studioSave(); setTab('learning'); document.getElementById('timer-toggle')?.focus();
}
function restoreStudio(){
  const r=readStudioRecord('study');
  if(r && [10,25,35,45].includes(r.minutes) && Number.isFinite(r.updated) && Date.now()-r.updated<86400000){
    state.plannedMin=r.minutes;
    state.studioTask=studioTask(r.task) ? r.task : '';
    state.timerSec=Math.min(r.minutes*60,studioRemaining(r));
    state.sessionTopic=typeof r.topic==='string' ? r.topic : '';
    state.sessionMission=r.mission?.track && r.mission?.skill ? r.mission : null;
    state.sessionInterrupted=!!state.sessionMission;
    state.timerRunning=!state.sessionMission && Number.isFinite(r.ends) && state.timerSec>0;
    state.timerEnds=state.timerRunning ? r.ends : null;
    if(state.sessionInterrupted && Number.isFinite(r.ends)) studioSave();
    if(state.timerRunning) window._timerInt=setInterval(studioTick,1000);
  }
  if(typeof restoreWeeklyFocus==='function') restoreWeeklyFocus();
}
function studioHandrailView(s,weekly,now=Date.now()){
  const weeklyHere=s.tab==='today';
  const studyHere=s.tab==='learning';
  if(weekly && weekly.ends>now && !weeklyHere) return {kind:'weekly',label:'Weekly block running',name:weekly.title};
  if(!studyHere && s.timerRunning) return {kind:'study',label:'Study block running',name:s.focusTaskTitle};
  if(!studyHere && Number.isFinite(s.timerSec) && s.timerSec<s.plannedMin*60){
    return {kind:'study',label:s.timerSec>0?'Study paused':'Study block finished',name:s.focusTaskTitle};
  }
  if(weekly && weekly.ends<=now && !weeklyHere && s.tab!=='reflection') return {kind:'proof',label:'Weekly block finished',name:weekly.title};
  return null;
}
function studioHandrailMarkup(view){
  if(!view) return '';
  const cta=({weekly:'Return to weekly block',proof:'Record weekly proof',study:'Return to study'})[view.kind];
  return `<span><b>${esc(view.label)}</b>${view.name ? '<small>'+esc(view.name)+'</small>' : ''}</span><button class="btn" type="button" onclick="studioReturn()">${cta}</button>`;
}
function studioHandrailState(){
  if(state.tab==='today') return null;  // Today owns active work and its optional return links.
  const row=typeof validWeeklyFocus==='function' ? validWeeklyFocus(state.weeklyFocus) : null;
  const item=row ? weeklyItems(row.week).find(x=>x.id===row.id) : null;
  const wk=item ? {...row,title:item.title} : null;
  return studioHandrailView({...state,focusTaskTitle:studioTask(state.studioTask)?.goal},wk);
}
function studioHandrailSync(){
  const el=document.getElementById('studio-handrail');
  if(!el) return;
  const html=studioHandrailMarkup(studioHandrailState());
  if(el.dataset.last!==html){
    const hadFocus=el.contains(document.activeElement);
    el.dataset.last=html; el.innerHTML=html; el.hidden=!html;
    if(hadFocus) (el.querySelector('button') || document.querySelector('#view h1'))?.focus({preventScroll:true});
  }
}
function studioReturn(){
  const view=studioHandrailState(); if(!view) return;
  if(view.kind==='proof'){ openWeeklyProof(state.weeklyFocus.id); return; }
  if(view.kind==='study') state.studyToolsOpen=true;
  if(view.kind==='weekly') state.todayOverride=null; // explicit return, not an automatic restart
  setTab(view.kind==='weekly'?'today':'learning');
  document.getElementById(view.kind==='weekly'?'week-focus-clock':'timer-toggle')?.focus();
}
function studioFocusBar(){
  const html=studioHandrailMarkup(studioHandrailState());
  const handrail=`<aside class="studio-handrail" id="studio-handrail" aria-label="Return to active work" ${html?'':'hidden'}>${html}</aside>`;
  if(!state.focusMode) return handrail;
  return '<section class="studio-controls" aria-label="Focus controls"><div class="studio-bar"><span><strong>Focus desk</strong><small>Navigation is hidden. Esc exits Focus.</small></span><div class="studio-bar-actions"><button type="button" class="btn capture-inline-trigger">Inbox</button><button class="btn" id="studio-exit" onclick="toggleFocus()">Exit Focus</button></div></div>'+handrail+'</section>';
}
let studioPending=0,studioStatusTimer=null;
function studioSaveStatus(stateText){
  const node=document.getElementById('studio-sync');
  if(node){
    clearTimeout(studioStatusTimer);
    node.textContent=studioPending>0 ? 'Saving…' : stateText;
    if(!studioPending&&!stateText.startsWith('Could not confirm')) studioStatusTimer=setTimeout(()=>{node.textContent='';},3500);
  }
}
"""

NAV_CSS += """
.focus-mode #view .today-layout>:not(.today-main){display:none!important}
"""
