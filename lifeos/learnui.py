"""Learn and Recall share the same source-checked study flow."""
LEARN_JS = r"""
function recallQueue(s){
  const due=s.due || [], dates=s.upcoming_reviews || [];
  const scheduled=dates.reduce((total,row)=>total+row.count,0);
  return `<aside class="week-sheet recall-queue" aria-label="Review schedule"><h2>Review queue</h2>
    <p>${due.length} due now</p>
    ${dates.length ? `<p>${scheduled} scheduled</p><ul class="week-list">${dates.slice(0,4).map(row=>`<li><time datetime="${esc(row.date)}">${esc(recallDate(row.date))}</time><span>${row.count} ${row.count===1?'retry':'retries'}</span></li>`).join('')}</ul>` : '<p>No later reviews scheduled yet.</p>'}
    <details class="quiet-details"><summary>Study tools</summary><div class="chips"><a class="btn" href="#study">Sources</a><a class="btn" href="#exam">Exam practice</a><a class="btn" href="#mock">Mock exam</a></div></details>
    ${due.length>1 ? `<details class="quiet-details"><summary>Choose a due question</summary>${due.slice(0,10).map(q=>`<button class="btn recall-choice" data-id="${esc(q.id)}" onclick="pickRecall(this.dataset.id)" aria-current="${state.recallId===q.id?'true':'false'}" ${state.recallBusy?'disabled':''}>${esc(q.prompt)}</button>`).join('')}</details>` : ''}</aside>`;
}
function recallDate(iso){
  return new Date(iso+'T12:00:00Z').toLocaleDateString(undefined,{weekday:'short',month:'short',day:'numeric',timeZone:'UTC'});
}
function pickRecall(id){
  if(state.recallBusy) return;
  state.recallId=id; state.recalledQuestion=null; state.revealedAnswer=null; state.committedResponse='';
  state.practiceStartedAt=Date.now(); render();
  document.getElementById('recall-prompt')?.focus();
}
function recallQuestion(study){
  const due=study.due || [];
  return state.recalledQuestion || due.find(q=>q.id===state.recallId) || due[0];
}
function recallDesk(study){
  const question=recallQuestion(study), result=state.revealedAnswer;
  if(question && !result && state.recallId!==question.id){
    state.recallId=question.id;
    state.practiceStartedAt=Date.now();
  }
  const task=question ? `<p class="recall-type">${question.last_rating ? 'Spaced retry' : 'Recall from memory'}</p>
    <h2 id="recall-prompt" tabindex="-1">${esc(question.prompt)}</h2>
    ${result ? recallFeedback(result) : `<form class="recall-form" data-id="${esc(question.id)}" onsubmit="event.preventDefault();revealPractice(this.dataset.id);">
      <label for="recall-draft-${esc(question.id)}">Your answer</label>
      <textarea class="input" id="recall-draft-${esc(question.id)}" name="answer" required minlength="12" maxlength="12000" rows="4" autocomplete="off" placeholder="Explain it in your own words…" ${state.recallBusy?'disabled':''}></textarea>
      <div><button class="btn primary" type="submit" ${state.recallBusy?'disabled':''}>Check answer</button></div></form>`}` :
    `<h2>No verified question is due</h2><p>Open a source to study or verify a grounded question to add it to your schedule.</p><div class="chips"><a class="btn primary" href="#study">Open sources</a><a class="btn" href="#practice" onclick="state.practiceMode='verify'">Verify questions</a></div>`;
  return `<div class="week-desk"><section class="week-focus recall-focus" aria-label="Recall desk">${task}</section>${recallQueue(study)}</div>`;
}
function recallFeedback(result){
  const rubric=result.evaluation || {}, due=result.attempt?.due;
  const missed=(rubric.missing_concepts || []).map(x=>`<li>${esc(x)}</li>`).join('');
  return `<section class="recall-feedback" aria-labelledby="recall-feedback" aria-live="polite">
    <h3 id="recall-feedback" tabindex="-1">Source-backed feedback</h3>
    ${rubric.graded ? `<p>${Math.round(rubric.score*100)}% of explicit rubric points matched.</p>${missed ? '<p>Revisit these points before the retry.</p><ul>'+missed+'</ul>' : ''}` : '<p>Compare your reasoning with the source, then rate your recall.</p>'}
    <p><b>Your answer</b><br>${esc(state.committedResponse)}</p>
    <p><b>Reference answer</b><br>${esc(result.answer)}</p>
    ${result.source_excerpt ? `<details class="quiet-details"><summary>Read the cited passage</summary><blockquote>${esc(result.source_excerpt)}${result.excerpt_truncated?'…':''}</blockquote></details>` : ''}
    <div class="recall-citation">${esc(result.citation)} ${result.source_path ? `<a class="btn" href="#study" data-source="${esc(result.source_path)}" onclick="selectRecallSource(this.dataset.source)">Open source</a>` : ''}</div>
    ${due ? `<p class="recall-retry" tabindex="-1"><strong>Next retry</strong> <time datetime="${esc(due)}">${esc(recallDate(due))}</time></p>
      <div><button class="btn primary" onclick="finishRecall()" ${state.recallBusy?'disabled':''}>Continue to next question</button></div>` :
      `<div class="chips" role="group" aria-label="Rate your recall">${[['again','Missed'],['hard','Partial'],['good','Correct'],['easy','Fluent']].map(([value,label])=>`<button class="btn" onclick="ratePractice('${value}')" ${state.recallBusy?'disabled':''}>${label}</button>`).join('')}</div>`}</section>`;
}
function selectRecallSource(path){
  const study=DATA.study_engine;
  const index=(study.sources || []).findIndex(source=>source.path===path);
  if(index<0) return;
  const course=(study.curricula || []).findIndex(c=>(c.steps||[]).some(s=>s.source_path===path));
  state.selectedSource=index;
  if(course>=0) state.selectedCurriculum=course;
  state.soloSource=course<0 ? path : '';
}
"""
LEARN_CSS = """
.recall-focus{align-self:start;overflow-wrap:anywhere}.recall-focus h2{max-width:38ch}.recall-type{font-size:.875rem}
.recall-form{display:grid;gap:8px}.recall-form .input{max-width:none;resize:vertical;min-height:110px}
.recall-feedback{display:grid;gap:11px;border-top:1px solid #85a999;padding-top:12px}
.recall-feedback p,.recall-feedback blockquote{margin:0;white-space:pre-wrap;overflow-wrap:anywhere}
.recall-feedback blockquote{padding-inline-start:12px;border-inline-start:2px solid #b8d7c8}
.recall-citation{color:#d0e6dc;font-size:.85rem;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.recall-retry time{font-weight:650}.recall-queue .week-list li{display:flex;gap:12px;justify-content:space-between}
.recall-choice{display:block;width:100%;margin-block:5px;text-align:left;overflow-wrap:anywhere}
.recall-choice[aria-current=true]{border-color:var(--blue)}
"""
