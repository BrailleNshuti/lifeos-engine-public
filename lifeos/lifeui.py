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
.kitchen-refill-total{padding:10px;border:1px dashed var(--line);border-radius:9px;background:var(--paper)}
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
function lifeControlDate(now){
  return [now.getFullYear(),String(now.getMonth()+1).padStart(2,'0'),String(now.getDate()).padStart(2,'0')].join('-');
}
// A detached or old-day control must not silently apply to today's device state.
function lifeActionNow(value){
  const expected=typeof value==='string'?value:null, now=expected?new Date():(value||new Date());
  const preview=typeof lifeSelectedDate!=='undefined'&&lifeSelectedDate!==null;
  const rendered=typeof lifeRenderedNow!=='undefined'?lifeRenderedNow:null;
  if(preview||expected&&lifeControlDate(now)!==expected||rendered&&lifeControlDate(rendered)!==lifeControlDate(now)){
    if(typeof toast==='function')toast('Date changed. Open Today before changing a guide.');
    return null;
  }
  return now;
}
function kitchenSet(i, value, now){
  const k = (DATA.life || {}).kitchen;
  if(!k || k.status !== 'ready' || !Number.isInteger(i) || !k.items[i] || !KITCHEN_STATES.includes(value)) return;
  now=lifeActionNow(now);if(!now)return;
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
    `<button type="button" aria-pressed="${v === status}" onclick="kitchenSet(${i},'${v}','${lifeControlDate(now)}')">${labels[v]}</button>`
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
function kitchenPriority(name){ return /pantry|cooking|dry|bulk|frozen/i.test(name) ? 0 : 1; }
function kitchenGroup(k, now){
  const groups = [...new Set(k.items.map(item => item.group))];
  groups.sort((a,b)=>kitchenPriority(a)-kitchenPriority(b));
  return groups.map(group => {
    const rows = k.items.map((item, i) => {
      const shown = kitchenFilter === 'all' || kitchenStatus(item,now) === kitchenFilter;
      return item.group === group && shown ? kitchenItem(item,i,now) : '';
    }).join('');
    return rows ? `<section class="kitchen-group"><h4>${esc(group)}</h4>${rows}</section>` : '';
  }).join('');
}
function kitchenPrepToggle(now){
  if(!lifeActionNow(now))return;
  kitchenPrepHidden = !kitchenPrepHidden;
  render();
}
function kitchenPrep(k,now=new Date()){
  if(kitchenPrepHidden){
    return '<section class="card kitchen" id="life-kitchen-prep"><span class="eyebrow">Sunday prep</span>' +
      '<p class="lf-note">Guide hidden for now; nothing is marked missed.</p>' +
      `<button class="btn" type="button" onclick="kitchenPrepToggle('${lifeControlDate(now)}')">Show prep guide</button></section>`;
  }
  const meals = k.meals.map(m => `<li>${esc(m)}</li>`).join('');
  const steps = k.steps.map(m => `<li>${esc(m)}</li>`).join('');
  return `<section class="card kitchen" id="life-kitchen-prep"><span class="eyebrow">Sunday prep</span>` +
    `<h2>Make the week easier</h2><div class="kitchen-plan"><h3>Meal ideas</h3><ul>${meals}</ul>` +
        `<h3>Sunday evening checklist</h3><ol>${steps}</ol></div>` +
    `<button class="btn" type="button" onclick="kitchenPrepToggle('${lifeControlDate(now)}')">Skip for now</button></section>`;
}
function renderKitchen(k, now, section){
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
  if(section==='meals') return kitchenPrep(k,now);
  const shopping = `<section class="card kitchen" id="life-kitchen-shopping"><div class="kitchen-head"><div><span class="eyebrow">Kitchen</span>` +
    `<h2>Monthly shopping list</h2></div><div><div class="kitchen-price">${total}</div>` +
    `<span class="kitchen-label">Estimated full restock</span></div></div>` +
    `<p class="lf-note">Reference basket, not a limit. Prices estimated ${esc(k.checked_on)}; shop prices may vary.</p>` +
    '<p class="lf-note">Check pantry stock first. Buy only what is needed and what can be stored safely; check expiry dates.</p>' +
    `<h3>Saturday refill check</h3><p class="lf-note">Week starting ${kitchenCycle(now)}. Check the pantry first.</p>` +
    `<span class="kitchen-label" role="status">${checked} checked / ${k.items.length} | ${needs} need refill | ${bought} bought</span>` +
    `<div class="kitchen-refill-total"><p class="lf-note">Marked refill reference: <b>${refill}</b>. Full listed packs only;` +
    ' choose what you actually need.</p></div>' +
    `<p class="lf-note">${info}</p>${kitchenViewControls()}` +
    (kitchenGroup(k,now) || '<p class="empty">No items in this view.</p>') +
    `<p class="kitchen-sources">${sources || 'No price links supplied.'}</p></section>`;
  return shopping + (section==='shopping'?'':kitchenPrep(k,now));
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
  now=lifeActionNow(now);if(!now)return;
  fitnessCurrent(now);
  fitnessState.previous = fitnessState.choice;
  fitnessState.choice = choice;
  render();
}
function fitnessUndo(now){
  if(!lifeActionNow(now))return;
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
  now=lifeActionNow(now);if(!now)return;
  const e = (DATA.life || {}).exercises;
  if(!e || e.status !== 'ready' || fitnessCurrent(now) !== 'planned') return;
  const steps = e.days[(now.getDay()+6)%7].steps;
  if(!Number.isInteger(i) || i<0 || i>=steps.length) return;
  const done = exerciseCurrent(now);
  exerciseState.items = done.includes(i) ? done.filter(x=>x!==i) : [...done,i];
  render();
}
function renderExerciseGuide(e,now,equipment){
  if(e.status !== 'ready') return '<p class="lf-note">Exercise guide unavailable; check private configuration.</p>';
  const plan = e.days[(now.getDay()+6)%7], choice = fitnessCurrent(now);
  if(!plan.steps.length) return `<p class="lf-note">${esc(plan.title)}. Rest is a valid choice.</p>`;
  if(choice==='rest' || choice==='finished') return '<p class="lf-note">Guide hidden for now; nothing is missed.</p>';
  if(choice==='easy') return '<p class="lf-note">Choose gentle movement or mobility, and stop whenever you need.</p>';
  const done = exerciseCurrent(now);
  const rows = plan.steps.map((item,i) => {
    const link=typeof lifeEquipmentLink==='function'?lifeEquipmentLink(equipment,now,i):'';
    const body=choice==='planned'?
      `<label class="chk"><input type="checkbox" ${done.includes(i)?'checked':''}`+
      ` onchange="exerciseToggle(${i},'${lifeControlDate(now)}')">${esc(item)}</label>`:
      `<span>${esc(item)}</span>`;
    return `<div id="exercise-step-${i}" tabindex="-1" class="exercise-row">${body}${link}</div>`;
  }).join('');
  return `<div class="care-guide"><h3>${esc(plan.title)}</h3><p class="lf-note">Optional guide. No completion target.</p>` + rows + '</div>';
}
// Home checklists store only the current period locally, not a diary.
const homeMemory = {};
let homeStorageBlocked = false;
let homeHidden = false, homeOpenKind = '';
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
  now=lifeActionNow(now);if(!now)return;
  homeOpenKind=kind;
  const value=homeCurrent(kind,now), id=h[kind][i].id;
  value.done=value.done.includes(id) ? value.done.filter(x=>x!==id) : [...value.done,id];
  try { localStorage.setItem('lifeos_home_v1_'+kind,JSON.stringify(value)); }
  catch (_) { homeStorageBlocked=true; }
  render();
}
function homeHide(now){
  if(!lifeActionNow(now))return;
  homeHidden=!homeHidden; render();
}
function homeRows(h,kind,now){
  const done=homeCurrent(kind,now).done;
  return h[kind].map((item,i) =>
    `<label class="chk"><input type="checkbox" ${done.includes(item.id)?'checked':''} onchange="homeToggle('${kind}',${i},'${lifeControlDate(now)}')">` +
    `<span>${esc(item.name)}</span></label>`).join('');
}
function renderHomeCare(h,now){
  if(h.status!=='ready') return '<section class="card"><h2>Home &amp; Personal Care</h2><p>Check private configuration.</p></section>';
  const heading='<section class="card kitchen"><span class="eyebrow">Home &amp; Personal Care</span>';
  if(homeHidden) return heading+'<p>Paused for now. Nothing is missed.</p>'+
    `<button class="btn" onclick="homeHide('${lifeControlDate(now)}')">Show guide</button></section>`;
  const daily=homeRows(h,'daily',now), weekly=homeRows(h,'weekly',now);
  const suggestion=h.daily.find(x=>!homeCurrent('daily',now).done.includes(x.id));
  const optional=h.optional.map(x=>`<li>${esc(x)}</li>`).join('');
  return heading+'<h2>A small reset</h2><p class="lf-note">Pick what helps today; one task is enough. Rest and leisure count too.</p>' +
    (suggestion ? `<p><b>One idea:</b> ${esc(suggestion.name)}</p>` : '<p>Nothing else needs a check-in today.</p>') +
    `<details class="lf-fold" ${homeOpenKind==='daily'?'open':''}><summary>Optional 10-minute daily reset</summary>`+daily+'</details>' +
    `<details class="lf-fold" ${homeOpenKind==='weekly'?'open':''}><summary>Weekly care</summary>`+weekly+'</details>' +
    (optional?'<details class="lf-fold"><summary>Optional personal care and admin</summary><ul>'+optional+'</ul></details>':'') +
    '<p class="lf-note">'+(homeStorageBlocked?'Storage unavailable; changes are temporary.':'Current period only, on this device.')+
    ' Tap a checked item to undo. No carry-over or score.</p>'+
    `<button class="btn" onclick="homeHide('${lifeControlDate(now)}')">Pause for now</button></section>`;
}
function renderFitness(f,now,e,equipment){
  if(f.status !== 'ready') return '<section class="card"><h2>Fitness</h2><p>Check private configuration.</p></section>';
  const choice = fitnessCurrent(now);
  const plans = {easy:'Easy',planned:'As planned',rest:'Rest'};
  const buttons = Object.entries(plans).map(([v,label]) =>
    `<button type="button" aria-pressed="${v===choice}" onclick="fitnessChoose('${v}','${lifeControlDate(now)}')">${label}</button>`
  ).join('');
  const plan = f.week[(now.getDay()+6)%7];
  const status = choice === 'finished' ? 'Enough for today.' : (plans[choice] || 'Choose what suits you today.');
  const routine = f.routine.map(s => `<div class="slot"><span class="t">${esc(s.time)}</span><span>${esc(s.what)}</span></div>`).join('');
  const week = f.week.map((w,i) => `<li><b>${['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][i]}</b> - ${esc(w)}</li>`).join('');
  return '<section class="card kitchen fitness"><span class="eyebrow">Fitness</span>' +
    `<h2>${esc(plan)}</h2><p class="lf-note">A flexible idea, not a required session.</p>` +
    `<div class="fitness-choices kitchen-controls" role="group" aria-label="Choose today">${buttons}</div>` +
    `<p role="status">${status}</p>` +
    `<div class="fitness-choices"><button class="btn" type="button" onclick="fitnessChoose('finished','${lifeControlDate(now)}')">Enough for today</button>` +
    (choice ? `<button class="btn" type="button" onclick="fitnessUndo('${lifeControlDate(now)}')">Undo</button>` : '') + '</div>' +
    '<p class="lf-note">No makeup session. Choices stay temporary in this tab. Leave time to eat, rest and travel.</p>' +
    (e ? renderExerciseGuide(e,now,equipment) : '') +
    '<details class="lf-fold"><summary>Morning routine</summary>' + routine + '</details>' +
    '<details class="lf-fold"><summary>Flexible week</summary><ul>' + week + '</ul></details>' +
    (f.event_date ? `<p class="lf-note">Optional event: ${esc(f.event_date)}. Distance undecided.</p>` : '') +
    '<p class="lf-note">No automatic progression.</p></section>';
}
let legacyGroceryTemporary=false;
const legacyGroceryMemory=new Map();
function groceryRead(key){
  if(legacyGroceryMemory.has(key))return legacyGroceryMemory.get(key);
  try{return localStorage.getItem(key);}catch(e){legacyGroceryTemporary=true;return null;}
}
function toggleGrocery(i,now){
  if(!lifeActionNow(now))return;
  const g=(DATA.life.groceries||[])[i];if(!g)return;
  const key='lifeos_groc_'+i+'_'+g.item,value=(groceryRead(key)??(g.done?'1':'0'))==='1'?'0':'1';
  try{localStorage.setItem(key,value);legacyGroceryMemory.delete(key);}
  catch(e){legacyGroceryMemory.set(key,value);legacyGroceryTemporary=true;}
  render();
}
const QUICK_AREAS = {german: 'German', study: 'Study', lab: 'Lab'};
let quickBusy = false;
async function quickLog(area){
  if(!QUICK_AREAS[area] || quickBusy || !lifeActionNow()) return;
  if(typeof lifeStale==='function'&&lifeStale(new Date())){toast('Refresh the dated view before logging.');return;}
  quickBusy = true;
  try{
    const r = await apiPost('/api/log', {action: 'hours', area, hours: '0.5'});
    if(r){ toast('Logged 30 min · ' + QUICK_AREAS[area]); refreshState(); }
  } finally { setTimeout(() => { quickBusy = false; }, 1500); }
}
function plainCmd(s){ return String(s || '').replace(/`lifeos log (hours|health|proof|ledger)[^`]*`/g, (m, a) => 'the ' + a + ' log').replace(/`lifeos week`/g, 'the weekly report').replace(/`[^`]*`/g, ''); }
function emptyState(line, form){ return `<div class="empty-state"><p>${line}</p>${form || ''}</div>`; }
function addForm(kind, placeholder, label){ if(typeof lifeStale==='function'&&lifeStale(new Date()))return ''; return `<form class="add-line" onsubmit="return lifeAdd(event,'${kind}')"><input class="input" name="t" maxlength="200" placeholder="${esc(placeholder)}" aria-label="${esc(label)}"><button class="btn primary" type="submit">${esc(label)}</button></form>`; }
async function lifeAdd(ev, kind){
  ev.preventDefault();
  if(!lifeActionNow())return false;
  if(typeof lifeStale==='function'&&lifeStale(new Date())){toast('Refresh the dated view before saving.');return false;}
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
  if(typeof lifeRenderedNow!=='undefined')lifeRenderedNow=lifeShift(now,0);
  if(typeof lifeIntegrated==='function'&&(lifeIntegrated(DATA.life||{})||lifeSelectedDate!==null))return renderLifeOverview(DATA.life,now);
  const life = DATA.life || {}, order = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'], dn = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][now.getDay()];
  const iso = now.getFullYear() + '-' + String(now.getMonth() + 1).padStart(2, '0') + '-' + String(now.getDate()).padStart(2, '0');
  const hm = String(now.getHours()).padStart(2, '0') + ':' + String(now.getMinutes()).padStart(2, '0'), gym = life.gym || {}, hasGym = Object.keys(gym).length > 0;
  const title = s => String(s || '').replace(/\s*\(.*\)\s*/, '');
  const modern=[life.fitness,life.kitchen,life.home_care].some(Boolean);
  const meals = (life.kitchen ? [] : life.meals || []).map(m => {
    const n = String(m.name), mo = n.match(/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b\s*(.*)$/i), kc = n.match(/about ([\d,]+) kcal(?:, (\d+) g protein)?/i);
    const kind = /^(Breakfast|Snack)\b/i.test(n) ? 'daily' : (mo ? 'day' : 'note'), what = mo ? mo[2].replace(/\(.*$/, '').trim() : n.replace(/\(.*$/, '').trim();
    return {kind, day: mo ? mo[1][0].toUpperCase() + mo[1].slice(1).toLowerCase() : '', what: what || n, detail: m.detail, kcal: kc ? Number(kc[1].replace(',', '')) : 0, protein: kc && kc[2] ? Number(kc[2]) : 0};
  });
  const rank = x => /breakfast/i.test(x.what) ? 0 : /lunch/i.test(x.what) ? 1 : /snack/i.test(x.what) ? 2 : /dinner/i.test(x.what) ? 3 : 4;
  const todays = meals.filter(x => x.kind === 'daily' || (x.kind === 'day' && x.day === dn)).sort((a, b) => rank(a) - rank(b));
  const kcal = todays.reduce((s, x) => s + x.kcal, 0), prot = todays.reduce((s, x) => s + x.protein, 0);
  const mealRow = x => `<div class="lf-meal"><b>${esc(x.what)}</b><span>${esc(x.detail)}</span>${!modern&&x.kcal ? `<small>${x.kcal} kcal${x.protein ? ' · ' + x.protein + ' g protein' : ''}</small>` : ''}</div>`;
  const classToday = (life.classes || []).filter(c => c.date === iso).map(c => c.what), nextClass = (life.classes || []).find(c => c.date > iso);
  const slots = life.schedule || [], nextIdx = slots.findIndex(x => x.time >= hm);
  const more = (k, ph, label) => typeof lifeStale==='function'&&lifeStale(now)?'':
    `<details class="quiet-details"><summary>Add another</summary>${addForm(k, ph, label)}</details>`;
  const sched = slots.map((x, i) => `<div class="slot${i < (nextIdx < 0 ? slots.length : nextIdx) ? ' past' : (i === nextIdx ? ' next' : '')}"><span class="t">${esc(x.time)}</span><span>${esc(x.what)}</span></div>`).join('') + (slots.length ? more('week', '07:30 Gym', 'Add to today') : '')
    || emptyState('No plan for today yet.', addForm('week', '05:00 Wake, water, gym bag', 'Add to today'));
  const nextLine = nextIdx >= 0 ? `<span>Next <b>${esc(slots[nextIdx].time)}</b> ${esc(slots[nextIdx].what)}</span>` : (slots.length ? '<span>Nothing else planned today. Rest counts.</span>' : '');
  const classLine = classToday.length ? `<span>Class today <b>${esc(classToday.join(' · '))}</b></span>` : (nextClass ? `<span>Next class <b>${esc(nextClass.date)}</b> ${esc(nextClass.what)}</span>` : '');
  const short = x => x.length > 18 ? x.slice(0, 17) + '…' : x;
  const strip = order.map(d => `<span class="${d === dn ? 'today' : ''}" title="${esc(title(gym[d]) || (hasGym ? 'rest' : '·'))}">${d} · ${esc(short(title(gym[d]) || (hasGym ? 'rest' : '·')))}</span>`).join('');
  const noteRe = /^(budget|shopping days|main shop|check day|check your)/i;
  const groc = (life.kitchen ? [] : life.groceries || []).map((g, i) => Object.assign({i}, g));
  const items = groc.filter(g => !noteRe.test(g.item)), notes = groc.filter(g => noteRe.test(g.item));
  const isOn = g => { const v = groceryRead('lifeos_groc_' + g.i + '_' + g.item); return v ? v === '1' : g.done; };
  const box = g => `<label class="chk ${isOn(g) ? 'done' : ''}"><input type="checkbox" ${isOn(g) ? 'checked' : ''} onchange="toggleGrocery(${g.i},'${lifeControlDate(now)}')"><span>${esc(g.item)}</span></label>`;
  const open = items.filter(g => !isOn(g)), done = items.filter(isOn), pct = items.length ? Math.round(100 * done.length / items.length) : 0;
  const groceries = items.length ? `<div class="lf-progress"><b style="width:${pct}%"></b></div><p class="lf-note">${done.length} of ${items.length} bought</p><div class="lf-list">${open.map(box).join('') || '<p class="empty">All bought.</p>'}</div>`
    + (done.length ? `<details class="lf-fold"><summary>Bought (${done.length})</summary>${done.map(box).join('')}</details>` : '')
    + '<p class="lf-note">'+(legacyGroceryTemporary?'Temporary in this tab.':'Checks stay on this device.')+'</p>'
    + more('groceries', 'Eggs', 'Add item')
    + (notes.length ? `<details class="lf-fold"><summary>Shopping plan</summary>${notes.map(g => `<p class="lf-note">${esc(g.item)}</p>`).join('')}</details>` : '')
    : emptyState('Your shopping list is empty.', addForm('groceries', 'Eggs', 'Add item'));
  const week = order.map(d => { const r = meals.filter(x => x.kind === 'day' && x.day === d); return r.length ? `<h4>${d}</h4>${r.map(mealRow).join('')}` : ''; }).join('');
  const every = meals.filter(x => x.kind === 'daily').map(mealRow).join(''), rules = meals.filter(x => x.kind === 'note');
  const fold = (week || every) ? `<details class="lf-fold"><summary>Whole week of meals</summary>${every ? '<h4>Every day</h4>' + every : ''}${week}</details>` : '';
  const ruleFold = rules.length ? `<details class="lf-fold"><summary>Rules and notes (${rules.length})</summary>${rules.map(x => `<p class="lf-note"><b>${esc(x.what)}</b> ${esc(x.detail)}</p>`).join('')}</details>` : '';
  const mealCard = meals.length ? `<section class="card"><span class="eyebrow">Today’s meals</span>${!modern&&kcal ? `<div class="lf-chips"><span class="lf-chip">${kcal} kcal</span>${prot ? `<span class="lf-chip">${prot} g protein</span>` : ''}</div>` : ''}${todays.map(mealRow).join('') || '<p class="empty">No meals planned for today.</p>'}${more('meals', 'Dinner: rice and lentils', 'Add meal')}${fold}${ruleFold}</section>`
    : `<section class="card"><span class="eyebrow">Meals</span>${emptyState('No meals planned yet.', addForm('meals', 'Sunday prep: rice, chicken, lentils', 'Add meal'))}</section>`;
  const fitnessCard=life.fitness?renderFitness(life.fitness,now,life.exercises,life.equipment)+
    (life.fitness.status==='ready'&&typeof renderLifeEquipment==='function'?renderLifeEquipment(life.equipment,now):''):'';
  const homeCard = life.home_care ? renderHomeCare(life.home_care,now) : '';
  const kitchenCard = life.kitchen ? renderKitchen(life.kitchen, now) : '';
  const mismatch=typeof lifeDateNotice==='function'?lifeDateNotice(now):'';
  const singleLead=typeof lifeDayLead==='function'&&[life.kitchen,life.fitness,life.home_care].some(Boolean)?lifeDayLead(life,now,now):null;
  const shownMeals = life.kitchen ? '' : mealCard;
  const shownGroceries = life.kitchen ? '' :
    `<section class="card"><span class="eyebrow">Groceries</span>${groceries}</section>`;
  const heatCard = DATA.heat ? `<section class="card"><span class="eyebrow">Evidence · last ${DATA.heat.weeks.length} weeks</span>${renderHeat(DATA.heat)}</section>` : '';
  const quickCard = `<section class="card"><span class="eyebrow">Log a 30-minute block</span><div class="chips">${Object.keys(QUICK_AREAS).map(a => `<button class="btn" onclick="quickLog('${a}')">${esc(QUICK_AREAS[a])}</button>`).join('')}</div><p class="lf-note">One tap adds one row of 0.5 hours to today’s hours log. Rows are never edited from here, so tap once.</p></section>`;
  return `<div class="lf"><section class="lf-hero"><span class="eyebrow">${esc(dn)} · ${esc(iso)}</span><h1>Life</h1>${mismatch}<p class="lead">${singleLead?esc(singleLead.title):life.fitness ? 'Choose your pace' : esc(title(gym[dn]) || (hasGym ? 'Rest day' : 'No training plan yet'))}</p>${!life.fitness && (gym[dn] || '').match(/\(.*\)/) ? `<span class="mono">${esc((gym[dn].match(/\((.*)\)/) || [])[1])}</span>` : ''}<div class="lf-sub">${nextLine}${classLine}</div>${life.fitness ? '' : '<div class="lf-week">' + strip + '</div>'}</section>
    ${fitnessCard}${homeCard}${kitchenCard}<div class="lf-grid"><section class="card"><span class="eyebrow">Your day</span>${sched}</section>${shownMeals}</div>
    <div class="lf-grid">${heatCard}${quickCard}</div>
    ${shownGroceries}</div>`;
}
"""

LIFE_OVERVIEW_JS = r"""
function lifeOverviewStyle(){
  if(typeof document==='undefined'||document.getElementById('life-overview-css')) return;
  const st=document.createElement('style'); st.id='life-overview-css';
  st.textContent = `
.life-overview{display:grid;gap:14px;max-width:1180px;margin:0 auto}
.life-top{display:grid;gap:12px;padding:clamp(16px,3vw,26px);border:1px solid var(--line);border-radius:24px;
background:linear-gradient(125deg,color-mix(in srgb,var(--moss) 14%,var(--paper)),var(--paper) 60%)}
.life-tophead{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}
.life-top h1{font:750 clamp(1.9rem,5vw,3rem)/1.1 var(--font-display);margin:4px 0}
.life-top p{margin:0;color:var(--muted)}
.life-weeknav{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px}
.life-weeknav button,.life-arrow{min-width:44px;border:1px solid var(--line);border-radius:12px;background:var(--paper);color:var(--text);
cursor:pointer;min-height:44px;padding:6px;display:grid;place-items:center;gap:2px}
.life-weeknav button[aria-pressed=true]{border:2px solid var(--moss);background:color-mix(in srgb,var(--moss) 14%,var(--paper))}
.life-arrow{min-width:44px}.life-weeknav small{font-size:.68rem;color:var(--muted)}.life-weeknav b{font:700 1.05rem var(--font-display)}
.life-weeknav button[aria-current=date] small{font-weight:750;color:var(--text)}
.life-navhead{display:flex;justify-content:space-between;align-items:center;gap:12px}
.life-switch{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,108px),1fr));gap:8px;padding:3px}
.life-tile{min-width:0;text-align:left;border:1px solid var(--line);border-radius:16px;background:var(--paper);color:var(--text);
padding:12px;display:grid;gap:7px;cursor:pointer;min-height:86px;flex:1 0 124px;scroll-snap-align:start}
.life-tile[aria-pressed=true]{border-color:var(--moss);background:color-mix(in srgb,var(--moss) 10%,var(--paper))}
.life-tile b{font:700 .95rem var(--font-display)}.life-tile small{font-size:.76rem;line-height:1.35;color:var(--muted)}
.life-icon{width:24px;height:24px;stroke:var(--moss);stroke-width:1.7;fill:none;stroke-linecap:round;stroke-linejoin:round}
.life-heroidea{display:flex;gap:18px;align-items:center;flex-wrap:wrap;justify-content:space-between}
.life-heroidea h2{font:750 clamp(1.35rem,4vw,2rem)/1.2 var(--font-display);margin:5px 0}
.life-heroidea p{margin:5px 0;color:var(--muted)}.life-heroidea>div{flex:1 1 190px}
.life-simple-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:12px}
.life-simple-card{border:1px solid var(--line);padding:16px;border-radius:16px;background:var(--paper);display:grid;gap:6px}
.life-simple-card.life-heroidea{display:flex;background:color-mix(in srgb,var(--moss) 5%,var(--paper))}
.life-simple-card h3{margin:0;font:700 1rem var(--font-display)}.life-simple-card p{margin:0;color:var(--muted);font-size:.9rem}
.life-simple-card .btn{justify-self:start;min-height:44px}.life-detail{display:grid;gap:12px}
.life-equipment{display:grid;gap:8px}.life-equipment article{border:1px solid var(--line);border-radius:12px;padding:12px}
.fitness .fitness-choices.kitchen-controls{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))}
.exercise-row,[id^=equipment-step-]{scroll-margin-top:85px}
.exercise-row{display:flex;align-items:center;gap:8px;justify-content:space-between;padding:8px 0;border-top:1px solid var(--hair)}
.exercise-row .btn{min-height:44px;flex-shrink:0}
.life-equipment h4{margin:0 0 3px;font-size:1rem}.life-equipment p{margin:5px 0;font-size:.84rem;color:var(--muted)}
.life-readonly{border:1px dashed var(--line);padding:12px;border-radius:10px;color:var(--muted)}
.life-overview button:focus-visible{outline:2px solid var(--blue);outline-offset:3px}
.card.life-today-summary{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-bottom:12px}
.life-today-summary>div{flex:1 1 180px}.life-today-summary p{margin:4px 0}
@media(min-width:850px){.life-simple-grid{grid-template-columns:1fr 1fr}.life-switch{display:grid;grid-template-columns:repeat(5,1fr)}}
@media(max-width:480px){.life-switch{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:4px;overflow:visible}
.life-tile{min-height:64px;padding:6px;place-items:center;text-align:center;gap:3px}.life-tile b{font-size:.72rem}
.life-tile small{display:none}.life-weeknav{grid-template-columns:repeat(auto-fit,minmax(44px,1fr));gap:3px}.life-weeknav button{padding:4px 2px}}
@media(max-width:340px){.life-switch{grid-template-columns:repeat(3,minmax(0,1fr))}.life-tile{min-width:44px}}
`;
  document.head.appendChild(st);
}
// Overview navigation stays separate from actual-day checklist state.
let lifeSelectedDate=null, lifePreviewOrigin=null, lifeRenderedNow=null, lifePanel='overview', lifeKitchenView='auto', lifeKitchenDate='';
const LIFE_PANELS=['overview','fitness','kitchen','home','schedule'];
function lifeReady(l,panel){
  const k=l.kitchen, f=l.fitness, h=l.home_care;
  const nonempty=v=>Array.isArray(v)&&v.length>0;
  if(panel==='kitchen') return k?.status==='ready'&&nonempty(k.items)&&nonempty(k.meals)&&nonempty(k.steps);
  if(panel==='fitness') return f?.status==='ready'&&Array.isArray(f.week)&&f.week.length===7&&nonempty(f.routine);
  if(panel==='home') return h?.status==='ready'&&nonempty(h.daily)&&nonempty(h.weekly);
  return false;
}
function lifeReadyCount(l){return ['kitchen','fitness','home'].filter(p=>lifeReady(l,p)).length;}
function lifeIntegrated(l){ return lifeReadyCount(l)>=2; }
function lifeShift(now,n){
  const day=new Date(now.getFullYear(),now.getMonth(),now.getDate(),12);
  day.setDate(day.getDate()+n); return day;
}
function lifeDateFromKey(key){
  const [y,m,d]=key.split('-').map(Number);return new Date(y,m-1,d,12);
}
function lifeCivilOffset(now,day){
  const utc=d=>Date.UTC(d.getFullYear(),d.getMonth(),d.getDate());
  return Math.round((utc(day)-utc(now))/86400000);
}
function lifeRenderedDay(now){return lifeSelectedDate?lifeDateFromKey(lifeSelectedDate):lifeShift(now,0);}
function lifeStale(now){return !!DATA.as_of_date&&DATA.as_of_date!==lifeDayKey(now);}
function lifeDateNotice(now){
  return lifeStale(now)?'<p class="lf-note">Dates as of '+esc(DATA.as_of_date)+
    ' · This device '+esc(lifeDayKey(now))+'. Device guides only; refresh before saving dated records.</p>':'';
}
function lifeFocus(selector){
  if(typeof document!=='undefined') document.querySelector(selector)?.focus();
}
function lifeSetKitchenView(view,day){
  lifeKitchenView=['meals','shopping'].includes(view)?view:'auto';lifeKitchenDate=lifeDayKey(day);
}
function lifeSelectDate(key,now=new Date(),explicitToday=false,origin=''){
  if(!/^\d{4}-\d{2}-\d{2}$/.test(key||''))return;
  const day=lifeDateFromKey(key), offset=lifeCivilOffset(now,day), wasPreview=lifeSelectedDate!==null;
  if(lifeDayKey(day)!==key||Math.abs(offset)>365)return;
  const crossed=wasPreview&&lifePreviewOrigin!==lifeDayKey(now)||origin&&origin!==lifeDayKey(now);
  if(offset===0&&(!crossed||explicitToday)){
    lifeSelectedDate=null;lifePreviewOrigin=null;
    if(wasPreview&&lifePanel==='kitchen')lifeSetKitchenView(now.getDay()===6?'shopping':'auto',now);
  }else{
    if(!wasPreview)lifePreviewOrigin=origin||lifeDayKey(now);
    lifeSelectedDate=key;
  }
  render();lifeFocus('.life-weeknav [aria-pressed=true]:not([disabled])');
}
function lifeSelectDay(offset){
  if(!Number.isInteger(offset)||Math.abs(offset)>365)return;
  const now=lifeRenderedNow||new Date();lifeSelectDate(lifeDayKey(lifeShift(now,offset)),now,offset===0);
}
function lifeNavigateDate(key,origin){lifeSelectDate(key,new Date(),false,origin);}
function lifeSelectToday(){lifeSelectDate(lifeDayKey(new Date()),new Date(),true);}
function lifeDayKeys(event){
  if(event.key==='ArrowLeft'||event.key==='ArrowRight'){
    event.preventDefault();
    const day=lifeRenderedDay(lifeRenderedNow||new Date());
    lifeNavigateDate(lifeDayKey(lifeShift(day,event.key==='ArrowLeft'?-1:1)),lifeDayKey(lifeRenderedNow||new Date()));
  }
}
function lifeKitchenSelect(view){
  if(lifeSelectedDate!==null)return;
  if(['meals','shopping'].includes(view)){
    lifeSetKitchenView(view,lifeRenderedNow||new Date());render();lifeFocus('.life-kitchen-switch [aria-pressed=true]');
  }
}
function lifeKitchenPanel(k,now){
  const saved=lifeKitchenDate===lifeDayKey(now)?lifeKitchenView:'auto';
  const view=saved==='auto'?(now.getDay()===6?'shopping':'meals'):saved;
  const tabs='<div class="kitchen-controls life-kitchen-switch" role="group" aria-label="Kitchen sections">'+
    [['meals','Meals & prep'],['shopping','Shopping list']].map(([key,label])=>
       `<button aria-pressed="${view===key}" onclick="lifeKitchenSelect('${key}')">${label}</button>`).join('')+'</div>';
  const next=now.getDay()===6?
    `<button class="btn" onclick="lifeNavigateDate('${lifeDayKey(lifeShift(now,1))}','${lifeDayKey(now)}')">`+
    'Preview Sunday prep &rarr;</button>':'';
  return tabs+next+renderKitchen(k,now,view);
}
function lifeOpenPanel(panel,view){
  if(LIFE_PANELS.includes(panel)){
    lifePanel=panel;
    if(panel==='kitchen'&&lifeSelectedDate===null&&view)lifeSetKitchenView(view,lifeRenderedNow||new Date());
    render();lifeFocus('.life-switch [aria-pressed=true]');
  }
}
function lifeDetailKeys(event){
  if(event.key==='Escape' && lifePanel!=='overview'){event.preventDefault();lifeOpenPanel('overview');}
}
function lifeOpenFromToday(panel,view){
  lifeSelectedDate=null;lifePreviewOrigin=null;lifePanel=LIFE_PANELS.includes(panel)?panel:'overview';
  lifeSetKitchenView(view,new Date());setTab('life');
  if(panel==='kitchen'&&view)lifeScroll(view==='meals'?'life-kitchen-prep':'life-kitchen-shopping');
  else if(lifeIntegrated(DATA.life||{}))lifeScroll('life-detail-panel');
}
function lifeDayKey(day){
  return [day.getFullYear(),String(day.getMonth()+1).padStart(2,'0'),String(day.getDate()).padStart(2,'0')].join('-');
}
function lifeDayName(day){return ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'][day.getDay()];}
function lifeWeekIndex(day){return (day.getDay()+6)%7;}
function lifeIcon(name){
  const paths={overview:'M4 4h7v7H4z M13 4h7v7h-7z M4 13h7v7H4z M13 13h7v7h-7z',
    fitness:'M4 9v6 M7 6v12 M17 6v12 M20 9v6 M7 12h10',
    kitchen:'M5 8h14l-2 12H7z M9 8V5a3 3 0 0 1 6 0v3',
    home:'M3 11l9-8 9 8 M5 10v10h14V10 M10 20v-6h4v6',
    schedule:'M4 6h16v14H4z M8 3v6 M16 3v6 M4 11h16'};
  return `<svg class="life-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]||paths.overview}"/></svg>`;
}
function lifeFitnessTitle(l,day){
  const i=lifeWeekIndex(day);
  if(l.exercises?.status==='ready') return l.exercises.days[i].title;
  if(l.fitness?.status==='ready') return l.fitness.week[i];
  return 'Flexible movement or rest';
}
function lifeKitchenTitle(day){
  return day.getDay()===0?'Sunday meal prep':day.getDay()===6?'Saturday refill check':'Meals and ingredients';
}
// One descriptive day lead. Preview branches before inspecting any actual-day state.
function lifeDayLead(l,day,actual,context={}){
  const readOnly=context.preview===true||lifeDayKey(day)!==lifeDayKey(actual);
  const weekday=day.getDay(), kitchen=lifeReady(l,'kitchen'), fitness=lifeReady(l,'fitness'), home=lifeReady(l,'home');
  const lead=(key,title,reason,panel='',kitchenView='',label='',suggest=false,rank=80)=>
    ({key,title,reason,panel,kitchenView,label,suggest,rank,readOnly});
  if(weekday===6&&kitchen){
    if(readOnly)return lead('refill','Saturday refill check','Preview the planned list; no device status is shown.',
      'kitchen','shopping','Open shopping list');
    const unsettled=l.kitchen.items.map(item=>kitchenStatus(item,actual)).some(x=>x==='unchecked'||x==='needed');
    if(unsettled)return lead('refill','Saturday refill check',kitchenStoreBlocked?
      'Status is temporary; check pantry supplies and choose only what needs replacing.':'Check pantry supplies and choose only what needs replacing.',
      'kitchen','shopping','Open shopping list',true,25);
    return lead('refill-settled','Your refill list is checked',kitchenStoreBlocked?
      'Status is temporary; browser storage is unavailable. Leave the afternoon open.':
      'Checked on this device. Leave the afternoon open.','kitchen','shopping','Review shopping list');
  }
  if(weekday===0&&kitchen){
    if(!readOnly&&kitchenPrepHidden)return lead('prep-hidden','Leave today open','Guide hidden for now; nothing is marked missed.',
      'kitchen','meals','Review prep options');
    return lead('prep','Make next week easier, if you want.',readOnly?'Preview the existing prep guide.':'Your Sunday prep guide is here if useful.',
      'kitchen','meals','Open prep guide',!readOnly,25);
  }
  if(weekday===0)return lead('sunday-rest','Leave Sunday open','No prep guide is available; rest or open a guide if you want.');
  if(!readOnly&&fitness&&fitnessState.day===fitnessDay(actual)){
    if(fitnessState.choice==='rest')return lead('rest','Rest today','Rest is selected for this session. Nothing else is required.');
    if(fitnessState.choice==='finished')return lead('finished','Enough for today','You finished for this session. Leave the day open.');
  }
  if(weekday===6&&!home)return lead('saturday-open','Leave today open','No refill guide is available. You can open a guide if you want.');
  if(fitness&&weekday!==6)return lead('life-choice',readOnly?lifeFitnessTitle(l,day):'Choose your pace',
    readOnly?'A plan preview, not a session record.':'Open the optional guide, take an easier option, or rest.',
    'fitness','','View guide',!readOnly);
  if(home&&!readOnly&&homeHidden)return lead('home-paused','Leave today open','Home guide paused for now. Nothing is missed.');
  if(home)return lead('home-choice','A small home reset, if useful','Optional ideas, not a checklist you have to complete.',
    'home','','Open home guide',!readOnly);
  if(kitchen)return lead('kitchen-choice','Meals and ingredients','Your existing kitchen guide is here if useful.',
    'kitchen','meals','Open kitchen guide',!readOnly);
  return lead('open','Leave today open','No usable private guide is configured here.');
}
function todayLifeCandidate(now){
  if(lifeStale(now))return null;
  const lead=lifeDayLead(DATA.life||{},now,now);
  if(!lead.suggest)return null;
  return {...lead,key:'life:'+lead.key+':'+lifeDayKey(now),kind:'life',action:'life'};
}
function lifeTile(name,title,detail){
  return `<button class="life-tile" type="button" aria-pressed="${lifePanel===name}" onclick="lifeOpenPanel('${name}')">`+
    lifeIcon(name)+`<b>${title}</b><small>${esc(detail)}</small></button>`;
}
function lifeNav(now,day){
  const selected=lifeCivilOffset(now,day), first=selected-lifeWeekIndex(day),origin=lifeDayKey(now);
  const disabled=n=>Math.abs(n)>365?' disabled':'';
  const buttons=Array.from({length:7},(_,i)=>{
    const offset=first+i, d=lifeShift(now,offset), label=lifeDayName(d)+' '+lifeDayKey(d);
    return `<button type="button" aria-label="${label}" ${offset===0?'aria-current="date"':''}`+
      ` aria-pressed="${offset===selected}" tabindex="${offset===selected?0:-1}"${disabled(offset)}`+
      ` onclick="lifeNavigateDate('${lifeDayKey(d)}','${origin}')"><small>${lifeDayName(d).slice(0,3)}</small><b>${d.getDate()}</b></button>`;
  }).join('');
  const prev=lifeDayKey(lifeShift(day,-1)), next=lifeDayKey(lifeShift(day,1));
  return '<div class="life-navhead"><button class="life-arrow" aria-label="Previous day"'+disabled(selected-1)+
    ` onclick="lifeNavigateDate('${prev}','${origin}')">&larr;</button><button class="btn" onclick="lifeSelectToday()">Today</button>`+
    '<button class="life-arrow" aria-label="Next day"'+disabled(selected+1)+
    ` onclick="lifeNavigateDate('${next}','${origin}')">&rarr;</button></div>`+
    '<div class="life-weeknav" role="group" aria-label="Choose a day" onkeydown="lifeDayKeys(event)">'+buttons+'</div>';
}
function lifeSummaryCard(panel,title,detail){
  return `<article class="life-simple-card">${lifeIcon(panel)}<h3>${esc(title)}</h3><p>${esc(detail)}</p>`+
    `<button class="btn" onclick="lifeOpenPanel('${panel}')">Open guide &rarr;</button></article>`;
}
function renderLifeAgenda(l,day,lead){
  const panels=[['fitness','Fitness','Optional exercises and equipment'],['kitchen',lifeKitchenTitle(day),'Shopping and meal ideas'],
    ['home','Home & personal care','Optional home reset ideas']];
  const other=panels.filter(([p])=>p!==lead.panel&&lifeReady(l,p)).map(([p,t,d])=>lifeSummaryCard(p,t,d)).join('');
  const missing=panels.filter(([p])=>l[p==='home'?'home_care':p]&&!lifeReady(l,p)).map(([,t])=>esc(t)+' unavailable').join(' · ');
  const action=lead.panel&&(lead.suggest||lead.readOnly||lead.key==='refill-settled')?
    `<button class="btn" onclick="lifeOpenPanel('${lead.panel}','${lead.kitchenView}')">${esc(lead.label)} &rarr;</button>`:'';
  return '<section class="life-simple-card life-heroidea"><div>'+lifeIcon(lead.panel||'overview')+
    `<h2>${esc(lead.title)}</h2><p>${esc(lead.reason)}</p></div>`+action+'</section>'+
    (other?'<div class="life-simple-grid">'+other+'</div>':'')+(missing?'<p class="lf-note">'+missing+'</p>':'');
}
function lifeScroll(id){
  if(typeof document==='undefined') return;
  const target=document.getElementById(id)||document.querySelector('.fitness');
  if(target){target.setAttribute('tabindex','-1');target.scrollIntoView({block:'start',behavior:'instant'});target.focus({preventScroll:true});}
}
function lifeEquipmentLink(e,day,i){
  const found=e?.status==='ready'&&e.days[lifeWeekIndex(day)].some(x=>x.step===i);
  return found?`<button class="btn" onclick="lifeScroll('equipment-step-${i}')">Find machine</button>`:'';
}
function renderLifeEquipment(e,day){
  if(!e) return '';
  if(e.status!=='ready') return '<p class="lf-note">Equipment reference unavailable.</p>';
  const items=e.days[lifeWeekIndex(day)];
  if(!items.length) return '';
  const rows=items.map((x,i)=>`<article id="equipment-step-${x.step??'ref-'+i}" tabindex="-1"><h4>${esc(x.name)}</h4>`+
    `<b>${esc(x.german)}</b><p>Look for: ${esc(x.cue)}</p><p>Alternative: ${esc(x.alternative)}</p>`+
    (Number.isInteger(x.step)?`<button class="btn" onclick="lifeScroll('exercise-step-${x.step}')">Back to exercise</button>`:'')+
    '</article>').join('');
  return '<section class="card life-equipment"><h3>Find the equipment</h3>'+
    '<p class="lf-note">Common names and recognition cues, not verified gym inventory. Ask staff to show setup if unfamiliar.</p>'+
    rows+'</section>';
}
function lifeReadonly(l,day,panel){
  const note='<p class="life-readonly">Read-only plan for this date. Checklists and choices are for the actual day only.</p>';
  if(panel==='fitness'){
    if(!lifeReady(l,'fitness'))return note+'<p class="lf-note">Fitness guide unavailable.</p>';
    const e=l.exercises?.status==='ready'?l.exercises.days[lifeWeekIndex(day)]:null;
    const steps=e?e.steps.map((x,i)=>`<li id="exercise-step-${i}" tabindex="-1">${esc(x)} ${lifeEquipmentLink(l.equipment,day,i)}</li>`).join(''):'';
    return note+`<section class="card"><h2>${esc(lifeFitnessTitle(l,day))}</h2><ul>${steps}</ul></section>`+
      renderLifeEquipment(l.equipment,day);
  }
  if(panel==='kitchen'){
    const k=l.kitchen;
    if(!lifeReady(l,'kitchen'))return note+'<p class="lf-note">Kitchen guide unavailable.</p>';
    const guide=k?.status==='ready'?k.meals.map(x=>`<li>${esc(x)}</li>`).join(''):'';
    const prep=k?.status==='ready'&&day.getDay()===0?k.steps.map(x=>`<li>${esc(x)}</li>`).join(''):'';
    const restock=k?.status==='ready'&&day.getDay()===6?[...k.items]:[];
    const refill=restock.sort((a,b)=>kitchenPriority(a.group)-kitchenPriority(b.group))
      .map(x=>`<li>${esc(x.name)} - ${esc(x.pack)}</li>`).join('');
    const check=refill?'<p>Check existing pantry stock, expiry dates and storage first. Buy only what is needed.</p><ul>'+refill+'</ul>':'';
    const origin=lifeDayKey(lifeRenderedNow||day);
    const nearby=day.getDay()===6?
      `<button class="btn" onclick="lifeNavigateDate('${lifeDayKey(lifeShift(day,1))}','${origin}')">Preview Sunday prep &rarr;</button>`:
      day.getDay()===0?`<button class="btn" onclick="lifeNavigateDate('${lifeDayKey(lifeShift(day,-1))}','${origin}')">&larr; Saturday refill</button>`:'';
    const meals=(refill||prep)?'<details class="lf-fold"><summary>Meal ideas</summary><ul>'+guide+'</ul></details>':'<ul>'+guide+'</ul>';
    return note+`<section class="card"><h2>${lifeKitchenTitle(day)}</h2>`+nearby+check+
      (prep?'<ol>'+prep+'</ol>':'')+meals+'</section>';
  }
  if(panel==='home'){
    if(!lifeReady(l,'home'))return note+'<p class="lf-note">Home guide unavailable.</p>';
    const h=l.home_care, items=h?.status==='ready'?[...h.daily,...(day.getDay()===0?h.weekly:[])]:[];
    return note+'<section class="card"><h2>Optional home ideas</h2><ul>'+
      items.map(x=>`<li>${esc(x.name)}</li>`).join('')+'</ul></section>';
  }
  return note+lifeSchedule(l,day,false);
}
function lifeSchedule(l,day,editable){
  const classes=(l.classes||[]).filter(x=>x.date===lifeDayKey(day)).map(x=>`<p>${esc(x.what)}</p>`).join('');
  const slots=(l.schedule||[]).map(x=>`<div class="slot"><span class="t">${esc(x.time)}</span><span>${esc(x.what)}</span></div>`).join('');
  return '<section class="card"><h2>Schedule</h2>'+(classes||'<p class="lf-note">No class listed.</p>')+
    (slots||'<p class="lf-note">No general routine listed.</p>')+
    (editable?addForm('week','07:30 Activity','Add to routine'):'')+
    '<p class="lf-note">Routine reference, not a calendar commitment.</p></section>';
}
function lifeTools(){
  const quick=Object.keys(QUICK_AREAS).map(a=>`<button class="btn" onclick="quickLog('${a}')">${esc(QUICK_AREAS[a])}</button>`).join('');
  return '<details class="card quiet-details"><summary>Learning logs and evidence</summary>'+
    '<p class="lf-note">Log a 30-minute block (adds one row).</p><div class="chips">'+quick+'</div>'+
    (DATA.heat?renderHeat(DATA.heat):'')+'</details>';
}
function lifeDetail(l,now,day,lead){
  if(lifePanel==='overview') return renderLifeAgenda(l,day,lead);
  if(lead.readOnly) return lifeReadonly(l,day,lifePanel);
  if(lifePanel==='fitness') return (l.fitness?renderFitness(l.fitness,now,l.exercises,l.equipment):'<p>No fitness guide configured.</p>')+
    renderLifeEquipment(l.equipment,day);
  if(lifePanel==='kitchen') return l.kitchen?lifeKitchenPanel(l.kitchen,now):'<p>No kitchen guide configured.</p>';
  if(lifePanel==='home') return l.home_care?renderHomeCare(l.home_care,now):'<p>No home guide configured.</p>';
  const canWrite=!lifeStale(now);
  return lifeSchedule(l,day,canWrite)+(canWrite?lifeTools():'');
}
function renderLifeOverview(l,now){
  lifeStyle(); lifeOverviewStyle();lifeRenderedNow=lifeShift(now,0);
  const day=lifeRenderedDay(now), lead=lifeDayLead(l,day,now,{preview:lifeSelectedDate!==null});
  const mark=lead.readOnly?'Plan preview':'Today',date=day.toLocaleDateString(undefined,{month:'long',day:'numeric',year:'numeric'});
  return '<div class="life-overview"><header class="life-top"><div class="life-tophead"><div>'+
    `<span class="eyebrow">Life overview / ${mark}</span><h1>${lifeDayName(day)}</h1><p aria-live="polite">${esc(date)}</p></div></div>`+
    (lead.readOnly&&lifePanel==='overview'?'<p class="life-readonly">Read-only plan preview. Choices remain on the actual day.</p>':'')+
    lifeDateNotice(now)+lifeNav(now,day)+'</header><nav class="life-switch" aria-label="Life sections">'+
    lifeTile('overview','Overview','A calm daily view')+lifeTile('fitness','Fitness','Exercises and equipment')+
    lifeTile('kitchen','Kitchen','Meals, shopping and prep')+lifeTile('home','Home','Care and reset')+
    lifeTile('schedule','Schedule','Routine and classes')+'</nav>'+
    '<section class="life-detail" id="life-detail-panel" tabindex="-1" aria-label="Selected life section"'+
    ' onkeydown="lifeDetailKeys(event)">'+lifeDetail(l,now,day,lead)+'</section></div>';
}
function renderLifeTodaySummary(l,now){
  if(!lifeIntegrated(l))return '';
  const lead=lifeDayLead(l,now,now);
  return '<section class="card life-today-summary">'+lifeIcon(lead.panel||'overview')+
    `<div><span class="eyebrow">Life today</span><h3>${esc(lead.title)}</h3><p>${esc(lead.reason)}</p></div>`+
    (lead.panel&&lead.suggest?
      `<button class="btn" onclick="lifeOpenFromToday('${lead.panel}','${lead.kitchenView}')">${esc(lead.label)}</button>`:'')+'</section>';
}
"""
