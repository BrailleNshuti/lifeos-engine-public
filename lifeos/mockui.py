"""The Mock exam tab of the cockpit: a plain script string, kept out of cockpit_page.py (size budget).

Pick a topic, build a 90-point sheet (`/api/exam/new`), answer it against a countdown, mark it (`/api/exam/mark`). The key stays on
the server. Typing never re-renders the page, so no answer is lost; only the clock and the answered counter update."""

NAV_BUTTON = '<button class="nav" data-tab="mock"><span>Mock exam</span><span class="mono">timed</span></button>'

MOCK_JS = r"""
state.mock = state.mock || {history: {}, sure: {}, startedAt: 0, topics: null, topic: 'database', sheet: null, picks: {}, result: null, busy: false, endAt: 0, timer: null};
function mockStyle(){
  if(typeof document === 'undefined' || document.getElementById('mock-css')) return;
  const st = document.createElement('style'); st.id = 'mock-css';
  st.textContent = `.mk-bar{position:sticky;top:0;z-index:5;display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap;padding:10px 14px;margin:0 0 14px;border:1px solid var(--line);border-radius:14px;background:var(--paper)}
.mk-clock{font:700 1.5rem var(--font-mono)}.mk-clock.low{color:var(--red)}.mk-part{margin:26px 0 8px;font:700 .8rem var(--font-mono);color:var(--mute)}
.mk-q{border:1px solid var(--hair);border-radius:14px;padding:14px 16px;margin:10px 0;background:color-mix(in srgb,var(--paper) 94%,var(--blue))}.mk-q.done{border-color:var(--moss)}
.mk-q h3{margin:0 0 8px;font-size:.96rem;line-height:1.5}.mk-pts{font:.72rem var(--font-mono);color:var(--faint);margin-left:8px}
.mk-opts{display:grid;gap:8px}.mk-opt{display:flex;gap:10px;align-items:flex-start;text-align:left;border:1px solid var(--line);background:transparent;color:var(--text);border-radius:12px;padding:10px 12px;cursor:pointer;font-size:.9rem}
.mk-opt b{min-width:1.4em}.mk-opt:hover{border-color:var(--blue)}.mk-opt.on{border-color:var(--blue);background:color-mix(in srgb,var(--blue) 14%,transparent);font-weight:650}
.mk-q pre{white-space:pre-wrap;font:.82rem var(--font-mono);margin:6px 0 10px}.mk-q textarea{width:100%;min-height:110px}
.mk-bars{display:grid;gap:10px;margin:14px 0}.mk-bar2{display:grid;grid-template-columns:150px 1fr 80px;gap:10px;align-items:center;font-size:.9rem}.mk-track{height:12px;border-radius:99px;background:var(--hair);overflow:hidden}.mk-fill{height:100%;background:var(--moss)}
.mk-grade{font:800 3.2rem var(--font-display);line-height:1}@media (max-width:600px){.mk-bar2{grid-template-columns:100px 1fr 64px}}`;
  document.head.appendChild(st);
}
function mockSave(){
  try{ const m = state.mock; if(m.result) sessionStorage.setItem('lifeos-mock', JSON.stringify({result: m.result})); else if(m.sheet) sessionStorage.setItem('lifeos-mock', JSON.stringify({sheet: m.sheet, picks: m.picks, endAt: m.endAt, startedAt: m.startedAt, sure: m.sure})); else sessionStorage.removeItem('lifeos-mock'); }catch(e){}
}
function mockRestore(){
  try{
    const m = state.mock; if(m.sheet || m.restored) return; m.restored = true;
    const s = JSON.parse(sessionStorage.getItem('lifeos-mock') || 'null');
    if(s && s.result){ m.result = s.result; return; }
    if(s && s.sheet){ m.sheet = s.sheet; m.picks = s.picks || {}; m.endAt = s.endAt || 0; m.startedAt = s.startedAt || 0; m.sure = s.sure || {}; mockTick(); }
  }catch(e){}
}
async function mockLoad(){
  const m = state.mock; if(m.topics || m.loading) return; m.loading = true;
  const r = await apiPost('/api/exam/topics', {}); m.loading = false;
  m.topics = r ? r.topics : []; m.history = r && r.history ? r.history : {}; if(m.topics.length && !m.topics.includes(m.topic)) m.topic = m.topics[0]; render();
}
function mockPick(t){ state.mock.topic = t; render(); }
async function mockBuild(){
  const m = state.mock; if(m.busy) return; m.busy = true; render();
  const r = await apiPost('/api/exam/new', {topic: m.topic}); m.busy = false;
  if(r){ m.sheet = r; m.picks = {}; m.result = null; m.endAt = Date.now() + r.minutes * 60000; m.startedAt = Date.now(); m.sure = {}; mockTick(); mockSave(); }
  render();
}
function mockSet(n, v, redraw){
  state.mock.picks[n] = v; mockSave(); const q = document.getElementById('mq-' + n);
  if(q) q.classList.toggle('done', !!String(v).trim());
  const c = document.getElementById('mk-count'); if(c) c.textContent = mockAnswered() + ' of ' + state.mock.sheet.items.length + ' answered';
  if(redraw) document.querySelectorAll('#mq-' + n + ' .mk-opt').forEach(b => b.classList.toggle('on', b.dataset.l === v));
}
function mockAnswered(){ return Object.values(state.mock.picks).filter(v => String(v).trim()).length; }
function mockTick(){
  const m = state.mock; clearInterval(m.timer);
  m.timer = setInterval(() => {
    const el = document.getElementById('mk-clock'); if(!m.sheet || m.result){ clearInterval(m.timer); return; }
    const left = Math.max(0, Math.round((m.endAt - Date.now()) / 1000));
    if(el){ el.textContent = String(Math.floor(left / 60)).padStart(2, '0') + ':' + String(left % 60).padStart(2, '0'); el.classList.toggle('low', left < 600); }
    if(left === 0){ clearInterval(m.timer); toast('Time is up. Mark it, or keep going and note the overrun.'); }
  }, 1000);
}
async function mockMark(){
  const m = state.mock; if(m.busy) return;
  const open = m.sheet.items.length - mockAnswered();
  if(open && !confirm(open + ' question(s) are empty and score 0. Mark it now?')) return;
  m.busy = true; render();
  const r = await apiPost('/api/exam/mark', {id: m.sheet.id, answers: m.picks, sure: m.sure, elapsed: Math.round((Date.now() - (m.startedAt || Date.now())) / 1000)}); m.busy = false;
  if(r){ m.result = r; clearInterval(m.timer); mockSave(); } render();
}
function mockItem(it){
  const pts = `<span class="mk-pts">${it.points} pt</span>`;
  let body;
  if(it.kind === 'mc') body = `<div class="mk-opts">${Object.entries(it.options).map(([l, t]) => `<button class="mk-opt ${state.mock.picks[it.n] === l ? 'on' : ''}" data-l="${l}" onclick="mockSet(${it.n},'${l}',true)"><b>${l}</b><span>${esc(t)}</span></button>`).join('')}</div>`;
  else body = `<pre>${esc(it.text.split('\n').slice(1).join('\n'))}</pre><textarea class="input mono" spellcheck="false" aria-label="Answer to question ${it.n}" placeholder="${it.kind === 'sql' ? 'Write your SQL here' : 'Write your answer in your own words'}" oninput="mockSet(${it.n},this.value)">${esc(state.mock.picks[it.n] || '')}</textarea>`;
  const head = it.kind === 'mc' ? it.text : it.text.split('\n')[0];
  const sure = it.kind === 'mc' ? `<label class="mk-pts"><input type="checkbox" ${state.mock.sure[it.n] ? 'checked' : ''} onchange="state.mock.sure[${it.n}]=this.checked;mockSave()"> I am sure</label>` : '';
  return `<div class="mk-q ${String(state.mock.picks[it.n] || '').trim() ? 'done' : ''}" id="mq-${it.n}"><h3>${it.n}. ${esc(head)}${pts}</h3>${body}${sure}</div>`;
}
function mockTimeReview(r){
  const review = r.time_review;
  if(!review || !review.recorded) return 'Timing was not recorded.';
  const used = Math.ceil(review.elapsed_seconds / 60);
  if(review.overtime_seconds) return `Used ${used} min with ${review.limit_minutes} min allowed. Practise stopping on time.`;
  return `Used ${used} of ${review.limit_minutes} min.`;
}
function mockRebuildRows(){
  const raw=readStudioRecord('sql_rebuilds');
  return Array.isArray(raw?.rows) ? raw.rows : [];
}
function mockSaveRebuild(button){
  const r=state.mock.result, f=r?.sql_repairs?.find(x=>x.question===Number(button.dataset.rebuildQuestion));
  if(!f) return;
  const row={key:JSON.stringify([r.topic,f.question,f.rebuild_on,f.skill]), skill:f.skill, due:f.rebuild_on, prompt:f.rebuild, proof:''};
  const rows=mockRebuildRows();
  if(!rows.some(x=>x.key===row.key)) writeStudioRecord('sql_rebuilds',{rows:[row,...rows].slice(0,20)});
  const saved=mockRebuildRows().some(x=>x.key===row.key);
  const note=button.parentElement.querySelector('[data-rebuild-note]');
  if(note) note.textContent=saved ? 'Saved on this device for '+row.due+'.' : 'This browser could not save the practice.';
  if(saved) button.disabled=true;
}
function mockFinishRebuild(form){
  const rows=mockRebuildRows(), row=rows[Number(form.dataset.rebuildIndex)];
  const proof=String(new FormData(form).get('proof')||'').trim().slice(0,300);
  if(!row || row.proof || !proof || row.due>isoLocal(new Date())) return false;
  writeStudioRecord('sql_rebuilds',{rows:rows.map(x=>x.key===row.key?{...x,proof}:x)});
  const saved=mockRebuildRows().find(x=>x.key===row.key)?.proof===proof;
  if(saved) render();
  else form.querySelector('[role=status]').textContent='This browser could not save your note.';
  return false;
}
function mockRebuildShelf(){
  const rows=mockRebuildRows(), today=isoLocal(new Date());
  if(!rows.length) return '';
  const items=rows.map((r,i)=>{
    const unlocked=r.due<=today;
    return `<li><strong>${esc(r.skill)}</strong> · <time datetime="${esc(r.due)}">${esc(r.due)}</time>
      ${unlocked ? `<p>${esc(r.prompt)}</p>` : '<p>Opens on the review day.</p>'}
      ${r.proof ? `<p>Your note: ${esc(r.proof)}</p>` : unlocked ? `<form class="stack" data-rebuild-index="${i}" onsubmit="return mockFinishRebuild(this)">
      <label>What did you predict, run and verify independently?<textarea class="input" name="proof" maxlength="300" required></textarea></label>
      <button class="btn" type="submit">Keep my evidence</button><small role="status"></small></form>` : ''}</li>`;
  }).join('');
  return `<section class="card"><h2>Rebuild without AI</h2><p>Start in a blank terminal. These notes stay on this device and are not an automatic grade.</p><ul class="list">${items}</ul></section>`;
}
function mockRepairReview(r){
  const steps = ((r.time_review || {}).steps || []).map(s => `<li><strong>${esc(s.part)}</strong> (${s.points}/${s.max}): ${esc(s.next)}</li>`).join('');
  const repairs = (r.sql_repairs || []).map(f => `<details class="quiet-details"><summary>Question ${f.question}: ${esc(f.skill)} regression fixture</summary>
    <p>${esc(f.prompt)}</p><pre>${esc(f.setup)}</pre><details><summary>Check after trying</summary><p>${esc(f.check)}</p></details>
    <p><strong>Reconstruct on ${esc(f.rebuild_on)}</strong>. Start without the old fixture or answer.</p><div><button class="btn" type="button" data-rebuild-question="${f.question}" onclick="mockSaveRebuild(this)">Save reconstruction practice</button> <small data-rebuild-note role="status"></small></div></details>`).join('');
  return steps || repairs ? `<section class="card"><span class="eyebrow">From paper to practice</span><h2>Repair one missed step</h2>
    ${steps ? '<ul class="list">' + steps + '</ul>' : ''}${repairs}</section>` : '';
}
function mockResult(r){
  const bars = Object.entries(r.parts).map(([k, v]) => { const pct = v[1] ? Math.round(100 * v[0] / v[1]) : 0; return `<div class="mk-bar2"><span>${esc(k)}</span><div class="mk-track"><div class="mk-fill" style="width:${pct}%"></div></div><b>${v[0]}/${v[1]}</b></div>`; }).join('');
  const lines = r.lines.map(l => `<li>${esc(l)}</li>`).join('');
  return `<section class="hero"><span class="eyebrow">Mock exam · marked</span><div class="mk-grade">${r.grade.toFixed(1)}</div><h1>${r.points} of ${r.max} points · ${r.percent}%</h1><p>${esc(mockTimeReview(r))} Sure and wrong: <b>${r.calibration ? r.calibration.sure_wrong : 0}</b> · unsure and right: <b>${r.calibration ? r.calibration.unsure_right : 0}</b>. Written answers are marked by your own concept keywords: read the master solution for depth.</p></section>
  <section class="card"><div class="mk-bars">${bars}</div></section>
  <section class="card"><span class="eyebrow">What to fix</span>${lines ? `<ul class="list">${lines}</ul>` : '<p>Nothing to fix.</p>'}
  <p>${r.to_recall ? r.to_recall + ' missed question(s) come back in your Telegram rounds.' : 'No new questions were added to your rounds.'}</p>
  <div class="chips"><button class="btn primary" onclick="setTab('drill')">Practice lab</button><button class="btn" onclick="state.mock.sheet=null;state.mock.result=null;mockSave();render()">Another mock</button></div></section>${mockRepairReview(r)}${mockRebuildShelf()}`;
}
function mockTrend(m){
  const rows = Object.entries(m.history || {}).map(([t, v]) => `<div class="mk-bar2"><span>${esc(t)}</span><div class="mk-track"><div class="mk-fill" style="width:${v[v.length - 1].percent}%"></div></div><b>${v.map(x => x.percent + '%').join(' → ')}</b></div>`).join('');
  return rows ? `<span class="eyebrow">Your mocks so far</span><div class="mk-bars">${rows}</div>` : '';
}
function renderMock(){
  mockStyle(); const m = state.mock, live = typeof location === 'undefined' || location.protocol !== 'file:';
  if(live) mockLoad();
  mockRestore();
  if(m.result) return mockResult(m.result);
  if(m.sheet){
    const parts = [['mc', 'Part A · multiple choice'], ['sql', 'Part B · SQL'], ['written', 'Part C · written']];
    const body = parts.map(([k, label]) => { const its = m.sheet.items.filter(i => i.kind === k); return its.length ? `<div class="mk-part">${label}</div>` + its.map(mockItem).join('') : ''; }).join('');
    return `<div class="mk-bar"><span class="mk-clock" id="mk-clock">--:--</span><span id="mk-count">${mockAnswered()} of ${m.sheet.items.length} answered</span><button class="btn primary" onclick="mockMark()">${m.busy ? 'Marking…' : 'Mark it'}</button></div>
      <section class="hero"><span class="eyebrow">${esc(m.sheet.topic)} · ${m.sheet.total} points · ${m.sheet.minutes} minutes</span><h1>No notes, no AI, no feedback until you mark.</h1></section>${body}`;
  }
  if(typeof drillStyle === 'function') drillStyle();
  const chips = (m.topics || []).map(t => `<button class="dr-chip ${t === m.topic ? 'on' : ''}" aria-pressed="${t === m.topic}" onclick='mockPick(${esc(JSON.stringify(t))})'>${esc(t)}</button>`).join('');
  return `<section class="hero"><span class="eyebrow">Mock exam</span><h1>Mock exam</h1><p>One sheet, one clock, one mark. Missed questions go to Recall and to your phone.</p></section>
    <section class="card"><div class="dr-row">${chips || '<span class="empty">' + (live ? 'Loading topics…' : 'Open the live Cockpit to load topics') + '</span>'}</div>
    ${mockTrend(m)}
    <p><button class="btn primary" onclick="mockBuild()" ${live && m.topics ? '' : 'disabled'}>${m.busy ? 'Building…' : 'Build a mock exam'}</button></p></section>${mockRebuildShelf()}`;
}
"""
