"""Learn and Recall share the same source-checked study flow."""
LEARN_JS = r"""
function examBlueprint(s,verified){
  const subjects=[...new Set((s.sources||[]).map(x=>x.subject).filter(Boolean))];
  const exams=(s.exams||[]).map(e=>`<li><span><b>${esc(e.title)}</b><br><span class="mono">${esc(e.path)}</span></span>`+
    `<button class="chip" onclick="copyText(${esc(JSON.stringify(e.path))})">Copy path</button></li>`).join('');
  return `
    <header class="page-heading"><div><h1>Exams</h1>`+
    `<p class="lead">Build a practice test from verified questions, or save a paper with a separate answer key.</p></div></header>
    <div class="learn-desk exam-desk">
      <section class="desk-paper work-surface"><h2>Exam Blueprint</h2>
        <p>${verified} verified questions currently available. The engine refuses an exam larger than verified coverage.</p>
        <label class="mono" for="exam-title">Name</label><input id="exam-title" class="input" value="Practice Exam">
        <label class="mono" for="exam-subject">Subject or module</label>
        <select id="exam-subject" class="input"><option value="">Mixed verified questions</option>
          ${subjects.map(x=>`<option value="${esc(x)}">${esc(x)}</option>`).join('')}</select>
        <div class="grid c2"><div><label class="mono" for="exam-count">Questions</label>
          <input id="exam-count" class="input" type="number" min="1" max="50" value="10"></div>
          <div><label class="mono" for="exam-minutes">Minutes</label>
          <input id="exam-minutes" class="input" type="number" min="5" max="240" value="60"></div></div>
        <div class="chips"><button class="btn primary" onclick="startQuickExam()"${verified ? '' : ' disabled'}>Start interactive test</button>
          <button class="btn" onclick="forgeExam()"${verified ? '' : ' disabled'}>Create printable paper & key</button></div>
      </section>
      ${studySittings()}
      <details class="week-sheet"><summary>Question trust and subject coverage</summary>
    <div class="trust-pipeline">`+
    `<div class="trust-step"><strong>Draft · ${s.trust_counts.draft||0}</strong>Not eligible</div>`+
    `<div class="trust-step"><strong>Grounded · ${s.trust_counts.grounded||0}</strong>Exact source span</div>`+
    `<div class="trust-step"><strong>Verified · ${s.trust_counts.verified||0}</strong>Human checked</div>`+
    `<div class="trust-step"><strong>Trusted · ${s.trust_counts.trusted||0}</strong>Clean practice history</div></div>
      <div class="learn-support">
      <aside class="syllabus" aria-label="Queue and sources"><span class="eyebrow">Blueprint coverage</span>`+
    `${subjects.map(subject=>`<div class="margin-note"><b>${esc(subject)}</b>`+
      `${(s.sources||[]).filter(x=>x.subject===subject).length} source(s)</div>`).join('')||'<p class="mono">Capture sources first.</p>'}</aside>
      <aside class="evidence-margin" aria-label="Evidence notes"><span class="eyebrow">Exam weather</span>`+
    `<div class="margin-note"><b>${verified>=10?'Ready for a mixed mock':'Coverage still building'}</b>`+
    `${verified>=10?'You have enough verified items for a ten-question paper.':'Verify grounded questions in Recall Studio first.'}</div>`+
    `<div class="margin-note"><b>Realism rule</b>Match the real exam format, points, allowed aids and time `+
    `before treating a score as evidence.</div><button class="btn" onclick="setTab('practice')">Review question trust</button></aside>
      </div></details>
      <details class="week-sheet"><summary>Frozen exam papers${exams?' · '+(s.exams||[]).length:''}</summary>
        <ul class="list">${exams||'<li>No frozen source-grounded exam yet.</li>'}</ul></details>
    </div>`;
}
function quickExamDraftKey(session,q){return 'quick-exam:'+(session.run||session.started)+':'+session.index+':'+q.id;}
async function submitExamAnswer(){
  const session=state.examSession,q=session?.questions?.[session.index];
  if(!q||session.busy)return;
  const index=session.index,field=document.getElementById('exam-answer'),key=quickExamDraftKey(session,q);
  if(!field||draftKey(field)!==key){toast('Open the current question before submitting.');return;}
  const original=field.value,response=original.trim();
  if(response.length<12){toast('Write a complete attempt before grading.');return;}
  const button=document.getElementById('exam-submit');session.busy=true;field.readOnly=true;if(button)button.disabled=true;
  try{
    const result=await apiPost('/api/study/submit',{question_id:q.id,response,elapsed_seconds:Math.round((Date.now()-session.started)/1000)});
    if(!result||state.examSession!==session||session.index!==index||result.question_id!==q.id)return;
    acknowledgeDraft(field,original);
    if(draftTemporary)studioSaveStatus((result.recorded?'Saved locally':'Feedback received · not recorded')+' · older draft may remain on reload');
    state.examResults.push(result);session.index+=1;session.started=Date.now();
  }finally{
    session.busy=false;field.readOnly=false;if(button)button.disabled=false;
    if(state.examSession===session)render();
  }
}
function careerMission(){
  const direction=DATA.career_direction || {}, tracks=direction.tracks || [];
  const track=tracks.find(row=>row.title===direction.weakest_track) || tracks[0];
  return track?.next_skill && track.next_proof ? track : null;
}
function missionMinutes(){ return state.checkin==='low-energy' ? 10 : 25; }
function startCareerMission(){
  const track=careerMission();
  if(!track || state.studioSaving) return;
  if(state.sessionMission || state.timerRunning || state.timerSec<state.plannedMin*60){ openStudyTimer(); return; }
  state.sessionMission={track:track.title,skill:track.next_skill};
  state.sessionTopic=track.next_skill;
  state.sessionReceipt=null;
  state.studioTask='';
  state.plannedMin=missionMinutes();
  state.timerSec=state.plannedMin*60;
  toggleTimer();
  openStudyTimer();
}
function learnMission(){
  const track=careerMission(), minutes=missionMinutes();
  if(!track) return `<section class="week-sheet"><h2>Choose your next proof</h2>
    <a class="btn" href="#mastery">Open the knowledge map</a></section>`;
  const active=state.sessionMission || state.timerRunning || state.timerSec<state.plannedMin*60;
  const resume=state.sessionInterrupted ? 'Resume your '+state.plannedMin+'-minute block' : 'Return to study session';
  const action=active ? resume :
    (minutes===10 ? 'Start 10-minute gentle proof' : 'Start 25-minute proof sprint');
  return `<section class="week-sheet learn-mission" aria-label="Career mission">
    <h2>Today\u2019s career mission</h2>
    <p><b>${esc(track.title)}</b> &middot; ${esc(track.next_skill)}</p>
    <p>${esc(track.next_proof)}</p>
    <button class="btn primary" onclick="startCareerMission()">${action}</button></section>`;
}
function learnDeskChoice(study, s=state){
  const timer=s.timerRunning||s.sessionMission||s.sessionInterrupted||s.studioSaving||
    Number.isFinite(s.timerSec)&&s.timerSec<s.plannedMin*60;
  const active=typeof activePracticeTargets==='function'?activePracticeTargets(s):[];
  if(timer) return {kind:'timer',active};
  if(active.length) return {kind:active[0].kind==='recall-active'?'recall':'practice-return',active};
  if(s.studioTask) return {kind:'timer',active};
  const due=DATA.covered_recall?.total??study.due_count;
  if(due>0) return {kind:DATA.covered_recall?'covered':'recall',active};
  return {kind:'source',active};
}
function learnReturnTarget(key){
  const target=activePracticeTargets(state).find(row=>row.key===key);
  if(target) returnToPracticeTarget(target);
  else {toast('That practice is no longer open.');render();}
}
function learnReturnLinks(choice){
  const rows=choice.active.filter(row=>choice.kind==='timer'||
    (choice.kind==='recall'?row.kind!=='recall-active':row!==choice.active[0]));
  if(!rows.length) return '';
  return `<details class="quiet-details"><summary>Other open practice</summary>
    <ul class="list">${rows.map(row=>`<li><span>${esc(row.title)}</span><button class="btn"
      data-key="${esc(row.key)}" onclick="learnReturnTarget(this.dataset.key)">${esc(row.label)}</button></li>`).join('')}</ul></details>`;
}
function learnPrimary(choice,study,timer){
  if(choice.kind==='timer')return timer;
  if(choice.kind==='recall')return recallDesk(study,true);
  if(choice.kind==='covered')return `<section class="week-sheet" aria-label="Next study step">
    <h2>Answer one covered-unit question</h2>
    <p>${esc(DATA.covered_recall.total)} source-backed questions. Answer before checking the reference; this view does not grade.</p>
    <button class="btn primary" onclick="state.practiceMode='recall';setTab('practice')">Open covered-unit recall</button></section>`;
  if(choice.kind==='practice-return'){
    const row=choice.active[0];
    return `<section class="week-sheet" aria-label="Continue practice"><h2>${esc(row.title)} is open</h2>
      <p>Continue where you left off.</p><button class="btn primary" data-key="${esc(row.key)}"
      onclick="learnReturnTarget(this.dataset.key)">${esc(row.label)}</button></section>`;
  }
  return `<section class="week-sheet" aria-label="Next study step">${recallInactive(study,true)}</section>`;
}
function studySittings(){
  const rows=(DATA.confirmed_sittings||[]).filter(row=>!row.approx&&row.date&&row.topic)
    .slice().sort((a,b)=>a.date.localeCompare(b.date)||a.topic.localeCompare(b.topic));
  if(!rows.length)return '';
  return `<section class="week-sheet study-sittings" aria-label="Confirmed assessment dates"><h2>Confirmed assessment dates</h2>
    <ul class="list">${rows.map(row=>`<li><span>${esc(row.topic)}</span><time datetime="${esc(row.date)}">${esc(row.date)}</time></li>`).join('')}</ul>
    <p class="mono">Recorded sittings · not practice readiness.</p></section>`;
}
function learnProgress(study, verified){
  const tracks=DATA.career_direction?.tracks || [];
  const rows=tracks.map(track=>{
    const value=Math.min(100,Math.max(0,Number(track.evidence_pct)||0)), title=esc(track.title);
    return `<li><b>${title}</b> <span>${value}%</span>
      <progress max="100" value="${value}" aria-label="${title} evidence ${value}%"></progress></li>`;
  }).join('');
  const counts=[[study.source_count,'Sources'],[verified,'Verified'],[study.attempt_count,'Attempts'],[study.due_count,'Due now']];
  const items=counts.map(([count,label])=>`<div><dt>${label}</dt><dd>${Number(count)||0}</dd></div>`).join('');
  return `<section class="week-sheet learn-progress" aria-label="Learning progress">
    ${rows ? '<h2>Career evidence</h2><ul class="learn-tracks">'+rows+'</ul>' : ''}
    <h2>Practice evidence</h2><dl class="learn-counts">${items}</dl></section>`;
}
function studyTopicOptions(tasks, goal){
  if(state.sessionMission){
    const skill=esc(state.sessionMission.skill);
    return `<option value="${skill}">${skill}</option>`;
  }
  const fallback='Independent recall practice';
  const selected=state.sessionTopic || goal?.goal || tasks[0]?.goal || fallback;
  return [...tasks.map(task=>task.goal),fallback].map(topic=>
    `<option value="${esc(topic)}"${selected===topic?' selected':''}>${esc(clip(topic,70))}</option>`).join('');
}
function learnReceipt(){
  const receipt=state.sessionReceipt;
  if(!receipt) return '';
  const next=receipt.next_move ? `<p>Next move queued: ${esc(receipt.next_move)}</p>` :
    `<label for="receipt-next">Tomorrow\u2019s first move</label>
      <input class="input" id="receipt-next" maxlength="160">
      <button class="btn" onclick="queueTomorrowMove()" ${state.receiptSaving?'disabled':''}>Queue next move</button>`;
  return `<section class="week-sheet learn-receipt" aria-label="Proof receipt">
    <h2>Proof receipt</h2><p>${esc(receipt.proof)}</p>
    <p>${receipt.minutes} min &middot; ${esc(receipt.track)} &middot; ${esc(receipt.skill)}</p>${next}</section>`;
}
async function queueTomorrowMove(){
  const receipt=state.sessionReceipt;
  if(!receipt || receipt.next_move || state.receiptSaving) return;
  const input=document.getElementById('receipt-next'), sentence=input?.value.trim();
  if(!sentence){ toast('Write the smallest useful next move first.'); input?.focus(); return; }
  state.receiptSaving=true;
  try {
    const res=await apiPost('/api/task',{sentence,level:'L2'},true);
    if(res){
      receipt.next_move=sentence;
      receipt.task_path=res.path || '';
      if(state.sessionReceipt===receipt) clearDraft('receipt-next');
      toast('Next move queued in Tasks.');
      await refreshState();
    }
  } finally { state.receiptSaving=false; render(); }
}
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
function openStudyTimer(){
  state.studyToolsOpen=true;
  if(state.tab!=='learning') setTab('learning'); else render();
  document.getElementById('timer-toggle')?.focus();
}
function recallInactive(study, learn){
  const grounded=Number(study.trust_counts?.grounded ?? (study.banks||[]).flatMap(b=>b.questions||[]).filter(q=>q.trust==='grounded').length)||0;
  const sources=study.source_count||0, next=study.upcoming_reviews?.[0];
  const primary=grounded ? `<button class="btn primary" onclick="state.practiceMode='verify';setTab('practice')">Verify ${grounded} ${grounded===1?'question':'questions'}</button>` :
    learn && sources ? '<button class="btn primary" onclick="openStudyTimer()">Open study timer</button>' :
    `<a class="btn primary" href="#study"${sources?'':' onclick="state.studyCaptureOpen=true"'}>${sources?'Read a source':'Add a source'}</a>`;
  const note=grounded ? 'Check each draft against the original source before it enters practice.' :
    next ? `The next review is ${recallDate(next.date)}. No catch-up is needed today.` :
    sources ? 'Read one section, then explain the main idea without looking.' : 'Add a local note to create your first source-backed practice question.';
  return `<p class="field-context">Start here</p><h2>${next?'You’re caught up for now':'No verified question is due'}</h2><p>${note}</p>
    <div class="chips">${primary}${learn && sources && !grounded ? '<a class="btn" href="#study">Read a source</a>' : ''}</div>`;
}
function chooseStudySource(index){
  const source=(DATA.study_engine.sources || [])[index];
  if(!source) return;
  selectRecallSource(source.path); state.studyReading=false; render();
  document.getElementById('study-source-title')?.focus();
}
function studySourcePicker(sources, selected){
  if(sources.length<2) return '';
  const options=sources.map((source,i)=>`<option value="${i}"${source===selected?' selected':''}>${esc(source.title)}</option>`).join('');
  return `<form class="study-source-picker" onsubmit="event.preventDefault();chooseStudySource(Number(this.elements.source.value))"><label for="study-source-picker">Local sources</label><div><select class="input" name="source" id="study-source-picker">${options}</select><button class="btn" type="submit">Show source</button></div></form>`;
}
function studySourcePanel(selected){
  if(!selected) return `<p class="field-context">Start here</p><h2>The desk is empty</h2><p>Add one set of notes or a short topic summary. It stays in your local library.</p><button class="btn primary" onclick="openStudyCapture()">Add a local note</button>`;
  return `<p class="field-context">${esc(selected.subject || 'Local source')}</p><h2 id="study-source-title" tabindex="-1">${esc(selected.title)}</h2>
    <div class="chips"><button class="btn primary" id="open-quiet-reader" onclick="studyReaderToggle(true)">Open quiet reader</button></div>
    <details class="quiet-details study-preview"><summary>Preview this source</summary><div class="note-body md">${mdSafe(selected.excerpt || selected.content)}</div></details>`;
}
function openStudyCapture(){
  const panel=document.getElementById('study-capture');
  if(panel){ panel.open=true; document.getElementById('note-title')?.focus(); }
}
function coverageProgress(course){
  const p=course.progress, code=course.code.toUpperCase();
  const scope=course.scope || (course.kind==='Session'?'slide sessions':'mapped textbook units');
  return `<li><b>${esc(code)}</b> · ${esc(p.done)}/${esc(p.total)} ${esc(scope)} · ${esc(p.percent)}%
    <progress aria-label="${esc(course.name)} coverage" value="${esc(p.done)}" max="${esc(p.total)}"></progress></li>`;
}
function coverageCodes(courses){
  if(!courses.length) return '';
  const options=courses.flatMap(c=>(c.units || []).filter(u=>!u.covered).map(u=>
    `<option value="${esc(u.command)}">${esc(c.code.toUpperCase())} · ${esc(c.kind)} ${esc(u.number)}${c.kind==='Session'?' (slides)':''}</option>`)).join('');
  const rows=courses.map(c=>{
    const done=c.units.filter(u=>u.covered).map(u=>u.number);
    return `<li><b>${esc(c.code.toUpperCase())}</b> · ${esc(c.name)}${c.official?' · '+esc(c.official):''}
      <br><small>${esc(c.status)}${c.progress?'':' · Coverage unavailable'}${done.length?' · Covered: '+esc(done.join(', ')):''}</small></li>`;
  }).join('');
  const progress=courses.filter(c=>c.progress).map(coverageProgress).join('');
  return `<section class="week-sheet"><h3>Finished a unit?</h3>
    <p>Copy the code and send it to your bot in Telegram. Cockpit shows it as covered after syncing Telegram's record.</p>
    ${progress?`<p><b>Course coverage</b> · not exam readiness</p><ul>${progress}</ul>`:''}
    ${options?`<form onsubmit="event.preventDefault();copyCoverageCode(this)">
      <label for="coverage-code">Course and unit</label>
      <select class="input" id="coverage-code" name="command">${options}</select>
      <button class="btn" type="submit">Copy Telegram code</button>
      <output name="result" aria-live="polite"></output>
    </form>`:''}
    <details class="quiet-details"><summary>Course codes and covered units</summary><ul>${rows}</ul></details></section>`;
}
async function copyCoverageCode(form){
  const command=form.elements.command.value, result=form.elements.result;
  if(!command) return;
  try{
    await navigator.clipboard.writeText(command);
    result.textContent='Copied '+command+'. Send it in Telegram to record the unit.';
  }catch(_err){
    result.textContent='Type this in Telegram: '+command;
  }
}
function coverageCheckpoint(item){
  if(!item) return '';
  const score=item.best===null?'No scored checkpoint':`Best ${esc(item.best)}/100`;
  const covered=item.unit2_covered?'studied':'not marked studied';
  return `<section class="week-sheet"><h3>Database Unit 1 checkpoint</h3>
    <p>${esc(item.state)} · ${score} · ${esc(item.threshold)}/100 required.</p>
    <p>Unit 2: ${covered}. Recall is ${item.unit2_eligible?'eligible':'locked'}.</p>
    <p>Use <code>/checkpoint</code> in Telegram for a paper or your current repair status. Your course coverage is separate.</p></section>`;
}
function coveredRecallDesk(queue){
  const cards=(queue.items || []).map(q=>`<section class="week-sheet"><p class="field-context">${esc(q.topic)}</p>
    <h3>${esc(q.prompt)}</h3><details class="quiet-details"><summary>Check after answering</summary>
    <p>${esc(q.answer)}</p><p><b>Source:</b> ${esc(q.source)}</p></details></section>`).join('');
  return `<section class="field-work"><p class="field-context">Covered units only</p><h2>Recall</h2><p>${esc(queue.status)}</p>
    ${coverageCodes(queue.courses || [])}${coverageCheckpoint(queue.checkpoint)}
    <p>${queue.total} source-backed questions. Answer before opening the reference.
    This view does not grade.</p>${cards}</section>`;
}
function recallDesk(study, learn=false){
  if(DATA.covered_recall) return coveredRecallDesk(DATA.covered_recall);
  const question=recallQuestion(study), result=state.revealedAnswer;
  if(question && !result && state.recallId!==question.id){
    state.recallId=question.id;
    state.practiceStartedAt=Date.now();
  }
  const task=question ? `<p class="field-context">${question.last_rating ? 'Spaced retry' : 'Verified recall'}</p>
    <h2 id="recall-prompt" tabindex="-1">${esc(question.prompt)}</h2>
    ${result ? recallFeedback(result) : `<form class="recall-form" data-id="${esc(question.id)}" onsubmit="event.preventDefault();revealPractice(this.dataset.id);">
      <p>Try from memory first. The answer and source stay hidden until you check.</p>
      <label for="recall-draft-${esc(question.id)}">Your answer</label>
      <textarea class="input" id="recall-draft-${esc(question.id)}" name="answer" required minlength="12" maxlength="12000" rows="4" autocomplete="off" placeholder="Explain it in your own words…" ${state.recallBusy?'disabled':''}></textarea>
      <div><button class="btn primary" type="submit" ${state.recallBusy?'disabled':''}>Check answer</button></div></form>`}` :
    recallInactive(study, learn);
  return `<div class="field-desk"><section class="field-work recall-focus" aria-label="Recall desk">${task}</section>${recallQueue(study)}</div>`;
}
function recallFeedback(result){
  const rubric=result.evaluation || {}, due=result.attempt?.due;
  const missed=(rubric.missing_concepts || []).map(x=>`<li>${esc(x)}</li>`).join('');
  return `<section class="recall-feedback" aria-labelledby="recall-feedback" aria-live="polite">
    <h3 id="recall-feedback" tabindex="-1">Source-backed feedback</h3>
    ${rubric.graded ? `<p>${Math.round(rubric.score*100)}% of explicit rubric points matched.</p>${missed ? '<p>Revisit these points before the retry.</p><ul>'+missed+'</ul>' : ''}` : '<p>Compare your reasoning with the source, then rate your recall.</p>'}
    <div class="recall-compare"><p><b>Your answer</b><br>${esc(state.committedResponse)}</p>
    <p><b>Reference answer</b><br>${esc(result.answer)}</p></div>
    <div class="recall-source-note"><div class="recall-citation"><b>Source</b> ${esc(result.citation)} ${result.source_path ? `<a class="btn" href="#study" data-source="${esc(result.source_path)}" onclick="selectRecallSource(this.dataset.source)">Open source</a>` : ''}</div>
    ${result.source_excerpt ? `<details class="quiet-details"><summary>Read the cited passage</summary><blockquote>${esc(result.source_excerpt)}${result.excerpt_truncated?'…':''}</blockquote></details>` : ''}</div>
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
function studyReaderKey(source){ return /^[a-f0-9]{64}$/.test(source.sha256 || '') ? source.sha256 : ''; }
function studyReaderSections(content){
  const sections=[{title:'Overview',level:0,lines:[]}]; let fence=null;
  String(content || '').split(/\r?\n/).forEach(line=>{
    const marker=line.match(/^ {0,3}(`{3,}|~{3,})(.*)$/);
    const closes=marker && fence && marker[1][0]===fence[0] && marker[1].length>=fence.length && !marker[2].trim();
    const head=!fence && !marker && line.match(/^ {0,3}(#{1,6})[ \t]+(.+?)\s*$/);
    if(head) sections.push({title:head[2].replace(/\s+#+$/, ''),level:head[1].length,lines:[]});
    else if(closes || (!fence && marker)){
      sections[sections.length-1].lines.push({fence:true}); fence=closes ? null : marker[1];
    } else sections[sections.length-1].lines.push({text:line,code:!!fence});
  });
  return sections.length>1 && !sections[0].lines.some(line=>line.text?.trim() || line.fence) ? sections.slice(1) : sections;
}
function studyReaderBody(lines){
  let chunks=[], buffer=[], code=false;
  const flush=()=>{ if(buffer.length) chunks.push(code ? '<pre><code>'+esc(buffer.join('\n'))+'</code></pre>' : mdSafe(buffer.join('\n'))); buffer=[]; };
  lines.forEach(line=>{ if(line.fence){ flush(); code=!code; } else buffer.push(line.text); });
  flush(); return chunks.join('');
}
const studyReaderPref='lifeos-study-reader-position';
function studyReaderBookmarks(){
  try { return Object.fromEntries(Object.entries(JSON.parse(localStorage.getItem(studyReaderPref) || '{}') || {})
    .filter(([key,value])=>/^[a-f0-9]{64}$/.test(key) && Number.isInteger(value) && value>=0).slice(-24)); }
  catch(e){ return {}; }
}
function studyReaderPosition(key,count){
  const n=studyReaderBookmarks()[key]; return Number.isInteger(n) && n<count ? n : 0;
}
function studyReaderRemember(key,n){
  if(!/^[a-f0-9]{64}$/.test(key) || !Number.isInteger(n) || n<0) return;
  const saved=studyReaderBookmarks(); delete saved[key]; saved[key]=n;
  try { localStorage.setItem(studyReaderPref,JSON.stringify(Object.fromEntries(Object.entries(saved).slice(-24)))); } catch(e){}
}
function studyReaderToggle(open){
  state.studyReading=open; state.studyReadingSection=null; render();
  document.getElementById(open ? 'quiet-reader-heading' : 'open-quiet-reader')?.focus();
}
function studyReaderJump(index){
  const reader=document.querySelector('[data-study-reader]');
  if(!reader || !Number.isInteger(index) || index<0 || index>=Number(reader.dataset.sectionCount)) return;
  state.studyReadingSection={key:reader.dataset.studyReader,index};
  studyReaderRemember(reader.dataset.studyReader,index); render();
  document.getElementById('quiet-reader-heading')?.focus();
}
function studyReader(source){
  const key=studyReaderKey(source), sections=studyReaderSections(source.content || source.excerpt);
  const chosen=state.studyReadingSection, hasCurrent=chosen && chosen.key===key && chosen.index<sections.length;
  const index=hasCurrent ? chosen.index : studyReaderPosition(key,sections.length), part=sections[index];
  const toc=sections.map((row,i)=>`<li><button class="btn reader-toc-item" aria-current="${index===i?'location':'false'}" data-depth="${row.level}" onclick="studyReaderJump(${i})">${i+1}. ${esc(row.title)}</button></li>`).join('');
  return `<section class="quiet-reader" data-study-reader="${key}" data-section-count="${sections.length}" aria-label="Quiet reader">
    <header class="reader-bar"><div><span class="eyebrow">Quiet reader · section ${index+1} of ${sections.length}</span><h1>${esc(source.title)}</h1></div><button class="btn" onclick="studyReaderToggle(false)">Back to study desk</button></header>
    ${sections.length>1 ? `<details class="quiet-details reader-toc"><summary>Contents</summary><nav aria-label="Source contents"><ol>${toc}</ol></nav></details>` : ''}
    <article class="reader-page" aria-labelledby="quiet-reader-heading"><h2 id="quiet-reader-heading" tabindex="-1">${esc(part.title)}</h2>
    <div class="note-body md">${studyReaderBody(part.lines) || '<p>No text in this section.</p>'}</div>
    ${sections.length>1 ? `<div class="reader-bar reader-pages"><button class="btn" onclick="studyReaderJump(${index-1})" ${index===0?'disabled':''}>Previous section</button><button class="btn" onclick="studyReaderJump(${index+1})" ${index===sections.length-1?'disabled':''}>Next section</button></div>` : ''}</article></section>`;
}
"""
LEARN_CSS = """
.learn-mission,.learn-receipt,.learn-progress{margin-block:0 16px}
.learn-mission{border-inline-start:3px solid var(--blue)}
.learn-mission .btn,.learn-receipt .btn{min-height:44px}
.learn-receipt{border-inline-start:3px solid var(--moss);overflow-wrap:anywhere}
.learn-receipt input{margin-block:6px;max-width:100%}
.learn-tracks{list-style:none;padding:0;display:grid;gap:12px}
.learn-tracks li{display:grid;grid-template-columns:1fr auto;gap:6px}
.learn-tracks progress{width:100%;grid-column:1/-1;accent-color:var(--blue)}
.learn-counts{display:grid;grid-template-columns:repeat(auto-fit,minmax(100px,1fr));gap:10px}
.learn-counts dd{margin:0;font-size:1.35rem;font-variant-numeric:tabular-nums}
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

.quiet-reader{max-width:76ch;margin:0 auto 24px;min-width:0;overflow-wrap:anywhere}
.reader-bar{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;flex-wrap:wrap}
.reader-bar h1{margin:.25rem 0 1rem}.quiet-reader .btn,.reader-toc summary{min-height:44px}
.reader-toc summary{display:flex;align-items:center}.reader-toc summary::before{content:'▸';margin-inline-end:8px}.reader-toc[open] summary::before{content:'▾'}
.reader-toc ol{list-style:none;padding-inline-start:0;margin-block:0 12px}.reader-toc-item{width:100%;text-align:start;margin:1px 0}
.reader-toc-item:is([data-depth="2"],[data-depth="3"],[data-depth="4"],[data-depth="5"],[data-depth="6"]){padding-inline-start:20px}
.reader-toc-item[aria-current=location]{border-color:var(--blue);font-weight:700}
.reader-page{border:1px solid var(--line);border-radius:14px;padding:clamp(16px,4vw,36px);background:var(--surface)}
.reader-page h2{scroll-margin-block-start:18px}.reader-page .note-body{max-width:62ch;font-size:1.04rem;line-height:1.8}
.reader-page pre{overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere}.reader-pages{margin-block-start:24px}

.field-work.recall-focus,.study-source-surface,.mk-paper{background:color-mix(in srgb,var(--surface) 92%,#a17743);color:var(--ink);box-shadow:none}
.recall-focus{border-top-width:1px;border-inline-start:3px solid var(--blue);min-width:0}
.recall-focus h2,#study-source-title{overflow-wrap:anywhere}
.recall-source-note{padding:10px 12px;border:1px solid var(--line);border-radius:8px;min-width:0}
.recall-compare{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.recall-compare p{padding:10px 12px;border:1px solid var(--line);border-radius:8px;max-width:none}
.recall-focus :is(button,input,summary),.study-source-surface :is(button,summary),.study-source-picker select{min-height:44px}
.study-desk{margin-top:16px}.study-source-picker{max-width:54ch;margin:0 0 16px}.study-source-picker>div{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}.study-source-picker .btn{min-height:44px}.study-source-picker label{display:block;font-weight:650;margin-bottom:4px}
.study-source-surface{padding:clamp(18px,3vw,34px);border:1px solid var(--line);border-radius:14px;min-width:0;overflow-wrap:anywhere}
.study-source-surface .note-body{max-width:62ch;line-height:1.75}.study-source-surface .quiet-details{margin-top:18px}
.study-source-surface p{max-width:58ch}.study-source-surface h2{margin-block:4px 14px}
.study-capture{margin-top:14px}.study-capture label{display:block;font-weight:650;margin-top:8px}
.study-desk .evidence-margin .btn{min-height:44px;white-space:normal}.study-desk .evidence-margin{overflow-wrap:anywhere}
@media(max-width:599px){.recall-compare{grid-template-columns:minmax(0,1fr)}}
"""
