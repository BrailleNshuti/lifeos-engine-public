"""Six-item navigation for the cockpit, kept out of cockpit_page.py (size budget).

Today, Plan, Learn, Life, Direction, Review. The older tabs stay reachable as modes inside their group (a strip under the page top),
so nothing is lost but the rail stops showing how the engine is built. On a phone the rail becomes a bottom bar.
The module also gives every field an accessible name and keeps unsent text when you switch tabs."""

NAV_HTML = """<div class="grp">Every day</div>
    <button class="nav on gnav" data-tab="today" data-group="today"><span>Today</span></button>
    <button class="nav gnav" data-tab="projects" data-group="plan"><span>Plan</span></button>
    <button class="nav gnav" data-tab="learning" data-group="learn"><span>Learn</span></button>
    <button class="nav gnav" data-tab="life" data-group="life"><span>Life</span></button>
    <button class="nav gnav" data-tab="build" data-group="direction"><span>Direction</span></button>
    <button class="nav gnav" data-tab="reflection" data-group="review"><span>Review</span></button>"""

NAV_CSS = """
#find{position:fixed;inset:0;z-index:300;background:rgba(10,12,18,.45);display:flex;align-items:flex-start;justify-content:center;padding:12vh 12px 0}
.find-card{width:min(560px,100%);background:var(--paper);color:var(--text);border:1px solid var(--line-strong);border-radius:16px;padding:12px;box-shadow:0 18px 50px rgba(0,0,0,.3)}
.find-card .input{width:100%;margin-bottom:8px}.find-row{display:flex;justify-content:space-between;gap:12px;width:100%;min-height:44px;align-items:center;text-align:left;background:none;border:0;border-radius:10px;padding:8px 10px;color:inherit;font:inherit;cursor:pointer}
.find-row.on,.find-row:hover{background:var(--blue);color:#fff}.find-row small{opacity:.75;white-space:nowrap}
.skip{position:absolute;left:-999px;top:8px;z-index:200;background:var(--paper);color:var(--text);padding:10px 14px;border-radius:10px;border:1px solid var(--line-strong)}.skip:focus{left:8px}
.subnav{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 16px}.subnav .chip{min-height:44px}.subnav .chip.on{background:var(--blue);color:#fff;border-color:var(--blue)}.subnav .chip .mono{margin-left:6px;opacity:.75}
#live-badge{min-height:40px}#live-badge.hot{background:var(--blue)!important;color:#fff!important}
body.night .subnav .chip.on,body.night .dot.done,body.night #live-badge.hot{color:#0A0C12!important}
.phone-tools{display:none}
html,body{max-width:100%;overflow-x:hidden}
.compass>*,.today-grid>*,.grid>*,.atelier>*,.card,.hero{min-width:0;max-width:100%}
.dots{flex-wrap:wrap}
@media (max-width:759px){
.rail{position:fixed!important;left:0;right:0;bottom:0;top:auto;height:auto!important;width:100vw;padding:4px 4px calc(4px + env(safe-area-inset-bottom))!important;display:flex;z-index:90;overflow:visible!important;box-shadow:0 -6px 24px rgba(0,0,0,.18)}
.rail .brand,.rail .grp{display:none}.rail-in{display:flex;width:100%;padding:0!important}
.rail .gnav{flex:1;min-width:0;justify-content:center;text-align:center;border-bottom:3px solid transparent;border-radius:10px;font-size:.7rem;padding:6px 2px;min-height:50px}
.rail .gnav.on{border-bottom-color:var(--blue)}
.main{width:100%!important;max-width:100%!important;padding-bottom:96px!important;padding-top:56px!important}
.shell{width:100%!important;max-width:100%!important}.rail{width:100%!important}
.phone-tools{display:flex;gap:8px;position:fixed;top:calc(env(safe-area-inset-top,0px) + 6px);left:10px;z-index:96}.phone-tools .rail-tool{min-height:40px;background:var(--paper);color:var(--text);border:1px solid var(--line-strong);border-radius:99px;padding:6px 12px;font:600 .72rem var(--font-mono)}
#live-badge{top:calc(env(safe-area-inset-top,0px) + 6px)!important;right:10px!important;left:auto!important;bottom:auto!important;padding:6px 12px!important}
.dots{gap:6px}.dot{width:40px!important;height:40px!important;min-width:40px!important;min-height:40px!important}}
@media (min-width:760px) and (max-width:919px){.shell{grid-template-columns:200px minmax(0,1fr)!important}.rail{position:sticky;top:0;height:100dvh}}
"""

NAV_JS = r"""

function findRun(q){
  const needle = String(q || '').trim().toLowerCase();
  const se = DATA.study_engine || {};
  const items = [];
  GROUPS.forEach(g => g.tabs.forEach(t => items.push({kind:'page', label:t[1], key:t[0], hint:'page'})));
  if(needle){
    (se.sources || []).forEach(x => items.push({kind:'source', label:x.title || x.path, key:x.title || x.path, hint:'source · ' + (x.subject || ''), extra:(x.subject || '') + ' ' + (x.path || '')}));
    (DATA.tasks || []).forEach(t => items.push({kind:'task', label:t.goal || t.id, key:t.id, hint:'task · ' + (t.status || ''), extra:t.id}));
  }
  const score = it => {
    const hay = (it.label + ' ' + (it.extra || '')).toLowerCase(), label = it.label.toLowerCase();
    if(!needle) return it.kind === 'page' ? 1 : -1;
    if(label.startsWith(needle)) return 3;
    if(label.includes(needle)) return 2;
    return hay.includes(needle) ? 1 : -1;
  };
  return items.map((it, i) => ({it, s:score(it), i})).filter(x => x.s > 0).sort((a, b) => b.s - a.s || a.i - b.i).slice(0, 10).map(x => x.it);
}
let findFrom = null, findPick = 0, findList = [];
function findClose(){
  const box = document.getElementById('find'); if(box) box.remove();
  if(findFrom && findFrom.focus) findFrom.focus(); findFrom = null;
}
function findGo(i){
  const r = findList[i]; if(!r) return; findClose();
  if(r.kind === 'source'){ state.sourceQuery = r.key; setTab('study'); }
  else if(r.kind === 'task'){ setTab('projects'); }
  else setTab(r.key);
}
function findPaint(){
  const q = document.getElementById('find-q').value;
  findList = findRun(q); findPick = Math.min(findPick, Math.max(findList.length - 1, 0));
  document.getElementById('find-list').innerHTML = findList.length
    ? findList.map((r, i) => `<button class="find-row ${i === findPick ? 'on' : ''}" role="option" aria-selected="${i === findPick}" onclick="findGo(${i})"><span>${esc(r.label)}</span><small>${esc(r.hint)}</small></button>`).join('')
    : '<p class="empty">Nothing matches. Try a page name, a source title or a task word.</p>';
}
function findOpen(){
  if(document.getElementById('find')) return;
  findFrom = document.activeElement; findPick = 0;
  const box = document.createElement('div');
  box.id = 'find'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', 'Find');
  box.innerHTML = '<div class="find-card"><input id="find-q" class="input" placeholder="Find a page, source or task" autocomplete="off" aria-label="Find"><div id="find-list" role="listbox"></div></div>';
  box.addEventListener('click', e => { if(e.target === box) findClose(); });
  document.body.appendChild(box);
  const input = document.getElementById('find-q');
  input.addEventListener('input', () => { findPick = 0; findPaint(); });
  input.addEventListener('keydown', e => {
    if(e.key === 'Escape'){ e.preventDefault(); findClose(); }
    else if(e.key === 'ArrowDown'){ e.preventDefault(); findPick = Math.min(findPick + 1, findList.length - 1); findPaint(); }
    else if(e.key === 'ArrowUp'){ e.preventDefault(); findPick = Math.max(findPick - 1, 0); findPaint(); }
    else if(e.key === 'Enter'){ e.preventDefault(); findGo(findPick); }
  });
  findPaint(); input.focus();
}
const GROUPS = [
  {id:'today', tabs:[['today','Today']]},
  {id:'plan', tabs:[['projects','Tasks']]},
  {id:'learn', tabs:[['learning','Study desk'],['study','Sources'],['practice','Recall'],['drill','Practice lab'],['exam','Exams'],['mastery','Knowledge map']]},
  {id:'life', tabs:[['life','Life']]},
  {id:'direction', tabs:[['build','Projects'],['radar','Radars']]},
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
  return '<nav class="subnav" aria-label="' + esc(g.id) + ' sections">' + g.tabs.map(p => '<button class="chip' + (p[0] === t ? ' on' : '') + '"' + (p[0] === t ? ' aria-current="page"' : '') + ' onclick="setTab(\'' + p[0] + '\')">' + esc(p[1]) + (tabCount(p[0]) ? '<span class="mono">' + esc(tabCount(p[0])) + '</span>' : '') + '</button>').join('') + '</nav>';
}
state.drafts = state.drafts || {};
const DRAFT_IDS = ['p-answer','h-sleep','h-note','q-note','q-hours'];
function clearDraft(id){ delete state.drafts[id]; }
function afterRender(el){
  el.insertAdjacentHTML('afterbegin', subnavHtml(state.tab));
  el.querySelectorAll('input,select,textarea').forEach(f => {
    if(f.type === 'hidden' || f.getAttribute('aria-label') || f.getAttribute('aria-labelledby') || (f.id && el.querySelector('label[for="' + f.id + '"]'))) return;
    const name = f.getAttribute('placeholder') || f.getAttribute('title') || (f.previousElementSibling && f.previousElementSibling.textContent) || f.id || 'field';
    f.setAttribute('aria-label', String(name).trim().slice(0, 80));
  });
  DRAFT_IDS.forEach(id => { const f = document.getElementById(id); if(f && !f.value && state.drafts[id]) f.value = state.drafts[id]; });
}
document.addEventListener('input', e => { if(e.target && DRAFT_IDS.includes(e.target.id)) state.drafts[e.target.id] = e.target.value; });
"""
