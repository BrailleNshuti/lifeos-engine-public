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
function livePresentation(mode, checked, snapshot, asOf){
  const [label,action,message]={
    snapshot:['Read-only','','Saved snapshot. Open the live Cockpit to refresh or save.'],
    checking:['Connecting','','Checking the Cockpit server.'],
    live:['Live','','Cockpit server reachable.'],
    paused:['Updates paused','','Updates will apply automatically after you finish your current work.'],
    updating:['Updating','','Applying the latest Cockpit data.'],
    code_paused:['Reload paused','','New Cockpit version. Reload after you finish your current work.'],
    update_failed:['Retry update','retry','The latest data could not be loaded. Your previous data is kept. The Cockpit will retry.'],
    offline:['Retry connection','retry','The Cockpit server is not responding. Your current screen is unchanged.'],
    data:['Update queued','data','New data will apply automatically. Activate to update now.'],
    code:['Reload Cockpit','code','A new Cockpit version is available. Reload when ready.'],
    restart:['Restart needed','','The engine changed on disk. Restart the Cockpit server to load it.'],
  }[mode];
  const stamp=mode!=='snapshot' && checked ? ' Last reachable: '+checked+' (device clock).' : '';
  const utc=snapshot?.generated_at;
  const valid=t=>typeof t==='string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(t) &&
    Number.isFinite(Date.parse(t)) && new Date(t).toISOString()===t;
  const date=typeof asOf==='string' && valid(asOf+'T00:00:00.000Z') ? asOf : '';
  const zone=typeof snapshot?.as_of_zone==='string' && /^[a-zA-Z0-9_+\-/ ]{1,80}$/.test(snapshot.as_of_zone) ? snapshot.as_of_zone : '';
  const applied=valid(utc) ? utc.slice(0,16).replace('T',' ')+' UTC' : 'unknown';
  const revision=typeof snapshot?.source_revision==='string' && /^[a-f0-9]{12}$/.test(snapshot.source_revision) ? snapshot.source_revision : '';
  const detail=message+stamp+' Data generated: '+applied+'. As of '+(date||'unknown')+(date&&zone?' ('+zone+')':'')+'. '+
    (revision?'Observed data version at read start: '+revision+'. ':'Source revision unknown. ')+'Source age unknown.';
  const baseLabel=snapshot && mode==='live' ? 'Online' : label;
  const datedLabel=snapshot && date ? baseLabel+' · '+date : baseLabel;
  return {label:datedLabel,action:action || (snapshot?'detail':''),message,detail};
}
function liveWorkBlocks(s,pending,editing){
  const practice=typeof activePracticeTargets==='function' && activePracticeTargets(s).length;
  const d=s.drill;
  return !!(editing || pending || s.timerRunning || s.weeklyFocus || s.studioSaving || s.sessionMission || practice ||
    s.recallBusy || s.revealedAnswer || s.committedResponse || d?.busy || d?.made&&!d.result || d?.choice&&!d.cresult ||
    s.mock?.busy || s.mock?.sheet&&!s.mock.result || s.examSession?.index<s.examSession?.questions?.length);
}
(function liveRefresh(){
  if(typeof location === 'undefined') return;
  const payload=()=>typeof DATA==='undefined' ? {} : DATA;
  const served=/^https?:$/.test(location.protocol) && payload().snapshot?.kind!=='saved' &&
    (typeof WRITE_NONCE==='undefined'||!!WRITE_NONCE);
  const initial=payload().live_version;
  let seenCode=initial?.code ?? null, seenData=initial?.data ?? null;
  let latest=null, checked='', mode='', last=0, checking=false, refreshing=false, acknowledgements=0, observations=0;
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
    const data=payload(), ui=livePresentation(next,checked,data.snapshot,data.as_of_date);
    badge.textContent=ui.label;
    if(next!==mode) notice.textContent=ui.message;
    badge.title=ui.detail; badge.setAttribute('aria-label',ui.label+'. '+ui.detail);
    badge.setAttribute('aria-disabled',String(!ui.action));
    badge.tabIndex=ui.action ? 0 : -1;
    badge.className=['data','code','offline','update_failed'].includes(next) ? 'hot' : '';
    badge.style.cursor=ui.action ? 'pointer' : 'default';
    mode=next;
  }
  if(!served){ note('snapshot'); if(payload().snapshot) badge.onclick=()=>toast(badge.title); return; }
  ['keydown','pointerdown','scroll','touchstart'].forEach(e=>addEventListener(e,()=>{last=Date.now();},{passive:true,capture:true}));
  const editable='textarea,select,input:not([type=checkbox]):not([type=radio]):not([type=button]):not([type=hidden]):not([readonly])';
  const fields=()=>Array.from(document.querySelectorAll(editable)).filter(el=>!el.readOnly&&!el.disabled);
  function selectChanged(el){
    const options=Array.from(el.options||[]), defaults=options.filter(o=>o.defaultSelected);
    const fallback=el.size>1?null:options.find(o=>!o.disabled);
    const expected=el.multiple?defaults:[defaults.at(-1)||fallback].filter(Boolean);
    return options.some(o=>!!o.selected!==expected.includes(o));
  }
  const editing=()=>!!document.querySelector?.('dialog[open]') || !!document.getElementById('find') || fields().some(el=>
    el===document.activeElement || (el.tagName==='SELECT'?selectChanged(el):(el.value||'')!==(el.defaultValue||'')));
  const workOpen=()=>liveWorkBlocks(state,studioPending,editing());
  function workContext(){
    const d=state.drill||{}, m=state.mock||{}, e=state.examSession||{};
    const refs=[state.weeklyFocus,state.sessionMission,state.sessionReceipt,state.examSession,d.made,d.choice,m.sheet,state.revealedAnswer];
    const fieldState=fields().map(el=>[el.id,el.tagName,el.value,el.selectedIndex,el===document.activeElement,
      el.multiple?Array.from(el.options||[]).map(o=>!!o.selected):null]);
    const values=JSON.stringify([state.tab,state.practiceMode,state.recallId,state.recalledQuestion?.id,state.committedResponse,
      state.studioTask,state.sessionTopic,state.timerRunning,state.recallBusy,state.studioSaving,state.receiptSaving,e.index,e.busy,
      d.generation,d.busy,d.format,d.picks,m.busy,m.picks,m.sure,fieldState,Object.entries(state.drafts||{}).sort()]);
    return {refs,values};  // transient comparison only; never logged or stored
  }
  function sameWorkContext(previous){
    const now=workContext();
    return now.values===previous.values && now.refs.every((ref,index)=>ref===previous.refs[index]);
  }
  function preservesRecall(next){
    const selected=state.recalledQuestion?.id||state.recallId, id=selected||payload().study_engine?.due?.[0]?.id;
    if(!id || state.revealedAnswer || !state.drafts?.['recall-draft-'+id]) return true;
    const due=next?.study_engine?.due||[];
    return selected ? due.some(q=>q.id===id) : due[0]?.id===id;
  }
  const display=()=>{
    if(!latest) return;
    if(latest.stale){ note('restart'); return; }
    const change=latest.code!==seenCode ? 'code' : latest.data!==seenData ? 'data' : '';
    note(change && workOpen() ? (change==='code'?'code_paused':'paused') : change || 'live');
  };
  async function applyData(manual=false){
    const safe=()=>!document.hidden && !workOpen() && (manual || Date.now()-last>=1200);
    if(refreshing || !safe()){ display(); return; }
    const target=latest.data;
    let ok=false, deferred=false;
    refreshing=true;
    note('updating');
    try{
      ok=await refreshState({quiet:true,preservePanels:true,canApply:()=>{deferred=!safe();return !deferred;}});
    }finally{ refreshing=false; if(ok || deferred || seenData===target) display(); else note('update_failed'); }
  }
  badge.onclick=async()=>{
    if(refreshing || checking) return;
    if(mode==='offline' || mode==='update_failed'){ await tick(true); return; }
    if(mode==='data'){ await applyData(true); return; }
    if(mode==='code' && !workOpen()){ location.reload(); return; }
    if(payload().snapshot && mode!=='code') toast(badge.title);
  };
  async function tick(force=false){
    if((document.hidden && !force) || checking || refreshing) return;
    checking=true;
    const before=acknowledgements;
    try{
      const response=await fetch('/api/version',{cache:'no-store'});
      if(!response.ok) throw new Error('version unavailable');
      const d=await response.json();
      if(typeof d.data!=='string' || typeof d.code!=='string') throw new Error('invalid version');
      checked=new Date().toISOString().slice(0,16).replace('T',' ')+' UTC';
      if(before!==acknowledgements){ display(); return; }
      latest=d; observations++;
      if(seenCode===null){ seenCode=d.code; seenData=d.data; }
      if(!d.stale && d.code===seenCode && d.data!==seenData){ await applyData(); return; }
      display();
    }catch(e){ if(before===acknowledgements) note('offline'); }
    finally{ checking=false; }
  }
  window.liveRequestStart=()=>({observations,busy:workOpen(),context:workContext()});
  window.liveCanApply=(version,ticket,next)=>{
    if(!ticket || !version) return false;
    if(!sameWorkContext(ticket.context) || !preservesRecall(next) || (!ticket.busy && workOpen())) return false;
    if(latest && (latest.stale || latest.code!==version.code)) return false;
    return observations===ticket.observations || latest?.data===version.data;
  };
  window.liveAck=version=>{
    if(version?.data && version.code===seenCode && !version.stale){
      seenData=version.data; latest=version; acknowledgements++;
      checked=new Date().toISOString().slice(0,16).replace('T',' ')+' UTC';
      if(!refreshing) display();
    }
  };
  note('checking'); tick(); setInterval(tick, 10000);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden) tick();});
  document.addEventListener('focusout',()=>{if(['paused','code_paused'].includes(mode)) setTimeout(()=>tick(),1200);});
})();
"""
