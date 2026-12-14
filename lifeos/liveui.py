"""Live refresh for the served cockpit: a plain script string kept out of cockpit_page.py (size budget).

HTTP(S) Cockpits poll /api/version and apply new data when the working view is idle.
Static exports get a read-only label.
"""

LIVE_JS = r"""
['submitPulse', 'submitNewTask', 'newDrill'].forEach(name => {
  const fn = window[name]; if(typeof fn !== 'function') return;
  let busy = false;
  window[name] = async function(...args){ if(busy) return; busy = true; try{ return await fn.apply(this, args); } finally { busy = false; } };
});
function livePresentation(mode, checked){
  const [label,action,message]={
    snapshot:['Read-only','','Saved snapshot. Open the live Cockpit to refresh or save.'],
    checking:['Connecting','','Checking the Cockpit server.'],
    live:['Live','','Cockpit server reachable.'],
    paused:['Updates paused','','Updates will apply automatically after you finish your current work.'],
    updating:['Updating','','Applying the latest Cockpit data.'],
    update_failed:['Retry update','retry','The server is reachable, but the latest data could not be loaded. The Cockpit will retry.'],
    offline:['Retry connection','retry','The Cockpit server is not responding. Your current screen is unchanged.'],
    data:['Update queued','data','New data will apply automatically. Activate to update now.'],
    code:['Reload Cockpit','code','A new Cockpit version is available. Reload when ready.'],
    restart:['Restart needed','','The engine changed on disk. Restart the Cockpit server to load it.'],
  }[mode];
  const stamp=mode!=='snapshot' && checked ? ' Last server check: '+checked+'.' : '';
  return {label,action,message,detail:message+stamp};
}
function liveWorkBlocks(s,pending,editing){
  return !!(editing || pending || s.timerRunning || s.weeklyFocus || s.studioSaving || s.recallBusy ||
    (s.mock && s.mock.sheet && !s.mock.result) || (s.examSession && s.examSession.index<s.examSession.questions.length));
}
(function liveRefresh(){
  if(typeof location === 'undefined') return;
  const served=/^https?:$/.test(location.protocol);
  const initial=typeof DATA==='undefined' ? null : DATA.live_version;
  let seenCode=initial?.code ?? null, seenData=initial?.data ?? null;
  let latest=null, checked='', mode='', bad=0, last=0, checking=false, refreshing=false;
  const openedAt=Date.now();
  const badge=document.createElement('button');
  badge.id='live-badge'; badge.type='button';
  badge.style.cssText='position:fixed;left:14px;bottom:14px;z-index:98;border:1px solid var(--line-strong);background:var(--paper);color:var(--text);border-radius:99px;padding:6px 12px;font:600 .72rem var(--font-mono);white-space:nowrap;max-width:41vw;text-overflow:ellipsis;overflow:hidden';
  const notice=document.createElement('span');
  notice.className='sr-only'; notice.setAttribute('role','status');
  notice.style.cssText='position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap';
  const narrow=document.createElement('style');
  narrow.textContent='@media(max-width:375px){#live-badge{top:auto!important;bottom:calc(68px + env(safe-area-inset-bottom,0px))!important;max-width:52vw}}';
  document.body.append(badge,notice,narrow);
  function note(next){
    const ui=livePresentation(next,checked);
    if(next!==mode){ badge.textContent=ui.label; notice.textContent=ui.message; }
    badge.title=ui.detail; badge.setAttribute('aria-label',ui.label+'. '+ui.detail);
    badge.setAttribute('aria-disabled',String(!ui.action));
    badge.tabIndex=ui.action ? 0 : -1;
    badge.className=['data','code','offline','update_failed'].includes(next) ? 'hot' : '';
    badge.style.cursor=ui.action ? 'pointer' : 'default';
    mode=next;
  }
  if(!served){ note('snapshot'); return; }
  ['keydown','pointerdown','scroll','touchstart'].forEach(e=>addEventListener(e,()=>{last=Date.now();},{passive:true,capture:true}));
  const editable='textarea,input:not([type=checkbox]):not([type=radio]):not([type=button]):not([type=hidden]):not([readonly])';
  const editing=()=>!!document.querySelector?.('dialog[open]') || !!document.getElementById('find') || Array.from(document.querySelectorAll(editable)).some(el=>
    !el.readOnly && (el===document.activeElement || (el.value || '')!==(el.defaultValue || '')));
  const workOpen=()=>liveWorkBlocks(state,studioPending,editing());
  const display=()=>{
    if(!latest) return;
    if(latest.stale){ note('restart'); return; }
    const change=latest.code!==seenCode ? 'code' : latest.data!==seenData ? 'data' : '';
    note(change && workOpen() ? 'paused' : change || 'live');
  };
  async function applyData(manual=false){
    const safe=()=>!document.hidden && !workOpen() && (manual || Date.now()-last>=1200);
    if(refreshing || !safe()){ display(); return; }
    const target=latest.data, before=seenData;
    let ok=false, deferred=false;
    refreshing=true;
    note('updating');
    try{
      ok=await refreshState({quiet:true,preservePanels:true,canApply:()=>{deferred=!safe();return !deferred;}});
      if(ok && seenData===before) seenData=target;
    }finally{ refreshing=false; if(ok || deferred || seenData===target) display(); else note('update_failed'); }
  }
  badge.onclick=async()=>{
    if(refreshing || checking) return;
    if(mode==='offline' || mode==='update_failed'){ await tick(true); return; }
    if(mode==='data') await applyData(true);
    if(mode==='code' && !workOpen()) location.reload();
  };
  async function tick(force=false){
    if((document.hidden && !force) || checking || refreshing) return;
    checking=true;
    try{
      const response=await fetch('/api/version',{cache:'no-store'});
      if(!response.ok) throw new Error('version unavailable');
      const d=await response.json();
      if(typeof d.data!=='string' || typeof d.code!=='string') throw new Error('invalid version');
      latest=d; checked=new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'}); bad=0;
      if(seenCode===null){ seenCode=d.code; seenData=d.data; }
      if(!d.stale && d.code!==seenCode && Date.now()-Math.max(openedAt,last)>45000 && !workOpen()){ location.reload(); return; }
      if(!d.stale && d.code===seenCode && d.data!==seenData){ await applyData(); return; }
      display();
    }catch(e){ bad+=1; if(bad>1 || force) note('offline'); }
    finally{ checking=false; }
  }
  window.liveAck=version=>{ if(version?.data && version.code===seenCode) seenData=version.data; };
  note('checking'); tick(); setInterval(tick, 10000);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden) tick();});
  document.addEventListener('focusout',()=>{if(mode==='paused') setTimeout(()=>tick(),1200);});
})();
"""
