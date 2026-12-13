"""Today: the owner's own why, a quick capture box and the wins log.

The strip quotes a goal's why exactly as written and adds only numbers that are in the data. No generated pep talk."""

CAPTURE_JS = r"""
function capDay(){ const d = new Date(); return Math.floor((d - new Date(d.getFullYear(), 0, 0)) / 86400000); }
function whyStrip(day){
  const goals = (DATA.goals || []).filter(g => g.status === 'active' && g.why);
  if(!goals.length) return '';
  const g = goals[(day === undefined ? capDay() : day) % goals.length], h = (DATA.week || {}).health || {};
  const gentle = (h.sleep_avg && h.sleep_avg < 6) || (h.energy_avg && h.energy_avg <= 2);
  const facts = gentle ? 'Lighter day: one small step is enough.' : [g.title, g.days_left !== null && g.days_left >= 0 ? g.days_left + ' days to the target' : '', g.week_hours > 0 ? g.week_hours + ' h ' + g.area + ' this week' : ''].filter(Boolean).join(' · ');
  return `<section class="why-strip" aria-label="Your why"><blockquote>${esc(g.why)}</blockquote><p>${esc(facts)}</p></section>`;
}
function captureCard(){
  const c = DATA.capture || {inbox: [], wins: []};
  const inbox = c.inbox.map(x => `<li><span>${esc(x.text)}<small>${esc(x.date)}</small></span><span class="cap-act"><button class="chip" data-id="${esc(x.id)}" onclick="capTask(this.dataset.id)" aria-label="Make task: ${esc(x.text)}">Make task</button><button class="chip" data-id="${esc(x.id)}" onclick="capClear(this.dataset.id)" aria-label="Mark done: ${esc(x.text)}">Done</button></span></li>`).join('');
  const wins = c.wins.slice(0, 3).map(x => `<li><span>${esc(x.text)}<small>${esc(x.date)}</small></span></li>`).join('');
  return `<section class="card cap-card" aria-label="Capture"><form class="add-line" onsubmit="return capSubmit(event)"><input class="input" id="cap-input" name="t" maxlength="300" placeholder="Capture a thought, or log a win" aria-label="Capture"><button class="btn" type="submit" data-kind="idea">Save idea</button><button class="btn" type="button" onclick="capWin()">Log a win</button></form>${inbox ? `<ul class="cap-list">${inbox}</ul>` : ''}${wins ? `<h3 class="cap-h">Recent wins</h3><ul class="cap-list wins">${wins}</ul>` : ''}</section>`;
}
function learningCard(){
  const L = DATA.hourly_learning;
  if(!L || (!L.today && !L.last)) return '';
  const rated = (L.tracks || []).filter(t => t.answers >= 5).sort((a, b) => a.accuracy - b.accuracy);
  const weakest = rated.length && rated[0].accuracy < 60 ? rated[0].track : '';
  const chips = (L.tracks || []).map(t => `<span class="lesson-stat${t.track === weakest ? ' weak' : ''}"><b>${esc(t.track)}</b>${t.answers ? esc(t.accuracy) + '% · ' + esc(t.answers) + (t.answers === 1 ? ' answer' : ' answers') : 'No answers yet'}${t.track === weakest ? ' · weakest' : ''}</span>`).join('');
  const last = L.last ? ` · last: ${esc(L.last.title)}` : '';
  return `<section class="card cap-card" aria-label="Learning"><h2 class="sub">Learning</h2><p class="mono">${L.today} lesson${L.today === 1 ? '' : 's'} today${last}</p><div class="chips">${chips}</div></section>`;
}
function deadlineLabel(days){
  return days < 0 ? Math.abs(days) + 'd overdue' : days === 0 ? 'Today' : days === 1 ? 'Tomorrow' : 'In ' + days + ' days';
}
function applicationOpen(status){
  return !['done', 'rejected', 'offer', 'withdrawn', 'submitted'].includes(status);
}
function upcomingItems(today = isoLocal(new Date())){
  const out = [], days = iso => Math.round((Date.parse(iso) - Date.parse(today)) / 86400000);
  const validDate = iso => /^\d{4}-\d{2}-\d{2}$/.test(iso || '') && Number.isFinite(days(iso));
  const dueTasks = (DATA.tasks || []).filter(t => !['done', 'archived'].includes(t.status) && validDate(t.due));
  dueTasks.forEach(t => out.push({text: t.goal || t.id, days: days(t.due), task: t.id, detail: t.done_when, kind: 'Task deadline', hard: true}));
  const applications = DATA.applications || {};
  (applications.rows || applications.due || []).filter(a => applicationOpen(a.status)).forEach(a => {
    const remaining = validDate(a.date) ? days(a.date) : a.days_left;
    if(a.item && Number.isFinite(remaining)) out.push({text: a.item, days: remaining, detail: a.next, kind: 'Application deadline', hard: true});
  });
  (DATA.app_plan || []).filter(s => validDate(s.start_by)).forEach(s => out.push({text: s.item, detail: s.what, days: days(s.start_by), kind: 'Start by', hard: true}));
  (DATA.plan_deadlines || []).filter(d => validDate(d.date) && (d.approx || days(d.date) >= 0)).forEach(d => {
    const when = d.approx ? new Date(d.date).toLocaleDateString(undefined, {month: 'short', year: 'numeric', timeZone: 'UTC'}) : '';
    out.push({text: d.text, days: days(d.date), kind: 'Weekly plan', hard: !d.approx, when});
  });
  ((DATA.capture || {}).reminders || []).forEach(r => out.push({text: r.text, days: days(r.date), date: r.date, remind: r.id}));
  (DATA.goals || []).filter(g => g.status === 'active').forEach(g => (g.milestones || []).forEach(m => { if(!m.done && m.date) out.push({text: m.text, days: days(m.date), date: m.date, goal: g.title}); }));
  const byDays = {};
  (DATA.exam_radar || []).filter(r => r.days_left >= 0).forEach(r => (byDays[r.days_left] = byDays[r.days_left] || []).push(r.topic));
  Object.keys(byDays).forEach(d => { const t = byDays[d]; out.push({text: (t.length > 3 ? t.slice(0, 3).join(', ') + ' +' + (t.length - 3) : t.join(', ')) + (t.length > 1 ? ' (exams)' : ' (exam)'), days: Number(d), date: ''}); });
  return out.sort((a, b) => a.days - b.days || Number(!!b.hard) - Number(!!a.hard));
}
function urgentCommitment(today){
  return upcomingItems(today).find(item => item.hard && item.days <= 7);
}
function commitmentCard(item, gentle){
  if(!item) return '';
  return `<h2>${esc(item.text)}</h2><p class="commitment-meta">${esc(item.kind)} · ${deadlineLabel(item.days)}</p>${item.detail ? '<p>' + esc(item.detail) + '</p>' : ''}
    ${gentle ? '<p>Spend ten minutes on the first step, then decide what to move.</p>' : ''}
    <div>${item.task ? `<button class="btn primary" data-task="${esc(item.task)}" onclick="openTask(this.dataset.task)">Open task</button>` : item.kind === 'Application deadline' || item.kind === 'Start by' ? '<a class="btn primary" href="#applications">Open applications</a>' : '<a class="btn primary" href="#upcoming" onclick="return openUpcoming()">Open deadlines</a>'}</div>`;
}
function openUpcoming(){
  const section = document.getElementById('upcoming');
  if(section){ section.focus(); section.scrollIntoView({block: 'start'}); }
  return false;
}
function upcomingRow(item){
  const action = item.task ? `<button class="chip" data-task="${esc(item.task)}" onclick="openTask(this.dataset.task)" aria-label="Open task: ${esc(item.text)}">Open</button>` :
    item.remind ? `<button class="chip" data-id="${esc(item.remind)}" onclick="remindDone(this.dataset.id)" aria-label="Complete reminder: ${esc(item.text)}">Done</button>` : '';
  return `<li class="${item.days < 0 && !item.when ? 'late' : ''}"><span class="up-text">${esc(item.text)}${item.detail || item.kind ? '<small>' + esc([item.kind, item.detail].filter(Boolean).join(' · ')) + '</small>' : ''}</span><span class="cap-act"><b>${item.when ? esc(item.when) : deadlineLabel(item.days)}</b>${action}</span></li>`;
}
function upcomingCard(){
  const items = upcomingItems();
  const rows = items.slice(0, 5).map(upcomingRow).join('');
  const more = items.length > 5 ? `<details class="quiet-details"><summary>Show ${items.length - 5} more</summary><ul class="cap-list">${items.slice(5).map(upcomingRow).join('')}</ul></details>` : '';
  return `<section id="upcoming" tabindex="-1" class="card cap-card" aria-label="Upcoming"><h2 class="sub">Upcoming</h2>${rows ? `<ul class="cap-list">${rows}</ul>` : '<p class="empty">Nothing dated yet.</p>'}${more}<details class="quiet-details"><summary>Add a reminder</summary><form class="add-line" onsubmit="return remindSubmit(event)"><input id="reminder-text" class="input" name="t" maxlength="300" required placeholder="What to remember" aria-label="Reminder"><input id="reminder-date" class="input date" name="d" type="date" required aria-label="Reminder date"><button class="btn" type="submit">Add</button></form></details></section>`;
}
async function remindSend(date, text){
  const r = await apiPost('/api/capture', {action: 'remind', date, text});
  if(r) toast('Reminder saved');
  return r;
}
function remindSubmit(ev){
  ev.preventDefault();
  const f = ev.target.elements, date = f.d.value;
  if(date) saveDraft(f.t, async text => {
    const result = await remindSend(date, text);
    if(result) acknowledgeDraft(f.d, date);
    return result;
  });
  return false;
}
function remindDone(id){ return actOnCapture('remind_done', id, 'Reminder completed'); }
async function capSend(kind, text){
  const r = await apiPost('/api/capture', {action: 'add', kind, text});
  if(r) toast(kind === 'win' ? 'Win logged' : 'Idea saved');
  return r;
}
const pendingDrafts = new Set();
function acknowledgeDraft(input, value){
  const live = (input.id && document.getElementById(input.id)) || input;
  if(live.value === value) live.value = '';
  if(typeof state.drafts !== 'undefined' && state.drafts[input.id] === value) clearDraft(input.id);
}
async function saveDraft(input, post){
  const value = input.value, key = input.id || input;
  if(!value.trim()){ toast('Write something first.'); return; }
  if(pendingDrafts.has(key)) return;
  pendingDrafts.add(key);
  try{
    const result = await post(value.trim());
    if(result){ acknowledgeDraft(input, value); refreshState(); }
  }finally{ pendingDrafts.delete(key); }
}
function capSubmit(ev){
  ev.preventDefault();
  saveDraft(ev.target.elements.t, text => capSend('idea', text));
  return false;
}
function capWin(){
  const input = document.getElementById('cap-input');
  if(input.value.trim()) saveDraft(input, text => capSend('win', text));
  else input.focus();
}
const pendingCaptureActions = new Set();
async function actOnCapture(action, id, message){
  if(pendingCaptureActions.has(id)) return;
  pendingCaptureActions.add(id);
  try{
    const r = await apiPost('/api/capture', {action, id});
    if(r){ toast(message); await refreshState(); }
  }finally{ pendingCaptureActions.delete(id); }
}
function capClear(id){ return actOnCapture('clear', id, 'Idea marked done'); }
function capTask(id){ return actOnCapture('convert', id, 'Task created'); }
document.addEventListener('keydown', e => {
  const t = e.target, typing = t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName);
  if(e.key === 'c' && !typing && !e.metaKey && !e.ctrlKey && !e.altKey){ const i = document.getElementById('cap-input'); if(i){ e.preventDefault(); i.focus(); } }
});
"""

CAPTURE_CSS = """/* capture */
.today-cols{display:flex;flex-direction:column;gap:16px}.col-main,.col-side{display:contents}.col-main>div,.col-side>div{min-width:0}
.t-o3{order:1}.t-o1{order:2}.t-o5{order:3}.t-o4{order:4}.t-o6{order:6}.t-o7{order:7}.t-o8{order:8}.t-o9{order:9}.t-o10{order:10}
.t-o1:empty,.t-o2:empty,.t-o7:empty,.t-o9:empty{display:none}
@media (min-width:1100px){.today-cols{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(300px,1fr);align-items:start;gap:20px}.col-main,.col-side{display:flex;flex-direction:column;gap:16px}}
.now-grid{display:grid;gap:20px;grid-template-columns:1fr}@media (min-width:700px){.now-grid{grid-template-columns:1fr 1fr}.now-grid>div:last-child{grid-column:1/-1}}
.now-card .gymday{font-size:var(--fs-4);margin-bottom:6px}.now-card .recommendation{grid-template-columns:1fr;border-top:0;padding:0 0 10px}.now-card .q{font-size:var(--fs-4);margin-bottom:8px}
.now-card .now-grid>div:last-child{display:grid;gap:10px 24px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}.now-card .now-grid>div:last-child>.eyebrow{grid-column:1/-1}
.lesson-stat{display:grid;gap:2px;min-width:0;padding:7px 10px;border:1px solid var(--line);border-radius:var(--r-s);font-size:var(--fs-1);color:var(--muted)}
.lesson-stat b{color:var(--ink);font-size:var(--fs-2);text-transform:capitalize}.lesson-stat.weak{border-color:var(--warn)}
.today-primary{border-top:3px solid var(--blue);padding:clamp(16px,2.2vw,26px)}
.today-primary h2{font-size:clamp(1.25rem,2.4vw,1.8rem);overflow-wrap:anywhere}
.commitment-meta{font-size:var(--fs-2);font-weight:600;color:var(--muted)}
#upcoming{scroll-margin-block-start:64px}.cap-list li>span:first-child{min-width:0;overflow-wrap:anywhere}

.why-strip{padding:0 var(--sp-1);display:grid;gap:2px}.why-strip blockquote{margin:0;font:italic 400 var(--fs-4)/1.4 var(--font-serif);color:var(--ink);max-width:64ch}.why-strip p{margin:0;font-size:var(--fs-1);color:var(--muted)}
.cap-act{align-items:center}.cap-act .chip{min-height:44px}
@media (max-width:440px){.cap-list li{align-items:start;flex-wrap:wrap;gap:4px 12px}.cap-list li>span:first-child{flex:1 1 155px}.cap-act{flex-wrap:wrap}}
.cap-list{list-style:none;margin:0;padding:0;display:grid}.cap-list li{display:flex;justify-content:space-between;gap:var(--sp-3);align-items:center;padding:var(--sp-2) 0;border-top:1px solid var(--line);font-size:var(--fs-2)}.cap-list small{display:block;color:var(--muted)}.cap-list li.late b{color:var(--warn)}.cap-act b{font-size:var(--fs-2);font-weight:600;color:var(--muted);white-space:nowrap;font-variant-numeric:tabular-nums}.cap-act{display:flex;gap:var(--sp-2);flex-shrink:0}.cap-h{margin:var(--sp-2) 0 0;font-size:var(--fs-2);color:var(--muted)}.wins li{border-top-color:var(--line)}.wins span::before{content:'';display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--win);margin-right:var(--sp-2)}
"""
