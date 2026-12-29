"""Weekend adventure interface; no private data in exported HTML."""

ADVENTURES_JS = r"""
/* LifeOS Adventure Calendar candidate: synthetic-only, no persistence/network.
   Inputs are owner-authorized and already curated, not generated from this module. */
function createAdventureCalendar(input, initial = {}, clock = () => new Date()) {
  const TARGET = 5000, HARD = 6000;
  const copy = x => JSON.parse(JSON.stringify(x));
  const assert = (ok, message) => { if (!ok) throw new Error(message); };
  const integer = x => Number.isSafeInteger(x) && x >= 0;
  const utcDateKey=d=>String(d.getUTCFullYear()).padStart(4,'0')+'-'+String(d.getUTCMonth()+1).padStart(2,'0')+'-'+String(d.getUTCDate()).padStart(2,'0');
  const dateOK = x => typeof x === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(x) &&
    !Number.isNaN(Date.parse(x+'T00:00:00Z')) && utcDateKey(new Date(x+'T00:00:00Z')) === x;
  const day = x => new Date(x+'T00:00:00Z').getUTCDay();
  const shift = (x,k) => utcDateKey(new Date(Date.parse(x+'T00:00:00Z')+k*86400000));
  const esc = x => String(x ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const money = n => new Intl.NumberFormat('en-DE',{style:'currency',currency:'EUR'}).format(n/100);
  const fmtDate = s => new Intl.DateTimeFormat('en-GB',{weekday:'short',day:'numeric',month:'short',timeZone:'UTC'}).format(new Date(s+'T00:00:00Z'));
  const categories = {watch_sport:'Watch sport',play_sport:'Play sport',swimming:'Swimming',games:'Games',food:'Food & restaurants',culture:'Culture',
    outdoors:'Outdoors',other:'Explore'};
  const costs = ['admission','fees','transit','extras'];
  const total = o => costs.every(key=>integer(o.cost[key])) ? costs.reduce((a,k)=>a+o.cost[k],0) : null;
  // Organizer links are permitted only as exact, preverified caller-supplied values.
  // This is a private-calendar display contract, not publicfeed/save-card permission.
  const safeHttps = u => typeof u==='string' && u.length<=700 &&
    /^https:\/\/[a-z0-9.-]+(?:[/?#][^\u0000-\u0020\u007f<>"\\]*)?$/.test(u);
  const approvedUrls = new Set(input.approvedSourceUrls ?? []);
  assert([...approvedUrls].every(safeHttps),'Invalid approved source URL');
  const canonical = u => safeHttps(u)&&approvedUrls.has(u);
  const weeks = copy(input.weeks ?? []).sort((a,b)=>a.key.localeCompare(b.key));
  assert(weeks.length <= 60 && new Set(weeks.map(w=>w.key)).size===weeks.length,'Invalid weeks');
  for(const w of weeks){
    assert(dateOK(w.key)&&day(w.key)===6&&Array.isArray(w.options)&&w.options.length<=12,'Invalid weekend');
    assert(new Set(w.options.map(o=>o.id)).size===w.options.length,'Duplicate option');
    for(const o of w.options){
      assert(typeof o.id==='string'&&/^[a-zA-Z0-9_-]{1,48}$/.test(o.id)&&Object.hasOwn(categories,o.category),'Invalid option');
      assert(typeof o.title==='string'&&typeof o.venue==='string'&&dateOK(o.date)&&[shift(w.key,-1),w.key,shift(w.key,1)].includes(o.date),
        'Invalid option date');
      assert(['manual','listed','unknown','cancelled','sold_out'].includes(o.status),'Invalid status');
      assert(o.sourceUrl===null?o.status==='manual':canonical(o.sourceUrl)&&o.status!=='manual','Invalid source');
      assert(o.checkedAt===null || (typeof o.checkedAt==='string'&&Number.isFinite(Date.parse(o.checkedAt))&&
        /(?:Z|[+-]\d\d:\d\d)$/.test(o.checkedAt)),'Invalid check time');
      assert(o.cost&&costs.every(k=>o.cost[k]===null||integer(o.cost[k])),'Invalid cost');
      assert(total(o)===null||Number.isSafeInteger(total(o)),'Invalid total');
    }
  }
  const trip = input.trip ? copy(input.trip) : null;
  if(trip)assert(dateOK(trip.start)&&dateOK(trip.end)&&trip.start<=trip.end&&(trip.budgetCents===null||integer(trip.budgetCents)),'Invalid trip');
  // Records are separate from current selected intent; cancellation cannot erase sunk costs.
  let state={records:[],declines:[],estimates:[],...copy(initial)};
  // Preserve old selected occurrences/expenses even if the current public list removes them.
  assert(Array.isArray(state.records)&&Array.isArray(state.declines)&&Array.isArray(state.estimates),'Invalid state');
  for(const r of state.records){
    assert(dateOK(r.week)&&day(r.week)===6&&dateOK(r.date)&&[shift(r.week,-1),r.week,shift(r.week,1)].includes(r.date)&&
      ['tentative','confirmed','done','cancelled'].includes(r.status)&&
      (r.estimateCents===null||integer(r.estimateCents))&&(r.actualCents===null||integer(r.actualCents)),'Invalid record');
    if(!weeks.some(w=>w.key===r.week))weeks.push({key:r.week,options:[]});
  }
  assert(new Set(state.records.map(r=>r.week+'|'+r.id)).size===state.records.length,'Duplicate record');
  assert(new Set(state.records.filter(r=>['tentative','confirmed','done'].includes(r.status)).map(r=>r.week)).size===
    state.records.filter(r=>['tentative','confirmed','done'].includes(r.status)).length,'Multiple active plans');
  for(const e of state.estimates)assert(dateOK(e.week)&&typeof e.id==='string'&&e.cost&&
    costs.every(k=>e.cost[k]===null||integer(e.cost[k])),'Invalid estimate');
  for(const d of state.declines)assert(dateOK(d.week)&&typeof d.id==='string'&&typeof d.restoreTentative==='boolean','Invalid decline');
  weeks.sort((a,b)=>a.key.localeCompare(b.key));
  const week = key => { const w=weeks.find(w=>w.key===key);assert(w,'Unknown weekend');return w; };
  const record=(key,id)=>state.records.find(r=>r.week===key&&r.id===id);
  const currentOption=(key,id)=>week(key).options.find(o=>o.id===id);
  const option=(key,id)=>{
    const current=currentOption(key,id),r=record(key,id);
    if(current){
      if(r?.snapshot&&r.status!=='tentative'&&!sameMaterial(material(r.snapshot),material(current)))
        return {...r.snapshot,changed:true};
      return current;
    }
    assert(r,'Unknown option');
    return {...(r.snapshot||{id,category:'other',title:'Previously chosen adventure',venue:'Source removed',
      date:r.date,time:'',status:'unknown',sourceUrl:null,checkedAt:null,caveat:'',
      cost:{admission:null,fees:null,transit:null,extras:null}}),removed:true};
  };
  const material=o=>Object.fromEntries(['date','title','venue','time','sourceUrl','status','cost'].map(k=>[k,copy(o[k])]));
  const sameMaterial=(a,b)=>a&&b&&['date','title','venue','time','sourceUrl','status'].every(k=>a[k]===b[k])&&costs.every(k=>a.cost[k]===b.cost[k]);
  const ownCosts=(key,o)=>{
    const prior=state.estimates.find(e=>e.week===key&&e.id===o.id);
    if(!prior)return o.cost;
    if(sameMaterial(prior.material,material(o)))return prior.cost;
    return {admission:o.cost.admission,fees:null,transit:null,extras:null};
  };
  const ownTotal=(key,o)=>total({cost:ownCosts(key,o)});
  function saveEstimate(key,id,cost){
    const o=currentOption(key,id),r=record(key,id);
    assert(o&&(!r||r.status==='tentative'),'Only current tentative options can be estimated');
    assert(cost&&costs.every(k=>cost[k]===null||integer(cost[k])),'Enter nonnegative integer EUR cents or leave unknown');
    assert(total({cost})===null||Number.isSafeInteger(total({cost})),'Invalid total');
    const cleaned=Object.fromEntries(costs.map(k=>[k,cost[k]]));
    state.estimates=state.estimates.filter(e=>e.week!==key||e.id!==id);
    state.estimates.push({week:key,id,cost:cleaned,material:material(o)});
    if(r)r.estimateCents=ownTotal(key,o);
  }
  // Accepting a new estimate does not change public source facts.
  function parseEuros(value){
    const v=String(value??'').trim();
    if(!v)return null;
    assert(/^\d{1,9}(?:[.,]\d{1,2})?$/.test(v),'Enter EUR with at most two decimal places');
    const [main,cents='']=v.replace(',','.').split('.');
    return Number(main)*100+Number(cents.padEnd(2,'0'));
  }
  function euroText(cents){return cents===null?'':(cents/100).toFixed(2);}
  const active=key=>state.records.find(r=>r.week===key&&['tentative','confirmed','done'].includes(r.status));
  const declined=key=>state.declines.filter(r=>r.week===key).map(r=>r.id);
  const age=o=>o.checkedAt===null?null:clock().valueOf()-Date.parse(o.checkedAt);
  const sourceReady=o=>o.status==='manual'||(o.status==='listed'&&age(o)!==null&&age(o)>=0&&age(o)<=86400000);
  const eligible=o=>!['cancelled','sold_out'].includes(o.status);
  const spend=r=>r.status==='cancelled'?(r.actualCents??r.estimateCents??0):
    r.status==='done'?(r.actualCents??r.estimateCents):r.status==='confirmed'?r.estimateCents:0;
  const monthTotals=month=>{
    const records=state.records.filter(r=>r.date.slice(0,7)===month);
    const used=records.reduce((a,r)=>a+spend(r),0);
    const pendingUnknown=records.filter(r=>r.status==='tentative'&&ownTotal(r.week,option(r.week,r.id))===null).length;
    return {used,target:TARGET,hard:HARD,remaining:Math.max(0,HARD-used),pendingUnknown,pendingCancellation:records.filter(r=>r.status==='cancelled'&&
      r.actualCents===null).length,overLimit:used>HARD};
  };
  const candidates=key=>{
    const w=week(key), blocked=new Set(declined(key)), chosen=active(key);
    const pool=w.options.filter(o=>{
      const old=record(key,o.id);
      return eligible(o)&&o.date>=localDate()&&!blocked.has(o.id)&&o.id!==chosen?.id&&
        (!old||old.status==='cancelled'&&old.actualCents===null&&old.estimateCents===0);
    });
    const prev=state.declines.filter(r=>r.week===key).at(-1);
    if(prev){const cat=currentOption(key,prev.id)?.category;pool.sort((a,b)=>Number(a.category===cat)-Number(b.category===cat));}
    return pool;
  };
  function accept(key,id){
    const o=currentOption(key,id), a=active(key);assert(o&&eligible(o),'Listing is removed, cancelled or sold out');assert(o.date>=localDate(),
      'This occurrence already passed');
    assert(!declined(key).includes(id),'Restore this option before accepting it');
    if(a){assert(a.id===id,'Decline the existing tentative choice or cancel the confirmed plan first');return;}
    const old=record(key,id);assert(!old||old.status==='cancelled'&&old.actualCents===null&&old.estimateCents===0,
      'Previous spending kept; choose another option');
    if(old)state.records=state.records.filter(r=>r!==old);
    state.records.push({week:key,id,date:o.date,status:'tentative',estimateCents:ownTotal(key,o),actualCents:null,snapshot:copy(o)});
  }
  function decline(key,id){
    option(key,id);
    if(declined(key).includes(id))return;
    const a=active(key);
    assert(!a||a.id!==id||a.status==='tentative','Cancel an existing confirmed plan explicitly');
    if(a?.id===id)state.records=state.records.filter(r=>r!==a);
    state.declines.push({week:key,id,restoreTentative:a?.id===id});
  }
  function undo(key){
    const last=state.declines.findLast(r=>r.week===key);if(!last)return;
    const a=active(key);assert(!a,'Decline or cancel the current choice before undo');
    state.declines=state.declines.filter(r=>r!==last);
    if(last.restoreTentative&&currentOption(key,last.id))accept(key,last.id);
  }
  function confirm(key,id){
    const r=record(key,id),o=currentOption(key,id);
    assert(r?.status==='tentative','Choose this tentative plan first');
    assert(o,'Listing removed; select another plan');assert(o.date>=localDate(),'This occurrence already passed');
    assert(r.date===o.date&&(!r.snapshot||sameMaterial(material(r.snapshot),material(o))),
      'Source details changed; decline and explicitly select the corrected option');
    assert(sourceReady(o),'Recheck source and availability before confirming your intent');
    const estimate=ownTotal(key,o);assert(estimate!==null,'Check all travel, price and fee amounts first');
    assert(monthTotals(o.date.slice(0,7)).used+estimate<=HARD,'Monthly hard limit exceeded');
    r.estimateCents=estimate;r.status='confirmed';
  }
  function complete(key,id,actual=null){
    const r=record(key,id);assert(r?.status==='confirmed','Confirm the plan first');
    assert(actual===null||integer(actual),'Enter actual EUR cents');r.actualCents=actual;r.status='done';
  }
  function cancel(key,id,actual=null){
    const r=record(key,id);assert(r&&['tentative','confirmed'].includes(r.status),'No active plan to cancel');
    assert(actual===null||integer(actual),'Enter nonrefundable EUR cents');
    if(r.status==='tentative')r.estimateCents=0;
    r.actualCents=actual;r.status='cancelled';
  }
  function recordActual(key,id,actual){
    const r=record(key,id);assert(r&&['done','cancelled'].includes(r.status),'Finish or cancel the plan first');
    assert(integer(actual),'Enter actual EUR cents');r.actualCents=actual;
  }
  const localDate=()=>{
    const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Berlin',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(clock());
    const p=t=>parts.find(x=>x.type===t).value;return p('year')+'-'+p('month')+'-'+p('day');
  };
  const upcoming=()=>weeks.find(w=>shift(w.key,1)>=localDate());
  function card(key,o,selected=false){
    const r=record(key,o.id), committed=r&&r.status!=='tentative';
    const t=committed?(r.actualCents??r.estimateCents):ownTotal(key,o), checked=age(o), stale=o.status!=='manual'&&(checked===null||checked<0||
      checked>86400000);
    const label=selected?(r.status==='tentative'?'Tentative choice':r.status==='confirmed'?'Confirmed by me':r.status==='done'?'Done':'Cancelled'):
      (stale?'Needs source recheck':o.status==='listed'?'Organizer listing':o.status==='manual'?'Personal idea':'Availability unknown');
    const action=(act,text)=>'<button data-ac-action="'+act+'" data-ac-week="'+esc(key)+'" data-ac-id="'+esc(o.id)+'">'+text+'</button>';
    const editable=!selected||r?.status==='tentative';
    const isRemoved=!!o.removed;
    const breakdown=ownCosts(key,o);
    const labels={admission:'Own ticket / restaurant total (include tickets you pay for)',fees:'Mandatory fees',transit:'Round-trip travel',extras:
      'Other own spending'};
    const totals='<details class="ac-cost"><summary>Cost breakdown / estimate</summary><p>Estimate only, not a payment or proof of availability.</p>'+
      costs.map(k=>'<label>'+esc(labels[k])+' (€)<input type="text" inputmode="decimal" data-ac-cost="'+k+'" value="'+esc(euroText(breakdown[k]))+'"'+
        (!editable||isRemoved?' disabled':'')+'></label>').join('')+
      (editable&&!isRemoved?action('estimate','Save my estimate'):'')+'</details>';
    const actual=(r&&['done','cancelled'].includes(r.status))?
      '<label>Actual amount paid / nonrefundable (€), if known<input type="text" inputmode="decimal" data-ac-actual value="'+
      esc(euroText(r.actualCents))+'"></label>'+action('actual','Record actual expense'):'';
    let actions='';
    if(!selected)actions=action('accept','Accept plan')+action('decline','Show me something else');
    else if(r.status==='tentative')actions=(!isRemoved?action('confirm','Confirm my plan'):'')+action('decline','Decline / show another');
    else if(r.status==='confirmed')actions=action('complete','Done')+action('cancel','Cancel my plan');
    return '<article class="ac-card" data-ac-card-week="'+esc(key)+'" data-ac-card-id="'+esc(o.id)+'"><span class="ac-tag">'+
      esc(categories[o.category])+' · '+esc(label)+'</span><h3 tabindex="-1">'+esc(o.title)+'</h3><p>'+
      esc(fmtDate(o.date))+' '+esc(o.time)+' · '+esc(o.venue)+'</p><strong>'+
      (t===null?'Total not yet known':money(t))+'</strong><p class="ac-note">'+
      (committed?r.actualCents!==null?'Recorded actual.':r.status==='cancelled'?'Pending cancellation expense; estimate retained.':
        'Reserved estimate, actual not recorded.':'Your planning estimate, not actual.')+' '+
      (o.status==='manual'?'Manual idea.':o.cost.admission===null?'Listed admission unknown.':'Listed admission '+money(o.cost.admission)+'.')+' '+
        esc(o.caveat||'')+
      (t===null?' Check admission, fees and round-trip travel.':committed?'':' Includes entered admission, fees, travel and extras.')+'</p>'+
      (o.status!=='manual'?'<p class="ac-note">Source: '+esc(o.status.replace('_',' '))+(stale?' · needs fresh check':' · checked recently')+
        '. Availability is not guaranteed.</p>':'')+
      (isRemoved?'<p role="status">No longer in the current guide; retained as your own plan. Recheck before going.</p>':o.changed?
        '<p role="status">Guide details changed; original plan and spending retained. Recheck before going.</p>':'')+
      (o.sourceUrl&&canonical(o.sourceUrl)?'<a href="'+esc(o.sourceUrl)+'" rel="noopener noreferrer" target="_blank">Check official source ↗</a>':
        o.status==='manual'?'<small>Not a listing.</small>':'<small>Source needs a new verified link.</small>')+
      totals+actual+'<div class="ac-actions">'+actions+'</div></article>';
  }
  function render(key=upcoming()?.key||weeks.at(-1)?.key){
    const w=weeks.find(x=>x.key===key);
    if(!w)return '<section class="ac"><h2>Weekend adventures</h2><p>No verified options yet.</p></section>';
    const a=active(key), pool=candidates(key), primary=a?option(key,a.id):pool[0];
    const budget=monthTotals((primary?.date||key).slice(0,7));
    const alt=primary?pool.find(o=>o.category!==primary.category):null;
    const cancelled=state.records.filter(r=>r.week===key&&r.status==='cancelled');
    const months=Array.from(new Set(weeks.map(x=>x.key.slice(0,7))));
    return '<section class="ac"><header class="ac-hero"><p>MAKE A LITTLE ROOM FOR LIFE</p><h2>'+(key===upcoming()?.key?'This weekend':shift(key,
      1)<localDate()?'Weekend history':'Weekend plan')+'</h2><p>'+esc(fmtDate(key))+' · Your choice, not an obligation.</p></header>'+
      '<div role="status" class="ac-budget">'+esc((primary?.date||key).slice(0,7))+' budget: '+money(budget.used)+' committed / '+money(TARGET)+
        ' target · '+money(HARD)+' limit'+
      (budget.pendingUnknown?' · '+budget.pendingUnknown+' tentative unknown cost':'')+(budget.pendingCancellation?' · '+budget.pendingCancellation+
        ' pending cancellation expense':'')+'</div>'+
      (primary?card(key,primary,!!a):'<p>No verified alternative yet. Try a personal walk or check the official sources.</p>')+
      (!a&&alt?'<details><summary>Something different</summary>'+card(key,alt)+'</details>':'')+
      (declined(key).length?'<button data-ac-action="undo" data-ac-week="'+esc(key)+'">Undo last decline</button>':'')+
      (cancelled.length?'<details><summary>Cancelled plans ('+cancelled.length+')</summary>'+
        cancelled.map(r=>card(key,option(key,r.id),true)).join('')+'<p class="ac-note">'+
        money(cancelled.reduce((n,r)=>n+spend(r),0))+' counted as actual or pending refund/expense estimate.</p></details>':'')+
      '<h3>Coming up</h3>'+months.map(m=>'<section class="ac-month"><h4>'+esc(m)+'</h4><div class="ac-grid">'+weeks.filter(x=>x.key.startsWith(m)).map(x=>
        '<button aria-pressed="'+(x.key===key)+'" data-ac-action="browse" data-ac-week="'+esc(x.key)+'">'+esc(fmtDate(x.key))+'<small>'+
        esc(active(x.key)?active(x.key).status:x.options.length?'Options ready':'Explore')+'</small></button>').join('')+'</div></section>').join('')+
      (trip?'<aside aria-label="Separate trip"><h3>Separate trip</h3><p>'+esc(trip.label)+' · '+esc(trip.start)+' to '+esc(trip.end)+'</p><p>'+
       (trip.budgetCents===null?'Budget not set':money(trip.budgetCents))+' · not included in local monthly cap.</p></aside>':'')+
       '<p class="ac-note">No tickets, invitations or bookings are sent. Confirmed means your own plan only.</p></section>';
  }
  const css='.ac-cost label,.ac-card>label{display:grid;gap:4px;margin:8px 0}.ac-cost input,.ac-card>label input{min-height:44px;'+
    'width:100%;max-width:16rem;font:inherit}.ac{font:inherit;color:inherit;'+
    'max-width:980px;margin:auto}.ac-hero{border-radius:24px;padding:24px;'+
    'background:#dceccd;color:#19392d}.ac-hero h2{font-size:clamp(1.6rem,6vw,2.7rem);'+
    'margin:.3em 0}.ac-tag,.ac-note{font-size:.84rem}.ac-card,.ac-budget,.ac-month,.ac aside{padding:16px;'+
    'border:1px solid #9fa99b;border-radius:16px;margin:12px 0;overflow-wrap:anywhere}'+
    '.ac-actions,.ac-grid{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}'+
    '.ac button{font:inherit;min-height:44px;padding:8px 14px;border:1px solid #315f49;'+
    'border-radius:12px;background:transparent;color:inherit;cursor:pointer}'+
    '.ac button[data-ac-action=accept],.ac button[aria-pressed=true]{background:#315f49;'+
    'color:#fff}.ac-grid small{display:block}.ac button:focus-visible,.ac a:focus-visible,.ac summary:focus-visible{outline:2px solid #315f49;'+
    'outline-offset:3px}@media(max-width:480px){.ac-actions button{width:100%}'+
    '.ac-hero,.ac-card{padding:14px}.ac-grid button{flex:1 1 43%;min-width:0}'+
    '}';
  function mount(root, onChange=()=>{}, adapter=null, initialKey=null, initialMessage=''){
    let key=weeks.some(w=>w.key===initialKey)?initialKey:(upcoming()?.key||weeks.at(-1)?.key), pending=false;
    const draw=message=>{
      root.innerHTML='<style>'+css+'</style><p role="status" data-ac-status>'+esc(message)+'</p>'+render(key);
      if(adapter&&adapter.afterRender)adapter.afterRender(root,key);
    };
    draw(initialMessage);
    root.onclick=async e=>{
      const b=e.target.closest('[data-ac-action]');if(!b||!root.contains(b))return;
      const k=b.dataset.acWeek,id=b.dataset.acId,action=b.dataset.acAction;
      try{
        if(pending)return;
        if(action==='browse'){key=k;draw('Weekend selected.');if(adapter)adapter.browse(k);}
        else if(adapter){
          if(adapter.beforeDispatch)adapter.beforeDispatch(action,k,id);
          const request={action,week:k};
          if(action!=='undo')request.id=id;
          if(action==='estimate'){
            const card=b.closest('.ac-card'),cost={};assert(card,'Estimate form missing');
            for(const name of costs)cost[name]=parseEuros(card.querySelector('[data-ac-cost="'+name+'"]').value);
            request.cost=cost;
          }else if(action==='actual'){
            const card=b.closest('.ac-card');assert(card,'Expense form missing');
            const amount=parseEuros(card.querySelector('[data-ac-actual]').value);
            assert(amount!==null,'Enter known actual amount, including zero when truly zero');
            request.actual=amount;
          }
          pending=true; const status=root.querySelector('[data-ac-status]');
          if(status)status.textContent='Saving your choice...';
          try{await adapter.dispatch(request,k);}finally{pending=false;}
          return;
        }
        else {
          if(action==='estimate'){
            const card=b.closest('.ac-card'),cost={};assert(card,'Estimate form missing');
            for(const name of costs)cost[name]=parseEuros(card.querySelector('[data-ac-cost="'+name+'"]').value);
            saveEstimate(k,id,cost);
          }else if(action==='actual'){
            const card=b.closest('.ac-card');assert(card,'Expense form missing');
            const amount=parseEuros(card.querySelector('[data-ac-actual]').value);
            assert(amount!==null,'Enter known actual amount, including zero when truly zero');
            recordActual(k,id,amount);
          }else{
            const actions={accept,decline,undo,confirm,complete,cancel};assert(actions[action],'Unknown action');actions[action](k,id);
          }
          key=k;draw(action==='accept'?'Tentative plan selected. Nothing booked.':action==='confirm'?'Your own plan confirmed. Nothing booked.':
            action==='estimate'?'Your estimate updated. No payment made.':'Plan updated.');onChange(snapshot());
        }
      }catch(err){const status=root.querySelector('[data-ac-status]');if(status)status.textContent=err.message;return;}
      root.querySelector('.ac-card h3')?.focus({preventScroll:true});
    };
  }
  const snapshot=()=>copy(state);
  return {accept,decline,undo,confirm,complete,cancel,recordActual,saveEstimate,parseEuros,monthTotals,candidates,render,mount,snapshot,css};
}


let acSelectedWeek=null,acLoadSequence=0,acDrafts=new Map(),acLastVersion=null,acReviewRequired=false;
function acResetDrafts(){acDrafts.clear();acLastVersion=null;acReviewRequired=false;}
function acBeforeDispatch(action,k,id){
  if(action==='confirm'&&acDrafts.has(k+'|'+id))throw Error('Save or discard your unsaved cost edits before confirming.');
  if(acReviewRequired&&acDrafts.size&&['estimate','actual','confirm'].includes(action))throw Error('Review the refreshed guide and your unsaved edits first.');
}
function acClearSubmitted(action,prior){
  const key=action.week+'|'+action.id, current=acDrafts.get(key);
  if(!current)return;
  const keys=action.action==='estimate'?['admission','fees','transit','extras']:action.action==='actual'?['actual']:[];
  for(const name of keys)if(Object.hasOwn(prior,name)&&current[name]===prior[name])delete current[name];
  if(!Object.keys(current).length)acDrafts.delete(key);
}
function acDraftKey(card){return card.dataset.acCardWeek+'|'+card.dataset.acCardId;}
function acCaptureDraft(e){
  const field=e.target.closest('[data-ac-cost],[data-ac-actual]'),card=field?.closest('[data-ac-card-week]');
  if(!card||field.disabled)return;
  const key=acDraftKey(card),values=acDrafts.get(key)||{};
  values[field.dataset.acCost||'actual']=field.value;acDrafts.set(key,values);
}
function acRestoreDrafts(body){
  for(const card of body.querySelectorAll('[data-ac-card-week]')){
    const draft=acDrafts.get(acDraftKey(card));if(!draft)continue;
    for(const field of card.querySelectorAll('[data-ac-cost],[data-ac-actual]')){
      const name=field.dataset.acCost||'actual';
      if(!field.disabled&&Object.hasOwn(draft,name)){field.value=draft[name];const detail=field.closest('details');if(detail)detail.open=true;}
    }
  }
}
function adventuresPanel(){
  return '<section class="card"><div id="ac-preview" role="region" aria-label="Weekend adventures">Opening Adventures...</div></section>';
}
async function mountAdventurePreview(){
  const root=document.getElementById('ac-preview');
  if(!root)return;
  const sequence=++acLoadSequence;
  const here=()=>sequence===acLoadSequence&&document.getElementById('ac-preview')===root&&bwLifeView==='adventures';
  if(typeof WRITE_NONCE==='undefined'||!WRITE_NONCE){
    root.textContent='Open the live private Cockpit to use Adventures. No plans are embedded in saved exports.';
    return;
  }
  let status=root.querySelector('[data-ac-live-status]'),body=root.querySelector('[data-ac-live-body]'),review=root.querySelector('[data-ac-review]'),
    discard=root.querySelector('[data-ac-discard]');
  if(!status||!body||!review||!discard){
    status=document.createElement('p');status.dataset.acLiveStatus='';status.setAttribute('role','status');
    const reload=document.createElement('button');reload.className='btn';reload.textContent='Refresh guide & saved plans';reload.onclick=mountAdventurePreview;
    review=document.createElement('button');review.dataset.acReview='';review.className='btn';review.textContent='Review complete - keep my edits';
      review.hidden=true;
    discard=document.createElement('button');discard.dataset.acDiscard='';discard.className='btn';discard.textContent='Discard unsaved cost edits';
      discard.hidden=true;
    body=document.createElement('div');body.dataset.acLiveBody='';
    body.addEventListener('input',e=>{acCaptureDraft(e);discard.hidden=!acDrafts.size;});
    root.replaceChildren(status,reload,review,discard,body);
  }
  review.onclick=()=>{acReviewRequired=false;review.hidden=true;status.textContent='Review acknowledged. Save your edited costs before confirming.';};
  discard.onclick=()=>{acDrafts.clear();acReviewRequired=false;mountAdventurePreview();};
  function paint(view,message=''){
    if(!here())return;
    if(!view||typeof view.version!=='string'||!view.guide||!view.state)throw Error('Adventure plans are unavailable.');
    if(acLastVersion!==null&&acLastVersion!==view.version&&acDrafts.size)acReviewRequired=true;
    acLastVersion=view.version;review.hidden=!(acReviewRequired&&acDrafts.size);discard.hidden=!acDrafts.size;
    status.textContent=acReviewRequired&&acDrafts.size?
      'Your guide or saved plans changed. Review the current details before keeping your unsaved edits.':acDrafts.size?
      'Unsaved cost edits are retained on this page.':'';
    const calendar=createAdventureCalendar(view.guide,view.state);
    calendar.mount(body,()=>{},{
      browse(k){acSelectedWeek=k;},
      afterRender:acRestoreDrafts,
      beforeDispatch(action,k,id){if(!here())throw Error('Refresh and review the current guide before saving.');acBeforeDispatch(action,k,id);},
      async dispatch(action,k){
        const prior={...(acDrafts.get(action.week+'|'+action.id)||{})};
        let r,data;
        try{
          r=await fetch('/api/adventures',{method:'POST',headers:{'Content-Type':'application/json','X-LifeOS-Nonce':WRITE_NONCE},
            body:JSON.stringify({version:view.version,action})});
          data=await r.json();
        }catch(e){throw Error('Save result unavailable. Refresh and review before retrying.');}
        if(!r.ok)throw Error(r.status>=500?'Save result unavailable. Refresh and review before retrying.':data.error||
          'Not saved; refresh and review before retrying.');
        if(!here())return;
        acClearSubmitted(action,prior);
        acSelectedWeek=k;
        paint(data,action.action==='accept'?'Tentative choice saved. Nothing booked.':action.action==='confirm'?'Your plan saved. Nothing booked.':
          'Plan updated.');
        body.querySelector('.ac-card h3')?.focus({preventScroll:true});
      }
    },acSelectedWeek,message);
  }
  status.textContent='Finding your weekends...';
  try{
    const r=await fetch('/api/adventures',{cache:'no-store'});
    const data=await r.json();
    if(!r.ok)throw Error(data.error||'Private adventure guide unavailable.');
    paint(data);
  }catch(e){if(here())status.textContent='Refresh unavailable. Previously displayed data, if any, is not current. '+e.message;}
}

"""
