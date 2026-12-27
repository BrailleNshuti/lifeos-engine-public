"""Private-only Life Beyond Work UI, no state in static HTML or browser storage."""

BEYOND_JS = r"""
function beyondPanel(){
  const initial=typeof WRITE_NONCE !== 'undefined' && WRITE_NONCE ? 'Loading private chamber...' :
    'Open the live private Cockpit to use this chamber. No plans are embedded in saved exports.';
  return `<section class="card bw"><span class="eyebrow">A life beyond work</span><h2>One little adventure</h2>
    <p>Choose something for yourself this week. Rest and skipping count as choices, not failures.</p>
    <div id="bw-content" aria-live="polite">${initial}</div></section>`;
}
function bwOption(list,v){return list.map(([k,label])=>`<option value="${esc(k)}" ${k===v?'selected':''}>${esc(label)}</option>`).join('');}
function bwForm(q, cards){
  const modes=[['solo','Solo'],['with_friend','With a friend'],['optional_shared','Optional shared activity']];
  const capacities=[['rest','Rest'],['micro','Micro · free / ≤30 min'],['normal','Normal · ≤120 min'],['stretch','Stretch · ≤240 min']];
  const steps=[['choose_time','Choose a time'],['check_source','Check source'],['prepare','Prepare one thing'],['go','Go'],['rest','Rest']];
  const fields=(id,label,value,type='text')=>`<label for="bw-${id}">${label}</label>
    <input class="input" id="bw-${id}" type="${type}" value="${esc(value||'')}" maxlength="80">`;
  const titles=['Walk','Museum idea','Coffee or tea','Read for pleasure','Rest this week','Creative activity',
    'Music or film','Cooking','Visit a public place'];
  const places=[['','Not specified'],...['Outdoors','At home','Public venue','Nearby area'].map(x=>[x,x])];
  const events=[['','Manual idea'],...cards.filter(c=>c.state==='reviewed').map(c=>[c.id,c.title]),
    ...(q.event_id&&!cards.some(c=>c.id===q.event_id&&c.state==='reviewed')?[[q.event_id,'Recheck previously linked event']]:[])];
  return `<div class="bw-form"><label for="bw-title">Generic activity</label>
    <select class="input" id="bw-title">${bwOption(titles.map(x=>[x,x]),q.title||'Walk')}</select>
    <label for="bw-mode">Mode</label><select class="input" id="bw-mode">${bwOption(modes,q.mode||'solo')}</select>
    <label for="bw-capacity">Capacity</label><select class="input" id="bw-capacity">${bwOption(capacities,q.capacity||'micro')}</select>
    ${fields('minutes','Duration in minutes',q.minutes??15,'number')}${fields('budget','Maximum budget (EUR)',(q.budget_minor||0)/100,'number')}
    <label for="bw-place">General place category</label><select class="input" id="bw-place">${bwOption(places,q.place||'')}</select>
    ${fields('when','Time with offset, e.g. 2027-01-02T15:00:00+01:00',q.scheduled_at)}
    <label for="bw-event">Curated event (optional)</label><select class="input" id="bw-event">${bwOption(events,q.event_id||'')}</select>
    <label for="bw-step">Tiny next action</label><select class="input" id="bw-step">${bwOption(steps,q.next_step||'choose_time')}</select>
    <div class="chips"><button class="btn" onclick="bwSave('draft')">Save draft</button><button class="btn" onclick="bwSave('planned')">Plan</button>
    </div></div>`;
}
function bwPrice(c){
  return c.price_kind==='unknown'?'Price unknown':c.price_kind==='from'?'From €'+(c.price_minor/100).toFixed(2):
    c.price_kind==='free'?'Free':'€'+(c.price_minor/100).toFixed(2);
}
function bwCards(cards){
  return cards.map(c=>`<div class="bw-event"><b>${esc(c.title)}</b><p>${esc(c.venue)} · ${esc(c.starts_at)}</p>
    <p>${esc(c.state.replaceAll('_',' '))} · ${bwPrice(c)}</p><p>Checked: ${esc(c.checked_at)}</p>
    <a href="${esc(c.source_url)}" rel="noopener noreferrer" target="_blank">Public listing</a>
    <button class="chip" data-bw-remove="${esc(c.id)}">Remove</button></div>`).join('') ||
    '<p>No curated events yet. Try a short walk, a free museum idea or rest. Ideas are not scheduled events.</p>';
}
function bwCardForm(){
  const prices=[['unknown','Unknown'],['free','Free'],['fixed','Exact'],['from','From']];
  const availability=[['unknown','Unknown'],['listed','Listed'],['cancelled','Cancelled'],['sold_out','Sold out']];
  return `<details><summary>Add a curated listing (verify yourself first)</summary><div class="bw-form">
    <label for="bw-ctitle">Event title</label><input id="bw-ctitle" class="input" maxlength="100">
    <label for="bw-venue">Venue</label><input id="bw-venue" class="input" maxlength="100">
    <label for="bw-start">Start with UTC offset</label><input id="bw-start" class="input">
    <label for="bw-url">Public HTTPS listing URL (no query)</label><input id="bw-url" class="input" type="url">
    <label for="bw-checked">Actual checked time with UTC offset</label><input id="bw-checked" class="input">
    <label for="bw-price-kind">Price type</label><select id="bw-price-kind" class="input">${bwOption(prices,'unknown')}</select>
    <label for="bw-price">Price EUR if known</label><input id="bw-price" class="input" type="number" min="0" step="0.01">
    <label for="bw-availability">Availability</label><select id="bw-availability" class="input">${bwOption(availability,'unknown')}</select>
    <button class="btn" onclick="bwAddCard()">Save checked listing</button></div></details>`;
}
function bwReflection(q){
  const reflections=[['','No reflection'],['enjoyed','Enjoyed'],['adjust','Adjust next time'],['rested','Rested'],['not_today','Not today']];
  const done=q.status==='planned'?'<button class="btn" onclick="bwFinish(\'done\')">Done</button>':'';
  return `<label for="bw-reflect">Private reflection</label><select id="bw-reflect" class="input">${bwOption(reflections,'')}</select>
    <div class="chips">${done}<button class="btn" onclick="bwFinish('skipped')">Skip</button></div>`;
}
function bwActive(d,q,closed){
  const notice=d.event_state&&d.event_state!=='reviewed'?
    `<p role="status">Linked listing needs recheck: ${esc(d.event_state.replaceAll('_',' '))}. Nothing has been replaced.</p>`:'';
  const plan=closed?`<p>${esc(q.title)} · ${esc(q.reflection||'No reflection')}</p>`:bwForm(q,d.cards);
  return `<p><b>${esc(q.status||'No plan yet')}</b></p>${notice}${plan}${closed?'':bwReflection(q)}
    <h3>Curated options (${d.cards.length}/3)</h3>${bwCards(d.cards)}${d.cards.length<3?bwCardForm():''}`;
}
let bwState=null;
async function mountBeyond(){
  const el=document.getElementById('bw-content');if(!el || !WRITE_NONCE)return;
  try {
    const r=await fetch('/api/beyond',{cache:'no-store'});if(!r.ok)throw Error('Unavailable');
    const d=await r.json();if(!document.contains(el))return;bwState=d;
    if(d.unavailable){el.textContent='Private chamber unavailable; nothing changed.';return;}
    if(!d.writable){
      el.textContent='This home is read-only for this chamber. A single authoritative private home is required; cross-device sync is not configured.';
      return;
    }
    const q=d.quest||{}, closed=['done','skipped'].includes(q.status);
    const retained=d.retained_prior_week?'<p role="status">Previous week data remains locally until you save or delete this week.</p>':'';
    el.innerHTML=`<p>Week of ${esc(d.week)} · private single-home mode; no cross-device sync or automatic reminders.</p>${retained}
      <button class="btn" onclick="bwAct('enable',{enabled:${!d.enabled}})">${d.enabled?'Turn off':'Turn on'}</button>
      ${d.enabled?bwActive(d,q,closed):''}<button class="chip" onclick="bwDelete()">Delete private week and listings</button>`;
    el.querySelectorAll('[data-bw-remove]').forEach(b=>b.onclick=()=>bwAct('card_remove',{id:b.dataset.bwRemove}));
  }catch{el.textContent='Private chamber unavailable; retry in the live Cockpit.';}
}
const bwVal=id=>document.getElementById('bw-'+id)?.value||'';
const bwId=()=>crypto.randomUUID().replaceAll('-','');
async function bwAct(action,extra={}){
  if(!bwState)return;
  const d=await apiPost('/api/beyond',{action,week:bwState.week,revision:bwState.revision,op:bwId(),...extra},true);
  if(d)await mountBeyond();
}
function bwSave(status){
  bwAct('plan',{quest:{status,title:bwVal('title'),mode:bwVal('mode'),capacity:bwVal('capacity'),minutes:Number(bwVal('minutes')),
    budget_minor:Math.round(Number(bwVal('budget'))*100),place:bwVal('place'),scheduled_at:bwVal('when'),reflection:'',
    event_id:bwVal('event'),next_step:bwVal('step')}});
}
function bwFinish(status){bwAct('finish',{status,reflection:bwVal('reflect')});}
function bwDelete(){if(confirm('Delete this private week and its listings?'))bwAct('delete');}
function bwAddCard(){
  const k=bwVal('price-kind');
  bwAct('card_add',{card:{title:bwVal('ctitle'),venue:bwVal('venue'),starts_at:bwVal('start'),source_url:bwVal('url'),
    checked_at:bwVal('checked'),price_kind:k,price_minor:k==='unknown'?null:k==='free'?0:Math.round(Number(bwVal('price'))*100),
    availability:bwVal('availability')}});
}
"""

BEYOND_CSS = r"""
.bw{margin-bottom:20px}.bw h2,.bw h3{margin-top:12px}.bw-form{display:grid;gap:6px;max-width:560px;margin:12px 0}
.bw-form label{font-size:.875rem;font-weight:600}.bw-form input,.bw-form select,.bw button{min-height:44px}
.bw-event{border-top:1px solid var(--line);padding:12px 0;overflow-wrap:anywhere}.bw-event p{margin:4px 0}.bw a{overflow-wrap:anywhere}
.bw button:focus-visible,.bw input:focus-visible,.bw select:focus-visible,.bw a:focus-visible{outline:2px solid var(--blue);outline-offset:3px}
"""
