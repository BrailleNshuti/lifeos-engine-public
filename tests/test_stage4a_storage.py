"""Stage 4A browser-storage and write-receipt regressions, synthetic render entry point."""
import json
import re
import shutil
import subprocess

import pytest

from lifeos import cockpit

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="Node.js unavailable")


def run_page(home, tail, *, live=False, storage_mode="denied"):
    html = cockpit.render_cockpit_html(home, write_nonce="synthetic-nonce" if live else "")
    before, script = html.rsplit("<script>", 1)
    code = script.split("</script>", 1)[0]
    host = re.findall(r'\bid="([^"]+)"', before)
    prefix = "const hostIds=" + json.dumps(host) + ";" + """
class Node{
 constructor(id=''){this.id=id;this.tagName='DIV';this.innerHTML='';this.textContent='';this.dataset={};
 this.style={};this.className='';this.classList={toggle(){},add(){},remove(){},contains(){return false}}}
 addEventListener(){} setAttribute(k,v){this[k]=v} removeAttribute(k){delete this[k]}
 appendChild(){} append(){} remove(){} focus(){} scrollIntoView(){} matches(){return false}
 querySelectorAll(){return []} querySelector(){return null} contains(){return false}
 insertAdjacentHTML(where,html){this.innerHTML=where==='afterbegin'?html+this.innerHTML:this.innerHTML+html}
}
const nodes=new Map(hostIds.map(id=>[id,new Node(id)]));
const document={getElementById:id=>nodes.get(id)||null,querySelectorAll:()=>[],querySelector:()=>null,
 body:new Node('body'),head:new Node('head'),documentElement:new Node('html'),
 createElement:()=>new Node(),addEventListener(){},activeElement:null};
const map=new Map(),sessionMap=new Map();let writes=0,posts=0,lastBody=null,mode=STORAGE_MODE;
const storageFor=(m)=>({getItem:k=>m.get(k)||null,setItem:(k,v)=>{if(mode==='quota')throw Error('quota');
 writes++;m.set(k,v)},removeItem:k=>{if(mode==='quota')throw Error('quota');m.delete(k)}});
if(mode==='corrupt'){map.set('lifeos_reply_draft_v1','{broken');sessionMap.set('lifeos_drafts_v1','[bad');}
const getStore=m=>{if(mode==='denied')throw Error('storage denied');return storageFor(m)};
Object.defineProperty(globalThis,'localStorage',{configurable:true,get:()=>getStore(map)});
Object.defineProperty(globalThis,'sessionStorage',{configurable:true,get:()=>getStore(sessionMap)});
const location={hash:'#today',protocol:PROTOCOL};const history={replaceState(){}};
const window={location,matchMedia:()=>({matches:false,addEventListener(){}}),addEventListener(){},scrollTo(){},
 setTimeout,clearTimeout,setInterval:()=>0,clearInterval(){}};
Object.defineProperty(window,'localStorage',{get:()=>getStore(map)});
const addEventListener=()=>{};const requestAnimationFrame=f=>f();
const setInterval=()=>0,clearInterval=()=>{};
let response=async()=>{throw Error('network failed');};
const fetch=async(p,o)=>{if(o?.method==='POST'){posts++;lastBody=o;return response(p,o)}
 throw Error('version check unavailable')};
const field=(id,value,key='')=>{let el=new Node(id);el.tagName='TEXTAREA';el.type='textarea';el.value=value;
 if(key)el.dataset.draftKey=key;nodes.set(id,el);return el};
"""
    prefix = prefix.replace("STORAGE_MODE", json.dumps(storage_mode)).replace("PROTOCOL", json.dumps("http:" if live else "file:"))
    result = subprocess.run(["node"], input=prefix + code + tail, text=True, capture_output=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr[-2500:]
    return json.loads(result.stdout)


def test_denied_storage_boot_and_gentle_day(demo):
    r = run_page(demo, """
const markup=renderToday(); saveCheckin('low-energy'); toggleTheme();
console.log(JSON.stringify({markup:markup.includes('today-main'),gentle:state.checkin,toast:nodes.get('toast').textContent,writes}));
""")
    assert r["markup"] and r["gentle"] == "low-energy" and not r["writes"]


def test_snapshot_post_never_contacts_backend(demo):
    r = run_page(demo, """
(async()=>{let result=await apiPost('/api/task',{sentence:'fixture'});
console.log(JSON.stringify({result,posts,message:nodes.get('toast').textContent}))})();
""", storage_mode="ok")
    assert r["result"] is None and r["posts"] == 0 and "saved copy" in r["message"]


def test_acknowledgment_exact_form_and_unknown_failure(demo):
    r = run_page(demo, """
(async()=>{
let a=field('t-sentence','A valid sentence'),b=field('unrelated','A valid sentence'),c=field('fragment','valid sentence');
for(const f of [a,b,c])draftSave(f);
response=async()=>({ok:true,status:200,json:async()=>({ok:true,path:'tasks/T-1.md'})});
await apiPost('/api/task',{sentence:a.value,level:'L2'},false,['t-sentence']);
const after={...state.drafts}, sent=lastBody.headers['X-LifeOS-Nonce'];
a.value='Another task';draftSave(a);response=async()=>{throw Error('lost response')};
const unknown=await apiPost('/api/task',{sentence:a.value},false,['t-sentence']);
const pending={...state.drafts},message=nodes.get('toast').textContent;
response=async()=>({ok:false,status:403,json:async()=>({error:'Local cockpit authorization required.'})});
await apiPost('/api/task',{sentence:a.value},false,['t-sentence']);const rejected=nodes.get('toast').textContent;
console.log(JSON.stringify({after,pending,message,rejected,unknown,sent,posts}))})();
""", live=True, storage_mode="ok")
    assert r["after"] == {"unrelated": "A valid sentence", "fragment": "valid sentence"}
    assert r["pending"]["t-sentence"] == "Another task"
    assert "Could not confirm" in r["message"] and "retry" in r["message"]
    assert "Not saved" in r["rejected"] and r["sent"] == "synthetic-nonce"
    assert r["posts"] == 3 and r["unknown"] is None


def test_quota_and_draft_edit_during_ack(demo):
    r = run_page(demo, """
(async()=>{
let a=field('t-sentence','First');draftSave(a);
const scope=draftScope();let finish;
response=()=>new Promise(resolve=>finish=resolve);
const pending=apiPost('/api/task',{sentence:a.value},false,['t-sentence']);
a.value='Second';draftSave(a);
finish({ok:true,status:200,json:async()=>({ok:true,path:'tasks/T-1.md'})});
await pending;
console.log(JSON.stringify({scope,draft:state.drafts['t-sentence'],value:a.value}));
})();
""", live=True, storage_mode="quota")
    assert "Temporary" in r["scope"] and r["draft"] == r["value"] == "Second"


def test_invalid_ack_and_generic_400_preserve_input(demo):
    r = run_page(demo, """
(async()=>{
const a=field('t-sentence','A valid sentence');draftSave(a);
response=async()=>({ok:true,status:200,json:async()=>({})});
const invalid=await apiPost('/api/task',{sentence:a.value},false,['t-sentence']);
const missing=nodes.get('toast').textContent;
response=async()=>({ok:false,status:400,json:async()=>({error:'Invalid or unsafe request.'})});
await apiPost('/api/task',{sentence:a.value},false,['t-sentence']);
const ambiguous=nodes.get('toast').textContent;
response=async()=>({ok:false,status:400,json:async()=>({error:'A task needs a sentence.'})});
await apiPost('/api/task',{sentence:a.value},false,['t-sentence']);
console.log(JSON.stringify({invalid,missing,ambiguous,validation:nodes.get('toast').textContent,drafts:state.drafts}));
})();
""", live=True, storage_mode="ok")
    assert r['invalid'] is None and 'Could not confirm' in r['missing'] and 'Could not confirm' in r['ambiguous']
    assert 'Not saved: A task needs a sentence' in r['validation'] and r['drafts']['t-sentence'] == 'A valid sentence'


def test_corrupt_storage_reply_and_active_blank_preserved(demo):
    r = run_page(demo, """
let a=field('reply-draft','Saved reply'),b=field('reply-context','Context');
saveReplyDraft();const saved=nodes.get('toast').textContent;
a.value='';draftSave(a);restoreReplyDraft();const blank=a.value;
mode='quota';a.value='Temporary text';draftSave(a);saveReplyDraft();
const temporary=nodes.get('toast').textContent;restoreReplyDraft();
console.log(JSON.stringify({saved,blank,temporary,value:a.value,posts}));
""", storage_mode="corrupt")
    assert 'saved on this device' in r['saved'] and r['blank'] == ''
    assert 'temporary in this tab' in r['temporary'] and r['value'] == 'Temporary text' and r['posts'] == 0


def test_quota_legacy_grocery_remains_temporary_and_separate_device(demo):
    a = run_page(demo, """
DATA.life={gym:{},schedule:[],meals:[],groceries:[{item:'Fixture oats',done:false}],classes:[]};
toggleGrocery(0);const checked=renderLife();
console.log(JSON.stringify({checked:checked.includes('1 of 1 bought'),label:checked.includes('Temporary in this tab'),writes,posts}));
""", storage_mode="quota")
    b = run_page(demo, """
DATA.life={gym:{},schedule:[],meals:[],groceries:[{item:'Fixture oats',done:false}],classes:[]};
const fresh=renderLife();console.log(JSON.stringify({checked:fresh.includes('1 of 1 bought'),posts}));
""", storage_mode="ok")
    assert a == {'checked': True, 'label': True, 'writes': 0, 'posts': 0}
    assert b == {'checked': False, 'posts': 0}


def test_pulse_ack_only_clears_its_submitted_field(demo):
    r = run_page(demo, """
(async()=>{
const a=field('p-answer','First answer'),b=field('unrelated','First answer');draftSave(a);draftSave(b);
response=async()=>({ok:true,status:200,json:async()=>({ok:true,line:'synthetic'})});
await submitPulse();const first={...state.drafts},cleared=a.value;
a.value='Second answer';draftSave(a);let finish;
response=()=>new Promise(resolve=>finish=resolve);const pending=submitPulse();
a.value='New unsent answer';draftSave(a);finish({ok:true,status:200,json:async()=>({ok:true,line:'synthetic'})});
await pending;console.log(JSON.stringify({first,cleared,draft:state.drafts['p-answer'],value:a.value}));
})();
""", live=True, storage_mode="ok")
    assert r['first'] == {'unrelated': 'First answer'} and r['cleared'] == ''
    assert r['draft'] == r['value'] == 'New unsent answer'


def test_feedback_without_recorded_attempt_is_not_a_saved_grade(demo):
    r = run_page(demo, """
(async()=>{
response=async()=>({ok:true,status:200,json:async()=>({ok:true,question_id:'fixture',recorded:false,evaluation:{},answer:'reference'})});
const feedback=await apiPost('/api/study/submit',{question_id:'fixture',response:'synthetic answer'});
const first=nodes.get('studio-sync').textContent;
response=async()=>({ok:true,status:200,json:async()=>({ok:true,question_id:'fixture',recorded:true,evaluation:{},answer:'reference',attempt:{question_id:'fixture'}})});
const recorded=await apiPost('/api/study/submit',{question_id:'fixture',response:'synthetic answer'});
const second=nodes.get('studio-sync').textContent;
console.log(JSON.stringify({feedback,recorded,first,second}));
})();
""", live=True, storage_mode="ok")
    assert r['feedback']['recorded'] is False and 'not recorded' in r['first'] and 'Saved' not in r['first']
    assert r['recorded']['recorded'] is True and r['second'] == 'Saved locally'


def test_form_double_tap_only_posts_once(demo):
    r = run_page(demo, """
(async()=>{
const area=field('q-area','study'),hours=field('q-hours','1'),note=field('q-note','Fixture note');draftSave(hours);draftSave(note);
const jobs=[];response=()=>new Promise(resolve=>jobs.push(resolve));
const first=submitHours(),second=submitHours();
const count=jobs.length;jobs.forEach(resolve=>resolve({ok:true,status:200,json:async()=>({ok:true,line:'synthetic'})}));
await Promise.all([first,second]);console.log(JSON.stringify({posts,count}));})();
""", live=True, storage_mode="ok")
    assert r == {'posts': 1, 'count': 1}


def test_bare_ok_without_task_receipt_and_failed_draft_clear(demo):
    r = run_page(demo, """
(async()=>{
const a=field('t-sentence','A valid sentence');draftSave(a);
response=async()=>({ok:true,status:200,json:async()=>({ok:true})});
const malformed=await apiPost('/api/task',{sentence:a.value},false,['t-sentence']);
const retained=state.drafts['t-sentence'];
response=async()=>({ok:true,status:200,json:async()=>({ok:true,path:'tasks/T-1.md'})});
mode='quota';await apiPost('/api/task',{sentence:a.value},false,['t-sentence']);
console.log(JSON.stringify({malformed,retained,after:state.drafts,stored:sessionMap.get('lifeos_drafts_v1'),status:nodes.get('studio-sync').textContent}));})();
""", live=True, storage_mode="ok")
    assert r['malformed'] is None and r['retained'] == 'A valid sentence'
    assert r['after'] == {} and 'A valid sentence' in r['stored']
    assert 'Saved locally' in r['status'] and 'older draft may remain' in r['status']


def test_quick_exam_double_tap_advances_once_and_never_reuses_previous_answer(demo):
    r = run_page(demo, """
(async()=>{
const session={run:'fixture',questions:[{id:'q1',prompt:'First'},{id:'q2',prompt:'Second'}],index:0,started:Date.now()};
state.examSession=session;state.examResults=[];
const firstKey='quick-exam:fixture:0:q1',a=field('exam-answer','First complete answer',firstKey);draftSave(a);
const jobs=[];response=()=>new Promise(resolve=>jobs.push(resolve));
const first=submitExamAnswer(),second=submitExamAnswer();
const count=jobs.length;jobs.forEach(resolve=>resolve({ok:true,status:200,json:async()=>({ok:true,question_id:'q1',answer:'reference',recorded:false,evaluation:{}})}));
await Promise.all([first,second]);const next=renderExam();
console.log(JSON.stringify({posts,count,index:session.index,results:state.examResults.map(r=>r.question_id),drafts:state.drafts,next}));})();
""", live=True, storage_mode="ok")
    assert r['posts'] == r['count'] == r['index'] == 1 and r['results'] == ['q1']
    assert r['drafts'] == {} and 'quick-exam:fixture:1:q2' in r['next'] and 'Second' in r['next']


def test_drill_seed_and_choice_inflight_protect_draft_and_attempt(demo):
    r = run_page(demo, """
(async()=>{
const d=state.drill;const q={id:'q1',type:'sql',topic:'fixture',prompt:'Prompt one'};
d.made={kind:'quiz',subject:'sql',seed:123,questions:[q]};
const old=renderDrill(), oldKey=old.match(/data-draft-key="([^"]+)"/)?.[1];
let a=field('ans-q1','SELECT 1',oldKey||'');draftSave(a);
d.made={kind:'quiz',subject:'sql',seed:456,questions:[{...q,prompt:'Prompt two'}]};
const current=renderDrill(), newKey=current.match(/data-draft-key="([^"]+)"/)?.[1];
a=field('ans-q1','SELECT 2',newKey||'');draftSave(a);
const jobs=[];response=()=>new Promise(resolve=>jobs.push(resolve));
const first=gradeDrill(),second=gradeDrill(),count=jobs.length;
jobs.splice(0).forEach(resolve=>resolve({ok:true,status:200,json:async()=>({seed:456,score:1,total:1,percent:100,items:[{id:'q1',ok:true}]})}));
await Promise.all([first,second]);
d.choice={questions:[{qid:'choice1',proof:'fixture'}]};d.picks={choice1:'A'};d.cresult=null;
const c1=gradeChoice(),c2=gradeChoice(),choiceCount=jobs.length;
jobs.splice(0).forEach(resolve=>resolve({ok:true,status:200,json:async()=>({kind:'choice',score:1,total:1,items:[{qid:'choice1',ok:true}]})}));
await Promise.all([c1,c2]);console.log(JSON.stringify({oldKey,newKey,count,choiceCount,posts,drafts:state.drafts}));})();
""", live=True, storage_mode="ok")
    assert r.get('oldKey') and r.get('newKey') and r['oldKey'] != r['newKey']
    assert r['count'] == r['choiceCount'] == 1 and r['posts'] == 2
    assert r['drafts'] == {r['oldKey']: 'SELECT 1'}


def test_known_capture_weekly_and_generation_shapes(demo):
    r = run_page(demo, """
const validCapture=postAcknowledged('/api/capture',{action:'add'},{ok:true,result:'- fixture'});
const invalidCapture=postAcknowledged('/api/capture',{action:'add'},{ok:true});
const clearCapture=postAcknowledged('/api/capture',{action:'clear'},{ok:true,result:null});
const validWeekly=postAcknowledged('/api/weekly',{action:'prove',id:'w1'},{ok:true,result:{id:'w1'}});
const invalidWeekly=postAcknowledged('/api/weekly',{action:'prove',id:'w1'},{ok:true,result:{id:'w2'}});
const validPaper=postAcknowledged('/api/study/exam',{}, {ok:true,exam_id:'fixture',exam_path:'reviews/exam.md',key_path:'key.md'});
const invalidPaper=postAcknowledged('/api/study/exam',{}, {ok:true,exam_id:'fixture',exam_path:'reviews/exam.md'});
const d={made:{kind:'quiz',subject:'sql',seed:123},generation:'one'};
const a=drillDraftKey(d,'q1');d.generation='two';const b=drillDraftKey(d,'q1');
console.log(JSON.stringify({validCapture,invalidCapture,clearCapture,validWeekly,invalidWeekly,validPaper,invalidPaper,distinct:a!==b}));
""", storage_mode="ok")
    assert r == {'validCapture': True, 'invalidCapture': False, 'clearCapture': True, 'validWeekly': True,
                 'invalidWeekly': False, 'validPaper': True, 'invalidPaper': False, 'distinct': True}
