"""The Practice lab tab of the cockpit: a plain script string, kept out of cockpit_page.py to respect its size budget.

It talks to `/api/drill/new` and `/api/drill/grade` (see drill.py). Answers are typed into text boxes; nothing leaves
the machine."""

NAV_BUTTON = '<button class="nav" data-tab="drill"><span>Practice lab · quiz, test, exam</span><span class="mono">on demand</span></button>'

DRILL_JS = r"""
state.drill = state.drill || {made: null, result: null, kind: 'quiz', subject: 'sql', busy: false};
function renderDrill(){
  const d = state.drill, opt = (v, cur) => `<option value="${v}" ${v === cur ? 'selected' : ''}>${v}</option>`;
  const pick = `<div class="chips"><select id="dr-kind" class="input">${['quiz','test','midterm','exam'].map(v => opt(v, d.kind)).join('')}</select>
    <select id="dr-subject" class="input">${['sql','python','mixed'].map(v => opt(v, d.subject)).join('')}</select>
    <button class="btn primary" onclick="newDrill()">${d.busy ? 'Working…' : 'Create now'}</button></div>`;
  let body = '<p>Pick a kind and a subject, then create. Each drill is built fresh; misses come back first next time.</p>';
  if(d.result){
    body = `<div class="score-badge">${d.result.score}/${d.result.total} · ${d.result.percent}%</div>` + d.result.items.map((it, i) =>
      `<div class="card soft"><span class="pill ${it.ok ? 'mint' : 'clay'}">${it.ok ? 'right' : 'wrong'} · ${esc(it.topic)}</span><p>${esc(d.made.questions[i].prompt)}</p>
       ${it.ok ? '' : `<p>${esc(it.note)}</p><pre class="mono">${esc(it.correction)}</pre>`}</div>`).join('') +
      `<button class="btn primary" onclick="state.drill.result=null;state.drill.made=null;render()">New drill</button>`;
  } else if(d.made){
    body = d.made.questions.map(q => `<div class="card"><span class="pill steel">${esc(q.id)} · ${esc(q.topic)} · ${esc(q.type)}</span><p>${esc(q.prompt)}</p>
      <textarea id="ans-${esc(q.id)}" class="input mono" rows="${q.type === 'sql' ? 3 : 6}" spellcheck="false" placeholder="${q.type === 'sql' ? 'One SELECT statement' : 'Your function'}"></textarea></div>`).join('') +
      `<button class="btn primary" onclick="gradeDrill()">${d.busy ? 'Grading…' : 'Hand in'}</button>`;
  }
  return `<section class="hero"><span class="eyebrow">Practice lab</span><h1>Made when you ask.</h1>${pick}</section><div class="work-surface">${body}</div>`;
}
async function newDrill(){
  const d = state.drill; d.kind = document.getElementById('dr-kind').value; d.subject = document.getElementById('dr-subject').value;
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
