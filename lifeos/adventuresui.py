"""Weekend-first activity cards; prices are ticket admission, not travel or extras."""
ADVENTURES_JS = r"""
const awKinds={
  watch_sport:['Watch sport','🏟','sport'],play_sport:['Get moving','🎾','active'],
  swimming:['Swimming','🏊','active'],games:['Games','🎲','social'],food:['Food & drink','🍜','social'],
  culture:['Culture','🎭','culture'],outdoors:['Outdoors','🌿','nature'],cinema:['Cinema','🎬','cinema'],
  other:['Explore','✦','culture']
};
const awFilters=[['all','All ideas'],['sport','Watch sport'],['active','Get moving'],['cinema','Cinema'],
  ['social','Food & games'],['culture','Culture'],['nature','Outdoors'],['free','Free entry']];
const awSafe=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const awMoney=n=>new Intl.NumberFormat('en-DE',{style:'currency',currency:'EUR'}).format(n/100);
const awValid=n=>Number.isSafeInteger(n)&&n>=0;
const awDate=(d,opts)=>new Intl.DateTimeFormat('en-GB',{...opts,timeZone:'UTC'}).format(new Date(d+'T00:00:00Z'));
const awToday=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Berlin',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
const awAddDay=(d,n)=>{const a=new Date(d+'T00:00:00Z');a.setUTCDate(a.getUTCDate()+n);
  return [a.getUTCFullYear(),String(a.getUTCMonth()+1).padStart(2,'0'),String(a.getUTCDate()).padStart(2,'0')].join('-');};
const awActive=r=>['tentative','planned','confirmed','done'].includes(r.status);
function awTicket(v){
  const n=String(v??'').trim().replace(',','.');
  if(!/^\d{1,7}(?:\.\d{1,2})?$/.test(n))throw Error('Enter a ticket amount, e.g. 8.50 or 0.');
  const [whole,dec='']=n.split('.');return Number(whole)*100+Number(dec.padEnd(2,'0'));
}
function awPrice(n){return awValid(n)?n===0?'Free entry':awMoney(n):'Check ticket price';}
function awBudget(records,month){
  const relevant=records.filter(r=>r.date.slice(0,7)===month&&['planned','confirmed','done','cancelled'].includes(r.status));
  return {used:relevant.reduce((n,r)=>n+(r.actualCents??r.estimateCents??0),0),
    unknown:relevant.filter(r=>r.actualCents==null&&r.estimateCents==null).length};
}
function awGlyph(o){
  const title=o.title.toLowerCase();
  if(o.category==='watch_sport'){
    if(title.includes('basket'))return '🏀';if(title.includes('volley'))return '🏐';
    if(title.includes('football')||title.includes('bundesliga')||title.includes(' sc '))return '⚽';
  }
  return (awKinds[o.category]||awKinds.other)[1];
}
function awAction(action,key,id,label,style='',disabled=false){
  return '<button class="aw-btn '+style+'" data-aw-action="'+action+'" data-aw-week="'+awSafe(key)+'" data-aw-id="'+
    awSafe(id??'')+'"'+(disabled?' disabled':'')+'>'+label+'</button>';
}
function awCard(o,key,record,active,guide,edit,remaining=6000){
  const kind=awKinds[o.category]||awKinds.other,selected=record&&awActive(record);
  const old=record?.status==='cancelled',finished=record?.status==='done',locked=active&&['confirmed','done'].includes(active.status);
  const past=o.date<awToday(),unavailable=['cancelled','sold_out'].includes(o.status);
  const price=selected||old?record.actualCents??record.estimateCents:o.cost.admission;
  const source=guide.approvedSourceUrls.includes(o.sourceUrl)&&typeof o.sourceUrl==='string'&&o.sourceUrl.startsWith('https://');
  const age=o.checkedAt?Date.now()-Date.parse(o.checkedAt):Infinity;
  const status=o.status==='manual'?'Personal idea':unavailable?o.status==='sold_out'?'Sold out':'Cancelled':
    o.status==='listed'&&age>=0&&age<=86400000?'Listed · check tickets':'Check opening or time';
  const id=key+'|'+o.id;
  const fromRate=!old&&(!selected||!awValid(price))&&awValid(o.cost.admission)&&o.cost.admission>0&&/^from\b/i.test(o.caveat||'');
  const priceLabel=fromRate?'From '+awMoney(o.cost.admission):awPrice(price);
  const overCap=!selected&&awValid(price)&&price>remaining;
  const selectedLabel=finished?'Done':selected?'Your pick':old?'Previous pick':status;
  let actions='';
  if(selected){
    if(!finished){
      if(record.status==='planned')actions+=awAction('unpick',key,o.id,'Remove','aw-quiet');
      else if(record.status==='tentative')actions+=awAction('decline',key,o.id,'Remove','aw-quiet');
      else actions+=awAction('cancel',key,o.id,'Cancel plan','aw-quiet');
      if(record.status!=='tentative')actions+=awAction('complete',key,o.id,'Done','aw-quiet');
      if(record.status==='planned')actions+=awAction('edit',key,o.id,'Edit ticket','aw-quiet');
    }else actions+=awAction('edit',key,o.id,'Record paid','aw-quiet');
  }else if(old){
    actions+=awAction('edit',key,o.id,'Record paid','aw-quiet');
  }else{
    actions+=awAction('pick',key,o.id,active?'Switch to this':'Pick this','aw-pick',past||unavailable||locked||overCap);
    actions+=awAction('decline',key,o.id,'Hide','aw-quiet',past||unavailable);
  }
  const link=source?'<a class="aw-link" href="'+awSafe(o.sourceUrl)+'" target="_blank" rel="noopener noreferrer">Official details ↗</a>':'';
  const editor=edit===id&&record?'<div class="aw-editor"><label>Ticket amount (€)<input inputmode="decimal" data-aw-ticket value="'+
    (awValid(price)?(price/100).toFixed(2):'')+'"></label>'+
    awAction(finished||old?'actual':'ticket',key,o.id,'Save','aw-pick')+awAction('closeEdit',key,o.id,'Cancel','aw-quiet')+'</div>':'';
  return '<article class="aw-card aw-'+kind[2]+(selected?' aw-chosen':'')+'" data-aw-card="'+awSafe(id)+'">'+
    '<div class="aw-card-top"><div class="aw-icon" aria-hidden="true">'+awGlyph(o)+'</div><div class="aw-price">'+
    awSafe(priceLabel)+'</div></div><div class="aw-card-main"><p class="aw-kind">'+awSafe(kind[0])+' · '+awSafe(selectedLabel)+'</p>'+
    '<h3>'+awSafe(o.title)+'</h3><div class="aw-meta">'+awSafe(awDate(o.date,{weekday:'short',day:'numeric',month:'short'}))+
    ' · '+awSafe(o.time||'Time to check')+'<br>'+awSafe(o.venue)+'</div>'+
    (overCap?'<p class="aw-cap">Over monthly ticket limit.</p>':'')+
    (o.caveat?'<details class="aw-details"><summary>Good to know</summary><p class="aw-caveat">'+awSafe(o.caveat)+'</p></details>':'')+
    '<div class="aw-card-actions">'+actions+link+'</div>'+editor+'</div></article>';
}
function awRender(guide,state,key,filter='all',edit=null){
  const weeks=guide.weeks.slice().sort((a,b)=>a.key.localeCompare(b.key)),records=state.records||[],declines=state.declines||[];
  const w=weeks.find(x=>x.key===key)||weeks.find(x=>awAddDay(x.key,1)>=awToday())||weeks.at(-1);
  if(!w)return '<div class="aw"><h2>More weekends soon</h2><p>No activities published yet.</p></div>';
  key=w.key;const month=key.slice(0,7),active=records.find(r=>r.week===key&&awActive(r)),budget=awBudget(records,month);
  const months=[...new Set(weeks.map(x=>x.key.slice(0,7)))];
  const options=w.options.slice(),ids=new Set(options.map(o=>o.id));
  for(const r of records.filter(r=>r.week===key&&!ids.has(r.id)&&r.snapshot))options.push({...r.snapshot,status:'unknown'});
  const hidden=new Set(declines.filter(d=>d.week===key).map(d=>d.id));
  let shown=options.filter(o=>!hidden.has(o.id)||active?.id===o.id);
  if(filter!=='all')shown=shown.filter(o=>filter==='free'?o.cost.admission===0:(awKinds[o.category]||awKinds.other)[2]===filter);
  // The first row offers different experiences, including cinema.
  if(filter==='all'){
    const first=[],more=[],seen=new Set();
    for(const o of shown){
      if(seen.has(o.category))more.push(o);else{seen.add(o.category);first.push(o);}
    }
    const cinema=first.findIndex(o=>o.category==='cinema');
    if(cinema>3)first.splice(3,0,first.splice(cinema,1)[0]);
    shown=first.concat(more);
  }
  shown.sort((a,b)=>Number(b.id===active?.id)-Number(a.id===active?.id));
  const monthBtns=months.map(m=>'<button class="aw-month" data-aw-action="month" data-aw-week="'+weeks.find(x=>x.key.startsWith(m)).key+
    '" aria-pressed="'+(m===month)+'">'+awDate(m+'-01',{month:'long'})+'</button>').join('');
  const weekBtns=weeks.filter(x=>x.key.startsWith(month)).map(x=>'<button class="aw-date" data-aw-action="browse" data-aw-week="'+
    x.key+'" aria-pressed="'+(x.key===key)+'"><span>Sat</span><strong>'+awDate(x.key,{day:'numeric'})+'</strong></button>').join('');
  const filterBtns=awFilters.map(([id,text])=>'<button class="aw-filter" data-aw-action="filter" data-aw-id="'+id+
    '" aria-pressed="'+(id===filter)+'">'+text+'</button>').join('');
  const selected=active?'<div class="aw-current"><span>✓ Picked for this weekend</span><strong>'+
    awSafe(active.snapshot?.title||options.find(o=>o.id===active.id)?.title||'Your plan')+'</strong></div>':'';
  const available=o=>6000-awBudget(records,o.date.slice(0,7)).used+
    (active?.status==='planned'&&active.date.slice(0,7)===o.date.slice(0,7)?active.estimateCents??0:0);
  const cards=shown.map(o=>awCard(o,key,records.find(r=>r.week===key&&r.id===o.id),active,guide,edit,available(o))).join('');
  const trip=guide.trip?'<aside aria-label="Separate trip" class="aw-trip"><span>Separate getaway</span><strong>'+
    awSafe(guide.trip.label)+'</strong><p>'+awSafe(guide.trip.start)+' – '+awSafe(guide.trip.end)+'</p></aside>':'';
  return '<div class="aw"><header class="aw-head"><div><p class="aw-subtitle">A little more life outside work</p><h2>Weekend plans</h2>'+
    '<p>Pick a weekend. Find your thing.</p></div><div class="aw-budget"><span>'+awDate(month+'-01',{month:'long'})+' tickets</span><strong>'+
    (budget.unknown?'At least ':'')+awMoney(budget.used)+' <small>/ €50</small></strong>'+
    '<div class="aw-bar"><i style="width:'+Math.min(100,budget.used/60)+'%"></i></div>'+
    '<small>€60 planned limit'+(budget.unknown?' · '+budget.unknown+' price to check':'')+'</small></div></header>'+
    '<div class="aw-calendar"><div class="aw-months" role="group" aria-label="Calendar months">'+monthBtns+'</div>'+
    '<div class="aw-dates" role="group" aria-label="Choose a weekend">'+weekBtns+'</div></div>'+
    '<div class="aw-section-title"><div><h2 tabindex="-1" data-aw-heading>'+awDate(key,{weekday:'long',day:'numeric',month:'long'})+
    '</h2><p>'+shown.length+' options · ticket prices only</p></div>'+
    awAction('refresh',key,'','Refresh','aw-quiet')+'</div>'+selected+
    '<div class="aw-filters" role="group" aria-label="Activity types">'+filterBtns+'</div>'+
    '<div class="aw-grid">'+(cards||'<p class="aw-empty">No options in this category. Try All ideas.</p>')+'</div>'+
    (hidden.size?awAction('undo',key,'','Undo last hide','aw-quiet'):'')+trip+
    '<p class="aw-foot">A pick is your plan, not a reservation. Food and other purchases are separate.</p></div>';
}
const AW_CSS = `
.aw{--aw-cta:#275e4c;--aw-on:#fff;--aw-soft:#e1eee4;--aw-warm:#f7efdf;--aw-sport:#d5e6f4;
  --aw-active:#cfe9df;--aw-social:#f8dfc7;--aw-culture:#ecdff3;--aw-nature:#e2ebcc;--aw-cinema:#f4d8df;
  color:var(--ink);font-family:var(--font-sans);max-width:1380px;margin:auto;padding:0 0 24px;container-type:inline-size}
body.night .aw{--aw-cta:#9bd2ae;--aw-on:#10251c;--aw-soft:#263e32;--aw-warm:#2d2b24;
  --aw-sport:#2e475b;--aw-active:#294b40;--aw-social:#4d392c;--aw-culture:#473751;
  --aw-nature:#39482c;--aw-cinema:#50363e}
.aw .aw-head{display:grid;grid-template-columns:1fr minmax(190px,255px);gap:18px;align-items:center;margin:0 0 14px}
.aw .aw-head h2{font:600 clamp(2rem,3vw,3rem)/1.04 var(--font-serif);letter-spacing:-.045em;color:var(--ink);margin:0 0 5px}
.aw .aw-head p{margin:0;color:var(--muted);font-size:1rem}
.aw .aw-subtitle{font-weight:600;color:var(--aw-cta);margin-bottom:3px!important}
.aw .aw-budget{padding:12px 15px;border:1px solid var(--line);border-radius:20px;background:var(--surface);display:grid;gap:7px}
.aw .aw-budget>span{font-size:.82rem;color:var(--muted);font-weight:600}
.aw .aw-budget>strong{font-size:1.75rem;line-height:1;font-weight:700;letter-spacing:-.045em}
.aw .aw-budget small{color:var(--muted);font-size:.78rem;font-weight:500}
.aw .aw-bar{height:6px;border-radius:20px;background:var(--line);overflow:hidden}
.aw .aw-bar i{display:block;height:100%;background:var(--aw-cta);border-radius:20px}
.aw .aw-calendar{display:flex;align-items:center;justify-content:space-between;gap:14px;min-width:0}
.aw .aw-months,.aw-filters,.aw-dates{display:flex;gap:8px;overflow-x:auto;padding:3px 2px 6px;scrollbar-width:thin}
.aw .aw-month,.aw .aw-filter,.aw .aw-date,.aw .aw-btn{font:600 .85rem/1.2 var(--font-sans);cursor:pointer;
  border:1px solid var(--line);color:var(--ink);background:var(--surface);border-radius:12px;min-height:44px;padding:10px 14px;flex-shrink:0}
.aw .aw-month[aria-pressed=true],.aw .aw-date[aria-pressed=true]{background:var(--aw-cta);color:var(--aw-on);border-color:var(--aw-cta)}
.aw .aw-filters{margin:8px 0 10px}
.aw .aw-filter{border-radius:999px;background:transparent;min-height:44px;color:var(--muted)}
.aw .aw-filter[aria-pressed=true]{background:var(--aw-soft);color:var(--ink);border-color:var(--aw-cta)}
.aw .aw-date{min-width:65px;min-height:54px;display:grid;gap:2px;text-align:center;padding:6px 12px}
.aw .aw-date span{font-size:.72rem;font-weight:500}.aw .aw-date strong{font-size:1.45rem;line-height:1}
.aw .aw-section-title{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:10px 0 0}
.aw .aw-section-title h2{font:650 clamp(1.35rem,2.1vw,1.9rem)/1.2 var(--font-sans);letter-spacing:-.035em;color:var(--ink);margin:0}
.aw .aw-section-title p{margin:4px 0 0;font-size:.88rem;color:var(--muted)}
.aw .aw-current{display:flex;align-items:center;justify-content:space-between;gap:10px;background:var(--aw-soft);border-radius:14px;
  padding:12px 14px;margin-top:12px;color:var(--ink);font-size:.88rem}
.aw .aw-current strong{overflow-wrap:anywhere;text-align:right}
.aw .aw-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px;align-items:stretch}
.aw .aw-card{min-width:0;background:var(--surface);border:1px solid var(--line);border-radius:22px;overflow:hidden;
  display:flex;flex-direction:column;box-shadow:0 5px 15px rgba(0,0,0,.045)}
.aw .aw-card.aw-chosen{border:2px solid var(--aw-cta)}
.aw .aw-card-top{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:9px 13px;
  background:var(--aw-warm);min-height:53px;position:relative;isolation:isolate}
.aw .aw-sport .aw-card-top{background:var(--aw-sport)}.aw .aw-active .aw-card-top{background:var(--aw-active)}
.aw .aw-social .aw-card-top{background:var(--aw-social)}.aw .aw-culture .aw-card-top{background:var(--aw-culture)}
.aw .aw-nature .aw-card-top{background:var(--aw-nature)}.aw .aw-cinema .aw-card-top{background:var(--aw-cinema)}
.aw .aw-card-top:before{content:'';position:absolute;inset:0;z-index:-1;opacity:.20;pointer-events:none;
  background:repeating-linear-gradient(115deg,transparent 0 22px,currentColor 23px 24px,transparent 25px 48px)}
.aw .aw-nature .aw-card-top:before{background:repeating-linear-gradient(160deg,transparent 0 15px,currentColor 16px 17px)}
.aw .aw-social .aw-card-top:before{background:repeating-linear-gradient(0deg,currentColor 0 1px,transparent 1px 18px),
  repeating-linear-gradient(90deg,currentColor 0 1px,transparent 1px 18px)}
.aw .aw-cinema .aw-card-top:before{background:repeating-linear-gradient(90deg,currentColor 0 3px,transparent 3px 20px)}
.aw .aw-icon{font-size:2.1rem;line-height:1}.aw .aw-price{border-radius:999px;background:var(--surface);color:var(--ink);padding:10px 13px;
  font-size:1.05rem;letter-spacing:-.035em;font-weight:750;white-space:nowrap}
.aw .aw-card-main{padding:12px 13px;display:flex;flex-direction:column;flex:1;gap:7px;min-width:0}
.aw .aw-kind{font-size:.76rem;color:var(--muted);font-weight:650;margin:0}
.aw .aw-card h3{font-size:1.11rem;line-height:1.2;letter-spacing:-.03em;color:var(--ink);margin:0;overflow-wrap:anywhere}
.aw .aw-meta{font-size:.88rem;line-height:1.45;color:var(--muted);overflow-wrap:anywhere}
.aw .aw-details{color:var(--muted);font-size:.79rem;flex:1}.aw .aw-details summary{cursor:pointer;min-height:26px}
.aw .aw-cap{font-size:.78rem;color:var(--muted);margin:0;font-weight:700}
.aw .aw-caveat{font-size:.81rem;line-height:1.45;color:var(--muted);margin:0;overflow-wrap:anywhere;flex:1}
.aw .aw-card-actions{display:flex;flex-wrap:wrap;gap:7px;align-items:center;margin-top:8px}
.aw .aw-pick{background:var(--aw-cta);color:var(--aw-on);border-color:var(--aw-cta);flex:1}
.aw .aw-quiet{background:transparent;color:var(--muted);border-color:transparent}
.aw .aw-btn:hover:not(:disabled),.aw-filter:hover,.aw-date:hover,.aw-month:hover{border-color:var(--aw-cta)}
.aw .aw-btn:disabled{opacity:.45;cursor:not-allowed}
.aw .aw-link{color:var(--accent);font-size:.8rem;text-decoration:underline;text-underline-offset:3px;padding:5px 0}
.aw .aw-editor{display:flex;align-items:end;gap:8px;flex-wrap:wrap;padding-top:8px;border-top:1px solid var(--line)}
.aw .aw-editor label{display:grid;gap:4px;max-width:100%;font-size:.82rem}
.aw .aw-editor input{width:120px;max-width:100%;min-height:44px;padding:8px;border-radius:10px;border:1px solid var(--control);
  background:var(--raised);color:var(--ink);font:inherit}
.aw .aw-trip{display:grid;gap:5px;background:var(--aw-warm);border-radius:17px;padding:18px;margin-top:18px;color:var(--ink)}
.aw .aw-trip span,.aw .aw-foot{font-size:.85rem;color:var(--muted)}.aw .aw-trip p{margin:0}
.aw .aw-foot{margin:10px 0 0}
.aw :focus-visible{outline:2px solid var(--accent);outline-offset:3px}
[data-aw-status]:empty{display:none!important}
[data-aw-status]{font-size:.9rem;line-height:1.35;color:var(--muted);padding:6px 0}
@container(min-width:960px){.aw .aw-grid{grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}}
@container(min-width:680px) and (max-width:959px){.aw .aw-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:680px){.aw .aw-head{grid-template-columns:1fr;gap:12px;margin-bottom:16px}
  .aw .aw-calendar{display:block}.aw .aw-budget{grid-template-columns:1fr auto;align-items:center}.aw .aw-budget .aw-bar{grid-column:1/-1}
  .aw .aw-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.aw .aw-card-top{min-height:56px;padding:11px 14px}
  .aw .aw-card-main{padding:11px;gap:5px}.aw .aw-card h3{font-size:1.04rem}.aw .aw-date{min-width:60px}
  .aw .aw-current{display:grid}.aw .aw-current strong{text-align:left}
  .aw .aw-section-title{align-items:flex-start}.aw .aw-price{font-size:.88rem;padding:6px 8px;white-space:normal}
  .aw .aw-icon{font-size:1.55rem}.aw .aw-card-actions{gap:4px}.aw .aw-btn{padding:8px 10px}}
@media(max-width:365px){.aw .aw-grid{grid-template-columns:1fr}}
@media(prefers-reduced-motion:no-preference){.aw .aw-btn,.aw .aw-date,.aw .aw-month,.aw .aw-filter{
  transition:background-color .15s,border-color .15s,color .15s}}
`;
let awSelectedWeek=null,awFilter='all',awEdit=null,awSequence=0,awPending=false;
function acResetDrafts(){awEdit=null;awFilter='all';awSequence++;}
function adventuresPanel(){
  return '<section aria-label="Weekend adventures" id="ac-preview"><p>Finding your weekends…</p></section>';
}
function awMount(body,view,adapter,message=''){
  body.innerHTML='<style>'+AW_CSS+'</style><div role="status" data-aw-status>'+awSafe(message)+'</div>'+
    awRender(view.guide,view.state,awSelectedWeek,awFilter,awEdit);
  body.onclick=async event=>{
    const button=event.target.closest('[data-aw-action]');
    if(!button||!body.contains(button)||button.disabled||awPending)return;
    const action=button.dataset.awAction,week=button.dataset.awWeek,id=button.dataset.awId;
    const status=body.querySelector('[data-aw-status]');
    try{
      if(action==='browse'||action==='month'){awSelectedWeek=week;awFilter='all';awEdit=null;
        awMount(body,view,adapter);body.querySelector('[data-aw-heading]')?.focus({preventScroll:true});return;}
      if(action==='filter'){awFilter=id;awMount(body,view,adapter);
        body.querySelector('[data-aw-action="filter"][aria-pressed="true"]')?.focus({preventScroll:true});return;}
      if(action==='edit'||action==='closeEdit'){awEdit=action==='edit'?week+'|'+id:null;
        awMount(body,view,adapter);body.querySelector('[data-aw-ticket]')?.focus({preventScroll:true});return;}
      if(action==='refresh'){await adapter.refresh();return;}
      const request={action,week};
      if(action!=='undo')request.id=id;
      if(action==='ticket'||action==='actual'){
        const input=button.closest('.aw-card')?.querySelector('[data-aw-ticket]');
        const amount=awTicket(input?.value);
        request[action==='ticket'?'amount':'actual']=amount;
      }
      awPending=true;if(status)status.textContent='Saving…';
      try{await adapter.dispatch(request);}finally{awPending=false;}
    }catch(err){if(status)status.textContent=err.message;}
  };
}
async function mountAdventurePreview(){
  const root=document.getElementById('ac-preview');
  if(!root)return;
  const seq=++awSequence,here=()=>seq===awSequence&&document.getElementById('ac-preview')===root&&bwLifeView==='adventures';
  if(typeof WRITE_NONCE==='undefined'||!WRITE_NONCE){
    root.textContent='Open the live Cockpit to choose your weekend. No plans are embedded in exports.';return;
  }
  let body=root.querySelector('[data-aw-live]');
  if(!body){body=document.createElement('div');body.dataset.awLive='';root.replaceChildren(body);}
  function paint(view,message=''){
    if(!here())return;
    if(!view||typeof view.version!=='string'||!view.guide||!view.state)throw Error('Adventures unavailable.');
    if(!awSelectedWeek)awSelectedWeek=view.guide.weeks.find(w=>awAddDay(w.key,1)>=awToday())?.key;
    awMount(body,view,{
      async refresh(){await mountAdventurePreview();},
      async dispatch(action){
        if(!here())throw Error('Refresh your plans before trying again.');
        let r,data;
        try{
          r=await fetch('/api/adventures',{method:'POST',headers:{'Content-Type':'application/json','X-LifeOS-Nonce':WRITE_NONCE},
            body:JSON.stringify({version:view.version,action})});
          data=await r.json();
        }catch(e){throw Error('Save result unavailable. Refresh before trying again.');}
        if(!r.ok)throw Error(r.status>=500?'Save result unavailable. Refresh before trying again.':data.error||'Not saved; refresh.');
        if(!here())return;
        awSelectedWeek=action.week;awEdit=null;
        paint(data,action.action==='pick'?'Picked for your weekend.':action.action==='unpick'?'Pick removed.':'Updated.');
        body.querySelector('.aw-chosen h3')?.focus({preventScroll:true});
      }
    },message);
  }
  try{
    const r=await fetch('/api/adventures',{cache:'no-store'}),data=await r.json();
    if(!r.ok)throw Error(data.error||'Weekend guide unavailable.');
    paint(data);
  }catch(e){
    if(here()){
      const status=body.querySelector('[data-aw-status]');
      if(status)status.textContent='Refresh unavailable. Displayed options may be old. '+e.message;
      else body.textContent=e.message;
    }
  }
}
"""
