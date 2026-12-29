"""Private-only Life Beyond Work UI, no state in static HTML or browser storage."""

BEYOND_JS = r"""
let bwLifeView='overview',bwLifeEpoch=0,bwRefreshSeq=0;
function bwLifeNavigation(){
  return `<div class="bw-life-switch" role="group" aria-label="Life sections">
    <button id="bw-life-overview" aria-controls="bw-life-section" aria-pressed="${bwLifeView==='overview'}"
      onclick="bwShowLife('overview')">Overview</button>
    <button id="bw-life-discover" aria-controls="bw-life-section" aria-pressed="${bwLifeView==='discover'}"
      onclick="bwShowLife('discover')">Discover ✦</button>
    <button id="bw-life-adventures" aria-controls="bw-life-section" aria-pressed="${bwLifeView==='adventures'}"
      onclick="bwShowLife('adventures')">Adventures</button></div>`;
}
function bwShowLife(view){
  if(!['overview','discover','adventures'].includes(view)||view===bwLifeView)return;
  if(bwLifeView==='adventures'&&view!=='adventures'&&typeof acResetDrafts==='function')acResetDrafts();
  bwLifeView=view;bwLifeEpoch++;
  if(view!=='discover'){bwState=null;if(typeof clearBeyondDrafts==='function')clearBeyondDrafts();}
  render();document.getElementById('bw-life-'+view)?.focus({preventScroll:true});
}
function bwResetLife(){
  if(typeof acResetDrafts==='function')acResetDrafts();
  bwLifeView='overview';bwLifeEpoch++;bwState=null;
  if(typeof clearBeyondDrafts==='function')clearBeyondDrafts();
}
function bwRenderLife(el){
  const discovering=bwLifeView==='discover', adventuring=bwLifeView==='adventures';
  el.innerHTML=bwLifeNavigation()+`<div id="bw-life-section" role="region" aria-labelledby="bw-life-${bwLifeView}">
    ${discovering?beyondPanel():adventuring?adventuresPanel():renderLife()}</div>`;
  if(discovering)mountBeyond();
  if(adventuring)mountAdventurePreview();
}
function beyondPanel(){
  const initial=typeof WRITE_NONCE !== 'undefined' && WRITE_NONCE ? 'Opening your guide...' :
    'Open the live private Cockpit to use this chamber. No plans are embedded in saved exports.';
  return `<section class="card bw"><div class="bw-hero"><div><span class="bw-kicker">LIFE BEYOND WORK</span>
    <h2>Let's go somewhere.</h2><p>A little adventure close to home.</p></div>
    <div class="bw-sun" aria-hidden="true"><span>✳</span><i></i><b></b></div></div>
    <p id="bw-guide-status" role="status"></p><div id="bw-content">${initial}</div></section>`;
}
function bwOption(list,v){return list.map(([k,label])=>`<option value="${esc(k)}" ${k===v?'selected':''}>${esc(label)}</option>`).join('');}
function bwForm(q, cards){
  const modes=[['solo','Solo'],['with_friend','With a friend'],
    ['optional_shared','Shared activity (e.g. with my girlfriend)']];
  const capacities=[['rest','Rest'],['micro','Micro · free / ≤30 min'],['normal','Normal · ≤120 min'],['stretch','Stretch · ≤240 min']];
  const steps=[['choose_time','Choose a time'],['check_source','Check source'],['prepare','Prepare one thing'],['go','Go'],['rest','Rest']];
  const fields=(id,label,value,type='text')=>`<label for="bw-${id}">${label}</label>
    <input class="input" id="bw-${id}" type="${type}" value="${esc(value??'')}" maxlength="80">`;
  const titles=['Walk','Museum idea','Coffee or tea','Read for pleasure','Rest this week','Creative activity',
    'Music or film','Cooking','Visit a public place'];
  const places=[['','Not specified'],...['Outdoors','At home','Public venue','Nearby area'].map(x=>[x,x])];
  const events=[['','Manual idea'],...cards.filter(c=>c.state==='reviewed').map(c=>[c.id,c.title]),
    ...(q.event_id&&!cards.some(c=>c.id===q.event_id&&c.state==='reviewed')?[[q.event_id,'Recheck previously linked event']]:[])];
  return `<div class="bw-form" data-bw-draft><label for="bw-title">Activity</label>
    <select class="input" id="bw-title">${bwOption(titles.map(x=>[x,x]),q.title||'Walk')}</select>
    <label for="bw-mode">Who's coming?</label><select class="input" id="bw-mode">${bwOption(modes,q.mode||'solo')}</select>
    <label for="bw-capacity">Pace</label><select class="input" id="bw-capacity">${bwOption(capacities,q.capacity||'micro')}</select>
    ${fields('minutes','Time to spend (minutes)',q.minutes??15,'number')}${fields('budget','Budget in EUR',(q.budget_minor||0)/100,'number')}
    <label for="bw-place">Where</label><select class="input" id="bw-place">${bwOption(places,q.place||'')}</select>
    ${fields('when','When (date and time with offset)',q.scheduled_at)}
    <label for="bw-event">Curated event (optional)</label><select class="input" id="bw-event">${bwOption(events,q.event_id||'')}</select>
    <label for="bw-step">Next little step</label><select class="input" id="bw-step">${bwOption(steps,q.next_step||'choose_time')}</select>
    <div id="bw-plan-conflict" hidden><p>Your saved plan changed while you were editing. Your edits are still here,
      alongside the refreshed plan values. Check every field before continuing.</p>
      <button class="btn" data-bw-review>I've reviewed these plan values</button></div>
    <div class="chips"><button class="btn" data-bw-focus="save-draft" onclick="bwSave('draft')">Save draft</button>
      <button class="btn" data-bw-focus="save-plan" onclick="bwSave('planned')">Make a plan</button>
    </div></div>`;
}
function bwPrice(c){
  if(c.price_kind==='unknown')return 'Price unknown';
  if(c.price_kind==='free')return 'Free';
  return (c.price_kind==='from'?'From ':'')+new Intl.NumberFormat('en-DE',{style:'currency',currency:'EUR'}).format(c.price_minor/100);
}
let bwFilter='all', bwMode='solo', bwSurprise=0;
const bwIdeas=[
  {title:'Walk',place:'Outdoors',icon:'↗',label:'Take the scenic route',sub:'Pick a new street or riverside view. 15 min · free'},
  {title:'Museum idea',place:'Public venue',icon:'✦',label:'Find something beautiful',
    sub:'Look for a free exhibit before heading out. 15 min to explore options'},
  {title:'Creative activity',place:'At home',icon:'✳',label:'Make something just for fun',sub:'A little drawing, playlist or photo walk. 15 min · free'},
  {title:'Read for pleasure',place:'At home',icon:'◐',label:'Switch off with a story',sub:'A few pages, no assignment attached. 15 min · free'}
];
function bwDate(value){
  const date=new Date(value);
  return Number.isNaN(date.valueOf())?'Time unavailable':
    new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Berlin',weekday:'short',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}).format(date);
}
function bwWeekend(c){
  const date=new Date(c.starts_at), day=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Berlin',weekday:'short'}).format(date);
  return day==='Sat'||day==='Sun';
}
function bwDayKey(date,zone){
  const parts=new Intl.DateTimeFormat('en-CA',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(date);
  const get=type=>parts.find(p=>p.type===type)?.value;
  return `${get('year')}-${get('month')}-${get('day')}`;
}
function bwCurrentWeek(c){
  const eventDay=bwDayKey(new Date(c.starts_at),'Europe/Berlin');
  // The week is a date-only calendar value. Move seven whole dates, not seven local elapsed days.
  const end=new Date(bwState.week+'T00:00:00Z');end.setUTCDate(end.getUTCDate()+7);
  return eventDay>=bwState.week&&eventDay<bwDayKey(end,'UTC');
}
function bwCards(cards,closed){
  const options=cards.filter(c=>bwFilter==='all'||(bwFilter==='free'&&c.price_kind==='free')||
    (bwFilter==='weekend'&&bwWeekend(c)&&bwCurrentWeek(c)));
  return options.map((c,i)=>{
    const ready=c.state==='reviewed'&&bwCurrentWeek(c)&&!closed&&c.title.length<=80&&c.venue.length<=80&&c.quick_minutes!==null;
    const label={reviewed:'Checked listing',stale:'Needs a fresh check',expired:'Past event',cancelled:'Cancelled',
      sold_out:'Sold out',unknown_price:'Price not confirmed',minimum_price:'Minimum price only',
      source_changed:'Listing changed · recheck',unknown:'Availability unknown'}[c.state]||'Not confirmed';
    return `<article class="bw-event"><div class="bw-event-art bw-art-${i%3}" aria-hidden="true">${['✦','◒','↗'][i%3]}</div>
      <div class="bw-event-body"><span class="bw-tag">${label}</span><h3>${esc(c.title)}</h3>
      <p>${esc(bwDate(c.starts_at))} · ${esc(c.venue)}</p><strong>${esc(bwPrice(c))}</strong>
      <small>Checked ${esc(bwDate(c.checked_at))} (Berlin)</small>
      <div class="bw-actions"><a href="${esc(c.source_url)}" rel="noopener noreferrer" target="_blank">See source ↗</a>
      ${ready?`<button class="bw-primary" data-bw-choose="${esc(c.id)}">Tentative plan · ${c.quick_minutes??60} min</button>`:''}</div>
      ${!ready&&c.state==='reviewed'&&!closed?'<small>Outside this week or choose duration manually.</small>':''}
      ${c.source_conflict?`<p role="status">${esc(c.source_conflict)}</p>`:c.source_caveat?`<small>${esc(c.source_caveat)}</small>`:''}
      <small>Plans are tentative. Check source, registration and availability.</small>
      <details class="bw-card-more" data-bw-detail="card-${esc(c.id)}"><summary>More options</summary>
      <button class="bw-quiet" data-bw-remove="${esc(c.id)}">Remove listing</button></details></div></article>`;
  }).join('') || '<div class="bw-empty"><b>No checked listings match yet.</b><p>Try the official city calendars below, or pick a little idea.</p>' +
    '<p>No live search is connected.</p></div>';
}
function bwFeedMatch(c,d){
  return d.cards.find(saved=>saved.title===c.title&&saved.venue===c.venue&&saved.source_url===c.source_url&&
    new Date(saved.starts_at).valueOf()===new Date(c.windows[0].starts_at).valueOf());
}
function bwFeedWeekend(c){
  return c.windows.some(w=>{
    const start={starts_at:w.starts_at}, end={starts_at:new Date(new Date(w.ends_at).valueOf()-1).toISOString()};
    return [start,end].some(x=>bwWeekend(x)&&bwCurrentWeek(x));
  });
}
function bwFeedOptions(d){
  return (d.discovery?.items||[]).filter(c=>bwFilter==='all'||(bwFilter==='free'&&c.price_kind==='free')||
    (bwFilter==='weekend'&&bwFeedWeekend(c)));
}
function bwWindowLabel(w){
  const day=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Berlin',weekday:'short',day:'numeric',month:'short'});
  const clock=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Berlin',hour:'2-digit',minute:'2-digit'});
  const start=new Date(w.starts_at), end=new Date(w.ends_at);
  return day.format(start)===day.format(end)?day.format(start)+' · '+clock.format(start)+'–'+clock.format(end):
    bwDate(w.starts_at)+' – '+bwDate(w.ends_at);
}
function bwFeedCard(c,i,d,closed){
  const saved=bwFeedMatch(c,d);
  const label={listed:'Checked listing',stale:'Needs a fresh check',cancelled:'Cancelled',
    sold_out:'Sold out at last check',unknown:'Availability unknown'}[c.state]||'Not confirmed';
  const times=c.windows.map(w=>`<li>${esc(bwWindowLabel(w))}</li>`).join('');
  const canSave=c.save_card&&!saved&&!closed&&d.cards.length<3;
  return `<article class="bw-event"><div class="bw-event-art bw-art-${i%3}" aria-hidden="true">${['✦','◒','↗'][i%3]}</div>
    <div class="bw-event-body"><span class="bw-tag">${label}</span><h3>${esc(c.title)}</h3>
    <strong>${esc(bwPrice(c))}</strong><p class="bw-hook">${esc(c.hook)}</p>
    <p>${esc(c.venue)} · ${c.timing==='fixed'?'Event time':'Opening windows'}</p><ul class="bw-times">${times}</ul>
    <div class="bw-actions"><a href="${esc(c.source_url)}" target="_blank" rel="noopener noreferrer">See source ↗</a>
      ${canSave?`<button class="bw-primary" data-bw-feed-save="${esc(c.id)}">Save to my picks</button>`:''}</div>
    <p class="bw-caveat">${esc(c.caveat)} · Availability not guaranteed.</p><small>Checked ${esc(bwDate(c.checked_at))} (Berlin)
      ${c.freshness==='stale'&&c.state!=='stale'?' · needs recheck':''}</small>
    ${saved?'<small>Already in your picks below.</small>':canSave?'':c.save_card&&!closed&&d.cards.length>=3?
      '<small>Your three picks are full; nothing has been removed.</small>':'<small>Explore only · check details at the source.</small>'}</div></article>`;
}
function bwFeed(d,closed){
  const guide=d.discovery||{status:'off',items:[]};
  const cards=bwFeedOptions(d);
  const notices={off:'No curated feed configured. Browse the official sources or add your own listing.',
    unavailable:'Curated guide unavailable. Your saved picks and ideas are unchanged.',
    empty:'No upcoming curated listings. New suggestions can appear when the guide is refreshed.'};
  const description=guide.generated_at?`<p class="bw-feed-note">Updated ${esc(bwDate(guide.generated_at))} · curated, not live.</p>`:'';
  return `${description}<div class="bw-list">${cards.map((c,i)=>bwFeedCard(c,i,d,closed)).join('')||
    `<div class="bw-empty"><b>${notices[guide.status]||'No suggestions match this filter.'}</b></div>`}</div>`;
}
async function bwSaveFeed(id){
  const panel=document.getElementById('bw-content'),epoch=bwLifeEpoch;
  const stillHere=()=>bwLifeView==='discover'&&epoch===bwLifeEpoch&&panel&&
    document.getElementById('bw-content')===panel&&document.contains(panel);
  const c=bwState?.discovery?.items.find(row=>row.id===id);
  if(!stillHere()||!c||!c.save_card||c.state!=='listed'||!bwState.enabled||bwFeedMatch(c,bwState)||
    bwState.cards.length>=3||['done','skipped'].includes(bwState.quest?.status))return;
  try{
    const response=await fetch('/api/beyond',{cache:'no-store'});
    if(!stillHere())return;
    if(!response.ok)throw Error('Refresh unavailable');
    const fresh=await response.json(), latest=fresh.discovery?.items.find(row=>row.id===id);
    if(!stillHere())return;
    if(!fresh.enabled||!fresh.writable||!latest?.save_card||
      JSON.stringify(latest.save_card)!==JSON.stringify(c.save_card)||
      fresh.cards.length>=3||bwFeedMatch(latest,fresh)||['done','skipped'].includes(fresh.quest?.status)){
      await mountBeyond();if(stillHere())toast('The guide or your picks changed. Recheck before saving.');return;
    }
    bwState=fresh;bwAct('card_add',{card:latest.save_card});
  }catch{if(stillHere())toast('Could not recheck the listing. Nothing saved.');}
}
function bwDiscovery(d,closed){
  const filters=[['all','All options'],['free','Free'],['weekend','This weekend']];
  const modes=[['solo','Just me'],['with_friend','With a friend'],['optional_shared','With my girlfriend']];
  const idea=bwIdeas[bwSurprise%bwIdeas.length];
  const picks=(values,selected,kind)=>values.map(([k,label])=>`<button class="bw-pill" aria-pressed="${selected===k}" data-bw-${kind}="${k}">
    ${label}</button>`).join('');
  return `<div class="bw-heading"><div><span class="bw-kicker">GET OUT & EXPLORE</span><h3>Upcoming near you</h3></div>
    <button class="bw-quiet" data-bw-refresh>Reload curated guide</button></div>
    <div class="bw-pills" aria-label="Listing filters">${picks(filters,bwFilter,'filter')}</div>
    <div class="bw-pills" aria-label="Company preference">${picks(modes,bwMode,'mode')}</div>
    ${bwFeed(d,closed)}
    ${d.cards.length?`<div class="bw-heading"><h3>My saved picks (${d.cards.length}/3)</h3></div><div class="bw-list">${bwCards(d.cards,closed)}</div>`:""}
    <div class="bw-sources"><a href="https://www.bonn.de/veranstaltungskalender" target="_blank" rel="noopener noreferrer">City calendar ↗</a>
      <a href="https://www.stadt-koeln.de/leben-in-koeln/freizeit-natur-sport" target="_blank" rel="noopener noreferrer">Regional events ↗</a></div>
    ${closed?'':`<div class="bw-idea"><div class="bw-idea-symbol" aria-hidden="true">${idea.icon}</div>
      <div><span class="bw-kicker">LITTLE IDEA · NOT A LISTING</span><h3>${idea.label}</h3><p>${idea.sub}</p>
      <div class="bw-actions"><button class="bw-primary" data-bw-idea>Try this</button>
      <button class="bw-quiet" data-bw-surprise>Surprise me ↻</button></div></div></div>`}
    <div class="bw-manage">${d.cards.length<3?bwCardForm():''}</div>`;
}
function bwCardForm(){
  const prices=[['unknown','Unknown'],['free','Free'],['fixed','Exact'],['from','From']];
  const availability=[['unknown','Unknown'],['listed','Listed'],['cancelled','Cancelled'],['sold_out','Sold out']];
  return `<details data-bw-detail="add-listing"><summary>Add a checked listing (optional)</summary><div class="bw-form" data-bw-draft>
    <label for="bw-ctitle">Event title</label><input id="bw-ctitle" class="input" maxlength="100">
    <label for="bw-venue">Venue</label><input id="bw-venue" class="input" maxlength="100">
    <label for="bw-start">Start with UTC offset</label><input id="bw-start" class="input">
    <label for="bw-url">Public HTTPS listing URL (no query)</label><input id="bw-url" class="input" type="url">
    <label for="bw-checked">Actual checked time with UTC offset</label><input id="bw-checked" class="input">
    <label for="bw-price-kind">Price type</label><select id="bw-price-kind" class="input">${bwOption(prices,'unknown')}</select>
    <label for="bw-price">Price EUR if known</label><input id="bw-price" class="input" type="number" min="0" step="0.01">
    <label for="bw-availability">Availability</label><select id="bw-availability" class="input">${bwOption(availability,'unknown')}</select>
    <button class="btn" data-bw-focus="add-listing" onclick="bwAddCard()">Save checked listing</button></div></details>`;
}
function bwReflection(q){
  const reflections=[['','No reflection'],['enjoyed','Enjoyed'],['adjust','Adjust next time'],['rested','Rested'],['not_today','Not today']];
  const done=q.status==='planned'?'<button class="btn" data-bw-focus="finish-done" onclick="bwFinish(\'done\')">Done</button>':'';
  return `<label for="bw-reflect">One thought, if you like</label><select id="bw-reflect" data-bw-field class="input">${bwOption(reflections,'')}</select>
    <div class="chips">${done}<button class="btn" data-bw-focus="finish-skip" onclick="bwFinish('skipped')">Skip</button></div>`;
}
function bwActive(d,q,closed){
  const notice=d.event_state&&d.event_state!=='reviewed'?
    `<p role="status">Linked listing needs recheck: ${esc(d.event_state.replaceAll('_',' '))}. Nothing has been replaced.</p>`:'';
  return `${bwDiscovery(d,closed)}
    <div class="bw-myplan" id="bw-myplan"><span class="bw-kicker">YOUR LITTLE PLAN</span><h3>${esc(q.title||'Nothing pencilled in yet')}</h3>
    <p>${esc(q.status==='planned'?'Tentative plan':q.status||'Pick an idea, or make your own.')}
      ${q.scheduled_at?' · '+esc(bwDate(q.scheduled_at)):''}</p>${notice}
    ${closed?`<p>${esc(q.reflection||'')}</p>`:
      `<details class="bw-manual" data-bw-detail="plan"><summary>${q.status?'Edit my plan':'Make my own plan'}</summary>${bwForm(q,d.cards)}</details>
      <details class="bw-manual" data-bw-detail="invite"><summary>Invite someone (optional)</summary>
        <p>Copy a friendly message, then send it yourself whenever you want.</p>
        <button class="bw-quiet" data-bw-copy>Copy an invitation</button><p id="bw-copy-status" role="status"></p></details>
      <details class="bw-manual" data-bw-detail="finish"><summary>Finish or take a break</summary>${bwReflection(q)}</details>`}</div>`;
}
function bwCanReplace(){
  if(!bwState?.enabled||['done','skipped'].includes(bwState.quest?.status))return false;
  return !bwState.quest||confirm('Replace your current little plan?');
}
function bwQuickIdea(){
  if(!bwCanReplace())return;
  const i=bwIdeas[bwSurprise%bwIdeas.length];
  bwAct('plan',{quest:{status:'draft',title:i.title,mode:bwMode,capacity:'micro',minutes:15,budget_minor:0,
    place:i.place,scheduled_at:'',reflection:'',event_id:'',next_step:'choose_time'}});
}
function bwQuickEvent(id){
  const c=bwState.cards.find(x=>x.id===id);
  if(!c||c.state!=='reviewed'||!bwCurrentWeek(c)||c.title.length>80||c.venue.length>80||c.quick_minutes===null||!bwCanReplace())return;
  const minutes=c.quick_minutes??60,capacity=minutes>120?'stretch':'normal';
  bwAct('plan',{quest:{status:'planned',title:c.title,mode:bwMode,capacity,minutes,budget_minor:c.price_minor,
    place:c.venue,scheduled_at:c.starts_at,reflection:'',event_id:c.id,next_step:'check_source'}});
}
async function bwCopyInvite(){
  const out=document.getElementById('bw-copy-status');
  try{await navigator.clipboard.writeText('Hey, fancy doing something fun this week? I found a little idea we could try!');
    out.textContent='Copied. Send it yourself whenever you like.';}
  catch{out.textContent='Copy this: Hey, fancy doing something fun this week?';}
}
function bwBind(el){
  const bind=(attr,fn)=>el.querySelectorAll('[data-bw-'+attr+']').forEach(b=>b.onclick=()=>fn(b.getAttribute('data-bw-'+attr)));
  bind('remove',id=>bwAct('card_remove',{id}));bind('choose',bwQuickEvent);bind('feed-save',bwSaveFeed);
  bind('filter',k=>{bwFilter=k;bwRender(el,bwState);});bind('mode',k=>{bwMode=k;bwRender(el,bwState);});
  bind('refresh',()=>mountBeyond());bind('idea',bwQuickIdea);bind('surprise',()=>{bwSurprise++;bwRender(el,bwState);});
  bind('copy',bwCopyInvite);bind('enable',value=>bwAct('enable',{enabled:value==='true'}));
  bind('jump',()=>document.getElementById('bw-myplan')?.scrollIntoView());
  bind('review',()=>{
    const notice=document.getElementById('bw-plan-conflict');
    if(notice&&notice.hidden===false){
      notice.hidden=true;
      if(document.getElementById('bw-event')?.selectedIndex!==-1)bwGuideStatus('Plan reviewed. Save only when ready.');
      el.querySelectorAll('[data-bw-focus]').forEach(node=>{
        if(node.getAttribute('data-bw-focus')==='save-draft')node.focus({preventScroll:true});
      });
    }
  });
  const event=Array.from(el.querySelectorAll(bwDraftSelector)).find(node=>node.id==='bw-event');
  if(event)event.onchange=()=>{
    if(event.selectedIndex!==-1&&(!event.value||bwState?.cards.some(c=>c.id===event.value&&c.state==='reviewed'))){
      const out=document.getElementById('bw-guide-status');
      if(out?.textContent===bwRemovedSelection)bwGuideStatus(bwPlanConflict()?bwConflictMessage:'Listing choice updated.');
    }
  };
}
function bwWeekLabel(week){
  const first=new Date(week+'T00:00:00Z'), last=new Date(first);
  last.setUTCDate(last.getUTCDate()+6);
  const fmt=new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',day:'numeric',month:'short'});
  return fmt.format(first)+' – '+fmt.format(last);
}
// The snapshot exists only during this synchronous render, never across views or in storage.
const bwDraftSelector='[data-bw-draft] input[id],[data-bw-draft] select[id],[data-bw-field]';
const bwFocusAttrs=['data-bw-focus','data-bw-filter','data-bw-mode','data-bw-surprise','data-bw-refresh',
  'data-bw-idea','data-bw-copy','data-bw-jump','data-bw-remove','data-bw-choose','data-bw-feed-save','data-bw-enable','data-bw-review'];
function bwFocusKey(node){
  if(!node)return null;
  if(node.id)return ['id',node.id];
  if(node.tagName==='SUMMARY'&&node.parentElement?.hasAttribute('data-bw-detail'))
    return ['summary',node.parentElement.getAttribute('data-bw-detail')];
  for(const attr of bwFocusAttrs)if(node.hasAttribute?.(attr))return [attr,node.getAttribute(attr)];
  return null;
}
function bwGuideStatus(message){
  const out=document.getElementById('bw-guide-status');if(out)out.textContent=message;
}
const bwRemovedSelection='Your unsaved linked listing is no longer available. Choose another listing or a manual idea before saving.';
const bwConflictMessage='Your saved plan changed. Review the refreshed fields before saving your edits.';
const bwPlanFields=['status','title','mode','capacity','minutes','budget_minor','place','scheduled_at','reflection','event_id','next_step'];
const bwPlanInputIds=['bw-title','bw-mode','bw-capacity','bw-minutes','bw-budget','bw-place','bw-when','bw-event','bw-step','bw-reflect'];
function bwQuestKey(q){
  return JSON.stringify(q==null?null:bwPlanFields.map(key=>q[key]??null));
}
function bwPlanConflict(){
  return document.getElementById('bw-plan-conflict')?.hidden===false;
}
function bwCaptureDraft(el,questChanged=false){
  const fields=Array.from(el.querySelectorAll(bwDraftSelector)).filter(node=>{
    if(node.tagName==='SELECT'){
      const options=Array.from(node.options);
      return node.selectedIndex===-1||node.value!==(options.find(o=>o.defaultSelected)||options[0])?.value;
    }
    return node.value!==node.defaultValue;
  }).map(node=>[node.id,node.value,node.tagName==='SELECT'&&node.selectedIndex===-1]);
  const details=Array.from(el.querySelectorAll('details[data-bw-detail][open]')).map(node=>node.getAttribute('data-bw-detail'));
  const focus=el.contains?.(document.activeElement)?bwFocusKey(document.activeElement):null;
  const conflict=bwPlanConflict()||(questChanged&&fields.some(([id])=>bwPlanInputIds.includes(id)));
  return {fields,details,focus,conflict};
}
function bwRestoreDraft(el,d,draft){
  if(!draft)return;
  const fields=Array.from(el.querySelectorAll(bwDraftSelector));
  let removed=false;
  for(const [id,value,unselected] of draft.fields){
    const node=fields.find(n=>n.id===id);
    if(id==='bw-event'&&(unselected||(value&&!d.cards.some(c=>c.id===value&&c.state==='reviewed')))){
      if(node)node.selectedIndex=-1;
      removed=true;continue;
    }
    if(!node)continue;
    if(node.tagName==='SELECT'&&!Array.from(node.options).some(o=>o.value===value&&!o.disabled))continue;
    node.value=value;
  }
  for(const node of el.querySelectorAll('details[data-bw-detail]'))
    if(draft.details.includes(node.getAttribute('data-bw-detail')))node.open=true;
  if(draft.conflict){
    const notice=document.getElementById('bw-plan-conflict');
    if(notice){notice.hidden=false;bwGuideStatus(bwConflictMessage);}
    for(const node of el.querySelectorAll('details[data-bw-detail]'))
      if(node.getAttribute('data-bw-detail')==='plan')node.open=true;
  }
  if(draft.focus){
    const target=Array.from(el.querySelectorAll('button,input,select,summary')).find(node=>{
      const key=bwFocusKey(node);return key&&key[0]===draft.focus[0]&&key[1]===draft.focus[1];
    });
    if(target&&!target.disabled)target.focus({preventScroll:true});
  }
  if(removed)bwGuideStatus(bwRemovedSelection);
}
function bwRender(el,d,preserve=true,questChanged=false){
  const q=d.quest||{}, closed=['done','skipped'].includes(q.status);
  const draft=preserve&&d.enabled&&!closed&&d.writable&&!d.unavailable?bwCaptureDraft(el,questChanged):null;
  const retained=d.retained_prior_week?'<p role="status">Previous week data remains locally until you save or delete this week.</p>':'';
  el.innerHTML=`<div class="bw-top" data-bw-rendered><span>Local guide · ${esc(bwWeekLabel(d.week))}</span>
    ${d.enabled?(q.status?'<button class="bw-quiet" data-bw-jump>My little plan ↓</button>':''):
      '<button class="bw-primary" data-bw-enable="true">Turn on</button>'}</div>${retained}
    ${d.enabled?bwActive(d,q,closed):'<div class="bw-empty"><h3>A little room for joy.</h3><p>Turn this on whenever you feel like exploring.</p>' +
      '<p>No automatic reminders or invites.</p></div>'}
    <details class="bw-settings" data-bw-detail="settings"><summary>Privacy & controls</summary><p>No cross-device sync or automatic reminders in this view.</p>
    ${d.enabled?'<button class="bw-quiet" data-bw-enable="false">Turn off</button>':''}
    <button class="bw-quiet" data-bw-focus="delete" onclick="bwDelete()">Delete private week and listings</button></details>`;
  bwBind(el);bwRestoreDraft(el,d,draft);
}
let bwState=null;
async function mountBeyond(preserve=true){
  const el=document.getElementById('bw-content');if(!el || !WRITE_NONCE||bwLifeView!=='discover')return;
  const epoch=bwLifeEpoch,seq=++bwRefreshSeq;
  const stillHere=()=>bwLifeView==='discover'&&epoch===bwLifeEpoch&&seq===bwRefreshSeq&&
    document.getElementById('bw-content')===el&&document.contains(el);
  try {
    const r=await fetch('/api/beyond',{cache:'no-store'});if(!stillHere())return;
    if(!r.ok)throw Error('Unavailable');
    const d=await r.json();if(!stillHere())return;
    const keep=preserve&&bwState?.week===d.week&&bwState.enabled&&!['done','skipped'].includes(bwState.quest?.status);
    if(d.unavailable){
      bwState=null;el.textContent='Private chamber unavailable; nothing changed.';bwGuideStatus('');return;
    }
    if(!d.writable){
      bwState=null;el.textContent='This home is read-only for this chamber. A single authoritative private home is required; '+
        'cross-device sync is not configured.';
      bwGuideStatus('');return;
    }
    const questChanged=keep&&bwQuestKey(bwState.quest)!==bwQuestKey(d.quest);
    bwState=d;bwGuideStatus('Curated guide reloaded.');bwRender(el,d,keep,questChanged);
  }catch{
    if(!stillHere())return;
    if(preserve&&el.querySelector?.('[data-bw-rendered]')){
      bwGuideStatus('Could not reload the guide. Your unsaved edits are still here.');return;
    }
    bwState=null;el.textContent='Private chamber unavailable; retry in the live Cockpit.';bwGuideStatus('');
  }
}
const bwVal=id=>document.getElementById('bw-'+id)?.value??'';
const bwId=()=>crypto.randomUUID().replaceAll('-','');
async function bwAct(action,extra={}){
  if(!bwState)return;
  const epoch=bwLifeEpoch;bwRefreshSeq++;
  const d=await apiPost('/api/beyond',{action,week:bwState.week,revision:bwState.revision,op:bwId(),...extra},true);
  if(d&&epoch===bwLifeEpoch&&bwLifeView==='discover'){
    const el=document.getElementById('bw-content');
    if(el){bwState=null;el.textContent='Refreshing saved changes...';bwGuideStatus('');await mountBeyond(false);}
  }
}
function bwSave(status){
  if(bwPlanConflict()){toast(bwConflictMessage);return;}
  if(document.getElementById('bw-event')?.selectedIndex===-1){
    toast('Choose another listing or a manual idea before saving.');return;
  }
  if(status==='planned'&&bwVal('event')&&bwState.cards.find(c=>c.id===bwVal('event'))?.state!=='reviewed'){
    toast('Recheck the listing or choose a different idea before planning.');return;
  }
  bwAct('plan',{quest:{status,title:bwVal('title'),mode:bwVal('mode'),capacity:bwVal('capacity'),minutes:Number(bwVal('minutes')),
    budget_minor:Math.round(Number(bwVal('budget'))*100),place:bwVal('place'),scheduled_at:bwVal('when'),reflection:'',
    event_id:bwVal('event'),next_step:bwVal('step')}});
}
function bwFinish(status){if(bwPlanConflict()){toast(bwConflictMessage);return;}bwAct('finish',{status,reflection:bwVal('reflect')});}
function bwDelete(){if(confirm('Delete this private week and its listings?'))bwAct('delete');}
function bwAddCard(){
  const k=bwVal('price-kind');
  bwAct('card_add',{card:{title:bwVal('ctitle'),venue:bwVal('venue'),starts_at:bwVal('start'),source_url:bwVal('url'),
    checked_at:bwVal('checked'),price_kind:k,price_minor:k==='unknown'?null:k==='free'?0:Math.round(Number(bwVal('price'))*100),
    availability:bwVal('availability')}});
}
"""

BEYOND_CSS = r"""
.bw-life-switch{display:flex;gap:4px;border:1px solid var(--line);border-radius:14px;background:var(--paper);
  padding:4px;margin:0 0 12px;width:max-content;max-width:100%}
.bw-life-switch button{min-height:44px;min-width:116px;border:1px solid transparent;border-radius:10px;
  background:transparent;color:var(--text);font:650 .9rem var(--font-sans);padding:8px 18px;cursor:pointer}
.bw-life-switch button[aria-pressed=true]{background:#315f49;color:#fff}
.bw-life-switch button:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
@media(max-width:480px){.bw-life-switch{width:100%;margin-bottom:8px}.bw-life-switch button{flex:1;min-width:0;padding:7px 10px}}
.bw{margin-bottom:20px;--bw-accent:#315f49;--bw-pale:#eaf3dd;--bw-ink:#19392d;--bw-warm:#f9df9e}
.bw-hero{position:relative;display:grid;grid-template-columns:1fr 110px;gap:14px;align-items:center;
  padding:clamp(18px,4vw,36px);background:#dceccd;color:#19392d;border-radius:20px;overflow:hidden}
.card.bw .bw-hero h2{font-size:clamp(1.9rem,4vw,3.8rem)!important;font-weight:740!important;line-height:1.02!important;
  letter-spacing:-.045em;max-width:20ch;margin:10px 0;color:#19392d}
.bw-hero p{margin:0;max-width:42ch;font-size:1rem}.bw-kicker{display:block;font-size:.67rem;font-weight:800;letter-spacing:.13em}
.bw-sun{position:relative;display:grid;place-items:center;width:108px;height:108px;border-radius:50%;background:#f8cc71;
  color:#325f4a;transform:rotate(-12deg)}.bw-sun span{font-size:72px;line-height:1}.bw-sun i,.bw-sun b{position:absolute;
  border:1px solid #315f49;border-radius:50%;width:128px;height:128px}.bw-sun b{width:88px;height:88px}
.bw-top,.bw-heading,.bw-actions{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.bw-top{margin:10px 0 24px;font-size:.82rem}.card.bw .bw-heading h3,.card.bw .bw-myplan h3{font-size:1.35rem!important;margin:5px 0 8px;line-height:1.2}
.bw button,.bw input,.bw select,.bw a{min-height:44px}.bw button{font:inherit;font-weight:700;cursor:pointer}
.bw-primary,.bw-pill,.bw-quiet{border-radius:999px;padding:8px 15px;border:1px solid var(--line);background:transparent;color:var(--text)}
.bw-primary,.bw-pill[aria-pressed=true]{background:var(--bw-accent);color:#fff;border-color:var(--bw-accent)}
.bw-quiet{border-color:transparent;background:transparent;text-decoration:underline;text-underline-offset:3px}
.bw-pills{display:flex;gap:7px;flex-wrap:wrap;margin:8px 0}.bw-pill{font-size:.84rem!important}
.bw-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:12px;margin:12px 0}
.bw-event,.bw-empty,.bw-myplan,.bw-idea{border:1px solid var(--line);border-radius:16px;overflow:hidden}
.bw-event-art{height:64px;display:grid;place-items:center;font-size:2.5rem;background:#ffe5a7;color:#854628}
.bw-art-1{background:#dce9f4;color:#325675}.bw-art-2{background:#e2d9ec;color:#704d83}
.bw-event-body{padding:14px;overflow-wrap:anywhere}.card.bw .bw-event h3{font-size:1.15rem!important;line-height:1.2;margin:7px 0}
.bw-event p{margin:4px 0;font-size:.9rem}.bw-hook{font-weight:650}
.bw-times{list-style:none;padding:0;margin:6px 0;font-size:.8rem}.bw-times li{margin:2px 0}
.bw-feed-note,.bw-caveat{font-size:.8rem;opacity:.9}.bw-caveat{line-height:1.35}.bw-event small{display:block;margin:4px 0;font-size:.76rem}
.bw-tag{font-size:.69rem;font-weight:800;border:1px solid var(--line);border-radius:999px;padding:3px 8px}
.bw a{color:var(--blue);display:inline-flex;align-items:center;overflow-wrap:anywhere;font-weight:600}.bw-empty,.bw-myplan{padding:18px}
.bw-empty p,.bw-idea p,.bw-myplan p{margin:5px 0 10px}.bw-sources{display:flex;gap:16px;flex-wrap:wrap;margin-bottom:12px}
.bw-idea{display:grid;grid-template-columns:56px 1fr;gap:16px;padding:18px;background:var(--bw-pale);color:var(--bw-ink)}
.bw-idea-symbol{width:56px;height:56px;border-radius:14px;background:var(--bw-warm);display:grid;place-items:center;font-size:2rem;color:#315f49}
.card.bw .bw-idea h3{margin:6px 0;font-size:1.13rem;color:var(--bw-ink)}.bw-idea .bw-quiet{color:var(--bw-ink)}
.bw-myplan{margin-top:18px}.bw-manage,.bw-settings{font-size:.84rem;margin:12px 0}
.bw details summary{min-height:44px;display:list-item;padding:12px 0;cursor:pointer;font-weight:650}
.bw-card-more{font-size:.76rem}.bw-card-more summary{font-weight:550}.bw-manual{border-top:1px solid var(--line);margin-top:4px}
.bw-form{display:grid;gap:6px;max-width:560px;margin:12px 0}
.bw-form label{font-size:.875rem;font-weight:600}.bw-form input,.bw-form select{min-width:0;width:100%}
.bw button:focus-visible,.bw input:focus-visible,.bw select:focus-visible,.bw a:focus-visible,.bw summary:focus-visible{
  outline:2px solid var(--blue);outline-offset:3px}
@media(max-width:480px){.bw-hero{grid-template-columns:minmax(0,1fr) 68px;gap:7px;padding:14px}
 .card.bw .bw-hero h2{font-size:1.62rem!important}.bw-hero p{font-size:.87rem;line-height:1.35}
 .bw-top{margin:4px 0 5px;flex-wrap:nowrap}.bw-feed-note{font-size:.72rem;margin:5px 0}
 .bw-top span{font-size:.76rem}.bw-heading{display:grid;grid-template-columns:1fr auto;gap:4px}
 .bw-heading .bw-kicker{display:none}.card.bw .bw-heading h3{font-size:1.05rem!important}
 .bw-heading .bw-quiet{font-size:.76rem;padding:6px}.bw-pills{gap:4px;margin:4px 0}.bw-pill{padding:7px 9px;font-size:.73rem!important}
 .bw-event-art{height:28px;font-size:1.35rem}.bw-list{margin:8px 0}.bw-event-body{padding:12px}.bw-sun{width:64px;height:64px}
 .bw-sun span{font-size:44px}.bw-sun i{width:76px;height:76px}.bw-sun b{width:51px;height:51px}
 .bw-idea{grid-template-columns:44px minmax(0,1fr);gap:10px}.bw-idea-symbol{width:44px;height:44px}}
"""
