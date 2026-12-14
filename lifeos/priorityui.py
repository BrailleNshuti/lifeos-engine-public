"""Today surfaces based on the same candidates used for recommendation routing."""

PRIORITY_JS = r"""
function todayPriority(gentle, commitment, sprint){
  let card='', kind='rescue';
  if(!gentle && sprint && (!commitment || sprint.days_left <= commitment.days)){
    card=sprintCard();
    if(card) kind='sprint';
  }
  if(!card && commitment){ card=commitmentCard(commitment,gentle); if(card)kind='commitment'; }
  if(!card && !gentle){ card=nextCard(); if(card)kind='recall'; }
  const priority=(kind==='sprint' && sprint.days_left<=1) || (kind==='commitment' && commitment.days<=1);
  return {card,kind,priority};
}
function explainToday(result, gentle, commitment, sprint, pinned, hasRecall){
  const first=pinned && !gentle && !result.priority ? 'project' : result.kind;
  const explanation={
    project:'Your pinned work comes first because Gentle day is off and the selected assessment or deadline is not urgent.',
    sprint:'A confirmed assessment with available practice is here first'+(commitment?' because it falls no later than the next tracked deadline.':'.'),
    commitment:'This is the earliest tracked deadline eligible for the desk. Planning targets and date windows do not qualify.',
    recall:'No tracked deadline or confirmed assessment took precedence, so the desk offers study practice.',
    rescue:gentle?'Gentle day is on. There is no eligible deadline to put ahead of the smaller next step.':'There is no eligible deadline, confirmed sprint, or study prompt to put ahead of this smaller step.'
  };
  const later=first==='project' && result.kind==='commitment' ? 'Next: '+commitment.text :
    first==='project' && result.kind==='sprint' ? 'Next: confirmed assessment practice' :
    first==='sprint' && commitment ? 'Next: '+commitment.text :
    first!=='project' && pinned ? 'Later: your pinned project' :
    first!=='recall' && hasRecall ? 'Later: recall practice' : '';
  return `<details class="quiet-details"><summary>Why this first?</summary><p>${esc(explanation[first])}</p>${later?`<p class="mono">${esc(later)}</p>`:''}</details>`;
}
function deadlineHorizon(items, range){
  return items.filter(x=>Number.isFinite(x.days) &&
    (x.days>=0 && x.days<=range || x.days<0 && x.windowActive));
}
function actionablyOverdue(item){
  return item.days < 0 && (item.hard || item.remind);
}
function deadlineRail(items){
  const week=deadlineHorizon(items,7), month=deadlineHorizon(items,30);
  const later=month.filter(x=>!week.includes(x));
  const rows=list=>`<ul class="cap-list">${list.map(upcomingRow).join('')}</ul>`;
  const late=items.filter(actionablyOverdue).reverse();
  const overdue=late.length ? `<div><p class="eyebrow">Overdue</p>${rows(late.slice(0,3))}${late.length>3 ? `<details class="quiet-details"><summary>More overdue items · ${late.length-3}</summary>${rows(late.slice(3))}</details>` : ''}</div>` : '';
  return `<div aria-label="Deadline windows">${overdue}<p class="eyebrow">Next 7 days</p>${week.length?rows(week):'<p class="empty">No dated items this week.</p>'}<details class="quiet-details"><summary>Extend to 30 days · ${later.length} more</summary>${later.length?rows(later):'<p class="empty">Nothing else dated in the next 30 days.</p>'}</details></div>`;
}
"""
