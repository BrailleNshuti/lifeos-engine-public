"""Live refresh for the served cockpit: a plain script string kept out of cockpit_page.py (size budget).

Only runs on http(s), never in a file export. Every few seconds it asks `/api/version` (a short hash of the data home and the
engine files, no content). When it changes the page reloads, unless you are typing: then a banner says "Updated, tap to
refresh" so nothing you wrote is lost. If the server stops answering, the corner badge says so and keeps trying."""

LIVE_JS = r"""
(function liveRefresh(){
  if(typeof location === 'undefined' || !/^https?:$/.test(location.protocol)) return;
  let seen = null, bad = 0;
  const badge = document.createElement('button');
  badge.id = 'live-badge'; badge.type = 'button';
  badge.style.cssText = 'position:fixed;left:14px;bottom:14px;z-index:98;border:1px solid var(--line-strong);background:var(--paper);color:var(--text);border-radius:99px;padding:6px 12px;font:600 .72rem var(--font-mono);cursor:pointer;opacity:.9';
  badge.onclick = () => location.reload();
  document.body.appendChild(badge);
  const typing = () => { const a = document.activeElement; return !!a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && (a.value || '').length > 0; };
  async function tick(){
    try{
      const r = await fetch('/api/version', {cache:'no-store'}); const d = await r.json(); bad = 0;
      if(seen === null) seen = d.v;
      if(d.v !== seen){
        if(typing()){ badge.textContent = 'Updated · tap to refresh'; badge.style.background = 'var(--blue)'; badge.style.color = '#fff'; }
        else location.reload();
      } else { badge.textContent = 'Live · ' + new Date().toTimeString().slice(0, 5); badge.style.background = 'var(--paper)'; badge.style.color = 'var(--text)'; }
    }catch(e){ bad += 1; if(bad > 1) badge.textContent = 'Offline · retrying'; }
  }
  tick(); setInterval(tick, 4000);
})();
"""
