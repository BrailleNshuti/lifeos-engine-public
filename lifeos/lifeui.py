"""The Life tab of the cockpit: a plain script string kept out of cockpit_page.py (size budget).

Read-only. Today first (training, next slot, meal totals), the full week and the long lists folded away. Text always goes
through esc(); the script builds strings and never writes to the page itself. Data comes from life.py (`life/*.md`)."""

LIFE_JS = r"""
function lifeStyle(){
  if(typeof document === 'undefined' || document.getElementById('life-css')) return;
  const st = document.createElement('style'); st.id = 'life-css';
  st.textContent = `.lf{display:grid;gap:16px}.lf-hero{padding:clamp(20px,3vw,32px);border:1px solid var(--line);border-radius:var(--r-lg);background:linear-gradient(140deg,color-mix(in srgb,var(--moss) 14%,var(--paper)),var(--paper) 65%);display:grid;gap:14px}
.lf-hero h1{font:750 clamp(1.7rem,4vw,2.6rem)/1.1 var(--font-display);margin:0}.lf-sub{color:var(--muted);font-size:.95rem;display:flex;flex-wrap:wrap;gap:6px 18px}.lf-sub b{color:var(--text)}
.lf-week{display:flex;flex-wrap:wrap;gap:6px}.lf-week span{flex:1 0 auto;min-width:64px;text-align:center;border:1px solid var(--line);border-radius:999px;padding:6px 10px;font-size:.74rem;color:var(--mute)}.lf-week span.today{border-color:var(--moss);background:color-mix(in srgb,var(--moss) 14%,transparent);color:var(--text);font-weight:700}
.lf-grid{display:grid;gap:16px}@media (min-width:1000px){.lf-grid{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
.lf-chips{display:flex;flex-wrap:wrap;gap:8px}.lf-chip{border:1px solid var(--line);border-radius:999px;padding:4px 11px;font:600 .74rem var(--font-mono);color:var(--muted)}
.lf-meal{display:grid;grid-template-columns:78px minmax(0,1fr);gap:4px 12px;padding:10px 0;border-top:1px solid var(--hair)}.lf-meal:first-of-type{border-top:0}.lf-meal b{font-size:.74rem;color:var(--blue);text-transform:capitalize}.lf-meal small{grid-column:2;color:var(--faint);font:.7rem var(--font-mono)}
.slot.past{opacity:.45}.slot.next .t{color:var(--moss)}.slot.next{background:color-mix(in srgb,var(--moss) 8%,transparent);border-radius:8px;padding-left:8px}
.lf-fold{border-top:1px solid var(--hair);padding-top:8px}.lf-fold summary{cursor:pointer;color:var(--mute);font-size:.84rem;padding:4px 0}.lf-fold[open] summary{color:var(--text)}.lf-fold .lf-day{margin-top:10px}.lf-fold h4{margin:12px 0 2px;font-size:.78rem;color:var(--blue)}
.lf-list{display:grid;column-gap:28px}@media (min-width:1000px){.lf-list{grid-template-columns:1fr 1fr}}.lf-list .chk{padding:7px 0}.lf-progress{height:6px;border-radius:99px;background:var(--line);overflow:hidden}.lf-progress b{display:block;height:100%;background:var(--moss)}.lf-note{font-size:.84rem;color:var(--muted);padding:5px 0}`;
  document.head.appendChild(st);
}
function toggleGrocery(i){ const g = (DATA.life.groceries || [])[i] || {}, k = 'lifeos_groc_' + i + '_' + (g.item || ''); localStorage.setItem(k, localStorage.getItem(k) === '1' ? '0' : '1'); render(); }
function renderLife(now){
  lifeStyle(); now = now || new Date();
  const life = DATA.life || {}, order = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'], dn = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][now.getDay()];
  const iso = now.getFullYear() + '-' + String(now.getMonth() + 1).padStart(2, '0') + '-' + String(now.getDate()).padStart(2, '0');
  const hm = String(now.getHours()).padStart(2, '0') + ':' + String(now.getMinutes()).padStart(2, '0'), gym = life.gym || {};
  const title = s => String(s || '').replace(/\s*\(.*\)\s*/, '');
  const meals = (life.meals || []).map(m => {
    const n = String(m.name), mo = n.match(/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b\s*(.*)$/i), kc = n.match(/about ([\d,]+) kcal(?:, (\d+) g protein)?/i);
    const kind = /^(Breakfast|Snack)\b/i.test(n) ? 'daily' : (mo ? 'day' : 'note'), what = mo ? mo[2].replace(/\(.*$/, '').trim() : n.replace(/\(.*$/, '').trim();
    return {kind, day: mo ? mo[1][0].toUpperCase() + mo[1].slice(1).toLowerCase() : '', what: what || n, detail: m.detail, kcal: kc ? Number(kc[1].replace(',', '')) : 0, protein: kc && kc[2] ? Number(kc[2]) : 0};
  });
  const rank = x => /breakfast/i.test(x.what) ? 0 : /lunch/i.test(x.what) ? 1 : /snack/i.test(x.what) ? 2 : /dinner/i.test(x.what) ? 3 : 4;
  const todays = meals.filter(x => x.kind === 'daily' || (x.kind === 'day' && x.day === dn)).sort((a, b) => rank(a) - rank(b));
  const kcal = todays.reduce((s, x) => s + x.kcal, 0), prot = todays.reduce((s, x) => s + x.protein, 0);
  const mealRow = x => `<div class="lf-meal"><b>${esc(x.what)}</b><span>${esc(x.detail)}</span>${x.kcal ? `<small>${x.kcal} kcal${x.protein ? ' · ' + x.protein + ' g protein' : ''}</small>` : ''}</div>`;
  const classToday = (life.classes || []).filter(c => c.date === iso).map(c => c.what), nextClass = (life.classes || []).find(c => c.date > iso);
  const slots = life.schedule || [], nextIdx = slots.findIndex(x => x.time >= hm);
  const sched = slots.map((x, i) => `<div class="slot${i < (nextIdx < 0 ? slots.length : nextIdx) ? ' past' : (i === nextIdx ? ' next' : '')}"><span class="t">${esc(x.time)}</span><span>${esc(x.what)}</span></div>`).join('')
    || '<p class="empty">Add life/week.md: one line per time, e.g. “- 05:00 Wake, water, gym bag”.</p>';
  const nextLine = nextIdx >= 0 ? `<span>Next <b>${esc(slots[nextIdx].time)}</b> ${esc(slots[nextIdx].what)}</span>` : (slots.length ? '<span>Nothing else planned today. Rest counts.</span>' : '');
  const classLine = classToday.length ? `<span>Class today <b>${esc(classToday.join(' · '))}</b></span>` : (nextClass ? `<span>Next class <b>${esc(nextClass.date)}</b> ${esc(nextClass.what)}</span>` : '');
  const short = x => x.length > 18 ? x.slice(0, 17) + '…' : x;
  const strip = order.map(d => `<span class="${d === dn ? 'today' : ''}" title="${esc(title(gym[d]) || 'rest')}">${d} · ${esc(short(title(gym[d]) || 'rest'))}</span>`).join('');
  const noteRe = /^(budget|shopping days|main shop|check day|check your)/i, groc = (life.groceries || []).map((g, i) => Object.assign({i}, g));
  const items = groc.filter(g => !noteRe.test(g.item)), notes = groc.filter(g => noteRe.test(g.item));
  const isOn = g => { const v = localStorage.getItem('lifeos_groc_' + g.i + '_' + g.item); return v ? v === '1' : g.done; };
  const box = g => `<label class="chk ${isOn(g) ? 'done' : ''}"><input type="checkbox" ${isOn(g) ? 'checked' : ''} onchange="toggleGrocery(${g.i})"><span>${esc(g.item)}</span></label>`;
  const open = items.filter(g => !isOn(g)), done = items.filter(isOn), pct = items.length ? Math.round(100 * done.length / items.length) : 0;
  const groceries = items.length ? `<div class="lf-progress"><b style="width:${pct}%"></b></div><p class="lf-note">${done.length} of ${items.length} bought</p><div class="lf-list">${open.map(box).join('') || '<p class="empty">All bought.</p>'}</div>`
    + (done.length ? `<details class="lf-fold"><summary>Bought (${done.length})</summary>${done.map(box).join('')}</details>` : '')
    + (notes.length ? `<details class="lf-fold"><summary>Shopping plan</summary>${notes.map(g => `<p class="lf-note">${esc(g.item)}</p>`).join('')}</details>` : '')
    : '<p class="empty">Add life/groceries.md: “- [ ] Eggs”.</p>';
  const week = order.map(d => { const r = meals.filter(x => x.kind === 'day' && x.day === d); return r.length ? `<h4>${d}</h4>${r.map(mealRow).join('')}` : ''; }).join('');
  const every = meals.filter(x => x.kind === 'daily').map(mealRow).join(''), rules = meals.filter(x => x.kind === 'note');
  const fold = (week || every) ? `<details class="lf-fold"><summary>Whole week of meals</summary>${every ? '<h4>Every day</h4>' + every : ''}${week}</details>` : '';
  const ruleFold = rules.length ? `<details class="lf-fold"><summary>Rules and notes (${rules.length})</summary>${rules.map(x => `<p class="lf-note"><b>${esc(x.what)}</b> ${esc(x.detail)}</p>`).join('')}</details>` : '';
  const mealCard = meals.length ? `<section class="card"><span class="eyebrow">Today’s meals</span>${kcal ? `<div class="lf-chips"><span class="lf-chip">${kcal} kcal</span>${prot ? `<span class="lf-chip">${prot} g protein</span>` : ''}</div>` : ''}${todays.map(mealRow).join('') || '<p class="empty">No meals planned for today.</p>'}${fold}${ruleFold}</section>`
    : '<section class="card"><span class="eyebrow">Meals</span><p class="empty">Add life/meals.md: “- Sunday prep: rice, chicken, lentils”.</p></section>';
  return `<div class="lf"><section class="lf-hero"><span class="eyebrow">${esc(dn)} · ${esc(iso)}</span><h1>${esc(title(gym[dn]) || 'Rest day')}</h1>${(gym[dn] || '').match(/\(.*\)/) ? `<span class="mono">${esc((gym[dn].match(/\((.*)\)/) || [])[1])}</span>` : ''}<div class="lf-sub">${nextLine}${classLine}</div><div class="lf-week">${strip}</div></section>
    <div class="lf-grid"><section class="card"><span class="eyebrow">Your day</span>${sched}</section>${mealCard}</div>
    <section class="card"><span class="eyebrow">Groceries</span>${groceries}</section></div>`;
}
"""
