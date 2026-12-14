"""Field Desk for Today and the weekly commitment ledger."""
WEEKLY_JS = r"""
const WEEKLY_MINUTES = [15,45,90];
function weeklyData(){ return DATA.weekly_hub || {week:'',weeks:{}}; }
function weeklyItems(week = weeklyData().week){ return weeklyData().weeks[week] || []; }
function weeklyProgress(rows){ return rows.filter(r=>r.status==='proved').length; }
function chooseWeeklyStep(rows, minutes){
  const open = rows.filter(r=>r.status==='open');
  const fit = open.find(r=>r.minutes<=minutes);
  if(fit) return {item:fit,title:fit.title,detail:fit.outcome,minutes:fit.minutes};
  return open.length ? {item:open[0],title:open[0].small,detail:'First step for '+open[0].title,minutes} : null;
}
function weeklyBudget(){ return state.weeklyBudget || (todayShape(state.checkin).gentle ? 15 : 45); }
function pickWeeklyBudget(n){
  state.weeklyBudget=n; render();
  document.querySelector('.week-budget [aria-pressed="true"]')?.focus();
}
function weeklyClock(){
  const left=Math.max(0,Math.ceil(((state.weeklyFocus?.ends || 0)-Date.now())/1000));
  const output=document.getElementById('week-focus-clock');
  if(output) output.textContent=left ? Math.floor(left/60)+':'+String(left%60).padStart(2,'0') : 'Block finished';
  if(!left && state.weeklyInterval){ clearInterval(state.weeklyInterval); state.weeklyInterval=null; }
  if(!left && typeof studioHandrailSync==='function') studioHandrailSync();
}
function validWeeklyFocus(row){
  return row && row.week===weeklyData().week && Number.isFinite(row.ends) &&
    row.ends >= Date.now()-86400000 && row.ends <= Date.now()+90*60000 &&
    weeklyItems(row.week).some(item=>item.id===row.id && item.status==='open') ? row : null;
}
function restoreWeeklyFocus(){
  state.weeklyFocus=validWeeklyFocus(readStudioRecord('weekly'));
  if(state.weeklyFocus?.ends > Date.now()) state.weeklyInterval=setInterval(weeklyClock,1000);
}
function startWeeklyFocus(id,minutes){
  state.weeklyFocus={id,week:weeklyData().week,ends:Date.now()+minutes*60000};
  writeStudioRecord('weekly',state.weeklyFocus);
  state.focusMode=true; document.body.classList.add('focus-mode');
  clearInterval(state.weeklyInterval);
  state.weeklyInterval=setInterval(weeklyClock,1000);
  render(); weeklyClock();
  document.getElementById('week-focus-clock')?.focus();
}
function stopWeeklyFocus(){
  clearInterval(state.weeklyInterval); state.weeklyInterval=null; state.weeklyFocus=null;
  writeStudioRecord('weekly',null);
  state.focusMode=false; document.body.classList.remove('focus-mode');
  render(); document.querySelector('.week-budget [aria-pressed="true"]')?.focus();
}
function openWeeklyProof(id){
  state.focusMode=false; document.body.classList.remove('focus-mode');
  state.reviewWeek=weeklyData().week; setTab('reflection');
  setAgendaFilter('all');
  const details=document.getElementById('weekly-details-'+id);
  if(details){details.open=true; details.querySelector('input')?.focus();}
}
function fieldDesk(next, priority){
  const minutes=weeklyBudget(), plan=chooseWeeklyStep(weeklyItems(),minutes);
  const fallback=minutes===15 ? `<h2>Start with one small step</h2><p>Use 15 minutes for one recall question or an outline of your next task.</p><div><button class="btn" onclick="setTab('practice')">Open Recall</button></div>` :
    next || `<h2>Choose what to move forward</h2><p>Set a weekly commitment or open your study desk.</p><div><button class="btn" onclick="setTab('learning')">Open study desk</button></div>`;
  const commitment=plan ? `<h2>${esc(plan.title)}</h2><p>${esc(plan.detail)}</p><div><button class="btn primary" data-id="${esc(plan.item.id)}" onclick="startWeeklyFocus(this.dataset.id,${plan.minutes})">Start ${plan.minutes}-minute block</button></div>` : fallback;
  const body=priority && next ? next + `<p>Use up to ${minutes} minutes on the first step.</p>${plan ? '<details class="quiet-details"><summary>Work on a weekly commitment</summary>'+commitment+'</details>' : ''}` : commitment;
  const running=state.weeklyFocus, current=running && weeklyItems().find(item=>item.id===running.id && item.status==='open');
  const focus=current ? `<div class="week-active"><p>Focus block for ${esc(current.title)}</p><p><b>Done when:</b> ${esc(current.outcome)}</p><p id="week-focus-clock" role="timer" tabindex="-1">${running.ends<=Date.now() ? 'Block finished' : 'Focus block running'}</p><div class="chips">
    <button class="btn" data-id="${esc(current.id)}" onclick="openWeeklyProof(this.dataset.id)">Record proof</button>
    <button class="btn" onclick="stopWeeklyFocus()">Close block</button></div></div>` : '';
  return `<section class="week-focus" aria-label="Next action"><span class="week-label">Available time</span><div class="week-budget" role="group" aria-label="Available time">
    ${WEEKLY_MINUTES.map(n=>`<button class="btn" aria-pressed="${n===minutes}" onclick="pickWeeklyBudget(${n})">${n} min</button>`).join('')}</div>
    ${focus || body}</section>`;
}
function weeklySummary(){
  const rows=weeklyItems(), count=weeklyProgress(rows);
  const proof=rows.filter(r=>r.status==='proved' && r.proof).slice(-2).reverse();
  const entries=rows.filter(r=>r.status!=='carried').map(r=>`<li><strong>${esc(r.title)}</strong><small>${r.status==='proved' ? 'Proved' : esc(r.outcome)}</small></li>`).join('');
  return `<section class="week-sheet" aria-labelledby="week-summary-heading"><h2 id="week-summary-heading">This week</h2>
    ${rows.length ? `<p>${count} of ${rows.length} commitments proved</p><progress value="${count}" max="${rows.length}" aria-label="Commitments proved"></progress>
      ${entries ? '<ul class="week-list">'+entries+'</ul>' : ''}` : '<p>Choose up to three outcomes and decide what will prove each one.</p>'}
    ${proof.length ? `<details class="quiet-details"><summary>Recent proof</summary><ul class="week-list">${proof.map(r=>`<li><b>${esc(r.title)}</b><small>${esc(r.proof)}</small></li>`).join('')}</ul></details>` : ''}
    <div><button class="btn" onclick="state.reviewWeek='';setTab('reflection')">${rows.length ? 'Open Weekly Review' : 'Set weekly commitments'}</button></div></section>`;
}
function weekDate(iso){
  const start=new Date(iso+'T12:00:00Z'), end=new Date(start.getTime()+6*86400000);
  const format=d=>d.toLocaleDateString(undefined,{month:'short',day:'numeric',timeZone:'UTC'});
  return format(start)+' – '+format(end);
}
function weekRow(item, week){
  const active=week<=weeklyData().week, carried=item.status==='carried';
  return `<li><div class="week-row-heading"><h3>${esc(item.title)}</h3><span>${item.status==='proved' ? 'Proved' : carried ? 'Carried forward' : item.minutes+' min'}</span></div>
    <p>${esc(item.outcome)}</p>${item.proof ? `<p class="week-proof">${esc(item.proof)} <time datetime="${esc(item.proved_on)}">${esc(item.proved_on)}</time></p>` : ''}
    ${active && !carried ? `<details id="weekly-details-${esc(item.id)}" class="quiet-details"><summary>${item.proof ? 'Edit proof' : 'Record proof'}</summary>
      <form class="week-form" data-id="${esc(item.id)}" data-week="${esc(week)}" onsubmit="return weeklySubmit(event,'prove')">
        <label>What did you produce or verify?<input class="input" id="proof-${esc(item.id)}" name="proof" maxlength="300" required autocomplete="off" placeholder="One result, artifact or link…" value="${esc(state.drafts?.['proof-'+item.id] ?? item.proof)}"></label>
        <button type="submit" class="btn primary">Save proof</button></form></details>` : ''}
    ${active && item.status==='open' ? `<button type="button" class="chip" data-id="${esc(item.id)}" data-week="${esc(week)}" onclick="carryWeekly(this)">Carry forward</button>` : ''}</li>`;
}
function telegramWeeklyNote(week){
  const tally=DATA.telegram_week;
  if(!tally || !week || tally.from!==week) return '';
  const count=Number(tally.answered)||0, right=Math.min(count,Number(tally.right)||0);
  return '<p class="mono" aria-label="Telegram practice summary">Telegram practice · '+(count>0 ? count+' answered, '+right+' correct' : 'No recorded answers this week')+'. Separate from commitments proved.</p>';
}
function telegramReceipts(week){
  if (DATA.telegram_week?.from!==week || !DATA.telegram_receipts?.length) return '';
  const rows=DATA.telegram_receipts.map(r=>`<li><strong>${esc(r.topic)} · ${r.correct ? 'Correct' : 'Review'}</strong>
    <small><time datetime="${esc(r.at)}">${esc(r.at.replace('T',' '))}</time> · <code>${esc(r.ref)}</code></small>
    <small>Saved in the log · ${r.feedback_sent ? 'Telegram accepted feedback or a receipt' : 'Feedback delivery not confirmed'}</small></li>`).join('');
  return `<details class="quiet-details"><summary>Recent Telegram answer receipts</summary><ul class="week-list">${rows}</ul></details>`;
}
const AGENDA_FILTERS=['all','open','proved','carried'];
function agendaFilter(){
  const value=state.agendaFilter || (typeof readStudioRecord==='function' && readStudioRecord('week-agenda')?.filter);
  return AGENDA_FILTERS.includes(value) ? value : 'all';
}
function setAgendaFilter(filter,focus=false){
  if(!AGENDA_FILTERS.includes(filter)) return;
  state.agendaFilter=filter;
  if(typeof writeStudioRecord==='function') writeStudioRecord('week-agenda',{filter});
  render();
  if(focus) document.getElementById('week-agenda-'+filter)?.focus({preventScroll:true});
}
function weeklyAgenda(rows,week){
  const filter=agendaFilter(), visible=rows.filter(r=>filter==='all'||r.status===filter);
  return `<div class="week-agenda-filters" role="group" aria-label="Agenda status filters">${AGENDA_FILTERS.map(key=>
    `<button id="week-agenda-${key}" type="button" class="chip" aria-pressed="${key===filter}" onclick="setAgendaFilter('${key}',true)">${key[0].toUpperCase()+key.slice(1)} ${rows.filter(r=>key==='all'||r.status===key).length}</button>`).join('')}</div>
    ${visible.length ? `<ul class="week-list">${visible.map(item=>weekRow(item,week)).join('')}</ul>` :
      `<p>${rows.length ? 'No commitments match this filter.' : 'No commitments recorded for this week.'}</p>`}`;
}
function weeklyReview(){
  const data=weeklyData();
  if(data.unavailable) return '<section class="week-sheet"><p>The commitment ledger could not be read.</p></section>';
  const week=data.weeks[state.reviewWeek] ? state.reviewWeek : data.week;
  if(!week) return '';
  const rows=weeklyItems(week), count=weeklyProgress(rows);
  const options=Object.keys(data.weeks).reverse().map(key=>`<option value="${esc(key)}" ${key===week ? 'selected' : ''}>${esc(weekDate(key))}${key===data.week ? ' (this week)' : ''}</option>`).join('');
  const form=week>=data.week && rows.filter(r=>r.status!=='carried').length<3 ? `<details class="week-sheet" ${!rows.length ? 'open' : ''}><summary>Add a commitment</summary>
    <form class="week-form" data-week="${esc(week)}" onsubmit="return weeklySubmit(event,'add')">
      <label>Outcome<input id="week-title-${esc(week)}" name="title" class="input" maxlength="100" required autocomplete="off" aria-label="Outcome" placeholder="What will you finish?"></label>
      <label>Proof you will keep<input id="week-outcome-${esc(week)}" name="outcome" class="input" maxlength="200" required autocomplete="off" aria-label="Proof you will keep" placeholder="What would count as done?"></label>
      <label>First small step<input id="week-small-${esc(week)}" name="small" class="input" maxlength="160" required autocomplete="off" aria-label="First small step" placeholder="What can you do in 15 minutes?"></label>
      <label>Focus block<select name="minutes" class="input" aria-label="Focus block"><option value="15">15 minutes</option><option value="45" selected>45 minutes</option><option value="90">90 minutes</option></select></label>
      <button type="submit" class="btn primary">Save commitment</button>
    </form></details>` : '';
  const telegram=telegramWeeklyNote(week), receipts=telegramReceipts(week);
  return `<div class="week-desk review-desk"><section class="week-focus" aria-label="Weekly progress">
    <label for="review-week">Week</label><select class="input" id="review-week" onchange="state.reviewWeek=this.value;render();document.getElementById('review-week').focus()">${options}</select>
    <h2>${rows.length ? count+' of '+rows.length+' commitments proved' : 'What will you finish?'}</h2>
    <p>${rows.length ? 'Review the evidence you kept and decide what to carry forward.' : 'Pick an outcome, name the proof, and plan a small first step.'}</p>
    ${rows.length ? `<progress value="${count}" max="${rows.length}" aria-label="Commitments proved"></progress>` : ''}</section>
    <section class="week-sheet review-agenda" aria-label="Weekly agenda"><h2>Weekly agenda</h2>
    ${weeklyAgenda(rows,week)}</section>
    ${telegram||receipts ? `<section class="review-practice" aria-labelledby="review-practice-heading"><h2 id="review-practice-heading">Practice evidence</h2>${telegram}${receipts}</section>` : ''}
    ${form}</div>`;
}
async function postWeekly(payload, control, fields=[]){
  if(control.disabled) return;
  const values=fields.map(field=>[field,field.value]);
  control.disabled=true;
  try{
    if(!await apiPost('/api/weekly',payload)) return;
    for(const [field,value] of values) acknowledgeDraft(field,value);
    if(payload.action==='prove' && state.weeklyFocus?.id===payload.id){
      clearInterval(state.weeklyInterval); state.weeklyFocus=null; writeStudioRecord('weekly',null);
    }
    toast({add:'Commitment saved',prove:'Proof saved',carry:'Commitment carried forward'}[payload.action]);
    await refreshState();
    document.getElementById('review-week')?.focus({preventScroll:true});
  }finally{control.disabled=false;}
}
function weeklySubmit(event,action){
  event.preventDefault();
  const form=event.target, fields=form.elements, payload={action,week:form.dataset.week};
  const inputs=action==='add' ? [fields.title,fields.outcome,fields.small] : [fields.proof];
  inputs.forEach(field=>{payload[field.name]=field.value;});
  if(action==='add') payload.minutes=Number(fields.minutes.value);
  else payload.id=form.dataset.id;
  postWeekly(payload,form.querySelector('button[type="submit"]'),inputs);
  return false;
}
function carryWeekly(button){postWeekly({action:'carry',week:button.dataset.week,id:button.dataset.id},button);}
"""
WEEKLY_CSS = """
.week-desk{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,1fr);gap:16px;margin-block:0 16px;align-items:start}
.review-desk{grid-template-columns:minmax(0,1fr) minmax(0,2fr);align-content:start}.review-agenda{margin:0}.review-practice{grid-column:2;padding:4px 0 12px;border-block-end:1px solid var(--line);display:grid;gap:7px}.review-practice h2{font-size:1rem;margin:0}.review-practice p{margin:0}.review-practice summary{cursor:pointer;min-height:44px;padding-block:10px}
.week-focus,.week-sheet{min-width:0;border-radius:12px;padding:clamp(16px,3vw,30px);display:grid;gap:12px;align-content:start}
.week-focus{background:var(--accent-soft);color:var(--ink);border:1px solid var(--line)}
.week-focus h2{font-size:var(--fs-6);line-height:1.15;letter-spacing:-.01em;text-wrap:balance;overflow-wrap:anywhere}
.week-focus p,.week-focus .mono,.week-label{color:var(--muted);max-width:54ch}
.week-focus .next-card{margin:0;display:grid;gap:8px;justify-items:start}
.week-agenda-filters{display:flex;flex-wrap:wrap;gap:6px}.week-agenda-filters .chip{min-height:44px}.week-agenda-filters [aria-pressed=true]{border-color:var(--blue);color:var(--blue);background:var(--accent-soft)}
.week-budget{display:flex;flex-wrap:wrap;gap:8px}
.week-sheet{background:var(--surface);border:1px solid var(--line);margin-block:0 16px}
.week-sheet summary{cursor:pointer;min-height:44px;display:list-item;padding-block:10px;font-weight:650}
.week-sheet h2,.week-sheet h3,.week-sheet p{margin:0;overflow-wrap:anywhere}
.week-sheet h2{font-size:clamp(1.05rem,2vw,1.32rem)}.week-sheet h3{font-size:1rem}
.week-list{display:grid;list-style:none;padding:0;margin:0}.week-list>li{padding-block:11px;border-top:1px solid var(--line);display:grid;gap:6px;min-width:0}
.week-list small,.week-row-heading span,.week-proof time{color:var(--muted);font-size:.85em}
.week-row-heading{display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap}
.week-sheet progress,.week-focus progress{width:100%;height:8px;accent-color:#478d6d}
.week-form{display:grid;gap:10px}.week-form label{display:grid;gap:4px}.week-form button,.week-list .chip{justify-self:start}
.week-proof{border-inline-start:3px solid #478d6d;padding-inline-start:10px}
.week-active{display:grid;gap:10px}.week-active [role=timer]{font-size:1.5rem;font-variant-numeric:tabular-nums}
@media(max-width:760px){.week-desk{grid-template-columns:minmax(0,1fr);gap:12px}.review-practice{grid-column:1}}
"""
