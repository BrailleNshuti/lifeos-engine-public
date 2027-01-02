"""One Today recommendation, with dated facts independent of the chosen action."""

PRIORITY_JS = r"""
function chooseToday(candidates, overrides={}, date){
  const current=overrides.date===date?overrides:{};
  if(current.rest) return null;
  return candidates.filter(c=>!(current.skipped||[]).includes(c.key))
    .sort((a,b)=>a.rank-b.rank || (a.days??0)-(b.days??0) || (a.tie??0)-(b.tie??0))[0] || null;
}
function activePracticeTargets(s){
  const targets=[];
  const add=(kind,key,title,tab,format)=>targets.push({kind,key,title,tab,format,active:true,rank:2,
    reason:'Your open practice is still here.',action:'practice-return',label:'Return to '+title.toLowerCase()});
  const exam=s.examSession;
  if(exam?.questions?.length && exam.index<exam.questions.length) add('exam-active','active:exam','Exam','exam');
  const d=s.drill||{};
  if(d.busy) add('drill-active','active:drill-busy','Practice lab','drill',d.format);
  else{
    const choice=(d.choice||Object.keys(d.picks||{}).length)&&!d.cresult;
    const typed=d.made&&!d.result;
    for(const format of d.format==='type'?['type','choose']:['choose','type']){
      if(format==='choose'&&choice) add('drill-active','active:choice','Quiz','drill','choose');
      if(format==='type'&&typed) add('drill-active','active:typed','Written drill','drill','type');
    }
  }
  if(s.mock?.busy||s.mock?.sheet&&!s.mock.result) add('mock-active','active:mock','Mock exam','mock');
  const due=typeof DATA==='undefined'?null:DATA.study_engine?.due?.[0]?.id;
  const recallId=s.recalledQuestion?.id||s.recallId||due;
  const draft=recallId&&s.drafts?.['recall-draft-'+recallId];
  if(s.recallBusy||s.revealedAnswer||s.committedResponse||draft) add('recall-active','active:recall','Recall','practice');
  return targets;
}
function returnToPracticeTarget(target){
  if(target.tab==='drill'&&!state.drill.busy&&['type','choose'].includes(target.format)) state.drill.format=target.format;
  if(target.tab==='practice') state.practiceMode='recall';
  if(['exam','drill','mock','practice'].includes(target.tab)) setTab(target.tab);
}
function todayActiveCandidates(now){
  const rows=[], weekly=validWeeklyFocus(state.weeklyFocus), running=!!state.timerRunning;
  if(weekly){
    const item=weeklyItems(weekly.week).find(row=>row.id===weekly.id);
    rows.push({key:'active:weekly:'+item.id,kind:'weekly-active',active:true,rank:weekly.ends>now.getTime()?0:3,
      title:item.title,reason:'Your existing block is here when you need it.',detail:item.outcome,
      action:'weekly-proof',label:'Record weekly proof',id:item.id,ends:weekly.ends});
  }
  const recoverable=Number.isFinite(state.timerSec) && state.timerSec<state.plannedMin*60;
  if(running || recoverable || state.sessionInterrupted || state.sessionMission || state.studioSaving){
    const task=studioTask(state.studioTask);
    rows.push({key:'active:study',kind:'study-active',active:true,rank:running?1:4,
      title:task?.goal||'Return to study',reason:'Your study desk is ready where you left it.',
      action:'study-return',label:'Return to study'});
  }
  return [...rows,...activePracticeTargets(state)];
}
function todayDateKey(item){ return 'date:'+JSON.stringify([item.kind,item.date,item.task||item.text]); }
function todayDateCandidate(item){
  const exact=!!item.date && Number.isFinite(item.days);
  if(!exact || !(item.hard && item.days<=7 || item.written && item.confirmed && item.days===0)) return null;
  const isExam=item.written && item.confirmed && item.days===0;
  const key=todayDateKey(item);
  const rank=isExam?9:item.days<=1?10:item.days<=3?20:40;
  if(isExam) return {key,kind:'exam-today',rank,days:item.days,tie:0,title:item.text,
    reason:'Your written assessment is listed for this date.',detail:item.date,
    action:'exam',label:'Show recorded exam date'};
  const action=item.task?'task':item.kind==='Application deadline'?'applications':'dates';
  const labels={task:'Open task',applications:'Open applications',dates:'Open dated item'};
  return {key,kind:'deadline',rank,days:item.days,tie:1,title:item.text,
    reason:item.kind+' · '+item.date+' · '+deadlineLabel(item.days),detail:item.detail,
    action,label:labels[action],id:item.task};
}
function todaySprintCandidate(entries,gentle){
  const s=DATA.sprint, item=s && entries.find(x=>x.confirmed && x.date===s.date && x.text===s.topic);
  if(!item || item.days<=0 || item.days>3) return null;
  if(gentle && item.days>1) return null;
  return {key:'sprint:'+JSON.stringify([s.topic,s.date]),kind:'sprint',rank:item.days===1?10:20,days:item.days,tie:0,
    title:s.topic,reason:'A confirmed written assessment is approaching.',detail:s.date,
    action:gentle?'exam':'sprint',label:gentle?'Show recorded exam date':'Open exam practice',topic:s.topic,dateKey:todayDateKey(item)};
}
function todayProjectCandidate(){
  const t=projectActive(DATA.tasks||[]); if(!t) return null;
  const p=projectRead(t.id), href=projectHref(p.artifact);
  return {key:'project:'+t.id, kind:'project',rank:50,title:t.goal||t.id,
    reason:'Your saved work card is ready.',detail:projectStep(p)||p.checkpoint||t.done_when,
    action:'project',label:href?'Open work section':'Open exact task',id:t.id,href};
}
function todayWeeklyCandidate(active){
  if(active.length) return null;  // A second timer is not a useful suggestion.
  const plan=chooseWeeklyStep(weeklyItems(),weeklyBudget());
  if(!plan) return null;
  return {key:'weekly:'+plan.item.id,kind:'weekly',rank:60,title:plan.title,
    reason:'One commitment fits the time you set aside.',detail:plan.detail,
    action:'weekly-start',id:plan.item.id,minutes:plan.minutes,label:'Start '+plan.minutes+'-minute block'};
}
function todayRecallCandidate(gentle){
  const count=reviewCount(); if(!(count>0)) return null;
  return {key:'recall',kind:'recall',rank:gentle?30:70,title:'Answer one recall question',
    reason:'Begin with memory, then check the source.',action:'recall',label:'Open recall'};
}
function todayNewCandidates(entries,active,gentle,now){
  const rows=entries.map(todayDateCandidate).filter(Boolean).filter(c=>!gentle||c.days<=1);
  if(!active.length) rows.push(todaySprintCandidate(entries,gentle));
  if(!gentle){
    rows.push(todayProjectCandidate(),todayWeeklyCandidate(active));
    // Life has its own optional guides; no workout, meal or home obligation is inferred here.
    if(typeof todayLifeCandidate==='function') rows.push(todayLifeCandidate(now));
  }
  if(!active.length) rows.push(todayRecallCandidate(gentle));
  return rows.filter(Boolean);
}
function todayContext(now=new Date()){
  const localDate=isoLocal(now), date=DATA.as_of_date||localDate, stale=date!==localDate;
  if(state.todayDay && state.todayDay!==localDate){
    try{state.checkin=localStorage.getItem('lifeos_checkin_'+localDate)||'';}
    catch(e){state.checkin='';}
    state.weeklyBudget=null;
  }
  state.todayDay=localDate;
  const gentle=todayShape(state.checkin).gentle, entries=upcomingItems(date);
  const active=todayActiveCandidates(now);
  const candidates=[...active,...(stale?[]:todayNewCandidates(entries,active,gentle,now))];
  const old=state.todayOverride?.date===localDate?state.todayOverride:{date:localDate,skipped:[],rest:false};
  const keys=new Set(candidates.map(c=>c.key));
  const overrides={...old,skipped:(old.skipped||[]).filter(key=>key==='recall'||keys.has(key))};
  state.todayOverride=overrides;
  return {localDate,date,stale,gentle,entries,candidates,overrides,chosen:chooseToday(candidates,overrides,localDate)};
}
function todayAdjust(action){
  const c=todayContext(), row=c.overrides;
  if(action==='swap' && c.chosen) row.skipped.push(c.chosen.key);
  else if(action==='rest') row.rest=true;
  else if(action==='undo'){ if(row.rest) row.rest=false; else row.skipped.pop(); }
  else return;
  if((action==='rest'||action==='swap')&&state.focusMode){
    state.focusMode=false; document.body.classList.remove('focus-mode');
  }
  render(); document.getElementById('today-main-heading')?.focus({preventScroll:true});
}
function todayActivate(key){
  const ctx=todayContext(), c=ctx.candidates.find(row=>row.key===key);
  if(!c || !(c.active || c.key===ctx.chosen?.key)) {toast('That option changed.');render();return;}
  if(!c.active && state.focusMode){state.focusMode=false;document.body.classList.remove('focus-mode');}
  switch(c.action){
    case 'weekly-proof': openWeeklyProof(c.id); break;
    case 'study-return': state.studyToolsOpen=true;setTab('learning');document.getElementById('timer-toggle')?.focus();break;
    case 'task': openTask(c.id); break;
    case 'project': projectEdit(c.id); break;
    case 'applications': setTab('applications'); break;
    case 'dates': case 'exam': openUpcomingItem(c.dateKey||c.key); break;
    case 'sprint': startNext(c.topic,''); break;
    case 'weekly-start': startWeeklyFocus(c.id,c.minutes); break;
    case 'recall': state.practiceMode='recall';setTab('practice'); break;
    case 'practice-return': returnToPracticeTarget(c); break;
    case 'life': lifeOpenFromToday(c.panel||'overview',c.kitchenView||''); break;
  }
}
function todayPrimary(c){
  if(!c) return '';
  if(c.kind==='project' && c.href) return `<a id="today-main-action" class="btn primary"
      data-key="${esc(c.key)}" href="${esc(c.href)}" target="_blank" rel="noopener noreferrer">${esc(c.label)}</a>`;
  return `<button id="today-main-action" type="button" class="btn primary" data-key="${esc(c.key)}"
      onclick="todayActivate(this.dataset.key)">${esc(c.label)}</button>`;
}
function todayTimeOptions(c){
  if(c?.kind!=='weekly') return '';
  return `<details id="today-time-options" class="quiet-details"><summary>Change available time</summary>
      <div class="week-budget" role="group" aria-label="Available time">${WEEKLY_MINUTES.map(n=>
        `<button class="btn" aria-pressed="${n===weeklyBudget()}" onclick="pickWeeklyBudget(${n})">${n} min</button>`).join('')}
      </div></details>`;
}
function todayActiveLinks(ctx){
  const others=ctx.candidates.filter(c=>c.active && c.key!==ctx.chosen?.key);
  if(!others.length) return '';
  return `<details class="quiet-details"><summary>Return to active work</summary><ul class="today-work-links">${others.map(c=>
    `<li><span>${esc(c.title)}</span><button class="btn" data-key="${esc(c.key)}" onclick="todayActivate(this.dataset.key)">
      ${esc(c.label)}</button>${c.kind==='weekly-active'?'<button class="btn" onclick="stopWeeklyFocus()">Close block</button>':''}</li>`
    ).join('')}</ul></details>`;
}
function todayMain(ctx){
  const c=ctx.chosen, title=c?.title||'Nothing needs deciding here right now';
  const reason=c?.reason||(ctx.stale?'The dated view is from a different day. Open the live Cockpit to refresh.':
    ctx.overrides.rest?'Leave today open. Your dates and work are still here.':'You can open a desk when you want.');
  const undo=ctx.overrides.rest||ctx.overrides.skipped.length;
  const detail=c?.detail?`<details class="quiet-details"><summary>More context</summary><p>${esc(c.detail)}</p></details>`:'';
  const clock=c?.kind==='weekly-active'?`<p id="week-focus-clock" role="timer" tabindex="-1">${
     c.ends<=Date.now()?'Block finished':'Focus block running'}</p>`:'';
  const close=c?.kind==='weekly-active'?'<button class="btn" onclick="stopWeeklyFocus()">Close block</button>':'';
  return `<section class="card today-main" aria-label="Next action"><p class="eyebrow">${c?'One useful thing':'Open time'}</p>
    <h2 tabindex="-1" id="today-main-heading">${esc(title)}</h2><p>${esc(reason)}</p>${clock}
    <div class="today-main-cta">${todayPrimary(c)}${close}</div>
    <div class="today-actions">${c?`<button id="today-swap" class="btn" onclick="todayAdjust('swap')">Something else?</button>
      <button id="today-rest" class="btn" onclick="todayAdjust('rest')">Not today</button>`:''}
      ${undo?'<button id="today-undo" class="btn" onclick="todayAdjust(\'undo\')">Undo</button>':''}</div>
    ${detail}${todayTimeOptions(c)}${todayActiveLinks(ctx)}</section>`;
}
function deadlineHorizon(items, range){
  return items.filter(x=>Number.isFinite(x.days) &&
    (x.days>=0 && x.days<=range || x.days<0 && x.windowActive));
}
function actionablyOverdue(item){
  return item.days < 0 && (item.hard || item.remind);
}
function deadlineRail(items, relative=true, omitTask=''){
  const week=deadlineHorizon(items,7), month=deadlineHorizon(items,30);
  const later=month.filter(x=>!week.includes(x));
  const rows=list=>`<ul class="cap-list">${list.map(x=>upcomingRow(x,relative,omitTask)).join('')}</ul>`;
  const late=items.filter(actionablyOverdue).reverse();
  const extra=late.length>3?`<details class="quiet-details"><summary>More overdue items · ${late.length-3}</summary>
    ${rows(late.slice(3))}</details>`:'';
  const overdue=late.length?`<div><p class="eyebrow">Overdue</p>${rows(late.slice(0,3))}${extra}</div>`:'';
  return `<div aria-label="Deadline windows">${overdue}<p class="eyebrow">Next 7 days</p>
    ${week.length?rows(week):'<p class="empty">No dated items this week.</p>'}
    <details class="quiet-details"><summary>Extend to 30 days · ${later.length} more</summary>
    ${later.length?rows(later):'<p class="empty">Nothing else dated in the next 30 days.</p>'}</details></div>`;
}
"""
