"""The Life tab of the cockpit: a plain script string kept out of cockpit_page.py (size budget).

Read-only. Today first (training, next slot, meal totals), the full week and the long lists folded away. Text always goes
through esc(); the script builds strings and never writes to the page itself. Data comes from life.py (`life/*.md`)."""

LIFE_JS = r"""
function lifeStyle(){
  if(typeof document === 'undefined' || document.getElementById('life-css')) return;
  const st = document.createElement('style'); st.id = 'life-css';
  st.textContent = `.lf{display:grid;gap:16px}.lf-hero{padding:clamp(20px,3vw,32px);border:1px solid var(--line);border-radius:var(--r-lg);background:linear-gradient(140deg,color-mix(in srgb,var(--moss) 14%,var(--paper)),var(--paper) 65%);display:grid;gap:14px}
.lf-hero h1{font:750 clamp(1.7rem,4vw,2.6rem)/1.1 var(--font-display);margin:0}.lf-sub{color:var(--muted);font-size:.95rem;display:flex;flex-wrap:wrap;gap:6px 18px}.lf-sub b{color:var(--text)}
.lf-week{display:flex;flex-wrap:wrap;gap:6px}.lf-week span{flex:1 0 auto;min-width:64px;text-align:center;border:1px solid var(--line);border-radius:999px;padding:6px 10px;font-size:.74rem;color:var(--mute)}.lf-week span.today{border-color:var(--moss);background:color-mix(in srgb,var(--moss) 14%,transparent);color:var(--text);font-weight:700}
.lf-grid{display:grid;gap:16px}@media (min-width:1000px){.lf-grid{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
.lf-chips{display:flex;flex-wrap:wrap;gap:8px}.lf-chip{border:1px solid var(--line);border-radius:999px;padding:4px 11px;font:600 .74rem var(--font-mono);color:var(--muted)}
.lf-meal{display:grid;grid-template-columns:78px minmax(0,1fr);gap:4px 12px;padding:10px 0;border-top:1px solid var(--hair)}.lf-meal:first-of-type{border-top:0}.lf-meal b{font-size:.74rem;color:var(--blue);text-transform:capitalize}.lf-meal small{grid-column:2;color:var(--faint);font:.7rem var(--font-mono)}
.slot.past{opacity:.45}.slot.next .t{color:var(--moss)}.slot.next{background:color-mix(in srgb,var(--moss) 8%,transparent);border-radius:8px;padding-left:8px}
.lf-fold{border-top:1px solid var(--hair);padding-top:8px}.lf-fold summary{cursor:pointer;color:var(--mute);font-size:.84rem;padding:4px 0}.lf-fold[open] summary{color:var(--text)}.lf-fold .lf-day{margin-top:10px}.lf-fold h4{margin:12px 0 2px;font-size:.78rem;color:var(--blue)}
.lf-list{display:grid;column-gap:28px}@media (min-width:1000px){.lf-list{grid-template-columns:1fr 1fr}}.lf-list .chk{padding:7px 0}.lf-progress{height:6px;border-radius:99px;background:var(--line);overflow:hidden}.lf-progress b{display:block;height:100%;background:var(--moss)}.lf-note{font-size:.84rem;color:var(--muted);padding:5px 0}.hm-wrap{display:flex;gap:3px;overflow-x:auto;padding:4px 0}.hm-col{display:grid;gap:3px}.hm,.hk{display:block;width:14px;height:14px;border-radius:3px;background:var(--line)}.hm.l1,.hk.l1{background:color-mix(in srgb,var(--moss) 28%,var(--paper))}.hm.l2,.hk.l2{background:color-mix(in srgb,var(--moss) 48%,var(--paper))}.hm.l3,.hk.l3{background:color-mix(in srgb,var(--moss) 72%,var(--paper))}.hm.l4,.hk.l4{background:var(--moss)}.hm.fut{background:transparent;border:1px dashed var(--hair)}.hm-lab i{width:auto;height:14px;font:normal .7rem/14px var(--font-mono);color:var(--faint);padding-right:4px}.hm-key{display:flex;align-items:center;gap:4px;font:.7rem var(--font-mono);color:var(--faint);margin:6px 0}.hm-tab{width:100%;border-collapse:collapse;font-size:.8rem}.hm-tab td,.hm-tab th{padding:4px 8px;text-align:left;border-top:1px solid var(--hair)}`;
  st.textContent += `
.kitchen{display:grid;gap:14px}.kitchen h2{margin:0;font:700 1.4rem var(--font-display)}
.kitchen h3{margin:0;font-size:1rem}.kitchen p{margin:0}
.kitchen-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:start;gap:10px}
.kitchen-price{font:700 clamp(1.15rem,4vw,1.5rem) var(--font-mono);color:var(--moss)}
.kitchen-plan{display:grid;gap:10px}.kitchen-plan li{line-height:1.55;margin-bottom:5px}
.kitchen-group{border-top:1px solid var(--hair);padding-top:12px}
.kitchen-group h4{margin:0 0 4px;color:var(--muted);font-size:.84rem}
.kitchen-row{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;
  padding:12px 0;border-top:1px solid var(--hair);align-items:center}
.kitchen-item{flex:1 1 11rem;min-width:0;overflow-wrap:anywhere;display:grid;gap:3px}
.kitchen-item small{font-size:.8rem;color:var(--muted)}
.kitchen-controls{display:flex;flex-wrap:wrap;gap:5px}
.kitchen-controls button{border:1px solid var(--line);border-radius:8px;background:var(--paper);
  color:var(--text);min-height:44px;padding:8px;cursor:pointer;font:600 .77rem var(--font-display)}
.kitchen-controls button[aria-pressed=true]{border-color:var(--moss);
  background:color-mix(in srgb,var(--moss) 16%,var(--paper));font-weight:750}
.kitchen-controls button:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
.kitchen-sources{font-size:.8rem;color:var(--muted);overflow-wrap:anywhere}
.care-guide{border:1px solid var(--line);padding:12px;border-radius:10px}.care-guide .chk{min-height:44px}
.fitness-choices{display:flex;flex-wrap:wrap;gap:8px}.fitness-choices button{min-height:44px;flex:1 1 7rem}
.kitchen-sources a{color:var(--blue)}.kitchen-label{font:.76rem var(--font-mono);color:var(--muted)}
`;
  document.head.appendChild(st);
}
// Local checklist: a new Saturday starts an unchecked list, not a buying obligation.
const KITCHEN_STATES = ['needed', 'stock', 'bought'];
const kitchenMemory = {};
let kitchenStoreBlocked = false;
let kitchenFilter = 'all';
let kitchenPrepHidden = false;
function kitchenCycle(now){
  const day = new Date(now.getFullYear(), now.getMonth(), now.getDate(), 12);
  day.setDate(day.getDate() - ((day.getDay() + 1) % 7));
  return day.getFullYear() + '-' + String(day.getMonth()+1).padStart(2,'0') +
    '-' + String(day.getDate()).padStart(2,'0');
}
function kitchenKey(item, now){
  return 'lifeos_kitchen_v1_' + kitchenCycle(now) + '_' + item.id;
}
function kitchenStatus(item, now){
  const key = kitchenKey(item, now);
  let value;
  if(Object.prototype.hasOwnProperty.call(kitchenMemory, key)) value = kitchenMemory[key];
  else {
    try { value = localStorage.getItem(key); }
    catch (_) { kitchenStoreBlocked = true; }
  }
  return KITCHEN_STATES.includes(value) ? value : 'unchecked';
}
function kitchenSet(i, value, now){
  const k = (DATA.life || {}).kitchen;
  if(!k || k.status !== 'ready' || !Number.isInteger(i) || !k.items[i] || !KITCHEN_STATES.includes(value)) return;
  now = now || new Date();
  const item = k.items[i], key = kitchenKey(item, now);
  const next = kitchenStatus(item, now) === value ? 'unchecked' : value;
  try { localStorage.setItem(key, next); delete kitchenMemory[key]; }
  catch (_) { kitchenStoreBlocked = true; kitchenMemory[key] = next; }
  render();
}
function kitchenMoney(low, high){
  const fmt = n => (n/100).toFixed(2);
  return 'EUR ' + fmt(low) + (low === high ? '' : ' - ' + fmt(high));
}
function kitchenItem(item, i, now){
  const status = kitchenStatus(item, now);
  const labels = {needed:'Need refill',stock:'Have enough',bought:'Bought'};
  const buttons = KITCHEN_STATES.map(v =>
    `<button type="button" aria-pressed="${v === status}" onclick="kitchenSet(${i},'${v}')">${labels[v]}</button>`
  ).join('');
  return `<div class="kitchen-row"><div class="kitchen-item"><b>${esc(item.name)}</b>` +
    `<small>${esc(item.pack)} | ${kitchenMoney(item.min_cents,item.max_cents)}</small></div>` +
    `<div class="kitchen-controls" role="group" aria-label="Refill status for ${esc(item.name)}">${buttons}</div></div>`;
}
function kitchenView(value){
  if(['all','needed','unchecked','bought'].includes(value)){ kitchenFilter = value; render(); }
}
function kitchenViewControls(){
  const views = {all:'All',needed:'Need refill',unchecked:'Check at home',bought:'Bought'};
  return '<div class="kitchen-controls" role="group" aria-label="Filter shopping list">' +
    Object.entries(views).map(([v,label]) =>
      `<button type="button" aria-pressed="${v===kitchenFilter}" onclick="kitchenView('${v}')">${label}</button>`
    ).join('') + '</div>';
}
function kitchenGroup(k, now){
  const groups = [...new Set(k.items.map(item => item.group))];
  return groups.map(group => {
    const rows = k.items.map((item, i) => {
      const shown = kitchenFilter === 'all' || kitchenStatus(item,now) === kitchenFilter;
      return item.group === group && shown ? kitchenItem(item,i,now) : '';
    }).join('');
    return rows ? `<section class="kitchen-group"><h4>${esc(group)}</h4>${rows}</section>` : '';
  }).join('');
}
function kitchenPrepToggle(){
  kitchenPrepHidden = !kitchenPrepHidden;
  render();
}
function kitchenPrep(k){
  if(kitchenPrepHidden){
    return '<section class="card kitchen"><span class="eyebrow">Sunday prep</span>' +
      '<p class="lf-note">Guide hidden for now; nothing is marked missed.</p>' +
      '<button class="btn" type="button" onclick="kitchenPrepToggle()">Show prep guide</button></section>';
  }
  const meals = k.meals.map(m => `<li>${esc(m)}</li>`).join('');
  const steps = k.steps.map(m => `<li>${esc(m)}</li>`).join('');
  return `<section class="card kitchen"><span class="eyebrow">Sunday prep</span>` +
    `<h2>Make the week easier</h2><div class="kitchen-plan"><h3>Meal ideas</h3><ul>${meals}</ul>` +
        `<h3>Sunday evening checklist</h3><ol>${steps}</ol></div>` +
    '<button class="btn" type="button" onclick="kitchenPrepToggle()">Skip for now</button></section>';
}
function renderKitchen(k, now){
  if(k.status !== 'ready') {
    return '<section class="card"><h2>Kitchen</h2><p>Shopping plan unavailable. Check the private configuration.</p></section>';
  }
  const state = k.items.map(i => kitchenStatus(i,now));
  const checked = state.filter(s => s !== 'unchecked').length;
  const selected = k.items.filter((_,i) => state[i] === 'needed');
  const needs = selected.length;
  const listedLow = selected.reduce((sum,item) => sum + item.min_cents,0);
  const listedHigh = selected.reduce((sum,item) => sum + item.max_cents,0);
  const refill = needs ? kitchenMoney(listedLow,listedHigh) : 'Nothing marked';
  const bought = state.filter(s => s === 'bought').length;
  const total = kitchenMoney(k.min_cents,k.max_cents);
  const sources = k.sources.map(s => `<a href="${esc(s.url)}" rel="noopener noreferrer">${esc(s.label)}</a>`).join(' | ');
  const info = kitchenStoreBlocked ? 'Browser storage unavailable: changes are temporary.' :
    'Status stays on this device. Tap a selected button again to undo.';
  return `<section class="card kitchen"><div class="kitchen-head"><div><span class="eyebrow">Kitchen</span>` +
    `<h2>Monthly shopping list</h2></div><div><div class="kitchen-price">${total}</div>` +
    `<span class="kitchen-label">Estimated full restock</span></div></div>` +
    `<p class="lf-note">Reference basket, not a limit. Prices estimated ${esc(k.checked_on)}; shop prices may vary.</p>` +
    `<h3>Saturday refill check</h3><p class="lf-note">Week starting ${kitchenCycle(now)}. Check the pantry first.</p>` +
    `<span class="kitchen-label" role="status">${checked} checked / ${k.items.length} | ${needs} need refill | ${bought} bought</span>` +
    `<p class="lf-note">Marked refill reference: <b>${refill}</b>. Full listed packs only; choose what you actually need.</p>` +
    `<p class="lf-note">${info}</p>${kitchenViewControls()}` +
    (kitchenGroup(k,now) || '<p class="empty">No items in this view.</p>') +
    `<p class="kitchen-sources">${sources || 'No price links supplied.'}</p></section>` + kitchenPrep(k);
}
// Fitness choices are session-only, never scored, logged or sent.
let fitnessState = {day:'', choice:'', previous:''};
function fitnessDay(now){ return now.toDateString(); }
function fitnessCurrent(now){
  if(fitnessState.day !== fitnessDay(now)){
    fitnessState = {day:fitnessDay(now), choice:'', previous:''};
  }
  return fitnessState.choice;
}
function fitnessChoose(choice,now){
  if(!['easy','planned','rest','finished'].includes(choice)) return;
  fitnessCurrent(now || new Date());
  fitnessState.previous = fitnessState.choice;
  fitnessState.choice = choice;
  render();
}
function fitnessUndo(){
  fitnessState.choice = fitnessState.previous;
  fitnessState.previous = '';
  render();
}
// Exercise checklist never leaves this tab and has no score or history.
let exerciseState = {day:'', items:[]};
function exerciseCurrent(now){
  const day = fitnessDay(now);
  if(day !== exerciseState.day) exerciseState = {day,items:[]};
  return exerciseState.items;
}
function exerciseToggle(i,now){
  now = now || new Date();
  const e = (DATA.life || {}).exercises;
  if(!e || e.status !== 'ready' || fitnessCurrent(now) !== 'planned') return;
  const steps = e.days[(now.getDay()+6)%7].steps;
  if(!Number.isInteger(i) || i<0 || i>=steps.length) return;
  const done = exerciseCurrent(now);
  exerciseState.items = done.includes(i) ? done.filter(x=>x!==i) : [...done,i];
  render();
}
function renderExerciseGuide(e,now){
  if(e.status !== 'ready') return '<p class="lf-note">Exercise guide unavailable; check private configuration.</p>';
  const plan = e.days[(now.getDay()+6)%7], choice = fitnessCurrent(now);
  if(!plan.steps.length) return `<p class="lf-note">${esc(plan.title)}. Rest is a valid choice.</p>`;
  if(choice==='rest' || choice==='finished') return '<p class="lf-note">Guide hidden for now; nothing is missed.</p>';
  if(choice==='easy') return '<p class="lf-note">Choose gentle movement or mobility, and stop whenever you need.</p>';
  const done = exerciseCurrent(now);
  const rows = plan.steps.map((item,i) => choice === 'planned' ?
    `<label class="chk"><input type="checkbox" ${done.includes(i)?'checked':''} onchange="exerciseToggle(${i})">${esc(item)}</label>` :
    `<li>${esc(item)}</li>`).join('');
  return `<div class="care-guide"><h3>${esc(plan.title)}</h3><p class="lf-note">Optional guide. No completion target.</p>` +
    (choice==='planned'?rows:'<ul>'+rows+'</ul>') + '</div>';
}
// Home checklists store only the current period locally, not a diary.
const homeMemory = {};
let homeStorageBlocked = false;
let homeHidden = false;
function homePeriod(kind,now){
  const date = new Date(now.getFullYear(),now.getMonth(),now.getDate(),12);
  if(kind==='weekly') date.setDate(date.getDate()-((date.getDay()+6)%7));
  return date.toDateString();
}
function homeCurrent(kind,now){
  const period = homePeriod(kind,now);
  let value = homeMemory[kind];
  if(!value) {
    try { value = JSON.parse(localStorage.getItem('lifeos_home_v1_'+kind)); }
    catch (_) { homeStorageBlocked = true; }
  }
  if(!value || value.period!==period || !Array.isArray(value.done)) value={period,done:[]};
  homeMemory[kind]=value;
  return value;
}
function homeToggle(kind,i,now){
  const h=(DATA.life||{}).home_care;
  if(!h || h.status!=='ready' || !['daily','weekly'].includes(kind) || !Number.isInteger(i) || !h[kind][i]) return;
  const value=homeCurrent(kind,now||new Date()), id=h[kind][i].id;
  value.done=value.done.includes(id) ? value.done.filter(x=>x!==id) : [...value.done,id];
  try { localStorage.setItem('lifeos_home_v1_'+kind,JSON.stringify(value)); }
  catch (_) { homeStorageBlocked=true; }
  render();
}
function homeHide(){
  homeHidden=!homeHidden; render();
}
function homeRows(h,kind,now){
  const done=homeCurrent(kind,now).done;
  return h[kind].map((item,i) =>
    `<label class="chk"><input type="checkbox" ${done.includes(item.id)?'checked':''} onchange="homeToggle('${kind}',${i})">` +
    `<span>${esc(item.name)}</span></label>`).join('');
}
function renderHomeCare(h,now){
  if(h.status!=='ready') return '<section class="card"><h2>Home &amp; Personal Care</h2><p>Check private configuration.</p></section>';
  const heading='<section class="card kitchen"><span class="eyebrow">Home &amp; Personal Care</span>';
  if(homeHidden) return heading+'<p>Paused for now. Nothing is missed.</p><button class="btn" onclick="homeHide()">Show guide</button></section>';
  const daily=homeRows(h,'daily',now), weekly=homeRows(h,'weekly',now);
  const suggestion=h.daily.find(x=>!homeCurrent('daily',now).done.includes(x.id));
  const optional=h.optional.map(x=>`<li>${esc(x)}</li>`).join('');
  return heading+'<h2>A small reset</h2><p class="lf-note">Pick what helps today; one task is enough. Rest and leisure count too.</p>' +
    (suggestion ? `<p><b>One idea:</b> ${esc(suggestion.name)}</p>` : '<p>Nothing else needs a check-in today.</p>') +
    '<details class="lf-fold"><summary>Optional 10-minute daily reset</summary>'+daily+'</details>' +
    '<details class="lf-fold"><summary>Weekly care</summary>'+weekly+'</details>' +
    (optional?'<details class="lf-fold"><summary>Optional personal care and admin</summary><ul>'+optional+'</ul></details>':'') +
    '<p class="lf-note">'+(homeStorageBlocked?'Storage unavailable; changes are temporary.':'Current period only, on this device.')+
    ' Tap a checked item to undo. No carry-over or score.</p><button class="btn" onclick="homeHide()">Pause for now</button></section>';
}
function renderFitness(f,now,e){
  if(f.status !== 'ready') return '<section class="card"><h2>Fitness</h2><p>Check private configuration.</p></section>';
  const choice = fitnessCurrent(now);
  const plans = {easy:'Easy',planned:'As planned',rest:'Rest'};
  const buttons = Object.entries(plans).map(([v,label]) =>
    `<button type="button" aria-pressed="${v===choice}" onclick="fitnessChoose('${v}')">${label}</button>`
  ).join('');
  const plan = f.week[(now.getDay()+6)%7];
  const status = choice === 'finished' ? 'Enough for today.' : (plans[choice] || 'Choose what suits you today.');
  const routine = f.routine.map(s => `<div class="slot"><span class="t">${esc(s.time)}</span><span>${esc(s.what)}</span></div>`).join('');
  const week = f.week.map((w,i) => `<li><b>${['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][i]}</b> - ${esc(w)}</li>`).join('');
  return '<section class="card kitchen fitness"><span class="eyebrow">Fitness</span>' +
    `<h2>${esc(plan)}</h2><p class="lf-note">A flexible idea, not a required session.</p>` +
    `<div class="fitness-choices kitchen-controls" role="group" aria-label="Choose today">${buttons}</div>` +
    `<p role="status">${status}</p>` +
    `<div class="fitness-choices"><button class="btn" type="button" onclick="fitnessChoose('finished')">Enough for today</button>` +
    (choice ? '<button class="btn" type="button" onclick="fitnessUndo()">Undo</button>' : '') + '</div>' +
    '<p class="lf-note">No makeup session. Choices stay temporary in this tab. Leave time to eat, rest and travel.</p>' +
    (e ? renderExerciseGuide(e,now) : '') +
    '<details class="lf-fold"><summary>Morning routine</summary>' + routine + '</details>' +
    '<details class="lf-fold"><summary>Flexible week</summary><ul>' + week + '</ul></details>' +
    (f.event_date ? `<p class="lf-note">Optional event: ${esc(f.event_date)}. Distance undecided.</p>` : '') +
    '<p class="lf-note">No automatic progression.</p></section>';
}
function toggleGrocery(i){ const g = (DATA.life.groceries || [])[i] || {}, k = 'lifeos_groc_' + i + '_' + (g.item || ''); localStorage.setItem(k, localStorage.getItem(k) === '1' ? '0' : '1'); render(); }
const QUICK_AREAS = {german: 'German', study: 'Study', lab: 'Lab'};
let quickBusy = false;
async function quickLog(area){
  if(!QUICK_AREAS[area] || quickBusy) return;
  quickBusy = true;
  try{
    const r = await apiPost('/api/log', {action: 'hours', area, hours: '0.5'});
    if(r){ toast('Logged 30 min · ' + QUICK_AREAS[area]); refreshState(); }
  } finally { setTimeout(() => { quickBusy = false; }, 1500); }
}
function plainCmd(s){ return String(s || '').replace(/`lifeos log (hours|health|proof|ledger)[^`]*`/g, (m, a) => 'the ' + a + ' log').replace(/`lifeos week`/g, 'the weekly report').replace(/`[^`]*`/g, ''); }
function emptyState(line, form){ return `<div class="empty-state"><p>${line}</p>${form || ''}</div>`; }
function addForm(kind, placeholder, label){ return `<form class="add-line" onsubmit="return lifeAdd(event,'${kind}')"><input class="input" name="t" maxlength="200" placeholder="${esc(placeholder)}" aria-label="${esc(label)}"><button class="btn primary" type="submit">${esc(label)}</button></form>`; }
async function lifeAdd(ev, kind){
  ev.preventDefault();
  const input = ev.target.elements.t, text = input.value.trim();
  if(!text) return false;
  const r = await apiPost('/api/life/add', {kind, text});
  if(r){ input.value = ''; toast('Added'); refreshState(); }
  return false;
}
function renderHeat(h){
  if(!h || !(h.weeks || []).length) return '';
  const label = d => d.future ? '' : d.date + ': ' + ((d.kinds || []).length ? d.kinds.join(', ') : 'no evidence');
  const lab = '<div class="hm-col hm-lab" aria-hidden="true">' + ['Mon', '', 'Wed', '', 'Fri', '', 'Sun'].map(t => '<i>' + t + '</i>').join('') + '</div>';
  const cols = lab + h.weeks.map(w => '<div class="hm-col">' + w.days.map(d => '<i class="hm l' + d.level + (d.future ? ' fut' : '') + '" title="' + esc(label(d)) + '"></i>').join('') + '</div>').join('');
  const summary = h.active_days + ' of ' + h.total_days + ' days had evidence in the last ' + h.weeks.length + ' weeks';
  const kinds = Object.keys(h.kinds || {}).map(k => h.kinds[k] + ' days with ' + k).join(' · ');
  const rows = h.weeks.map(w => '<tr><td>' + esc(w.start) + '</td><td>' + w.days.filter(d => d.level > 0).length + ' of 7 days</td></tr>').join('');
  return '<div class="hm-wrap" role="img" aria-label="' + esc(summary) + '">' + cols + '</div>'
    + '<div class="hm-key"><span>fewer kinds</span><i class="hk l0"></i><i class="hk l1"></i><i class="hk l2"></i><i class="hk l3"></i><i class="hk l4"></i><span>more kinds</span></div>'
    + '<p class="lf-note"><b>' + esc(summary) + '.</b>' + (kinds ? ' ' + esc(kinds) + '.' : '') + ' A day counts when it has a check-in, hours, a proof, a recall answer or a drill. Different kinds make it darker; ten rows of one kind do not.</p>'
    + '<details class="lf-fold"><summary>Week by week</summary><table class="hm-tab"><thead><tr><th>Week starting</th><th>Days with evidence</th></tr></thead><tbody>' + rows + '</tbody></table></details>';
}
function renderLife(now){
  lifeStyle(); now = now || new Date();
  const life = DATA.life || {}, order = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'], dn = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][now.getDay()];
  const iso = now.getFullYear() + '-' + String(now.getMonth() + 1).padStart(2, '0') + '-' + String(now.getDate()).padStart(2, '0');
  const hm = String(now.getHours()).padStart(2, '0') + ':' + String(now.getMinutes()).padStart(2, '0'), gym = life.gym || {}, hasGym = Object.keys(gym).length > 0;
  const title = s => String(s || '').replace(/\s*\(.*\)\s*/, '');
  const meals = (life.kitchen ? [] : life.meals || []).map(m => {
    const n = String(m.name), mo = n.match(/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b\s*(.*)$/i), kc = n.match(/about ([\d,]+) kcal(?:, (\d+) g protein)?/i);
    const kind = /^(Breakfast|Snack)\b/i.test(n) ? 'daily' : (mo ? 'day' : 'note'), what = mo ? mo[2].replace(/\(.*$/, '').trim() : n.replace(/\(.*$/, '').trim();
    return {kind, day: mo ? mo[1][0].toUpperCase() + mo[1].slice(1).toLowerCase() : '', what: what || n, detail: m.detail, kcal: kc ? Number(kc[1].replace(',', '')) : 0, protein: kc && kc[2] ? Number(kc[2]) : 0};
  });
  const rank = x => /breakfast/i.test(x.what) ? 0 : /lunch/i.test(x.what) ? 1 : /snack/i.test(x.what) ? 2 : /dinner/i.test(x.what) ? 3 : 4;
  const todays = meals.filter(x => x.kind === 'daily' || (x.kind === 'day' && x.day === dn)).sort((a, b) => rank(a) - rank(b));
  const kcal = todays.reduce((s, x) => s + x.kcal, 0), prot = todays.reduce((s, x) => s + x.protein, 0);
  const mealRow = x => `<div class="lf-meal"><b>${esc(x.what)}</b><span>${esc(x.detail)}</span>${x.kcal ? `<small>${x.kcal} kcal${x.protein ? ' · ' + x.protein + ' g protein' : ''}</small>` : ''}</div>`;
  const classToday = (life.classes || []).filter(c => c.date === iso).map(c => c.what), nextClass = (life.classes || []).find(c => c.date > iso);
  const slots = life.schedule || [], nextIdx = slots.findIndex(x => x.time >= hm);
  const more = (k, ph, label) => `<details class="quiet-details"><summary>Add another</summary>${addForm(k, ph, label)}</details>`;
  const sched = slots.map((x, i) => `<div class="slot${i < (nextIdx < 0 ? slots.length : nextIdx) ? ' past' : (i === nextIdx ? ' next' : '')}"><span class="t">${esc(x.time)}</span><span>${esc(x.what)}</span></div>`).join('') + (slots.length ? more('week', '07:30 Gym', 'Add to today') : '')
    || emptyState('No plan for today yet.', addForm('week', '05:00 Wake, water, gym bag', 'Add to today'));
  const nextLine = nextIdx >= 0 ? `<span>Next <b>${esc(slots[nextIdx].time)}</b> ${esc(slots[nextIdx].what)}</span>` : (slots.length ? '<span>Nothing else planned today. Rest counts.</span>' : '');
  const classLine = classToday.length ? `<span>Class today <b>${esc(classToday.join(' · '))}</b></span>` : (nextClass ? `<span>Next class <b>${esc(nextClass.date)}</b> ${esc(nextClass.what)}</span>` : '');
  const short = x => x.length > 18 ? x.slice(0, 17) + '…' : x;
  const strip = order.map(d => `<span class="${d === dn ? 'today' : ''}" title="${esc(title(gym[d]) || (hasGym ? 'rest' : '·'))}">${d} · ${esc(short(title(gym[d]) || (hasGym ? 'rest' : '·')))}</span>`).join('');
  const noteRe = /^(budget|shopping days|main shop|check day|check your)/i;
  const groc = (life.kitchen ? [] : life.groceries || []).map((g, i) => Object.assign({i}, g));
  const items = groc.filter(g => !noteRe.test(g.item)), notes = groc.filter(g => noteRe.test(g.item));
  const isOn = g => { const v = localStorage.getItem('lifeos_groc_' + g.i + '_' + g.item); return v ? v === '1' : g.done; };
  const box = g => `<label class="chk ${isOn(g) ? 'done' : ''}"><input type="checkbox" ${isOn(g) ? 'checked' : ''} onchange="toggleGrocery(${g.i})"><span>${esc(g.item)}</span></label>`;
  const open = items.filter(g => !isOn(g)), done = items.filter(isOn), pct = items.length ? Math.round(100 * done.length / items.length) : 0;
  const groceries = items.length ? `<div class="lf-progress"><b style="width:${pct}%"></b></div><p class="lf-note">${done.length} of ${items.length} bought</p><div class="lf-list">${open.map(box).join('') || '<p class="empty">All bought.</p>'}</div>`
    + (done.length ? `<details class="lf-fold"><summary>Bought (${done.length})</summary>${done.map(box).join('')}</details>` : '')
    + more('groceries', 'Eggs', 'Add item')
    + (notes.length ? `<details class="lf-fold"><summary>Shopping plan</summary>${notes.map(g => `<p class="lf-note">${esc(g.item)}</p>`).join('')}</details>` : '')
    : emptyState('Your shopping list is empty.', addForm('groceries', 'Eggs', 'Add item'));
  const week = order.map(d => { const r = meals.filter(x => x.kind === 'day' && x.day === d); return r.length ? `<h4>${d}</h4>${r.map(mealRow).join('')}` : ''; }).join('');
  const every = meals.filter(x => x.kind === 'daily').map(mealRow).join(''), rules = meals.filter(x => x.kind === 'note');
  const fold = (week || every) ? `<details class="lf-fold"><summary>Whole week of meals</summary>${every ? '<h4>Every day</h4>' + every : ''}${week}</details>` : '';
  const ruleFold = rules.length ? `<details class="lf-fold"><summary>Rules and notes (${rules.length})</summary>${rules.map(x => `<p class="lf-note"><b>${esc(x.what)}</b> ${esc(x.detail)}</p>`).join('')}</details>` : '';
  const mealCard = meals.length ? `<section class="card"><span class="eyebrow">Today’s meals</span>${kcal ? `<div class="lf-chips"><span class="lf-chip">${kcal} kcal</span>${prot ? `<span class="lf-chip">${prot} g protein</span>` : ''}</div>` : ''}${todays.map(mealRow).join('') || '<p class="empty">No meals planned for today.</p>'}${more('meals', 'Dinner: rice and lentils', 'Add meal')}${fold}${ruleFold}</section>`
    : `<section class="card"><span class="eyebrow">Meals</span>${emptyState('No meals planned yet.', addForm('meals', 'Sunday prep: rice, chicken, lentils', 'Add meal'))}</section>`;
  const fitnessCard = life.fitness ? renderFitness(life.fitness,now,life.exercises) : '';
  const homeCard = life.home_care ? renderHomeCare(life.home_care,now) : '';
  const kitchenCard = life.kitchen ? renderKitchen(life.kitchen, now) : '';
  const shownMeals = life.kitchen ? '' : mealCard;
  const shownGroceries = life.kitchen ? '' :
    `<section class="card"><span class="eyebrow">Groceries</span>${groceries}</section>`;
  const heatCard = DATA.heat ? `<section class="card"><span class="eyebrow">Evidence · last ${DATA.heat.weeks.length} weeks</span>${renderHeat(DATA.heat)}</section>` : '';
  const quickCard = `<section class="card"><span class="eyebrow">Log a 30-minute block</span><div class="chips">${Object.keys(QUICK_AREAS).map(a => `<button class="btn" onclick="quickLog('${a}')">${esc(QUICK_AREAS[a])}</button>`).join('')}</div><p class="lf-note">One tap adds one row of 0.5 hours to today’s hours log. Rows are never edited from here, so tap once.</p></section>`;
  return `<div class="lf"><section class="lf-hero"><span class="eyebrow">${esc(dn)} · ${esc(iso)}</span><h1>Life</h1><p class="lead">${life.fitness ? 'Choose your pace' : esc(title(gym[dn]) || (hasGym ? 'Rest day' : 'No training plan yet'))}</p>${!life.fitness && (gym[dn] || '').match(/\(.*\)/) ? `<span class="mono">${esc((gym[dn].match(/\((.*)\)/) || [])[1])}</span>` : ''}<div class="lf-sub">${nextLine}${classLine}</div>${life.fitness ? '' : '<div class="lf-week">' + strip + '</div>'}</section>
    ${fitnessCard}${homeCard}${kitchenCard}<div class="lf-grid"><section class="card"><span class="eyebrow">Your day</span>${sched}</section>${shownMeals}</div>
    <div class="lf-grid">${heatCard}${quickCard}</div>
    ${shownGroceries}</div>`;
}
"""
