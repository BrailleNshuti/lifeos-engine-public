"""Private, browser-local work launch cards for existing tasks."""

PROJECT_FOCUS_JS = r"""
const projectSizes = [12,25,50];
const projectStages = ['draft','ready','submitted','graded'];
function projectRead(id){
  const row=readStudioRecord('project_focus_'+id) || {};
  return {...row, minutes:projectSizes.includes(row.minutes) ? row.minutes : 25,
    evidence:row.evidence && typeof row.evidence==='object' ? row.evidence : {},
    stage:projectStages.includes(row.stage) ? row.stage : 'draft'};
}
function projectHref(raw){
  try{
    const url=new URL(String(raw||'').trim());
    if(url.protocol==='https:' && url.hostname && !url.username && !url.password) return url.href;
  }catch(e){}
  return '';
}
function projectStep(row){ return row['step'+row.minutes] || ''; }
function projectActive(tasks){
  const pin=readStudioRecord('project_focus_pin') || {};
  const active=tasks.filter(t=>!['done','archived'].includes(t.status));
  return active.find(t=>t.id===pin.id) || active.find(t=>projectRead(t.id).artifact) || null;
}
function projectEvidenceNeeded(stage){
  return ({ready:['ready'],submitted:['ready','submitted'],graded:['ready','submitted','graded']})[stage] || [];
}
function projectValidate(row){
  const missing=projectEvidenceNeeded(row.stage).filter(k=>!String(row.evidence[k]||'').trim());
  if(missing.length) return 'Add evidence for: '+missing.join(', ')+'. Nothing was changed.';
  if(row.artifact && !projectHref(row.artifact)) return 'Use an HTTPS artifact link without credentials.';
  if(row.brief && !projectHref(row.brief)) return 'Use an HTTPS brief link without credentials.';
  return '';
}
function projectFocusForm(task){
  const row=projectRead(task.id);
  const input=(key,label,value,max=350)=>`<label class="studio-proof"><b>${label}</b><input class="input" name="${key}" value="${esc(value||'')}" maxlength="${max}"></label>`;
  return `<details class="quiet-details" data-project-focus="${esc(task.id)}">
    <summary>Set up exact work, finish lines and evidence</summary>
    <p class="mono">Saved in this browser only. Use private links, not course content or sensitive details.</p>
    <form class="stack" data-project="${esc(task.id)}" onsubmit="return projectSave(this)">
      ${input('artifact','Artifact HTTPS link (include the section anchor)',row.artifact,1300)}
      ${input('brief','Optional brief HTTPS link',row.brief,1300)}
      ${[12,25,50].map((n,i)=>input('step'+n, ['12 min · smallest usable result','25 min · build on the 12-minute result','50 min · complete and verify'][i],row['step'+n])).join('')}
      ${input('checkpoint','Resume here next time',row.checkpoint)}
      <label class="studio-proof"><b>My recorded project stage</b><select class="input" name="stage">
        ${projectStages.map((s,i)=>`<option value="${s}" ${row.stage===s?'selected':''}>${['Draft in progress','Draft ready','Submitted','Grade recorded'][i]}</option>`).join('')}
      </select></label>
      ${input('ready','Draft evidence: requirement, section and independent check',row.evidence.ready)}
      ${input('submitted','Submission evidence: receipt or submission reference',row.evidence.submitted)}
      ${input('graded','Grading evidence: feedback or result reference',row.evidence.graded)}
      <p class="mono" role="status" data-project-status></p>
      <button type="submit" class="btn primary">Save and pin to Today</button>
    </form></details>`;
}
function projectSave(form){
  const id=form.dataset.project, base=projectRead(id), fields=new FormData(form);
  const get=(k,n)=>String(fields.get(k)||'').trim().slice(0,n);
  const stage=get('stage',16);
  const row={minutes:base.minutes,artifact:get('artifact',1300),brief:get('brief',1300),
    step12:get('step12',350),step25:get('step25',350),step50:get('step50',350),checkpoint:get('checkpoint',350),
    stage:projectStages.includes(stage)?stage:'draft',
    evidence:{ready:get('ready',350),submitted:get('submitted',350),graded:get('graded',350)}};
  let message=projectValidate(row);
  if(!message){
    writeStudioRecord('project_focus_'+id,row);
    const saved=projectRead(id);
    if(JSON.stringify(saved)!==JSON.stringify(row)) message='This browser did not save the work card.';
    else{
      writeStudioRecord('project_focus_pin',{id});
      const pin=readStudioRecord('project_focus_pin') || {};
      message=pin.id===id?'Saved and pinned to Today in this browser.':'Saved, but the browser did not pin the card.';
    }
  }
  form.querySelector('[data-project-status]').textContent=message;
  return false;
}
function projectChoose(el){
  const id=el.dataset.project, minutes=Number(el.dataset.minutes);
  if(!projectSizes.includes(minutes)) return;
  writeStudioRecord('project_focus_'+id,{...projectRead(id),minutes});
  const section=el.closest('[data-project-launch]');
  const row=projectRead(id);
  section.querySelectorAll('[data-minutes]').forEach(button=>{
    const active=Number(button.dataset.minutes)===row.minutes;
    button.setAttribute('aria-pressed',String(active)); button.classList.toggle('on',active);
  });
  section.querySelector('[data-project-step]').textContent=projectStep(row) || 'No finish line set for this size yet.';
}
function projectEdit(id){
  openTask(id);
  const panel=document.getElementById('task-'+id)?.querySelector('[data-project-focus]');
  if(panel){ panel.open=true; panel.querySelector('summary')?.focus(); }
}
function projectBriefLine(value){
  return String(value||'').replace(/(?:[a-z][a-z0-9+.-]*:\/\/|www\.)\S+/gi,'[link omitted]')
    .replace(/[\r\n\t]+/g,' ').replace(/\s{2,}/g,' ').trim().slice(0,350);
}
function projectBrief(t,row){
  const line=(type,value)=>{const safe=projectBriefLine(value);return safe?type+': '+safe:'';};
  return ['WORK BRIEF · DRAFT — review before sharing', line('Task',t.goal||t.id),
    line(row.minutes+'-minute outcome',projectStep(row)), line('Finish evidence',t.done_when),
    line('Resume note',row.checkpoint),
    'Bring back: what changed, one check you ran, and where to resume.',
    'Keep private links and course content out of anything you share.'
  ].filter(Boolean).join('\n');
}
async function projectCopyBrief(button){
  const section=button.closest('[data-project-launch]'), status=section.querySelector('[data-brief-status]');
  const t=(DATA.tasks||[]).find(task=>task.id===button.dataset.project);
  if(!t){status.textContent='This task is no longer available.';return;}
  const text=projectBrief(t,projectRead(t.id));
  const fallback=section.querySelector('[data-brief-preview]'), field=fallback.querySelector('textarea');
  field.value=text;
  try{
    await navigator.clipboard.writeText(text);
    status.textContent='Draft copied. Review it before sharing.';
  }catch(e){
    fallback.open=true; field.focus(); field.select();
    status.textContent='Clipboard unavailable. The draft is selected below for manual copy.';
  }
}
function projectLaunchCard(tasks, compact=false){
  const t=projectActive(tasks);
  if(!t) return '';
  const row=projectRead(t.id), href=projectHref(row.artifact), brief=projectHref(row.brief);
  const card=`<section class="card studio-proof" data-project-launch aria-labelledby="project-launch-title">
    <p class="eyebrow">Resume work · ${['Draft','Draft ready','Submitted','Grade recorded'][projectStages.indexOf(row.stage)]}</p>
    <h2 id="project-launch-title" class="sub">${esc(t.goal)}</h2>
    <div class="chips" role="group" aria-label="Work block size">
    ${projectSizes.map(n=>`<button class="chip ${row.minutes===n?'on':''}" data-project="${esc(t.id)}" data-minutes="${n}" aria-pressed="${row.minutes===n}" onclick="projectChoose(this)">${n} min</button>`).join('')}</div>
    <p data-project-step aria-live="polite">${esc(projectStep(row)||'No finish line set for this size yet.')}</p>
    ${row.checkpoint?`<p><b>Resume here:</b> ${esc(row.checkpoint)}</p>`:''}
    <div class="chips">
      ${href?`<a class="btn${compact?'':' primary'}" href="${esc(href)}" target="_blank" rel="noopener noreferrer">Open work section ↗</a>`:''}
      ${brief?`<a class="btn" href="${esc(brief)}" target="_blank" rel="noopener noreferrer">Open brief ↗</a>`:''}
      <button class="btn" data-project="${esc(t.id)}" onclick="projectEdit(this.dataset.project)">Edit work card</button>
      <button class="btn" data-project="${esc(t.id)}" onclick="projectCopyBrief(this)">Copy draft work brief</button>
    </div>
    <p class="mono">Check before sharing. Leave private links and course content out.</p>
    <p class="mono studio-sync" data-brief-status role="status"></p>
    <details class="quiet-details" data-brief-preview><summary>View draft text</summary><label class="mono">Selected work brief<textarea class="input" rows="7" readonly placeholder="Use Copy draft work brief to prepare the text."></textarea></label></details>
    </section>`;
  return compact ? `<details class="quiet-details"><summary>Resume pinned work</summary>${card}</details>` : card;
}
"""
