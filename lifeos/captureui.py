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
  const inbox = c.inbox.map((x, i) => `<li><span>${esc(x.text)}<small>${esc(x.date)}</small></span><span class="cap-act"><button class="chip" onclick="capTask(${i})">Make task</button><button class="chip" onclick="capClear(${i})">Done</button></span></li>`).join('');
  const wins = c.wins.slice(0, 3).map(x => `<li><span>${esc(x.text)}<small>${esc(x.date)}</small></span></li>`).join('');
  return `<section class="card cap-card" aria-label="Capture"><form class="add-line" onsubmit="return capSubmit(event)"><input class="input" id="cap-input" name="t" maxlength="300" placeholder="Capture a thought, or log a win" aria-label="Capture"><button class="btn" type="submit" data-kind="idea">Save idea</button><button class="btn primary" type="button" onclick="capWin()">Log a win</button></form>${inbox ? `<ul class="cap-list">${inbox}</ul>` : ''}${wins ? `<h3 class="cap-h">Recent wins</h3><ul class="cap-list wins">${wins}</ul>` : ''}</section>`;
}
function learningCard(){
  const L = DATA.hourly_learning;
  if(!L || (!L.today && !L.last)) return '';
  const rated = (L.tracks || []).filter(t => t.answers >= 5).sort((a, b) => a.accuracy - b.accuracy);
  const weakest = rated.length && rated[0].accuracy < 60 ? rated[0].track : '';
  const chips = (L.tracks || []).map(t => `<span class="chip${t.track === weakest ? ' weak' : ''}">${esc(t.track)} ${t.answers ? t.accuracy + '%' : 'new'}${t.track === weakest ? ' · weakest' : ''}</span>`).join('');
  const last = L.last ? ` · last: ${esc(L.last.title)}` : '';
  return `<section class="card cap-card" aria-label="Learning"><h2 class="sub">Learning</h2><p class="mono">${L.today} lesson${L.today === 1 ? '' : 's'} today${last}</p><div class="chips">${chips}</div></section>`;
}
function upcomingItems(){
  const out = [], today = isoLocal(new Date()), days = iso => Math.round((new Date(iso + 'T00:00:00') - new Date(today + 'T00:00:00')) / 86400000);
  ((DATA.capture || {}).reminders || []).forEach((r, i) => out.push({text: r.text, days: days(r.date), date: r.date, remind: i}));
  (DATA.goals || []).filter(g => g.status === 'active').forEach(g => (g.milestones || []).forEach(m => { if(!m.done && m.date) out.push({text: m.text, days: days(m.date), date: m.date, goal: g.title}); }));
  const byDays = {};
  (DATA.exam_radar || []).filter(r => r.days_left >= 0).forEach(r => (byDays[r.days_left] = byDays[r.days_left] || []).push(r.topic));
  Object.keys(byDays).forEach(d => { const t = byDays[d]; out.push({text: (t.length > 3 ? t.slice(0, 3).join(', ') + ' +' + (t.length - 3) : t.join(', ')) + (t.length > 1 ? ' (exams)' : ' (exam)'), days: Number(d), date: ''}); });
  return out.sort((a, b) => a.days - b.days).slice(0, 6);
}
function upcomingCard(){
  const items = upcomingItems();
  const label = d => d < 0 ? 'overdue' : d === 0 ? 'today' : d === 1 ? 'tomorrow' : d + ' days';
  const rows = items.map(i => `<li class="${i.days < 0 ? 'late' : ''}"><span>${esc(i.text)}</span><span class="cap-act"><b>${label(i.days)}</b>${i.remind !== undefined ? `<button class="chip" onclick="remindDone(${i.remind})">Done</button>` : ''}</span></li>`).join('');
  return `<section class="card cap-card" aria-label="Upcoming"><h2 class="sub">Upcoming</h2>${rows ? `<ul class="cap-list">${rows}</ul>` : '<p class="empty">Nothing dated yet.</p>'}<div class="row"><button class="chip" onclick="setTab('goals')">All goals</button></div><details class="quiet-details"><summary>Add a reminder</summary><form class="add-line" onsubmit="return remindSubmit(event)"><input class="input" name="t" maxlength="300" placeholder="What to remember" aria-label="Reminder"><input class="input date" name="d" type="date" aria-label="Reminder date"><button class="btn" type="submit">Add</button></form></details></section>`;
}
async function remindSend(date, text){
  const r = await apiPost('/api/capture', {action: 'remind', date, text});
  if(r){ toast('Reminder saved'); refreshState(); }
  return false;
}
function remindSubmit(ev){ ev.preventDefault(); const f = ev.target.elements, t = f.t.value.trim(); return t && f.d.value ? remindSend(f.d.value, t) : false; }
async function remindDone(index){ const r = await apiPost('/api/capture', {action: 'remind_done', index}); if(r) refreshState(); }
async function capSend(kind, text){
  const r = await apiPost('/api/capture', {action: 'add', kind, text});
  if(r){ toast(kind === 'win' ? 'Win logged' : 'Saved'); refreshState(); }
  return false;
}
function capSubmit(ev){ ev.preventDefault(); const i = ev.target.elements.t, v = i.value.trim(); if(v){ i.value = ''; capSend('idea', v); } return false; }
function capWin(){ const i = document.getElementById('cap-input'), v = i.value.trim(); if(v){ i.value = ''; capSend('win', v); } else i.focus(); }
async function capClear(index){ const r = await apiPost('/api/capture', {action: 'clear', index}); if(r) refreshState(); }
async function capTask(index){
  const item = ((DATA.capture || {}).inbox || [])[index];
  if(!item) return;
  const r = await apiPost('/api/task', {sentence: item.text, level: 'L2'});
  if(r){ await capClear(index); toast('Task created'); }
}
document.addEventListener('keydown', e => {
  const t = e.target, typing = t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName);
  if(e.key === 'c' && !typing && !e.metaKey && !e.ctrlKey && !e.altKey){ const i = document.getElementById('cap-input'); if(i){ e.preventDefault(); i.focus(); } }
});
"""

CAPTURE_CSS = """/* capture */
.today-cols{display:flex;flex-direction:column;gap:16px}.col-main,.col-side{display:contents}.col-main>div,.col-side>div{min-width:0}
.t-o1{order:1}.t-o2{order:2}.t-o3{order:3}.t-o4{order:4}.t-o5{order:5}.t-o6{order:6}.t-o7{order:7}.t-o8{order:8}.t-o9{order:9}.t-o10{order:10}.t-o11{order:11}.t-o12{order:12}
.t-o1:empty,.t-o2:empty,.t-o7:empty,.t-o9:empty{display:none}
@media (min-width:1100px){.today-cols{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(300px,1fr);align-items:start;gap:20px}.col-main,.col-side{display:flex;flex-direction:column;gap:16px}}
.now-grid{display:grid;gap:20px;grid-template-columns:1fr}@media (min-width:700px){.now-grid{grid-template-columns:1fr 1fr}.now-grid>div:last-child{grid-column:1/-1}}
.now-card .gymday{font-size:var(--fs-4);margin-bottom:6px}.now-card .recommendation{grid-template-columns:1fr;border-top:0;padding:0 0 10px}.now-card .q{font-size:var(--fs-4);margin-bottom:8px}
.now-card .now-grid>div:last-child{display:grid;gap:10px 24px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}.now-card .now-grid>div:last-child>.eyebrow{grid-column:1/-1}
.chip.weak{border-color:var(--warn);color:var(--warn)}

.why-strip{padding:0 var(--sp-1);display:grid;gap:2px}.why-strip blockquote{margin:0;font:italic 400 var(--fs-4)/1.4 var(--font-serif);color:var(--ink);max-width:64ch}.why-strip p{margin:0;font-size:var(--fs-1);color:var(--muted)}
.cap-list{list-style:none;margin:0;padding:0;display:grid}.cap-list li{display:flex;justify-content:space-between;gap:var(--sp-3);align-items:center;padding:var(--sp-2) 0;border-top:1px solid var(--line);font-size:var(--fs-2)}.cap-list small{display:block;color:var(--muted)}.cap-list li.late b{color:var(--warn)}.cap-act b{font-size:var(--fs-2);font-weight:600;color:var(--muted);white-space:nowrap;font-variant-numeric:tabular-nums}.cap-act{display:flex;gap:var(--sp-2);flex-shrink:0}.cap-h{margin:var(--sp-2) 0 0;font-size:var(--fs-2);color:var(--muted)}.wins li{border-top-color:var(--line)}.wins span::before{content:'';display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--win);margin-right:var(--sp-2)}
"""
