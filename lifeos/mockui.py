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
  st.textContent += `.mk-paper{max-width:76ch;padding:clamp(16px,3vw,30px);margin-bottom:14px}
.mk-eligibility{padding:10px 0;border-top:1px solid var(--hair);margin:10px 0}.mk-eligibility p{margin:5px 0}
.mk-setup-control{max-width:48ch}.mk-setup-control label{display:block;font-weight:650;margin-bottom:4px}
.mk-paper .btn,.mk-bar .btn,.mk-bar a,.mk-opt{min-height:44px}
.mk-sheet{max-width:85ch;overflow-wrap:anywhere;min-width:0}.mk-sheet .mk-part{font-family:var(--font-display);font-size:1.04rem;scroll-margin-top:118px}
.mk-jumps{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}.mk-jumps button{min-height:44px}
.mk-q textarea{font-size:1rem}.mk-history{margin-top:12px}.mk-result-focus{line-height:1.28}
.mk-grade{margin-top:9px}.mk-opt:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
@media (max-width:420px){.mk-bar{gap:6px;padding:8px}.mk-bar h2{flex-basis:100%}.mk-q{padding:10px}}`;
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
function mockDataRevision(){return typeof DATA==='undefined'?null:(DATA.live_version?.data??null);}
async function mockLoad(retry=false){
  const m = state.mock; if((m.topics && !retry) || m.loading) return; m.loading = true;
  if(retry) render();
  const revision=mockDataRevision();
  const r = await apiPost('/api/exam/topics', {}); m.loading = false;
  m.loadError=!Array.isArray(r?.topics);
  m.topics=m.loadError ? [] : r.topics;
  m.eligibility=revision===mockDataRevision()?(r?.eligibility||{}):{}; m.eligibilityAt=Date.now(); m.eligibilityRevision=revision;
  m.history=r?.history || {}; if(m.topics.length && !m.topics.includes(m.topic)) m.topic=m.topics[0]; render();
  if(retry && state.tab==='mock') document.getElementById(m.loadError?'mock-load-retry':'mock-topic')?.focus();
}
function mockPick(t){
  const m=state.mock;if(m.sheet||m.result||m.busy)return;m.topic=t;m.buildError=false;render();
  document.getElementById('mock-topic')?.focus();
}
function mockAvailability(m){
  const item=m.eligibility?.[m.topic];
  const age=Date.now()-m.eligibilityAt;
  const revision=mockDataRevision();
  return item && revision && m.eligibilityRevision===revision && Number.isFinite(m.eligibilityAt) && age>=0 && age<=300000 ? item : {state:'unknown'};
}
function mockBlocked(m){const item=mockAvailability(m);return item.state==='blocked'&&item.eligible_questions===0;}
function mockEligibility(m){
  const item=mockAvailability(m), units=item.units, lessons=item.lessons;
  const facts=[units?`${esc(units.done)} of ${esc(units.total)} ${esc(units.scope)} recorded`:null,
    lessons?`${esc(lessons.eligible)} of ${esc(lessons.total)} lessons eligible`:null,
    Number.isInteger(item.pool_questions)?`${esc(item.pool_questions)} usable bank questions`:null,
    Number.isInteger(item.eligible_questions)?`${esc(item.eligible_questions)} eligible questions`:null].filter(Boolean).join(' · ');
  const label={blocked:'Not ready to build',partial:'Partial paper available',limited:'Too few questions for this paper',
    whole:'Whole-course scope eligible',unknown:'Eligibility not confirmed'}[item.state]||'Eligibility not confirmed';
  const blocked=item.basis==='served'?'No eligible questions yet. Check recorded lessons and the mapped question bank.':
    'No eligible questions yet. Record only units you have actually studied, or check mapped sources.';
  const detail=item.state==='blocked'?blocked:
    item.state==='partial'?`Up to ${esc(item.paper_questions)} multiple-choice questions from eligible lessons; not a whole-course readiness result.`:
    item.state==='limited'?'There are some eligible questions, but not enough for this paper. Try Recall or refresh eligibility.':
    item.state==='whole'?(item.mini?'Mini quiz only; not a whole-course readiness result.':
      'A full paper is possible when the question bank supports all required parts; otherwise it is practice.'):
    'Refresh eligibility or try building. The server will check again before creating a paper.';
  const checkpoint=item.checkpoint_locked?' Database Unit 2 is excluded until the Unit 1 checkpoint reaches 90/100.':'';
  const starts=item.starts_later?` Covered-unit review starts ${esc(item.starts_later)}.`:'';
  return `<section class="mk-eligibility"><div id="mock-eligibility" role="status" aria-live="polite"><b>${label}</b>
    ${facts?`<p>${facts}. Course coverage is not a mastery score.</p>`:''}<p>${detail}${checkpoint}${starts}</p></div>
    <div class="chips"><button class="btn" onclick="state.practiceMode='recall';setTab('practice')">Coverage codes</button>
      <button class="btn" onclick="setTab('exam')">Exam Blueprint</button><button class="btn" onclick="setTab('drill')">Practice lab</button>
      <button class="btn" type="button" onclick="mockLoad(true)" ${m.loading||m.busy?'disabled':''}>Refresh eligibility</button></div></section>`;
}
async function mockBuild(){
  const m=state.mock; if(m.busy || m.sheet || m.result || mockBlocked(m) || !m.topics?.includes(m.topic)) return; m.busy=true; m.buildError=false; render();
  const r = await apiPost('/api/exam/new', {topic: m.topic}); m.busy=false; m.buildError=!r;
  if(r){ m.sheet=r; m.picks={}; m.result=null; m.endAt=Date.now()+r.minutes*60000; m.startedAt=Date.now(); m.sure={}; mockTick(); mockSave(); }
  render();
  if(state.tab==='mock') document.getElementById(r?'mock-sheet-title':'mock-build')?.focus();
}
function mockSet(n, v, redraw){
  state.mock.picks[n] = v; mockSave(); const q = document.getElementById('mq-' + n);
  if(q) q.classList.toggle('done', !!String(v).trim());
  const c = document.getElementById('mk-count'); if(c) c.textContent = mockAnswered() + ' of ' + state.mock.sheet.items.length + ' answered';
  if(redraw) document.querySelectorAll('#mq-' + n + ' .mk-opt').forEach(b => {const pressed=b.dataset.l===v; b.classList.toggle('on',pressed); b.setAttribute('aria-pressed',String(pressed));});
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
  if(r){ m.result=r; clearInterval(m.timer); mockSave(); } render();
  if(state.tab==='mock') document.getElementById(r?'mock-result-title':'mock-mark')?.focus();
}
function mockItem(it){
  const pts = `<span class="mk-pts">${it.points} pt</span>`;
  let body;
  if(it.kind === 'mc') body = `<div class="mk-opts">${Object.entries(it.options).map(([l, t]) => `<button class="mk-opt ${state.mock.picks[it.n] === l ? 'on' : ''}" data-l="${l}" aria-pressed="${state.mock.picks[it.n] === l}" onclick="mockSet(${it.n},'${l}',true)"><b>${l}</b><span>${esc(t)}</span></button>`).join('')}</div>`;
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
  const resultTitle={mini:'Mini quiz',practice:'Multiple-choice practice'}[r.mode] || 'Mock exam';
  return `<section class="hero"><span class="eyebrow">${resultTitle} · marked</span>${typeof r.grade==='number' ? `<div class="mk-grade">${r.grade.toFixed(1)}</div>` : '<p>Practice result · indicative format</p>'}<h1 class="mk-result-focus" id="mock-result-title" tabindex="-1">${r.points} of ${r.max} points · ${r.percent}%</h1><p>${esc(mockTimeReview(r))} Sure and wrong: <b>${r.calibration ? r.calibration.sure_wrong : 0}</b> · unsure and right: <b>${r.calibration ? r.calibration.unsure_right : 0}</b>. Written answers are marked by your own concept keywords: read the master solution for depth.</p></section>
  <section class="card"><div class="mk-bars">${bars}</div></section>
  <section class="card"><span class="eyebrow">What to fix</span>${lines ? `<ul class="list">${lines}</ul>` : '<p>Nothing to fix.</p>'}
  <p>${r.to_recall ? r.to_recall + ' missed question(s) were added to the recall pool.' : 'No new questions were added to your rounds.'}</p>
  <div class="chips"><button class="btn primary" onclick="setTab('drill')">Practice lab</button><button class="btn" onclick="state.mock.sheet=null;state.mock.result=null;mockSave();render()">Another mock</button></div></section>${mockRepairReview(r)}${mockRebuildShelf()}`;
}
function mockTrend(m){
  const rows = Object.entries(m.history || {}).map(([t, v]) => `<div class="mk-bar2"><span>${esc(t)}</span><div class="mk-track"><div class="mk-fill" style="width:${v[v.length - 1].percent}%"></div></div><b>${v.map(x => x.percent + '%').join(' → ')}</b></div>`).join('');
  return rows ? `<span class="eyebrow">Your mocks so far</span><div class="mk-bars">${rows}</div>` : '';
}
function mockSetup(m,live){
  if(!live) return '<p>This saved copy cannot start a mock. Open the live Cockpit to choose a topic.</p>';
  if(m.loading || !m.topics) return '<p role="status">Loading topics…</p>';
  if(m.loadError) return '<p role="status">Could not load mock topics. Your saved work is unchanged.</p><button class="btn primary" id="mock-load-retry" onclick="mockLoad(true)">Try loading again</button>';
  if(!m.topics.length) return '<p>No mock topics are available. Try a verified recall question or read a source instead.</p><a class="btn primary" href="#practice">Go to Recall</a>';
  const options=m.topics.map(t=>`<option value="${esc(t)}"${t===m.topic?' selected':''}>${esc(typeof nice==='function' ? nice(t) : t)}</option>`).join('');
  return `<div class="mk-setup-control"><label for="mock-topic">Choose a topic</label><select class="input" id="mock-topic" aria-describedby="mock-eligibility"
      onchange="mockPick(this.value)">${options}</select>
    ${mockEligibility(m)}<p>Allow the full sitting if you can. The clock starts when the paper opens.</p>
    ${m.buildError?'<p role="status">The paper did not open. You can try again.</p>':''}
    <button class="btn primary" id="mock-build" aria-describedby="mock-eligibility" onclick="mockBuild()"
      ${m.busy||mockBlocked(m)?'disabled':''}>${m.busy?'Building…':'Build a mock exam'}</button></div>`;
}
function mockJump(part){
  const heading=document.getElementById('mock-part-'+part);
  if(heading){ heading.scrollIntoView({block:'start'}); heading.focus({preventScroll:true}); }
}
function renderMock(){
  mockStyle();const m=state.mock, live=(typeof location==='undefined'||location.protocol!=='file:')&&
    (typeof DATA==='undefined'||DATA.snapshot?.kind!=='saved')&&(typeof WRITE_NONCE==='undefined'||!!WRITE_NONCE);
  if(live){mockLoad();mockRestore();}
  if(m.result) return mockResult(m.result);
  if(m.sheet){
    const parts = [['mc','Part A · multiple choice'],['sql','Part B · SQL'],['written','Part C · written']]
      .filter(([kind])=>m.sheet.items.some(item=>item.kind===kind));
    const body = parts.map(([kind,label])=>`<section aria-labelledby="mock-part-${kind}"><h2 class="mk-part" id="mock-part-${kind}" tabindex="-1">${label}</h2>` +
      m.sheet.items.filter(item=>item.kind===kind).map(mockItem).join('')+'</section>').join('');
    const left=Math.max(0,Math.round((m.endAt-Date.now())/1000));
    const clock=String(Math.floor(left/60)).padStart(2,'0')+':'+String(left%60).padStart(2,'0');
    const sheetTitle={mixed:'Mixed mock paper', mini:'Mini quiz', practice:'Multiple-choice practice'}[m.sheet.mode] || 'Timed paper';
    return `<div class="mk-sheet"><header class="page-heading"><div><p class="mono">${esc(m.sheet.topic)} · ${m.sheet.total} points · ${m.sheet.minutes} minutes</p><h1 id="mock-sheet-title" tabindex="-1">${sheetTitle}</h1><p>${m.sheet.assumed?'Practice format and timing are indicative. ':''}No notes, no AI. Feedback stays hidden until you submit.</p></div></header>
      <div class="mk-bar"><span class="mk-clock" id="mk-clock" role="timer" aria-label="Time remaining">${clock}</span><span id="mk-count">${mockAnswered()} of ${m.sheet.items.length} answered</span><button class="btn primary" id="mock-mark" onclick="mockMark()" ${m.busy?'disabled':''}>${m.busy?'Marking…':'Mark it'}</button></div>
      <nav class="mk-jumps" aria-label="Jump to paper section">${parts.map(([kind,label])=>`<button class="btn" onclick="mockJump('${kind}')">${label}</button>`).join('')}</nav>${body}</div>`;
  }
  return `<header class="page-heading"><div><p class="mono">One timed sitting, then one fix</p><h1>Mock exam</h1></div></header>
    <section class="card mk-paper"><h2>Start a timed paper</h2>${mockSetup(m,live)}</section>
    ${m.history && Object.keys(m.history).length ? `<details class="card quiet-details mk-history"><summary>Past mock scores</summary>${mockTrend(m)}</details>` : ''}${mockRebuildShelf()}`;
}
"""
