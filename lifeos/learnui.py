"""Learn and Recall share the same source-checked study flow."""
LEARN_JS = r"""
function recallQueue(s){
  const due=s.due || [], dates=s.upcoming_reviews || [];
  const scheduled=dates.reduce((total,row)=>total+row.count,0);
  return `<aside class="week-sheet recall-queue" aria-label="Review schedule"><h2>Review queue</h2>
    <p class="recall-queue-count"><strong>${due.length}</strong><span>due now</span></p>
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
  const task=question ? `<p class="field-context">${question.last_rating ? 'Spaced retry' : 'Verified recall'}</p>
    <h2 id="recall-prompt" tabindex="-1">${esc(question.prompt)}</h2>
    ${result ? recallFeedback(result) : `<form class="recall-form" data-id="${esc(question.id)}" onsubmit="event.preventDefault();revealPractice(this.dataset.id);">
      <label for="recall-draft-${esc(question.id)}">Your answer</label>
      <textarea class="input" id="recall-draft-${esc(question.id)}" name="answer" required minlength="12" maxlength="12000" rows="4" autocomplete="off" placeholder="Explain it in your own words…" ${state.recallBusy?'disabled':''}></textarea>
      <div><button class="btn primary" type="submit" ${state.recallBusy?'disabled':''}>Check answer</button></div></form>`}` :
    `<h2>No verified question is due</h2><p>Open a source to study or verify a grounded question to add it to your schedule.</p><div class="chips"><a class="btn primary" href="#study">Open sources</a><a class="btn" href="#practice" onclick="state.practiceMode='verify'">Verify questions</a></div>`;
  return `<div class="field-desk"><section class="field-work recall-focus" aria-label="Recall desk">${task}</section>${recallQueue(study)}</div>`;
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
.field-desk{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:20px;align-items:start;margin-block:0 16px}
.field-work{min-width:0;display:grid;gap:14px;align-content:start;padding:clamp(18px,3vw,32px);border:1px solid var(--line);border-top:3px solid var(--blue);border-radius:11px;background:var(--surface);overflow-wrap:anywhere}
.field-work h2,.field-work p{margin:0}#view .field-work h2{line-height:1.13;font-size:clamp(1.55rem,3vw,2.1rem);letter-spacing:-.035em;text-wrap:balance;max-width:34ch}
.field-work p{color:var(--muted);max-width:52ch}.field-work .field-context{font-weight:650;font-size:.81rem;color:var(--blue)}
.field-work .btn{min-height:44px}.field-desk .week-sheet{padding:clamp(16px,2vw,24px)}
.field-desk a.btn{text-decoration:none}
.field-desk .quiet-details{margin:0;background:transparent}
.recall-form{display:grid;gap:8px}.recall-form .input{resize:vertical;min-height:115px;padding:12px;background:var(--paper)}
.recall-queue-count{display:flex;align-items:baseline;gap:8px}.recall-queue-count strong{font-size:1.85rem;line-height:1;font-variant-numeric:tabular-nums;color:var(--ink)}
.recall-feedback{display:grid;gap:11px;border-top:1px solid var(--line);padding-top:12px}
.recall-feedback p,.recall-feedback blockquote{margin:0;white-space:pre-wrap;overflow-wrap:anywhere}
.recall-feedback blockquote{padding-inline-start:12px;border-inline-start:2px solid var(--blue)}
.recall-citation{color:var(--muted);font-size:.85rem;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.recall-retry time{font-weight:650}.recall-queue .week-list li{display:flex;gap:12px;justify-content:space-between}
.recall-choice{display:block;width:100%;margin-block:5px;text-align:left;overflow-wrap:anywhere}
.recall-choice[aria-current=true]{border-color:var(--blue)}
@media(max-width:850px){.field-desk{grid-template-columns:minmax(0,1fr);gap:12px}}
@media(max-width:759px){
  .subnav:is([aria-label="learn sections"],[aria-label="direction sections"]){overflow:visible;flex-wrap:wrap;padding:0 0 4px;gap:3px;margin-bottom:14px}
  .subnav:is([aria-label="learn sections"],[aria-label="direction sections"]) .chip{padding-inline:8px}
}
"""
