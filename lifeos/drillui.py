"""The Practice lab tab of the cockpit: a plain script string, kept out of cockpit_page.py to respect its size budget.

It talks to `/api/drill/new` and `/api/drill/grade` (see drill.py). Answers are typed into text boxes; nothing leaves
the machine. The `choose` format (see quizbank.py) shows options A to D to tap; it uses `/api/choice/new` and `/api/choice/grade`."""

NAV_BUTTON = '<button class="nav" data-tab="drill"><span>Practice lab · quiz, test, exam</span><span class="mono">on demand</span></button>'

DRILL_JS = r"""
state.drill = state.drill || {made: null, result: null, kind: 'quiz', subject: 'sql', busy: false, format: 'type', choice: null, picks: {}, cresult: null};
function drillStyle(){
  if(typeof document === 'undefined' || document.getElementById('drill-css')) return;
  const st = document.createElement('style'); st.id = 'drill-css';
  st.textContent = `.dr-pick{display:grid;gap:14px;margin-top:6px}.dr-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.dr-row small{min-width:64px;color:var(--faint);font:.7rem var(--font-mono)}.dr-chip{border:1px solid var(--line);background:transparent;color:var(--mute);border-radius:999px;padding:9px 16px;font-size:.86rem;cursor:pointer}.dr-chip:hover{border-color:var(--blue);color:var(--text)}.dr-chip.on{border-color:var(--blue);background:color-mix(in srgb,var(--blue) 12%,transparent);color:var(--text);font-weight:700}.dr-q{display:grid;gap:10px}`;
  document.head.appendChild(st);
}
function drillDraftKey(d,id,mode='answer'){
  const m=d.made;return ['drill',mode,m.kind,m.subject,m.seed,d.generation||'',id].join(':');
}
function pickDrill(field,v){if(state.drill.busy)return;state.drill[field]=v;if(field==='subject')state.drill.topic='';render();}
function renderDrill(){
  drillStyle();
  const d = state.drill, chip = (field, v) => `<button class="dr-chip ${v === d[field] ? 'on' : ''}" aria-pressed="${v === d[field]}" onclick="pickDrill('${field}','${v}')">${v}</button>`;
  const live=(typeof location==='undefined'||location.protocol!=='file:')&&
    (typeof DATA==='undefined'||DATA.snapshot?.kind!=='saved')&&(typeof WRITE_NONCE==='undefined'||!!WRITE_NONCE);
  const pick = `<div class="dr-pick"><div class="dr-row"><small>kind</small>${['quiz','test','midterm','exam'].map(v => chip('kind', v)).join('')}</div>
    <div class="dr-row"><small>subject</small>${['sql','python','mixed','neural','vision','robotics','cloud'].map(v => chip('subject', v)).join('')}</div>
    <div class="dr-row"><small>format</small>${['type','choose'].map(v => chip('format', v)).join('')}</div>
    <div class="dr-row"><button class="btn primary" onclick="${d.format === 'choose' ? 'newChoice()' : 'newDrill()'}" ${live ? '' : 'disabled'}>${d.busy ? 'Working…' : 'Create now'}</button></div></div>`;
  if(d.format === 'choose') return `<section class="hero"><span class="eyebrow">Practice lab</span><h1>Practice lab</h1><p class="lead">Tap the right one.</p>${pick}</section><div class="work-surface">${renderChoice(live)}</div>`;
  let body = `<p class="empty">${live ? 'Pick a kind and a subject, then create. Each drill is built fresh; misses come back first next time.' : 'This page is an export. Creating a drill needs the live Cockpit. Open it from your computer.'}</p>`;
  if(d.result){
    const wrong = d.result.items.filter(it => !it.ok);
    const topics = [...new Set(wrong.map(it => it.topic))];
    body = `<div class="score-badge">${d.result.score}/${d.result.total} · ${d.result.percent}%</div>` +
      (wrong.length ? `<section class="card"><span class="eyebrow">Mistake clinic</span><h2>${wrong.length} to fix. Do them now, while the steps are fresh.</h2><p class="mono">Topics: ${topics.map(esc).join(' · ')}</p></section>` : `<section class="card"><span class="eyebrow">Mistake clinic</span><h2>Nothing to fix.</h2></section>`) +
      d.result.items.map((it, i) => {
        const fixed = (d.fixed || {})[it.id], q = d.made.questions[i];
        return `<div class="card soft"><span class="pill ${it.ok || fixed ? 'mint' : 'clay'}">${it.ok ? 'right' : fixed ? 'fixed on retry' : 'wrong'} · ${esc(it.topic)}</span><p>${esc(q.prompt)}</p>
       ${it.ok ? '' : `<p class="mono">Your answer</p><pre class="mono">${esc(it.your || '(blank)')}</pre><p class="mono">Reference</p><pre class="mono">${esc(it.correction)}</pre>
       ${fixed ? '' : `<div class="dr-row">${q.type === 'python' ? `<textarea id="retry-${esc(it.id)}" data-draft-key="${esc(drillDraftKey(d,it.id,'retry'))}" class="input mono" rows="5" spellcheck="false" placeholder="Try it again without looking"></textarea>` : `<input id="retry-${esc(it.id)}" data-draft-key="${esc(drillDraftKey(d,it.id,'retry'))}" class="input mono" type="text" autocomplete="off" spellcheck="false" placeholder="Try it again without looking">`}<button class="btn" onclick="retryDrill('${esc(it.id)}')">Retry</button></div>`}`}</div>`;
      }).join('') +
      `<button class="btn primary" onclick="state.drill.result=null;state.drill.made=null;state.drill.fixed={};render()">New drill</button>`;
  } else if(d.made){
    body = `<p class="mono">${d.made.questions.length} questions · ${esc(d.made.kind)} · ${esc(d.made.subject)}</p>` + d.made.questions.map(q => `<div class="card dr-q"><span class="pill steel">${esc(q.id)} · ${esc(q.topic)} · ${esc(q.type)}</span><p>${esc(q.prompt)}</p>
      ${q.type === 'num' ? `<input id="ans-${esc(q.id)}" data-draft-key="${esc(drillDraftKey(d,q.id))}" ${d.busy?'readonly':''} class="input mono" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" placeholder="One number">` : `<textarea id="ans-${esc(q.id)}" data-draft-key="${esc(drillDraftKey(d,q.id))}" ${d.busy?'readonly':''} class="input mono" rows="${q.type === 'sql' ? 3 : 6}" spellcheck="false" placeholder="${q.type === 'sql' ? 'One SELECT statement' : 'Your function'}"></textarea>`}</div>`).join('') +
      `<button class="btn primary" onclick="gradeDrill()" ${d.busy?'disabled':''}>${d.busy ? 'Grading…' : 'Hand in'}</button>`;
  }
  return `<section class="hero"><span class="eyebrow">Practice lab</span><h1>Practice lab</h1>${pick}</section><div class="work-surface">${body}</div>`;
}
function pickChoice(i, j){ const d = state.drill; if(d.busy)return; d.picks[d.choice.questions[i].qid] = d.choice.questions[i].options[j]; render(); }
function renderChoice(live){
  const d = state.drill, c = d.choice, r = d.cresult;
  if(r && r.error) return `<p class="empty">${esc(r.error)}</p><button class="btn primary" onclick="state.drill.cresult=null;state.drill.choice=null;state.drill.picks={};render()">New quiz</button>`;
  if(r) return `<div class="score-badge">${r.score}/${r.total} · ${r.percent}%</div>` + r.items.map(it => `<div class="card soft"><span class="pill ${it.ok ? 'mint' : 'clay'}">${it.ok ? 'right' : 'wrong'} · ${esc(it.topic)}</span><p>${esc(it.prompt)}</p>${it.ok ? '' : `<p class="mono">Your answer</p><pre class="mono">${esc(it.your || '(none)')}</pre><p class="mono">Right answer</p><pre class="mono">${esc(it.correction)}</pre><p>${esc(it.why)}</p>`}</div>`).join('') +
    `<button class="btn primary" onclick="state.drill.cresult=null;state.drill.choice=null;state.drill.picks={};render()">New quiz</button>`;
  if(!c) return `<p class="empty">${live ? 'Pick a kind and a topic, then create. Each question has four options; tap one.' : 'This page is an export. Creating a quiz needs the live Cockpit. Open it from your computer.'}</p>`;
  return `<p class="mono">${c.fallback ? 'No tap questions for that topic yet, so this is a mixed quiz. ' : ''}${c.questions.length} questions · tap one option each</p>` + c.questions.map((q, i) => `<div class="card dr-q"><span class="pill steel">${esc(q.id)} · ${esc(q.topic)}</span><p>${esc(q.prompt)}</p><div class="dr-row" role="radiogroup" aria-label="${esc(q.id)}">${q.options.map((o, j) => `<button class="dr-chip ${d.picks[q.qid] === o ? 'on' : ''}" role="radio" aria-checked="${d.picks[q.qid] === o}" onclick="pickChoice(${i},${j})">${'ABCD'[j]}) ${esc(o)}</button>`).join('')}</div></div>`).join('') +
    `<button class="btn primary" onclick="gradeChoice()" ${d.busy?'disabled':''}>${d.busy ? 'Grading…' : 'Hand in'}</button>`;
}
function startNext(topic, part){
  // Suggested practice is a return, not a destructive reset of an unfinished session.
  const existing=typeof activePracticeTargets==='function'?activePracticeTargets(state)[0]:null;
  if(existing){returnToPracticeTarget(existing);return;}
  if(typeof todayActiveCandidates==='function'&&todayActiveCandidates(new Date()).length){
    toast('Return to open work before starting new practice.');return;
  }
  if(part === 'B'){ const d0 = state.drill; d0.kind = 'quiz'; d0.format = 'type'; d0.subject = 'sql'; d0.topic = ''; setTab('drill'); return; }
  if(part === 'C'){ setTab('mock'); return; }
  const d = state.drill; d.kind = 'quiz'; d.format = 'choose'; d.cresult = null;
  d.subject = ['sql','python','neural','vision','robotics','cloud'].includes(topic) ? topic : 'mixed';
  d.topic = String(topic || '').slice(0, 20); setTab('drill'); newChoice();
}
async function newChoice(){
  const d = state.drill;if(d.busy)return;
  d.busy = true; d.cresult = null; d.picks = {}; render();
  const res = await apiPost('/api/choice/new', {kind: d.kind, topic: d.topic || (['sql', 'python'].includes(d.subject) ? d.subject : '')});
  d.busy = false; d.choice = res && res.questions ? res : null; render();
}
async function gradeChoice(){
  const d = state.drill;if(d.busy||!d.choice||d.cresult)return;
  d.busy = true; render();
  const res = await apiPost('/api/choice/grade', {answers: d.picks, proofs: Object.fromEntries(d.choice.questions.map(q => [q.qid, q.proof]))});
  d.busy = false; if(res) d.cresult = res; render();
}
async function newDrill(){
  const d = state.drill;if(d.busy)return;
  d.busy = true; d.result = null; render();
  const res = await apiPost('/api/drill/new', {kind: d.kind, subject: d.subject});
  d.busy=false;d.made=res&&res.questions?res:null;if(d.made)d.generation=localAttemptId();render();
}
async function retryDrill(id){
  const d = state.drill, el = document.getElementById('retry-' + id);
  const res = await apiPost('/api/drill/retry', {kind: d.made.kind, subject: d.made.subject, seed: d.made.seed, qid: id, answer: el ? el.value : '', weak: d.result.weak || []});
  if(!res) return;
  if(res.ok){ d.fixed = Object.assign({}, d.fixed, {[id]: true}); toast('Fixed. That one is yours now.'); }
  else toast(res.note || 'Not yet. Compare with the reference and try again.');
  render();
}
async function gradeDrill(){
  const d=state.drill,made=d.made,answers={};
  if(d.busy||!made||d.result)return;
  for(const q of made.questions){
    const f=document.getElementById('ans-'+q.id);
    if(!f||draftKey(f)!==drillDraftKey(d,q.id)){toast('Open the current drill before grading.');return;}
    answers[q.id]=f.value;
  }
  d.busy=true;
  const pending=apiPost('/api/drill/grade',{kind:made.kind,subject:made.subject,seed:made.seed,answers},
    false,Object.keys(answers).map(id=>'ans-'+id));
  render();const res=await pending;
  d.busy=false;if(res&&d.made===made)d.result=res;render();
}

"""
