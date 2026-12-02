"""The Practice lab tab of the cockpit: a plain script string, kept out of cockpit_page.py to respect its size budget.

It talks to `/api/drill/new` and `/api/drill/grade` (see drill.py). Answers are typed into text boxes; nothing leaves
the machine."""

NAV_BUTTON = '<button class="nav" data-tab="drill"><span>Practice lab · quiz, test, exam</span><span class="mono">on demand</span></button>'

DRILL_JS = r"""
state.drill = state.drill || {made: null, result: null, kind: 'quiz', subject: 'sql', busy: false};
function drillStyle(){
  if(typeof document === 'undefined' || document.getElementById('drill-css')) return;
  const st = document.createElement('style'); st.id = 'drill-css';
  st.textContent = `.dr-pick{display:grid;gap:14px;margin-top:6px}.dr-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.dr-row small{min-width:64px;color:var(--faint);font:.7rem var(--font-mono)}.dr-chip{border:1px solid var(--line);background:transparent;color:var(--mute);border-radius:999px;padding:9px 16px;font-size:.86rem;cursor:pointer}.dr-chip:hover{border-color:var(--blue);color:var(--text)}.dr-chip.on{border-color:var(--blue);background:color-mix(in srgb,var(--blue) 12%,transparent);color:var(--text);font-weight:700}.dr-q{display:grid;gap:10px}`;
  document.head.appendChild(st);
}
function pickDrill(field, v){ state.drill[field] = v; render(); }
function renderDrill(){
  drillStyle();
  const d = state.drill, chip = (field, v) => `<button class="dr-chip ${v === d[field] ? 'on' : ''}" onclick="pickDrill('${field}','${v}')">${v}</button>`;
  const live = typeof location === 'undefined' || location.protocol !== 'file:';
  const pick = `<div class="dr-pick"><div class="dr-row"><small>kind</small>${['quiz','test','midterm','exam'].map(v => chip('kind', v)).join('')}</div>
    <div class="dr-row"><small>subject</small>${['sql','python','mixed','neural','vision'].map(v => chip('subject', v)).join('')}</div>
    <div class="dr-row"><button class="btn primary" onclick="newDrill()" ${live ? '' : 'disabled'}>${d.busy ? 'Working…' : 'Create now'}</button></div></div>`;
  let body = `<p class="empty">${live ? 'Pick a kind and a subject, then create. Each drill is built fresh; misses come back first next time.' : 'This page is an export. Creating a drill needs the live cockpit: run lifeos cockpit --serve and open it.'}</p>`;
  if(d.result){
    body = `<div class="score-badge">${d.result.score}/${d.result.total} · ${d.result.percent}%</div>` + d.result.items.map((it, i) =>
      `<div class="card soft"><span class="pill ${it.ok ? 'mint' : 'clay'}">${it.ok ? 'right' : 'wrong'} · ${esc(it.topic)}</span><p>${esc(d.made.questions[i].prompt)}</p>
       ${it.ok ? '' : `<p>${esc(it.note)}</p><pre class="mono">${esc(it.correction)}</pre>`}</div>`).join('') +
      `<button class="btn primary" onclick="state.drill.result=null;state.drill.made=null;render()">New drill</button>`;
  } else if(d.made){
    body = `<p class="mono">${d.made.questions.length} questions · ${esc(d.made.kind)} · ${esc(d.made.subject)}</p>` + d.made.questions.map(q => `<div class="card dr-q"><span class="pill steel">${esc(q.id)} · ${esc(q.topic)} · ${esc(q.type)}</span><p>${esc(q.prompt)}</p>
      ${q.type === 'num' ? `<input id="ans-${esc(q.id)}" class="input mono" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" placeholder="One number">` : `<textarea id="ans-${esc(q.id)}" class="input mono" rows="${q.type === 'sql' ? 3 : 6}" spellcheck="false" placeholder="${q.type === 'sql' ? 'One SELECT statement' : 'Your function'}"></textarea>`}</div>`).join('') +
      `<button class="btn primary" onclick="gradeDrill()">${d.busy ? 'Grading…' : 'Hand in'}</button>`;
  }
  return `<section class="hero"><span class="eyebrow">Practice lab</span><h1>Made when you ask.</h1>${pick}</section><div class="work-surface">${body}</div>`;
}
async function newDrill(){
  const d = state.drill;
  d.busy = true; d.result = null; render();
  const res = await apiPost('/api/drill/new', {kind: d.kind, subject: d.subject});
  d.busy = false; d.made = res && res.questions ? res : null; render();
}
async function gradeDrill(){
  const d = state.drill, answers = {};
  d.made.questions.forEach(q => { answers[q.id] = document.getElementById('ans-' + q.id).value; });
  d.busy = true; render();
  const res = await apiPost('/api/drill/grade', {kind: d.made.kind, subject: d.made.subject, seed: d.made.seed, answers});
  d.busy = false; if(res) d.result = res; render();
}
"""
