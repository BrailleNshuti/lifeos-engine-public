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
.why-strip{border-left:3px solid var(--win);padding:var(--sp-2) var(--sp-4);display:grid;gap:var(--sp-1)}.why-strip blockquote{margin:0;font:italic 400 var(--fs-5)/1.4 var(--font-serif);color:var(--ink);max-width:56ch}.why-strip p{margin:0;font-size:var(--fs-2);color:var(--muted)}
.cap-list{list-style:none;margin:0;padding:0;display:grid}.cap-list li{display:flex;justify-content:space-between;gap:var(--sp-3);align-items:center;padding:var(--sp-2) 0;border-top:1px solid var(--line);font-size:var(--fs-2)}.cap-list small{display:block;color:var(--muted)}.cap-act{display:flex;gap:var(--sp-2);flex-shrink:0}.cap-h{margin:var(--sp-2) 0 0;font-size:var(--fs-2);color:var(--muted)}.wins li{border-top-color:var(--line)}.wins span::before{content:'';display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--win);margin-right:var(--sp-2)}
"""
