"""The Radar tab of the cockpit: a plain script string kept out of cockpit_page.py (size budget).

Read-only. It shows the four radars from `logs/radar.csv` (see radar.py): newest first, stale items marked, each with its
source link. A link is only made clickable when it starts with http:// or https://."""

NAV_BUTTON = '<button class="nav" data-tab="radar"><span>Radars · masters, jobs, projects, ideas</span><span class="mono"></span></button>'

RADAR_JS = r"""
function renderRadar(){
  const groups = DATA.radar || {}, link = u => /^https?:\/\//.test(u || '') ? `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">source</a>` : '';
  const sect = ([kind, g]) => {
    const stale = new Set((g.stale || []).map(r => r.item)), rows = (g.items || []).slice().sort((a, b) => b.date.localeCompare(a.date));
    const list = rows.length ? rows.map(r => `<div class="card soft"><span class="pill ${stale.has(r.item) ? 'clay' : 'mint'}">${stale.has(r.item) ? 'stale' : 'fresh'} · ${esc(r.date)}</span>
      <p><b>${esc(r.item)}</b></p><p>${esc(r.detail)}</p><p class="mono">${link(r.link)}</p></div>`).join('')
      : `<p class="empty">Nothing yet. Add one: lifeos radar add ${esc(kind)} ITEM DETAIL LINK</p>`;
    return `<section class="card"><span class="eyebrow">${esc(kind)} · ${g.count || 0} item(s) · ${(g.stale || []).length} stale</span>${list}</section>`;
  };
  return `<section class="hero"><span class="eyebrow">Radars</span><h1>Every row has a date and a link.</h1><p>Check the stale ones on Sunday.</p></section>${Object.entries(groups).map(sect).join('')}`;
}
"""
