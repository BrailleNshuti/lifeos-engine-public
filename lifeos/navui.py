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
.skip{position:absolute;left:-999px;top:8px;z-index:200;background:var(--paper);color:var(--text);padding:10px 14px;border-radius:10px;border:1px solid var(--line-strong)}.skip:focus{left:8px}
.subnav{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 16px}.subnav .chip{min-height:44px}.subnav .chip.on{background:var(--blue);color:#fff;border-color:var(--blue)}.subnav .chip .mono{margin-left:6px;opacity:.75}
#live-badge{min-height:44px}
@media (max-width:759px){
.rail{position:fixed!important;left:0;right:0;bottom:0;top:auto;height:auto!important;width:100vw;padding:4px 4px calc(4px + env(safe-area-inset-bottom))!important;display:flex;z-index:90;overflow:visible!important;box-shadow:0 -6px 24px rgba(0,0,0,.18)}
.rail .brand,.rail .grp{display:none}.rail-in{display:flex;width:100%;padding:0!important}
.rail .gnav{flex:1;min-width:0;justify-content:center;text-align:center;border-bottom:3px solid transparent;border-radius:10px;font-size:.7rem;padding:6px 2px;min-height:50px}
.rail .gnav.on{border-bottom-color:var(--blue)}
.main{padding-bottom:96px!important}#live-badge{bottom:68px!important}}
"""

NAV_JS = r"""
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
