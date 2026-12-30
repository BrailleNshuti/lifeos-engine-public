"""The Radar tab of the cockpit: a plain script string kept out of cockpit_page.py (size budget).

Read-only. It shows the four radars from `logs/radar.csv` (see radar.py): newest first, stale items marked, each with its
source link. A link is only made clickable when it starts with http:// or https://."""

NAV_BUTTON = '<button class="nav" data-tab="radar"><span>Radars · masters, jobs</span><span class="mono">weekly</span></button>'

RADAR_JS = r"""
function radarStyle(){
  if(typeof document === 'undefined' || document.getElementById('radar-css')) return;
  const st = document.createElement('style'); st.id = 'radar-css';
  st.textContent = `.rd-head{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;justify-content:space-between}.rd-tabs{display:flex;gap:8px;flex-wrap:wrap}.rd-tab{border:1px solid var(--line);background:transparent;color:var(--mute);border-radius:999px;padding:8px 14px;font-size:.84rem;cursor:pointer}.rd-tab b{color:var(--text);margin-left:6px}.rd-tab.on{border-color:var(--blue);color:var(--text);background:color-mix(in srgb,var(--blue) 10%,transparent)}
.rd-find{max-width:320px}.rd-list{display:grid}.rd-row{border-top:1px solid var(--hair);padding:2px 0}.rd-row:first-child{border-top:0}.rd-row summary{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 14px;align-items:center;cursor:pointer;list-style:none;padding:11px 2px}.rd-row summary::-webkit-details-marker{display:none}.rd-row summary:hover{background:color-mix(in srgb,var(--blue) 5%,transparent)}
.rd-row .t{font-weight:650;font-size:.92rem}.rd-row .m{display:flex;gap:10px;align-items:center;font:.72rem var(--font-mono);color:var(--faint)}.rd-row .m a{color:var(--blue)}.rd-row p{margin:0 2px 12px;color:var(--muted);font-size:.88rem;line-height:1.6;max-width:80ch}.rd-dot{width:8px;height:8px;border-radius:50%;background:var(--moss);display:inline-block}.rd-dot.stale{background:var(--red)}
.rd-row .m a{display:inline-flex;align-items:center;min-height:44px;padding-inline:8px}
.job-rejected{--job-tone:var(--red)}.job-proceeding{--job-tone:var(--moss)}.job-accepted{--job-tone:var(--ochre)}
:is(.job-rejected,.job-proceeding,.job-accepted)>summary{border:2px solid var(--job-tone);border-left-width:7px;
 padding:11px 10px;border-radius:8px;background:color-mix(in srgb,var(--job-tone) 25%,var(--paper))}
:is(.job-rejected,.job-proceeding,.job-accepted)>summary:hover{background:color-mix(in srgb,var(--job-tone) 32%,var(--paper))}
:is(.job-rejected,.job-proceeding,.job-accepted)>summary .m{color:var(--text);font-weight:700}
.job-goals{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,170px),1fr));gap:10px;margin:12px 0}
.job-goal,.job-stat{border:1px solid var(--line);border-radius:8px;padding:12px;min-width:0;background:var(--paper)}
.job-goal strong,.job-stat strong{display:block;font:750 1.45rem var(--font-display);color:var(--text)}
.job-goal progress{display:block;width:100%;height:12px;margin:8px 0;accent-color:var(--blue)}
.job-stat{border-color:var(--job-tone);border-left:7px solid var(--job-tone);
 background:color-mix(in srgb,var(--job-tone) 25%,var(--paper));color:var(--text);font-weight:650}
.application-list li{align-items:flex-start;gap:12px}.application-list li>div{min-width:0;overflow-wrap:anywhere}
.application-list h3,.application-list p{margin:0 0 4px}.application-date{flex:none;color:var(--muted);font-size:var(--fs-2)}
@media (max-width:700px){.rd-row summary{grid-template-columns:1fr}}`;
  document.head.appendChild(st);
}
function radarSet(kind){ state.radarKind = kind; state.radarQuery = ''; render(); }
function radarFind(v){ state.radarQuery = v; const el = document.getElementById('rd-body'); if(el){ el.innerHTML = radarBody(); } }
function radarBody(){
  const groups = DATA.radar || {}, kind = radarKind(), g = groups[kind] || {}, q = (state.radarQuery || '').toLowerCase();
  const link = u => /^https?:\/\//.test(u || '') ? `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation()">source</a>` : '';
  const stale = new Set((g.stale || []).map(r => r.item));
  const rows = (g.items || []).filter(r => !q || (r.item + ' ' + r.detail).toLowerCase().includes(q))
    .sort((a, b) => (stale.has(b.item) - stale.has(a.item)) || b.date.localeCompare(a.date));
  if(!rows.length) return `<p class="empty">${(g.items || []).length ? 'No row matches that search.' : 'Nothing here yet.'}</p>`;
  return `<div class="rd-list">${rows.map(r => `<details class="rd-row"><summary><span class="t">${esc(r.item)}</span><span class="m"><span class="rd-dot ${stale.has(r.item) ? 'stale' : ''}" title="${stale.has(r.item) ? 'stale: check it again' : 'fresh'}"></span>${esc(r.date)} ${link(r.link)}</span></summary><p>${esc(r.detail)}</p></details>`).join('')}</div>`;
}
function radarKind(){
  const groups = DATA.radar || {}, names = Object.keys(groups);
  if(state.radarKind && groups[state.radarKind]) return state.radarKind;
  return names.find(k => (groups[k].count || 0) > 0) || names[0] || 'masters';
}
function renderRadar(){
  radarStyle();
  const groups = DATA.radar || {}, kind = radarKind(), staleAll = Object.values(groups).reduce((s, g) => s + (g.stale || []).length, 0);
  const label = k => k[0].toUpperCase() + k.slice(1);
  const tabs = Object.entries(groups).map(([k, g]) => `<button class="rd-tab ${k === kind ? 'on' : ''}" onclick="radarSet(${esc(JSON.stringify(k))})">${esc(label(k))}<b>${g.count || 0}</b></button>`).join('');
  return `<section class="hero"><span class="eyebrow">Radars</span><h1>Radars</h1><p>${staleAll ? staleAll + ' row(s) are stale: check them on Sunday.' : 'Nothing is stale.'} Tap a row for the detail.</p></section>
    <section class="card"><div class="rd-head"><div class="rd-tabs">${tabs}</div><input class="input rd-find" placeholder="Search this radar" value="${esc(state.radarQuery || '')}" oninput="radarFind(this.value)"></div><div id="rd-body">${radarBody()}</div></section>`;
}
function jobEvidence(value,kind){
  if(!value) return '';
  if(kind === 'submitted' && /^gmail(?:-sent)?:/i.test(value)) return 'Sent email record (not employer acknowledgment): ' + esc(value);
  return /^https:\/\//.test(value) ? `<a href="${esc(value)}" target="_blank" rel="noopener noreferrer">Evidence</a>` : esc(value);
}
function jobTone(r){
  if(r.status === 'rejected') return 'job-rejected';
  if(r.status === 'withdrawn') return '';
  if(r.status === 'offer') return 'job-accepted';
  if(r.status === 'interview') return 'job-proceeding';
  // Legacy feedback notes used explicit screening/request wording before the structured stage field existed.
  for(const e of (r.events || []).slice().reverse()){
    if(e.kind === 'interview_cancelled') break;
    if(e.kind !== 'feedback' || !e.evidence) continue;
    if(e.stage === 'screening' || /^(Screening requested\b|Employer requests (?:start date|availability|work authorization)\b)/i.test(e.note || ''))
      return 'job-proceeding';
  }
  return '';
}
function jobGoals(j){
  const goals = j.goals || {}, rows = j.rows || [];
  const counts = {'job-rejected':0,'job-proceeding':0,'job-accepted':0};
  for(const row of rows){ const tone = jobTone(row); if(tone) counts[tone]++; }
  const goal = (title, value, target) => {
    const n = Math.max(0,Number(value)||0);
    if(!target) return `<section class="job-goal"><span>${title}</span><strong>${n}</strong>
      <span>${goals.campaign_status === "unavailable" ? "Goal settings unavailable" : "No active quota"}</span></section>`;
    return `<section class="job-goal"><span>${title}</span><strong>${n} / ${target}</strong>
      <progress aria-label="${title}: ${n} of ${target}" max="${target}" value="${Math.min(n,target)}"></progress>
      <span>${Math.round(n/target*100)}% of goal</span></section>`;
  };
  const stat = (title,tone) => `<section class="job-stat ${tone}"><strong>${title}: ${counts[tone]}</strong></section>`;
  const week = goals.campaign_status === 'active' ? 'Campaign week' : 'This week (Mon–Sun)';
  return `<div class="job-goals">${goal('Today (Berlin)',goals.today,goals.daily_target ?? 150)}
    ${goal(week,goals.campaign_week ?? goals.week,goals.weekly_target ?? 1000)}
    ${stat('Rejected','job-rejected')}${stat('Progressing','job-proceeding')}${stat('Offer / accepted','job-accepted')}</div>
    <p class="mono">Unique evidenced submissions by verified occurrence date (receipt time if only receipt is known);
    older records use recording time as a proxy. Failed deliveries excluded. Gold marks recorded offers, not signed contracts.</p>`;
}
function renderJobApplications(){
  const j = DATA.job_applications || {}, rows = j.rows || [];
  const label = value => String(value || '').replaceAll('_',' ');
  const verified = j.goals ? j.goals.verified : Number(j.confirmed)||0;
  const header = `<h2>Job applications</h2>${jobGoals(j)}<p>Verified submissions: ${verified} · Unverified: ${rows.length - verified}</p>
    <p>Evidence of sending or receipt; employer responses appear separately.</p>`;
  const source = `<p class="mono">Source: ${esc(j.source || 'none')} ${esc((j.revision || '').slice(0,12))}</p>`;
  if(j.status !== 'ready') return `<section class="card"><h2>Job applications</h2>${source}
    <p>Ledger unavailable: ${esc(j.status || 'missing')}. No verified totals.</p></section>`;
  const warning = j.invalid ? `<p role="status">${Number(j.invalid)} invalid/conflicting event(s) excluded; review ledger.</p>` : '';
  const list = rows.map(r => {
    const tone = jobTone(r), isScreening = tone === 'job-proceeding' && r.status === 'feedback';
    const verified = r.goal_verified ?? r.confirmed;
    const status = r.confirmed && !verified ? 'Delivery failed' :
      tone === 'job-accepted' ? 'Offer / accepted' : label(r.status) + (isScreening ? ' (Proceeding)' : '');
    return `<details class="rd-row${tone ? ' ' + tone : ''}"><summary><span class="t">${esc(r.company)} · ${esc(r.role)}</span>
      <span class="m">${esc(status)} · ${verified?'verified submission':'unverified'}</span></summary>
      <p>Submission recorded: ${esc(r.submitted_at || 'not verified')} ${jobEvidence(r.submission_evidence,'submitted')}</p>
      ${r.interview_at ? `<p>Interview: ${esc(r.interview_at)} ${jobEvidence(r.interview_evidence,'interview')}</p>` : ''}
      ${r.followup_at ? `<p>Follow-up: ${esc(r.followup_at)}</p>` : ''}
      <ul class="list">${r.events.map(e => `<li><div>${esc(label(e.kind))} · Recorded: ${esc(e.at)}
      ${e.kind === 'submitted' ? (e.occurred_at
        ? `<p>Evidence time (${esc(e.occurred_at_source)}): ${esc(e.occurred_at)}</p>`
        : '<p>Occurrence unknown; recorded time is the goal proxy.</p>') : ''}
      ${e.note ? `<p>${esc(e.note)}</p>` : ''}${e.when ? `<p>Scheduled: ${esc(e.when)}</p>` : ''}
      ${jobEvidence(e.evidence,e.kind)}</div></li>`).join('')}</ul></details>`;
  }).join('');
  return `<section class="card">${header}${source}${warning}${list || '<p>No job application events recorded yet.</p>'}</section>`;
}
function renderApplications(){
  radarStyle();
  const rows = ((DATA.applications || {}).rows || []).slice().sort((a,b) => a.date.localeCompare(b.date));
  const open = rows.filter(r => applicationOpen(r.status));
  const history = rows.filter(r => !applicationOpen(r.status)).reverse();
  const renderRow = (r, active) => `<li><div><h3>${esc(r.item)}</h3><span class="mono">${esc(r.kind)} · ${esc(r.status)} · <time datetime="${esc(r.date)}">${esc(r.date)}</time></span>
    ${active && r.next ? '<p>' + esc(r.next) + '</p>' : ''}</div>
    ${active && Number.isFinite(r.days_left) ? '<b class="application-date">' + esc(deadlineLabel(r.days_left)) + '</b>' : ''}</li>`;
  return `<header class="page-heading"><h1>Applications</h1></header>${renderJobApplications()}
    <section class="card"><h2>Open deadlines</h2>
    ${open.length ? '<ul class="list application-list">' + open.map(r => renderRow(r, true)).join('') + '</ul>' :
      `<p>No application deadlines are recorded.</p><button class="btn" onclick="setTab('radar')">Browse research and opportunities</button>`}</section>
    ${history.length ? '<details class="card quiet-details"><summary>Application history</summary><ul class="list application-list">' + history.map(r => renderRow(r, false)).join('') + '</ul></details>' : ''}`;
}
"""
