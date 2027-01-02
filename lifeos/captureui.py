"""Today: the owner's own why, a quick capture box and the wins log.

The strip quotes a goal's why exactly as written and adds only numbers that are in the data. No generated pep talk."""

CAPTURE_JS = r"""
function capDay(){ const d = new Date(); return Math.floor((d - new Date(d.getFullYear(), 0, 0)) / 86400000); }
function whyStrip(day,gentle=false){
  const goals = (DATA.goals || []).filter(g => g.status === 'active' && g.why);
  if(!goals.length) return '';
  const g = goals[(day === undefined ? capDay() : day) % goals.length];
  const facts = gentle ? 'Lighter day: one small step is enough.' : [g.title, g.days_left !== null && g.days_left >= 0 ? g.days_left + ' days to the target' : '', g.week_hours > 0 ? g.week_hours + ' h ' + g.area + ' this week' : ''].filter(Boolean).join(' · ');
  return `<section class="why-strip" aria-label="Your why"><blockquote>${esc(g.why)}</blockquote><p>${esc(facts)}</p></section>`;
}
function captureCard(){
  const c = DATA.capture || {inbox: [], wins: []};
  const inbox = c.inbox.map(x => `<li><span>${esc(x.text)}<small>${esc(x.date)}</small></span><span class="cap-act"><button class="chip" data-id="${esc(x.id)}" onclick="capTask(this.dataset.id)" aria-label="Make task: ${esc(x.text)}">Make task</button><button class="chip" data-id="${esc(x.id)}" onclick="capClear(this.dataset.id)" aria-label="Mark done: ${esc(x.text)}">Done</button></span></li>`).join('');
  const wins = c.wins.slice(0, 3).map(x => `<li><span>${esc(x.text)}<small>${esc(x.date)}</small></span></li>`).join('');
  return `<section class="card cap-card" aria-label="Capture"><form class="add-line" onsubmit="return capSubmit(event)"><input class="input" id="cap-input" name="t" maxlength="300" placeholder="Idea or win" aria-label="Capture"><button class="btn" type="submit" data-kind="idea">Save idea</button><button class="btn" type="button" onclick="capWin()">Log a win</button></form><button type="button" class="btn capture-inline-trigger">Open inbox</button>${inbox ? `<ul class="cap-list">${inbox}</ul>` : ''}${wins ? `<h3 class="cap-h">Recent wins</h3><ul class="cap-list wins">${wins}</ul>` : ''}</section>`;
}
function learningCard(){
  const L = DATA.hourly_learning;
  if(!L || (!L.today && !L.last)) return '';
  const rated = (L.tracks || []).filter(t => t.answers >= 5).sort((a, b) => a.accuracy - b.accuracy);
  const weakest = rated.length && rated[0].accuracy < 60 ? rated[0].track : '';
  const chips = (L.tracks || []).map(t => `<span class="lesson-stat${t.track === weakest ? ' weak' : ''}"><b>${esc(t.track)}</b>${t.answers ? esc(t.right) + ' of ' + esc(t.answers) + ' correct' : 'No answers yet'}${t.track === weakest ? ' · weakest' : ''}</span>`).join('');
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
  const out=[], days=iso=>Math.round((Date.parse(iso)-Date.parse(today))/86400000);
  const validDate=iso=>{
    if(!/^\d{4}-\d{2}-\d{2}$/.test(iso||'')||!Number.isFinite(days(iso))) return false;
    const [y,m,d]=iso.split('-').map(Number), date=new Date(iso);
    return date.getUTCFullYear()===y&&date.getUTCMonth()+1===m&&date.getUTCDate()===d;
  };
  const dueTasks=(DATA.tasks||[]).filter(t=>!['done','archived'].includes(t.status)&&validDate(t.due));
  dueTasks.forEach(t=>out.push({text:t.goal||t.id,date:t.due,days:days(t.due),task:t.id,
    detail:t.done_when,kind:'Task deadline',hard:true}));
  const applications=DATA.applications||{};
  (applications.rows||applications.due||[]).filter(a=>applicationOpen(a.status)).forEach(a=>{
    const date=validDate(a.date)?a.date:'', remaining=date?days(date):a.days_left;
    if(a.item && Number.isFinite(remaining)) out.push({text:a.item,date,days:remaining,detail:a.next,
       kind:'Application deadline',hard:true});
  });
  (DATA.app_plan||[]).filter(s=>validDate(s.start_by)).forEach(s=>out.push({text:s.item,detail:s.what,
    date:s.start_by,days:days(s.start_by),kind:'Personal target',when:s.start_by,hard:false}));
  (DATA.plan_deadlines||[]).filter(d=>validDate(d.date)&&(d.hard||d.approx||days(d.date)>=0)).forEach(d=>{
    const hard=d.hard===true&&!d.approx&&!d.end;
    const when=d.end?d.date+' to '+d.end:d.approx?new Date(d.date).toLocaleDateString(undefined,
      {month:'short',year:'numeric',timeZone:'UTC'}):hard?'':d.date;
    out.push({text:d.text,date:d.date,days:days(d.date),kind:d.end||d.approx?'Planning window':hard?'Weekly deadline':'Planning date',
      hard,when,windowActive:validDate(d.end)&&days(d.end)>=0});
  });
  ((DATA.capture||{}).reminders||[]).filter(r=>validDate(r.date)).forEach(r=>out.push({text:r.text,date:r.date,
    days:days(r.date),remind:r.id,kind:'Reminder'}));
  (DATA.goals||[]).filter(g=>g.status==='active').forEach(g=>(g.milestones||[]).forEach(m=>{
    if(!m.done&&validDate(m.date)) out.push({text:m.text,date:m.date,days:days(m.date),when:m.date,
      kind:'Goal target',goal:g.title});
  }));
  const assessments=[...(DATA.confirmed_sittings||[]),...(DATA.exam_radar||[])], sittingKeys=new Set();
  assessments.filter(r=>validDate(r.date)&&days(r.date)>=0).forEach(r=>{
    const confirmed=!r.approx&&['confirmed','booked','scheduled-on-demand'].includes(r.status);
    const written=['written','written-exam'].includes(r.kind);
    if(confirmed){const key=JSON.stringify([r.date,r.topic,r.kind]);if(sittingKeys.has(key))return;sittingKeys.add(key);}
    const when=r.approx?new Date(r.date).toLocaleDateString(undefined,{month:'short',year:'numeric',timeZone:'UTC'}):r.date;
    const kind=confirmed?'Confirmed assessment':r.approx||r.status==='window'?'Assessment window':
      r.status==='target'?'Assessment target':'Unconfirmed assessment date';
    out.push({text:r.topic,date:r.date,days:days(r.date),kind,when:confirmed?'':when,hard:false,confirmed,written});
  });
  const sprint=DATA.sprint;
  if(sprint&&validDate(sprint.date)&&days(sprint.date)>=0&&!out.some(x=>x.confirmed&&x.date===sprint.date&&x.text===sprint.topic)){
    out.push({text:sprint.topic,date:sprint.date,days:days(sprint.date),kind:'Confirmed assessment',
      hard:false,confirmed:true,written:true});
  }
  return out.sort((a,b)=>a.days-b.days||Number(!!b.hard)-Number(!!a.hard));
}
function urgentCommitment(today){
  return upcomingItems(today).find(item=>item.hard&&item.days>=0&&item.days<=7);
}
function openUpcoming(){
  const section=document.getElementById('upcoming');
  if(section){ section.focus(); section.scrollIntoView({block:'start'}); }
  return false;
}
function openUpcomingItem(key){
  const section=document.getElementById('upcoming');
  const row=section&&[...section.querySelectorAll('[data-date-key]')].find(el=>el.dataset.dateKey===key);
  if(!row) return openUpcoming();
  for(let parent=row.parentElement;parent&&parent!==section;parent=parent.parentElement){
    if(parent.tagName==='DETAILS') parent.open=true;
  }
  row.setAttribute('tabindex','-1');row.focus({preventScroll:true});row.scrollIntoView({block:'center'});
  return false;
}
function upcomingRow(item,relative=true,omitTask=''){
  const action=item.task&&item.task!==omitTask?`<button class="chip" data-task="${esc(item.task)}" onclick="openTask(this.dataset.task)"
    aria-label="Open task: ${esc(item.text)}">Open</button>`:item.remind&&relative?`<button class="chip" data-id="${esc(item.remind)}"
    onclick="remindDone(this.dataset.id)" aria-label="Complete reminder: ${esc(item.text)}">Done</button>`:'';
  const due=item.when||(item.date?(item.date+(relative?' · '+deadlineLabel(item.days):'')):
    relative?deadlineLabel(item.days)+' · Date not recorded':'Date not recorded');
  const label=item.days<0?'late':item.days===0?'today':item.days<=3?'soon':'later';
  const detail=[item.kind,item.detail].filter(Boolean).join(' · ');
  return `<li class="${item.days<0&&!item.when?'late':''}" data-due="${label}"
    data-date-key="${esc(todayDateKey(item))}">
    <span class="up-text" title="${esc(item.text)}">${esc(item.text)}${detail?'<small>'+esc(detail)+'</small>':''}</span>
    <span class="cap-act"><b>${esc(due)}</b>${action}</span></li>`;
}
function upcomingCard(items=upcomingItems(),ctx=null){
  const date=ctx?.date||isoLocal(new Date()), relative=!ctx?.stale, life=DATA.life||{}, chosen=ctx?.chosen;
  const omitTask=chosen?.action==='task'||chosen?.action==='project'&&!chosen.href?chosen.id:'';
  const near=items.filter(x=>actionablyOverdue(x)||x.days>=0&&x.days<=1&&(x.hard||x.remind||x.confirmed));
  if(!near.length){const next=items.find(x=>x.days>=2&&x.days<=7&&(x.hard||x.confirmed));if(next)near.push(next);}
  const remaining=items.filter(x=>!near.includes(x));
  const outside=remaining.filter(x=>!actionablyOverdue(x)&&!deadlineHorizon([x],30).length);
  const rows=list=>`<ul class="cap-list">${list.map(x=>upcomingRow(x,relative,omitTask)).join('')}</ul>`;
  const more=outside.length?`<details class="quiet-details"><summary>Other dated items · ${outside.length}</summary>
    ${rows(outside)}</details>`:'';
  const classes=(life.classes||[]).filter(c=>c.date===date);
  const routine=(life.schedule||[]).map(x=>`<li>${esc(x.time)} · ${esc(x.what)}</li>`).join('');
  const nextClass=(life.classes||[]).find(c=>c.date>date);
  const show=near.slice(0,3), extra=near.slice(3);
  const rest=extra.length?`<details class="quiet-details"><summary>More dated commitments · ${extra.length}</summary>${rows(extra)}</details>`:'';
  return `<section id="upcoming" tabindex="-1" class="card cap-card today-dates" aria-label="Upcoming">
    <h2>Known dates</h2>${ctx?.stale?`<p class="mono">Dates as of ${esc(date)} · This device ${esc(ctx.localDate)}</p>`:''}
    ${classes.length?`<ul class="today-classes">${classes.map(c=>`<li><b>Class · ${esc(c.date)}</b> ${esc(c.what)}</li>`).join('')}</ul>`:
      '<p class="empty">No class listed for this date.</p>'}
    ${show.length?rows(show):'<p class="empty">No imminent dated items recorded.</p>'}${rest}
    <details class="quiet-details"><summary>More dates &amp; routine</summary>${deadlineRail(remaining,relative,omitTask)}${more}
      ${nextClass?`<p>Next listed class · ${esc(nextClass.date)} · ${esc(nextClass.what)}</p>`:''}
      ${routine?`<p class="mono">General routine (not a booked commitment)</p><ul>${routine}</ul>`:''}</details>
    ${relative?`<details class="quiet-details"><summary>Add a reminder</summary><form class="add-line" onsubmit="return remindSubmit(event)">
      <input id="reminder-text" class="input" name="t" maxlength="300" required placeholder="What to remember" aria-label="Reminder">
      <input id="reminder-date" class="input date" name="d" type="date" required aria-label="Reminder date">
      <button class="btn" type="submit">Add</button></form></details>`:''}</section>`;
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
function captureSheetStatus(message){
  const el=document.getElementById('capture-inbox-status');
  if(el) el.textContent=message;
}
const capturePending = new Map();
async function captureIntent(kind, text){
  const random=globalThis.crypto;
  if(!random?.getRandomValues) return {};
  const bytes=new TextEncoder().encode(kind+'\\n'+text.replace(/\s+/g,' '));
  const hex=b=>Array.from(b).map(x=>x.toString(16).padStart(2,'0')).join('');
  const key=random.subtle ? hex(new Uint8Array(await random.subtle.digest('SHA-256',bytes))) : kind+'|'+text;
  if(capturePending.has(key)) return {key,id:capturePending.get(key),store:!!random.subtle};
  const known=random.subtle && typeof readStudioRecord==='function' ? readStudioRecord('capture_request_'+kind) : null;
  const id=known?.key===key && /^[a-f0-9]{32}$/.test(known.id) ? known.id : hex(random.getRandomValues(new Uint8Array(16)));
  if(capturePending.size>=8) capturePending.delete(capturePending.keys().next().value);
  capturePending.set(key,id);
  if(random.subtle && typeof writeStudioRecord==='function') writeStudioRecord('capture_request_'+kind,{key,id});
  return {key,id,store:!!random.subtle};
}
function captureIntentDone(kind, intent){
  if(!intent.id) return;
  if(capturePending.get(intent.key)===intent.id) capturePending.delete(intent.key);
  if(intent.store && typeof readStudioRecord==='function' && typeof writeStudioRecord==='function'
      && readStudioRecord('capture_request_'+kind)?.id===intent.id) writeStudioRecord('capture_request_'+kind,null);
}
async function capSend(kind, text){
  captureSheetStatus('Saving…');
  const intent = await captureIntent(kind, text);
  const r = await apiPost('/api/capture', {action: 'add', kind, text, request_id:intent.id});
  if(r) captureIntentDone(kind,intent);
  const message=kind==='win'?'Win logged':'Idea saved';
  captureSheetStatus(r ? message : 'Could not confirm the save. You can try again.');
  if(r) toast(message);
  return r;
}
const pendingDrafts = new Set();
function acknowledgeDraft(input, value){
  const key=typeof draftKey==='function'?draftKey(input):input.id;
  const live=(input.id&&document.getElementById(input.id))||input;
  const same=typeof draftKey!=='function'||draftKey(live)===key;
  if(same&&live.value===value)live.value='';
  if(typeof state.drafts!=='undefined'&&state.drafts[key]===value&&(!same||live.value===''))clearDraft(key);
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
  captureSheetStatus('Saving…');
  try{
    const r = await apiPost('/api/capture', {action, id});
    captureSheetStatus(r ? message : 'Could not confirm the change. You can try again.');
    if(r){ toast(message); await refreshState(); }
  }finally{ pendingCaptureActions.delete(id); }
}
function capClear(id){ return actOnCapture('clear', id, 'Idea marked done'); }
function capTask(id){ return actOnCapture('convert', id, 'Task created'); }
let captureReturn=null, captureMode='inbox';
function captureDrawerTools(root){
  if(typeof document.querySelectorAll!=='function') return;
  document.querySelectorAll('.rail-tools,.phone-tools').forEach(bar=>{
    if(bar.querySelector('.capture-trigger')) return;
    const trigger=document.createElement('button');
    trigger.type='button'; trigger.className='rail-tool capture-trigger'; trigger.textContent='Inbox';
    trigger.setAttribute('aria-haspopup','dialog'); trigger.setAttribute('aria-label','Open Capture Inbox');
    bar.append(trigger);
    trigger.addEventListener('click',()=>captureDrawerOpen(trigger));
  });
  root?.querySelectorAll('.capture-inline-trigger').forEach(button=>{
    button.setAttribute('aria-haspopup','dialog');
    button.addEventListener('click',()=>captureDrawerOpen(button));
  });
}
function captureDrawerOpen(from=document.activeElement){
  if(document.getElementById('find') || document.getElementById('capture-inbox')) return;
  captureReturn=from; captureMode='inbox';
  const dialog=document.createElement('dialog');
  dialog.id='capture-inbox'; dialog.setAttribute('aria-labelledby','capture-inbox-heading');
  dialog.innerHTML=`<div class="capture-sheet">
    <header><div><span class="eyebrow">Quick capture</span><h2 id="capture-inbox-heading">Capture Inbox</h2></div><button class="btn" type="button" data-capture-close>Close</button></header>
    <p>Save a thought without leaving this page. Make it a task when it’s ready.</p>
    <form class="capture-sheet-form" onsubmit="return capSubmit(event)">
      <label for="capture-inbox-draft">New idea</label>
      <input id="capture-inbox-draft" class="input" name="t" maxlength="300" required autocomplete="off">
      <button class="btn primary" type="submit">Save idea</button>
    </form>
    <div class="capture-filters" role="group" aria-label="Capture state">
      <button class="chip" data-capture-filter="inbox" type="button">To triage</button>
      <button class="chip" data-capture-filter="recent" type="button">Recent processed</button>
    </div>
    <p class="mono" id="capture-inbox-status" role="status"></p>
    <section aria-label="Capture items" id="capture-inbox-rows" tabindex="-1"></section>
  </div>`;
  document.body.append(dialog);
  const draft=dialog.querySelector('input');
  draft.value=state.drafts?.[draft.id] || '';
  dialog.querySelector('[data-capture-close]').addEventListener('click',()=>dialog.close());
  dialog.querySelectorAll('[data-capture-filter]').forEach(button=>button.addEventListener('click',()=>{
    captureMode=button.dataset.captureFilter; captureDrawerRender();
  }));
  dialog.addEventListener('keydown',e=>{ if(e.key==='Escape') e.stopPropagation(); });
  dialog.addEventListener('click',e=>{if(e.target===dialog) dialog.close();});
  dialog.addEventListener('close',()=>{
    dialog.remove();
    if(!dialog.dataset.navigating){
      const target=captureReturn?.isConnected ? captureReturn : [...document.querySelectorAll('.capture-trigger')].find(el=>el.offsetWidth);
      target?.focus();
    }
    captureReturn=null;
  });
  captureDrawerRender();
  dialog.showModal();
  dialog.querySelector('[data-capture-close]').focus();
}
function captureDrawerRender(){
  const dialog=document.getElementById('capture-inbox'); if(!dialog) return;
  dialog.querySelectorAll('[data-capture-filter]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.captureFilter===captureMode)));
  const c=DATA.capture || {}, recent=captureMode==='recent', rows=(recent ? c.recent : c.inbox) || [];
  const host=dialog.querySelector('#capture-inbox-rows');
  const active=host.contains(document.activeElement) ? document.activeElement.dataset : null;
  const count=recent ? rows.length : (c.inbox_total ?? rows.length);
  const summary=recent ? 'Processed ideas · newest captures first' : count+' '+(count===1?'idea':'ideas')+' to triage';
  host.innerHTML=`<p class="mono">${esc(summary)}${count>rows.length ? ' · showing '+rows.length+' newest' : ''}</p>`+
    (rows.length ? '<ul class="cap-list">'+rows.map(row=>{
      const action=recent ? (row.status==='converted' && row.task ? `<button class="btn" type="button" data-task="${esc(row.task)}">Open task</button>` : '') :
        `<button class="btn" type="button" data-action="convert" data-id="${esc(row.id)}" aria-label="Make task: ${esc(row.text)}">Make task</button><button class="btn" type="button" data-action="clear" data-id="${esc(row.id)}" aria-label="Mark done: ${esc(row.text)}">Mark done</button>`;
      return `<li><span><b>${esc(row.text)}</b><small>Captured ${esc(row.date)}${recent ? (row.status==='converted'?' · Converted':' · Done') : ''}</small></span><div class="cap-act">${action}</div></li>`;
    }).join('')+'</ul>' : `<p class="empty">${recent ? 'No processed ideas are recorded.' : 'The inbox is clear.'}</p>`);
  const actions=[...host.querySelectorAll('button')];
  actions.forEach(button=>button.addEventListener('click',()=>captureDrawerAction(dialog,button)));
  if(active) (actions.find(b=>active.id===b.dataset.id && active.action===b.dataset.action && active.task===b.dataset.task) || host).focus({preventScroll:true});
}
async function captureDrawerAction(dialog,button){
  if(button.dataset.task){ dialog.dataset.navigating='1'; dialog.close(); openTask(button.dataset.task); return; }
  const action=button.dataset.action, id=button.dataset.id;
  if(!id || pendingCaptureActions.has(id)) return;
  const peers=[...button.closest('.cap-act').querySelectorAll('button')];
  peers.forEach(el=>{el.setAttribute('aria-disabled','true');});
  try { await (action==='convert' ? capTask(id) : capClear(id)); }
  finally { peers.forEach(el=>el.removeAttribute('aria-disabled')); }
}
document.addEventListener('keydown', e => {
  const t = e.target, typing = t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName);
  if(e.key === 'c' && !typing && !t?.isContentEditable && !e.metaKey && !e.ctrlKey && !e.altKey && !document.getElementById('capture-inbox') && !document.getElementById('find')){ const i = document.getElementById('cap-input'); e.preventDefault(); if(i) i.focus(); else captureDrawerOpen(); }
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
/* Cross-screen Capture: same private ledger; accessible modal and narrow action sheet. */
.rail-tools{flex-wrap:wrap}
#capture-inbox{width:min(590px,calc(100vw - 24px));max-width:none;max-height:calc(100dvh - 28px);overflow:auto;overscroll-behavior:contain;color:var(--ink);background:var(--paper);border:1px solid var(--line-strong);border-radius:var(--r-lg);padding:clamp(14px,4vw,25px)}
#capture-inbox::backdrop{background:rgba(10,12,18,.54)}
.capture-sheet header{display:flex;align-items:start;justify-content:space-between;gap:12px}.capture-sheet h2,.capture-sheet header .eyebrow{margin:0}.capture-sheet>p{color:var(--muted)}
.capture-sheet form,.capture-filters{display:flex;gap:var(--sp-2);align-items:end;flex-wrap:wrap;margin:12px 0}
.capture-sheet-form label{flex:1 0 100%;font-size:var(--fs-2);color:var(--muted)}.capture-sheet-form .input{flex:1;min-width:0;font-size:16px}
.capture-sheet .btn,.capture-sheet .chip{min-height:44px}.capture-sheet [aria-pressed=true]{border-color:var(--blue);color:var(--ink);background:var(--accent-soft)}
#capture-inbox-status:empty{display:none}.capture-sheet [aria-disabled=true]{opacity:.66}.capture-sheet #capture-inbox-rows{scroll-margin-block-start:12px}.capture-sheet .cap-list li{align-items:flex-start}
.capture-sheet :focus-visible{outline:2px solid var(--blue);outline-offset:3px}
.capture-inline-trigger{margin-block:8px}.focus-mode .phone-tools .capture-trigger{display:none}
@media(max-width:470px){
  .phone-tools{gap:4px;left:8px}.phone-tools .rail-tool{padding:6px 8px;min-height:44px}
  .phone-tools .capture-trigger{min-width:44px}
  #live-badge{top:auto!important;bottom:calc(68px + env(safe-area-inset-bottom,0px))!important;max-width:52vw!important}
  #capture-inbox{max-height:calc(100dvh - env(safe-area-inset-top,0px) - 12px);width:100%;margin:auto 0 0;border-radius:var(--r-lg) var(--r-lg) 0 0;padding-bottom:calc(16px + env(safe-area-inset-bottom,0px))}
}
@media(max-width:390px){
  .capture-sheet .cap-list li{display:grid;grid-template-columns:1fr;gap:6px}
  .capture-sheet .cap-act{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:7px}
  .capture-sheet .btn{overflow-wrap:anywhere;white-space:normal}
  :is(.today-primary,.study-first .focus-card,[id^="task-"],[data-project-launch]) :is(.btn,.chip){min-height:44px;max-width:100%;white-space:normal;overflow-wrap:anywhere}
  :is(.today-primary,.study-first .focus-card,[id^="task-"],[data-project-launch]) .btn.primary{display:flex;align-items:center;justify-content:center;text-align:center;width:100%}
  [id^="task-"]{scroll-margin-block-start:68px}[id^="task-"]>div:first-child>.mono{min-width:0;overflow-wrap:anywhere}
}
@media(prefers-reduced-motion:reduce){#capture-inbox,#capture-inbox::backdrop{scroll-behavior:auto;transition:none;animation:none}}
"""
