"""The Projects and Knowledge map tabs of the cockpit: plain script strings kept out of cockpit_page.py (size budget).

Projects shows one "start here" project first, a progress ring you move yourself ("Mark shipped" is stored only in this
browser) and compact rows that open on demand. Knowledge map shows the skills as short rows with five level steps. Both only
read `DATA`; every text goes through esc(); no innerHTML is built from data outside esc()."""

NAV_BUTTON = '<button class="nav" data-tab="build"><span>Projects · build proofs</span><span class="mono" id="nav-project-count"></span></button>'

BUILD_JS = r"""
function buildStyle(){
  if(typeof document === 'undefined' || document.getElementById('build-css')) return;
  const st = document.createElement('style'); st.id = 'build-css';
  st.textContent = `.pj-hero{display:grid;gap:18px;align-items:center}@media(min-width:760px){.pj-hero{grid-template-columns:auto 1fr}}
.pj-ring{--p:0;width:104px;height:104px;border-radius:50%;background:conic-gradient(var(--moss) calc(var(--p)*1%),var(--line) 0);display:grid;place-items:center}.pj-ring b{width:82px;height:82px;border-radius:50%;background:var(--paper);display:grid;place-items:center;font:700 1.35rem var(--font-display)}
.pj-next{border-left:5px solid var(--blue);display:grid;gap:10px}.pj-next ol{margin:0;padding-left:20px;display:grid;gap:4px;font-size:.9rem}
.direction-evidence .km-tracks{grid-template-columns:1fr;gap:0}.direction-evidence .km-track{border:0;border-top:1px solid var(--line);border-radius:0;padding:10px 0}
.direction-evidence .km-track p{margin:3px 0}.direction-evidence .km-track summary{min-height:44px}.direction-evidence .km-track .btn{margin-top:5px}
.direction-stack{display:grid;gap:14px;min-width:0}
.intake-compare{overflow-x:auto;border-block:1px solid var(--line);border-radius:8px}
.intake-compare:focus-visible{outline:2px solid var(--blue);outline-offset:3px}
.intake-table{width:100%;border-collapse:collapse;line-height:1.35;table-layout:fixed}
.intake-table th,.intake-table td{text-align:start;vertical-align:top;padding:10px clamp(6px,1.8vw,14px);overflow-wrap:anywhere;border-bottom:1px solid var(--line)}
.intake-table thead th{background:var(--accent-soft);color:var(--ink)}.intake-table tbody th{width:27%;color:var(--muted);font-size:.84rem}
.intake-table tbody tr:last-child>*{border-bottom:0}.intake-table.more{min-width:660px}
.intake-note{display:block;color:var(--muted);font-size:.84rem}
.intake-next{border-block-end:1px solid var(--line);padding-block:3px}.intake-next .btn{margin-block:8px}
@media(max-width:480px){.intake-table th,.intake-table td{font-size:.8rem}.intake-table tbody th{font-size:.76rem}}
#career-evidence-title{margin-bottom:12px}.km-track h3{margin:0 0 5px}.km-track p{overflow-wrap:anywhere}
.pj-filter{display:flex;gap:8px;flex-wrap:wrap;margin:6px 0}.pj-row{padding:0;overflow:hidden}.pj-row>summary{list-style:none;cursor:pointer;padding:14px 18px;display:grid;grid-template-columns:auto 1fr auto;gap:4px 14px;align-items:center}.pj-row>summary::-webkit-details-marker{display:none}
.pj-row .pj-id{font:700 .72rem var(--font-mono);color:var(--blue)}.pj-row h3{font-size:1rem}.pj-row .pj-meta{grid-column:2/4;display:flex;gap:6px;flex-wrap:wrap}.pj-body{padding:2px 18px 18px;display:grid;gap:10px;border-top:1px solid var(--hair)}.pj-row.done h3{text-decoration:line-through;color:var(--faint)}
.pj-fold>summary{cursor:pointer;font-weight:650;padding:2px 0}.pj-fold{padding:14px 18px}
.km-hero{display:grid;gap:6px}.km-row{display:grid;grid-template-columns:minmax(0,1.1fr) auto minmax(0,1.6fr);gap:6px 16px;align-items:center;padding:12px 0;border-top:1px solid var(--hair)}.km-row:first-child{border-top:0}
.km-steps{display:flex;gap:4px}.km-steps i{width:18px;height:8px;border-radius:3px;background:var(--line)}.km-steps i.on{background:var(--moss)}.km-steps i.goal{outline:1px dashed var(--blue);outline-offset:1px}
.km-next{font-size:.84rem;color:var(--mute)}.km-syl{grid-column:1/-1;font-size:.84rem}.km-syl>summary{cursor:pointer;font-weight:650;color:var(--blue)}.km-repo{padding:8px 0 4px}.km-repo ul{margin:6px 0 0;padding-left:18px;max-height:260px;overflow:auto;display:grid;gap:2px;list-style:none}.km-repo a{color:var(--blue)}.km-lesson{background:none;border:0;padding:0;color:var(--blue);cursor:pointer;text-align:left;font:inherit;text-decoration:underline}.km-pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:70vh;overflow:auto;font:.85rem/1.55 var(--font-mono);padding:12px;border:1px solid var(--hair);border-radius:10px}.km-tracks{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px}.km-track{padding:14px;border:1px solid var(--hair);border-radius:var(--r-s)}.km-track strong{font:700 1.25rem var(--font-display)}@media(max-width:759px){.km-row{grid-template-columns:1fr}}`;
  document.head.appendChild(st);
}
function shippedSet(){ try{ return new Set(JSON.parse(localStorage.getItem('lifeos_shipped_v1') || '[]')); }catch(e){ return new Set(); } }
function toggleShipped(id){
  const s=shippedSet();if(s.has(id))s.delete(id);else s.add(id);
  try{localStorage.setItem('lifeos_shipped_v1',JSON.stringify([...s]));toast('Marked on this device.');}
  catch(e){toast('Could not save this device status.');}
  render();
}
function projectFold(title, body, open, key){ return `<details class="card pj-fold" ${open ? 'open' : ''} ${key ? `ontoggle="state.${key}=this.open"` : ''}><summary>${esc(title)}</summary>${body}</details>`; }
function planEvidence(text){
  state.taskComposerOpen=true;
  if(!['projects','tasks'].includes(state.tab)||!document.getElementById('t-sentence'))setTab('projects');
  const field = document.getElementById('t-sentence');
  if(!field) return;
  const composer=document.getElementById('task-composer');
  if(composer)composer.open=true;
  if(!field.value.trim()){ field.value = text; draftSave(field); }
  else toast('Your current task draft is open in Plan.');
  field.focus();
}
function weeklyDecisions(){
  const priorities = ((DATA.now || {}).top3 || []).slice(0, 3);
  const wins = ((DATA.capture || {}).wins || []).slice(0, 3);
  return `<section class="card" aria-labelledby="review-decisions">
    <h2 id="review-decisions">Decide what to carry forward</h2>
    ${priorities.length ? `<ul class="cap-list">${priorities.map(p => `<li><span>${esc(p)}</span><button class="chip" data-proof="${esc(p)}" onclick="planEvidence(this.dataset.proof)">Draft task</button></li>`).join('')}</ul>` :
      `<p>Your weekly priorities will appear here once they’re recorded.</p><button class="btn" onclick="setTab('projects')">Open Plan</button>`}
    ${wins.length ? `<h3 class="cap-h">Recent wins</h3><ul class="cap-list wins">${wins.map(w => `<li><span>${esc(w.text)}</span></li>`).join('')}</ul>` : ''}
  </section>`;
}
function directionEvidence(){
  const tracks = (DATA.career_direction || {}).tracks || [];
  if(!tracks.length) return '';
  const cards = tracks.map(track => `<article class="km-track">
    <h3>${esc(track.title)}</h3>
    <p class="mono">${esc(track.proved)} of ${esc(track.total)} skills at target</p>
    ${track.proved < track.total && track.next_skill ? `<details class="quiet-details"><summary>${esc(track.next_skill)}</summary>
      ${track.next_proof ? `<p>${esc(track.next_proof)}</p><button class="btn" data-proof="${esc(track.next_proof)}" onclick="planEvidence(this.dataset.proof)" aria-label="Plan next proof for ${esc(track.title)}">Plan this proof</button>` : '<p>No next proof recorded.</p>'}</details>` : '<p>All tracked skills are at target.</p>'}
  </article>`).join('');
  return `<section class="week-sheet direction-evidence" aria-labelledby="career-evidence-title"><h2 id="career-evidence-title">Career evidence</h2><div class="km-tracks">${cards}</div><div><a class="btn" href="#mastery">Open skill map</a></div></section>`;
}
function mastersDesk(){
  const targets=(DATA.profile || {}).masters_intakes || [];
  const research=((DATA.radar || {}).masters || {}).count || 0;
  const applications=((DATA.applications || {}).rows || []).filter(r=>r.kind==='masters');
  const months=targets.map(target=>new Date(target.intake+'-01T12:00:00Z').toLocaleDateString(undefined,{month:'long',year:'numeric',timeZone:'UTC'}));
  const unknown='<span class="intake-note">Unknown</span>';
  const sourced=source=>`<small class="intake-note">${source ? 'Source recorded: '+esc(source) : 'Unverified'}</small>`;
  const facts=[
    ['Goal',target=>esc(target.goal)],
    ['Application register',target=>{
      const match=applications.filter(r=>target.application_item && r.item===target.application_item);
      return match.length ? match.map(r=>`<div><time datetime="${esc(r.date)}">${esc(r.date)}</time> <span class="intake-note">${esc(r.status)}</span></div>`).join('') : '<span class="intake-note">Not linked</span>';
    }],
    ['Math gap',target=>target.math_gap ? esc(target.math_gap)+sourced(target.math_source) : unknown],
    ['Completion proof deadline',target=>target.proof_deadline ? `<time datetime="${esc(target.proof_deadline)}">${esc(target.proof_deadline)}</time>`+sourced(target.proof_source) : unknown]
  ];
  for(const key of ['ur','wit']){
    if(targets.some(t=>t[key])) facts.push([key.toUpperCase()+' transcript',target=>target[key] ?
      esc(target[key])+'<small class="intake-note">Acceptance not confirmed here</small>' : '<span class="intake-note">Not recorded</span>']);
  }
  const comparison=targets.length ? `<p>Dates in the application register are not completion-proof deadlines.</p>
    <div class="intake-compare" role="region" aria-label="Compare target intakes" tabindex="0">
      <table class="intake-table ${targets.length>2 ? 'more' : ''}"><thead><tr><th scope="col">Target intake</th>${months.map(month=>`<th scope="col">${esc(month)}</th>`).join('')}</tr></thead>
      <tbody>${facts.map(([label,display])=>`<tr><th scope="row">${esc(label)}</th>${targets.map(target=>`<td>${display(target)}</td>`).join('')}</tr>`).join('')}</tbody></table>
    </div>` : '<p>No target intakes are recorded. Review programme research and add dates to the application register as you confirm them.</p>';
  const next=targets.map((target,i)=>target.next ? `<details class="intake-next"><summary>${esc(months[i])} · next step</summary>
    <p>${esc(target.next)}</p><button class="btn" data-proof="${esc(target.next)}" onclick="planEvidence(this.dataset.proof)" aria-label="Draft next step for ${esc(months[i])}">Draft next step</button></details>` : '').join('');
  return `<section class="week-sheet" aria-labelledby="masters-heading"><h2 id="masters-heading">Master’s pathway</h2>
    ${comparison}${next}
    <div class="chips"><a class="btn" href="#applications">Application deadlines${applications.length ? ' ('+applications.length+')' : ''}</a>
    <a class="btn" href="#radar" onclick="state.radarKind='masters';state.radarQuery=''">Programme research${research ? ' ('+research+')' : ''}</a></div></section>`;
}
function renderProjectChamber(){
  buildStyle();
  const c = DATA.project_chamber || {};
  const projects = c.projects || [];
  if (!projects.length) return `<header class="page-heading"><h1>Direction</h1></header>
    <div class="field-desk"><div class="direction-stack"><section class="field-work"><h2>Plan a project</h2><p>Choose one deliverable and define the proof you’ll keep.</p>
    <div><a class="btn primary" href="#projects">Open Plan</a></div></section>${mastersDesk()}</div>${directionEvidence()}</div>`;
  const done = shippedSet();
  const shipped = projects.filter(p => done.has(p.id)).length;
  const tracks = ['all', ...new Set(projects.map(p => p.track).filter(Boolean))];
  const stages = ['all', ...new Set(projects.map(p => p.stage).filter(Boolean))];
  const shown = projects.filter(p => (state.projectTrack === 'all' || p.track === state.projectTrack) && (state.projectStage === 'all' || p.stage === state.projectStage));
  const next = shown.find(p => !done.has(p.id));
  const nextCard = next ? `<section class="field-work" aria-label="Next portfolio deliverable"><p class="field-context">Start here · ${esc(next.id)}${next.scope ? ' · '+esc(next.scope) : ''}</p>
      <h2>${esc(next.title)}</h2><p><b>Deliverable:</b> ${esc(next.outcome)}</p>
      ${next.proofs?.[0] ? `<p><b>Proof to keep:</b> ${esc(next.proofs[0])}</p>` : ''}
      <div class="chips"><button class="btn primary" data-proof="${esc(next.outcome || next.title)}" onclick="planEvidence(this.dataset.proof)">Draft portfolio work</button>
      <button class="btn" data-project="${esc(next.id)}" onclick="openPortfolioProject(this.dataset.project)">Open the full plan</button></div></section>`
    : `<section class="card"><h2>${shipped === projects.length ? 'All projects shipped' : 'No open projects in this filter'}</h2></section>`;
  const rows = shown.map(p => {
    const isDone = done.has(p.id);
    const proofs = (p.proofs || []).map(x => `<li><span>${esc(x)}</span><span class="pill mint">Evidence</span></li>`).join('');
    const qs = (p.interview_questions || []).map((q, i) => `<button class="chip" onclick="state.interviewProject=${projects.indexOf(p)};beginInterview(${projects.indexOf(p)},${i})">${esc(q)}</button>`).join('');
    return `<details class="card pj-row ${isDone ? 'done' : ''}" id="pj-${esc(p.id)}" ${state.pOpen === p.id ? 'open' : ''} ontoggle="if(this.open){state.pOpen=${esc(JSON.stringify(p.id))}}else if(state.pOpen===${esc(JSON.stringify(p.id))}){state.pOpen=''}">
      <summary><span class="pj-id">${esc(p.id)}</span><h3>${esc(p.title)}</h3><span class="pill ${isDone ? 'mint' : ''}">${isDone ? 'shipped' : esc(p.stage)}</span>
        <span class="pj-meta"><span class="pill copper">${esc(p.track)}</span><span class="pill">${esc(p.scope || '')}</span>${(p.skills || []).slice(0, 3).map(x => `<span class="pill">${esc(x)}</span>`).join('')}</span></summary>
      <div class="pj-body"><div class="notice"><b>Why:</b> ${esc(p.why)}</div><p><b>Finished means:</b> ${esc(p.outcome)}</p>
        <span class="eyebrow">Steps</span><ol class="steps">${(p.procedure || []).map(x => `<li>${esc(x)}</li>`).join('')}</ol>
        <span class="eyebrow">Proof to keep</span><ul class="list">${proofs}</ul>
        <span class="eyebrow">Practise explaining it</span><div class="chips">${qs}</div>
        <div class="chips"><button class="btn ${isDone ? '' : 'primary'}" onclick="toggleShipped(${esc(JSON.stringify(p.id))})">${isDone ? 'Undo shipped' : 'Mark shipped (I have the proof)'}</button></div></div></details>`;
  }).join('');
  const project = projects[Math.min(state.interviewProject, Math.max(0, projects.length - 1))] || {};
  const questions = project.interview_questions || ['What problem did you solve and why did it matter?'];
  const question = questions[state.interviewQuestion % questions.length];
  const rubric = (c.interview_rubric || ['Problem', 'Ownership', 'Metric', 'Trade-off', 'Learning']).map((x, i) => `<label><input type="checkbox" class="interview-check" value="${i}"> ${esc(x)}</label>`).join('');
  const room = `<div class="interview" style="display:grid;gap:10px;margin-top:10px"><select class="input" onchange="state.interviewProject=Number(this.value);state.interviewQuestion=0;render()">${projects.map((p, i) => `<option value="${i}" ${i === state.interviewProject ? 'selected' : ''}>${esc(p.id)} · ${esc(p.title)}</option>`).join('')}</select>
      <h3>${esc(question)}</h3><textarea id="interview-answer" class="input" rows="6" placeholder="Problem, your decision, evidence, trade-off, lesson. Say it aloud first."></textarea>
      <div class="rubric">${rubric}</div><div class="chips"><button class="btn primary" onclick="saveInterviewAnswer()">Score and save here</button><button class="btn" onclick="nextInterviewQuestion()">Next question</button></div>
      <p class="mono">Aim: 90 seconds for a recruiter, 5 minutes for a hiring manager. Saved only in this browser.</p></div>`;
  const signals = (c.market_signals || []).map(s => `<li><span><b>${esc(s.name || s.signal)}</b><br><span class="mono">${esc(s.demand || s.why || '')}</span></span></li>`).join('');
  const method = (c.build_method || []).map(s => `<li><b>${esc(s.stage || s.name)}</b><br><span class="mono">${esc(s.done_when || s.outcome || '')}</span></li>`).join('');
  const sources = (c.sources || []).filter(s => /^https?:\/\//.test(s.url || '')).map(s => `<li><span>${esc(s.label)}</span><a href="${esc(s.url)}" target="_blank" rel="noreferrer" class="mono">open</a></li>`).join('');
  return `<header class="page-heading"><h1>Direction</h1><p class="mono">${shipped}/${projects.length} projects shipped</p></header>
    <div class="field-desk"><div class="direction-stack">${nextCard}${mastersDesk()}</div>${directionEvidence()}</div>
    ${projectFold('Project catalogue (' + projects.length + ') · browse when you pick the next one', `    <div class="pj-filter">${tracks.map(x => `<button class="chip ${state.projectTrack === x ? 'on' : ''}" onclick="state.projectTrack=${esc(JSON.stringify(x))};render()">${esc(x)}</button>`).join('')}</div>
    <div class="pj-filter">${stages.map(x => `<button class="chip ${state.projectStage === x ? 'on' : ''}" onclick="state.projectStage=${esc(JSON.stringify(x))};render()">${esc(x)}</button>`).join('')}</div>
    <div class="grid" style="margin:10px 0 18px">${rows || '<div class="card empty">No projects match these filters.</div>'}</div>`, state.catOpen, 'catOpen')}
    ${projectFold('Practise the recruiter conversation', room, state.recOpen, 'recOpen')}
    ${projectFold('What employers ask you to prove', `<ul class="list">${signals}</ul>`)}
    ${projectFold('How to build each one (12 steps)', `<ol class="steps">${method}</ol>`)}
    ${projectFold('Evidence sources', `<ul class="list">${sources}</ul>`)}`;
}
function openPortfolioProject(id){
  state.catOpen=true; state.pOpen=id; render();
  document.getElementById('pj-'+id)?.querySelector('summary')?.focus();
}
function sylFold(name){
  const row = ((DATA.syllabus || []).find(r => r.skill === name));
  if(!row || !(row.repos || []).length) return '';
  const body = row.repos.map(r => {
    const link = /^https:\/\/github\.com\//.test(r.url || '') ? `<a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.repo)}</a>` : `<span>${esc(r.repo)}</span>`;
    const readBtn = (path, text) => `<button class="km-lesson" onclick="sylRead(${esc(JSON.stringify(r.repo))},${esc(JSON.stringify(path))})">${esc(text)}</button>`;
    const items = (r.outline || []).map(i => `<li style="margin-left:${Math.max(0, (Number(i.level) || 1) - 1) * 14}px">${i.path ? readBtn(i.path, i.text) : esc(i.text)}</li>`).join('');
    const lessons = (r.lessons || []).map(i => `<li>${readBtn(i.path, i.text)}</li>`).join('');
    return `<div class="km-repo"><b>${link}</b> ${readBtn('README.md', 'Read README')}${r.fetched ? ` <span class="mono">copied ${esc(r.fetched)}</span>` : ''}${lessons ? `<div class="mono">Lessons (${(r.lessons || []).length})</div><ul>${lessons}</ul>` : ''}${items ? `<ul>${items}</ul>` : (lessons ? '' : '<p class="mono">No outline yet for this repo. Open the link to read it there.</p>')}</div>`;
  }).join('');
  return `<details class="km-syl"><summary>Study from GitHub · ${row.repos.length} repo${row.repos.length === 1 ? '' : 's'}</summary>${body}</details>`;
}
async function sylRead(repo, path){
  const r = await apiPost('/api/syllabus/read', {repo, path});
  if(!r) return;
  state.reader = r; render();
  const el = document.querySelector('.km-reader h2'); if(el){ el.setAttribute('tabindex', '-1'); el.scrollIntoView({block:'start'}); el.focus({preventScroll:true}); }
}
function sylReader(){
  const r = state.reader;
  if(!r) return '';
  const gh = /^https:\/\/github\.com\//.test(r.url || '') ? `<a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">Open on GitHub</a>` : '';
  return `<section class="card km-reader"><div class="eyebrow">Reading from GitHub${r.cached ? ' · saved copy' : ''}</div><h2>${esc(r.repo)} · ${esc(r.path)}</h2>
    <div class="chips">${gh}<button class="btn" onclick="state.reader=null;render()">Close</button></div>
    ${r.truncated ? '<p class="mono">The text was cut for the screen. Open it on GitHub for the rest.</p>' : ''}<pre class="km-pre">${esc(r.text)}</pre></section>`;
}
function renderCareer(){
  buildStyle();
  const skills = (DATA.skills || []).slice().sort((a, b) => (b.level - a.level) || a.skill.localeCompare(b.skill));
  const total = skills.length, started = skills.filter(s => s.level > 0).length;
  const pct = (DATA.learning || {}).mastery_pct || 0;
  const direction = DATA.career_direction || {tracks:[]};
  const trackMeasured = (direction.tracks || []).some(t=>t.evidence_pct>0);
  const trackCards = (direction.tracks || []).map(t => `<div class="km-track"><div class="eyebrow">${esc(t.title)}</div><strong>${t.evidence_pct>0 ? esc(t.evidence_pct)+'%' : 'No evidence yet'}</strong><p class="mono">${esc(t.proved)}/${esc(t.total)} skills at target</p><p><b>${esc(t.next_skill)}</b><br>Next proof: ${esc(t.next_proof)}</p></div>`).join('');
  const rows = skills.map(s => {
    const steps = [0, 1, 2, 3, 4].map(i => `<i class="${i < s.level ? 'on' : ''} ${i + 1 === s.target ? 'goal' : ''}"></i>`).join('');
    return `<div class="km-row"><div><b>${esc(s.skill)}</b><div class="mono">${s.proof ? 'Proved: ' + esc(s.proof) : 'No proof yet'}</div></div>
      <div class="km-steps" title="Level ${s.level} of target ${s.target}">${steps}</div><div class="km-next"><b>Next proof:</b> ${esc(s.next_proof || 'not set yet')}</div>${sylFold(s.skill)}</div>`;
  }).join('');
  const targets = ((DATA.profile || {}).targets || []).map((t, n) => `<li><span><b>${n + 1}. ${esc(t.title)}</b><br><span class="mono">${esc(t.when)}${t.detail ? ' · ' + esc(t.detail) : ''}</span></span></li>`).join('');
  return `<section class="hero km-hero"><div class="eyebrow">Knowledge map · evidence, not course completion</div><h1>Knowledge map</h1><p class="lead">${total ? started+' of '+total+' skills started' : 'No skill evidence recorded yet.'}</p>
      <p>${started ? 'Recorded mastery '+esc(pct)+'%. Pick a next proof that fits your time: 3 is timed without AI, 4 is shipped.' : 'Start with one skill and one check you can run without help. There is no mastery score yet.'}</p></section>
    ${sylReader()}
    ${(DATA.skill_proof || []).length ? projectFold('Measured practice evidence', '<ul>' + DATA.skill_proof.map(s => '<li>' + esc(s) + '</li>').join('') + '</ul>') : ''}
    ${trackCards ? `<section class="card"><div class="eyebrow">Role evidence coverage · not an employability score</div><h2>${trackMeasured ? 'Weakest track: '+esc(direction.weakest_track) : 'Role targets'}</h2><div class="km-tracks">${trackCards}</div></section>` : ''}
    <section class="card">${rows || '<div class="empty-state"><p>No skills listed yet.</p><div><button class="btn" type="button" onclick="setTab(\'build\')">Choose a project proof</button></div></div>'}</section>
    ${projectFold('Exam and certification targets', `<ul class="list">${targets || '<li><span class="mono">No targets yet. Add them under "targets" in cockpit.json.</span></li>'}</ul>`)}`;
}
"""
