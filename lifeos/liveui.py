"""Live refresh for the served cockpit: a plain script string kept out of cockpit_page.py (size budget).

Only runs on http(s), never in a file export. Every few seconds it asks `/api/version` for two short stamps (no content).
It never throws away what you are writing:
- new data: only a badge, "Data changed · tap to refresh". The page is never reloaded for data.
- new engine code: the page reloads only after 45 seconds with no key, tap or scroll and nothing typed; otherwise the
  badge says "Updated · tap to refresh".
If the server stops answering, the badge says so and keeps trying."""

LIVE_JS = r"""
['submitPulse', 'submitNewTask', 'newDrill'].forEach(name => {
  const fn = window[name]; if(typeof fn !== 'function') return;
  let busy = false;
  window[name] = async function(...args){ if(busy) return; busy = true; try{ return await fn.apply(this, args); } finally { busy = false; } };
});
(function liveRefresh(){
  if(typeof location === 'undefined' || !/^https?:$/.test(location.protocol)) return;
  let seenCode = null, seenData = null, bad = 0, last = Date.now();
  ['keydown', 'pointerdown', 'scroll', 'touchstart'].forEach(e => addEventListener(e, () => { last = Date.now(); }, {passive: true, capture: true}));
  const idleMs = () => Date.now() - last;
  const badge = document.createElement('button');
  badge.id = 'live-badge'; badge.type = 'button';
  badge.style.cssText = 'position:fixed;left:14px;bottom:14px;z-index:98;border:1px solid var(--line-strong);background:var(--paper);color:var(--text);border-radius:99px;padding:6px 12px;font:600 .72rem var(--font-mono);cursor:pointer;opacity:.9';
  let kind = '';
  badge.onclick = async () => {
    if(kind === 'data'){
      try{
        const d = await (await fetch('/api/version', {cache:'no-store'})).json();
        if(await refreshState()){ seenData = d.data; kind = ''; note('Live · ' + new Date().toTimeString().slice(0, 5), false); }
      }catch(e){}
    } else if(kind === 'code') location.reload();
  };
  document.body.appendChild(badge);
  const typed = () => Array.from(document.querySelectorAll('textarea,input:not([type=checkbox]):not([type=radio]):not([type=button])')).some(a => (a.value || '').length > 0);
  const mockOpen = () => typeof state !== 'undefined' && state.mock && state.mock.sheet && !state.mock.result;
  const workOpen = () => state.timerRunning || state.weeklyFocus || state.studioSaving || studioPending>0 || mockOpen();
  const note = (text, hot, k) => { badge.textContent = text; badge.className = hot ? 'hot' : ''; kind = hot ? (k || '') : ''; };
  async function tick(){
    if(document.hidden) return;
    try{
      const r = await fetch('/api/version', {cache:'no-store'}); const d = await r.json(); bad = 0;
      if(seenCode === null){ seenCode = d.code; seenData = d.data; }
      if(d.stale){ note('Engine changed on disk · restart the Cockpit', true, 'code'); return; }
      if(d.code !== seenCode){
        if(idleMs() > 45000 && !typed() && !workOpen()) location.reload(); else note('Updated · tap to refresh', true, 'code');
      } else if(d.data !== seenData){ note('Data changed · tap to refresh', true, 'data'); }
      else note('Live · ' + new Date().toTimeString().slice(0, 5), false);
    }catch(e){ bad += 1; if(bad > 1) note('Offline · retrying', false); }
  }
  window.liveAck = async () => { try{ const d = await (await fetch('/api/version', {cache:'no-store'})).json(); seenData = d.data; if(!d.stale && d.code === seenCode) note('Live · ' + new Date().toTimeString().slice(0, 5), false); }catch(e){} };
  tick(); setInterval(tick, 10000); document.addEventListener('visibilitychange', () => { if(!document.hidden) tick(); });
})();
"""
