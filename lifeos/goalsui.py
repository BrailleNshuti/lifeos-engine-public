"""Goals on Today: a horizon line from today to the furthest target, then one card per goal with its why.

Everything shown is read from goals.md or the hours log. Nothing is estimated or invented."""

GOALS_JS = r"""
function hzDays(iso){ return Math.round((new Date(iso + 'T00:00:00') - new Date(isoLocal(new Date()) + 'T00:00:00')) / 86400000); }
function hzLabel(d){ return d === 0 ? 'today' : d === 1 ? '1 day' : d < 70 ? d + ' days' : Math.round(d / 30.4) + ' months'; }
function hzItems(goals){
  const out = [];
  goals.forEach(g => {
    if(g.status !== 'active') return;
    if(g.days_left !== null && g.days_left >= 0) out.push({goal: true, text: g.title, days: g.days_left, date: g.target});
    (g.milestones || []).forEach(m => { const d = m.date ? hzDays(m.date) : null; if(!m.done && d !== null && d >= 0) out.push({goal: false, text: m.text, days: d, date: m.date}); });
  });
  return out.sort((a, b) => a.days - b.days);
}
function horizonSvg(items){
  const W = 1000, x0 = 36, x1 = W - 36, span = Math.max(30, ...items.map(i => i.days));
  const X = d => Math.round(x0 + (d / span) * (x1 - x0)), clip = s => s.length > 34 ? s.slice(0, 33) + '…' : s;
  let flip = 0;
  const marks = items.map(i => {
    const x = X(i.days), up = i.goal ? (flip++ % 2 === 0) : false, anchor = x < 120 ? 'start' : x > W - 120 ? 'end' : 'middle';
    return i.goal
      ? `<g class="hz-goal"><line x1="${x}" x2="${x}" y1="${up ? 44 : 66}" y2="${up ? 66 : 88}"/><circle cx="${x}" cy="66" r="5"/><text x="${x}" y="${up ? 34 : 106}" text-anchor="${anchor}">${esc(clip(i.text))}</text><text class="hz-d" x="${x}" y="${up ? 20 : 122}" text-anchor="${anchor}">${esc(hzLabel(i.days))}</text><title>${esc(i.text)} · ${esc(i.date)}</title></g>`
      : `<g class="hz-ms"><circle cx="${x}" cy="66" r="3"/><title>${esc(i.text)} · ${esc(i.date)}</title></g>`;
  }).join('');
  const label = 'Timeline from today: ' + items.filter(i => i.goal).map(i => i.text + ' in ' + hzLabel(i.days)).join(', ');
  return `<svg class="hz" viewBox="0 0 ${W} 140" role="img" aria-label="${esc(label)}"><line class="hz-line" x1="${x0}" x2="${x1}" y1="66" y2="66"/><circle class="hz-now" cx="${x0}" cy="66" r="7"/><text class="hz-d" x="${x0}" y="92" text-anchor="start">today</text>${marks}</svg>`;
}
function horizon(goals){
  const items = hzItems(goals);
  if(!items.length) return '';
  const next = items.slice(0, 5).map(i => `<li><span>${esc(i.text)}</span><b>${esc(hzLabel(i.days))}</b></li>`).join('');
  return `<section class="card hz-card" aria-label="Your horizon">${horizonSvg(items)}<ul class="hz-list">${next}</ul></section>`;
}
function goalCard(g, gi){
  const pct = g.total ? Math.round(100 * g.done / g.total) : 0, now = isoLocal(new Date());
  const ms = (g.milestones || []).map((m, mi) => {
    const d = m.date ? hzDays(m.date) : null, late = !m.done && d !== null && d < 0;
    return `<li class="${m.done ? 'done' : ''}"><label><input type="checkbox" ${m.done ? 'checked' : ''} onchange="goalCheck(${gi},${mi},this.checked)"><span>${esc(m.text)}</span></label>${m.date ? `<small class="${late ? 'late' : ''}">${esc(m.date)}${late ? ' · past' : d !== null && !m.done ? ' · ' + esc(hzLabel(d)) : ''}</small>` : ''}</li>`;
  }).join('');
  const hrs = g.area && g.week_hours !== null ? `<p class="mono">This week: ${g.week_hours} h ${esc(g.area)}</p>` : '';
  const head = g.status === 'proposed' ? `<span class="chip-s">Suggested</span>` : (g.days_left !== null ? `<span class="chip-s">${g.days_left >= 0 ? esc(hzLabel(g.days_left)) + ' left' : 'target passed'}</span>` : '');
  return `<article class="goal${g.status === 'proposed' ? ' proposed' : ''}"><header><h3>${esc(g.title)}</h3>${head}</header>${g.why ? `<p class="why">${esc(g.why)}</p>` : ''}${g.total ? `<div class="lf-progress" role="img" aria-label="${g.done} of ${g.total} milestones done"><b style="width:${pct}%"></b></div><p class="lf-note">${g.done} of ${g.total} milestones</p>` : ''}${hrs}<ul class="ms">${ms}</ul>
    <details class="quiet-details"><summary>Add a milestone</summary><form class="add-line" onsubmit="return goalMilestone(event,${gi})"><input class="input" name="t" maxlength="120" placeholder="Add a milestone" aria-label="Add a milestone to ${esc(g.title)}"><input class="input date" name="d" type="date" aria-label="Milestone date"><button class="btn" type="submit">Add</button></form></details>${g.status === 'proposed' ? `<button class="btn" onclick="goalKeep(${gi})">Keep this goal</button>` : ''}</article>`;
}
function goalAddForm(){
  return `<form class="add-line goal-add" onsubmit="return goalAdd(event)"><input class="input" name="title" maxlength="80" placeholder="A goal, in a few words" aria-label="Goal"><input class="input" name="why" maxlength="300" placeholder="Why it matters to you" aria-label="Why it matters"><input class="input date" name="target" type="date" aria-label="Target date"><button class="btn primary" type="submit">Add goal</button></form>`;
}
function goalsHorizon(){ return horizon(DATA.goals || []); }
function goalsWall(){
  const goals = DATA.goals || [];
  if(!goals.length) return `<section class="card">${emptyState('Your goals will live here, each with the reason you care.', goalAddForm())}</section>`;
  return `<section class="goals" aria-label="Your goals">${goals.map(goalCard).join('')}</section><details class="quiet-details"><summary>Add a goal</summary>${goalAddForm()}</details>`;
}
function renderGoals(){ return '<header class="page-heading"><h1>Goals</h1></header>' + goalsHorizon() + goalsWall(); }
async function goalSend(payload){
  const r = await apiPost('/api/goals/edit', payload);
  if(r){ toast('Saved'); refreshState(); }
  return !!r;
}
function goalCheck(goal, milestone, done){ goalSend({action: 'check', goal, milestone, done}).then(ok => { if(!ok) render(); }); }
function goalKeep(goal){ goalSend({action: 'keep', goal}); }
function goalMilestone(ev, goal){
  ev.preventDefault();
  const f = ev.target.elements, text = f.t.value.trim();
  return text ? goalSend({action: 'milestone', goal, text, date: f.d.value}) : false;
}
function goalAdd(ev){
  ev.preventDefault();
  const f = ev.target.elements, title = f.title.value.trim();
  return title ? goalSend({action: 'add', title, why: f.why.value.trim(), target: f.target.value}) : false;
}
"""

GOALS_CSS = """/* goals */
.hz-card{padding:var(--sp-4) var(--sp-6)}.hz{width:100%;height:auto;display:block}.hz text{font:600 13px var(--font-sans);fill:var(--ink)}.hz .hz-d{font-weight:400;fill:var(--muted);font-variant-numeric:tabular-nums}
.hz-line{stroke:var(--line-strong);stroke-width:1.5}.hz-now{fill:var(--accent)}.hz-goal line{stroke:var(--accent);stroke-width:1.5}.hz-goal circle{fill:var(--surface);stroke:var(--accent);stroke-width:2.5}.hz-ms circle{fill:var(--muted)}
.hz-list{display:none;list-style:none;margin:0;padding:0}.hz-list li{display:flex;justify-content:space-between;gap:var(--sp-3);padding:var(--sp-2) 0;border-top:1px solid var(--line);font-size:var(--fs-2)}.hz-list b{color:var(--muted);font-weight:600;white-space:nowrap}
@media (max-width:759px){.hz{display:none}.hz-list{display:block}.hz-list li:nth-child(n+4){display:none}}
.goals{display:grid;gap:var(--sp-4)}@media (min-width:1000px){.goals{grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}}
.goal{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:var(--sp-6);display:grid;gap:var(--sp-3);box-shadow:var(--shadow)}.goal.proposed{border-style:dashed;background:var(--raised)}
.goal header{display:flex;justify-content:space-between;gap:var(--sp-3);align-items:baseline}.goal h3{margin:0;font-size:var(--fs-4)}
.chip-s{font-size:var(--fs-1);font-weight:600;color:var(--accent);background:var(--accent-soft);border-radius:999px;padding:2px 10px;white-space:nowrap}
.goal .why{margin:0;font:italic 400 var(--fs-3)/1.55 var(--font-serif);color:var(--ink);max-width:62ch}
.ms{list-style:none;margin:0;padding:0;display:grid;gap:2px}.ms li{display:flex;justify-content:space-between;gap:var(--sp-3);align-items:center;min-height:36px;font-size:var(--fs-2)}.ms li.done span{color:var(--muted);text-decoration:line-through}.ms label{display:flex;gap:var(--sp-2);align-items:center;cursor:pointer}.ms small{color:var(--muted);white-space:nowrap;font-variant-numeric:tabular-nums}.ms small.late{color:var(--warn)}
.add-line .date{flex:0 0 auto;width:auto}
.goal .lf-progress{height:6px;border-radius:999px;background:var(--line);overflow:hidden}.goal .lf-progress b{display:block;height:100%;background:var(--accent);border-radius:999px}
.hz text{font-size:12px}
"""
