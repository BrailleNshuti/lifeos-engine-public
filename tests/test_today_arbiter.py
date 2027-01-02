"""Synthetic Today selection, factual date and no-mutation interaction contracts."""
import json
import shutil
import subprocess

import pytest
from lifeos import captureui, drillui, priorityui, projectfocusui, weeklyui

NODE = shutil.which('node')
pytestmark = pytest.mark.skipif(NODE is None, reason='Node.js needed for Today UI tests')
DAY = '2030-01-02'


def run(script, **overrides):
    data = {'as_of_date': DAY, 'tasks': [], 'applications': {}, 'plan_deadlines': [],
            'exam_radar': [], 'sprint': None, 'study_engine': {'due_count': 0},
            'capture': {'reminders': []}, 'life': {}, 'week': {}, 'goals': [],
            'weekly_hub': {'week': '2030-01-01', 'weeks': {'2030-01-01': []}}}
    data.update(overrides)
    prefix = '''const DATA = ''' + json.dumps(data) + ''';
    const RealDate=Date, now=new RealDate(2030,0,2,12);
    global.Date=class extends RealDate{constructor(...a){super(...(a.length?a:[now.getTime()]))} static now(){return now.getTime()}};
    const state = {tab:'today', checkin:'', plannedMin:35, timerSec:2100};
    const localStorage={getItem:()=>null,setItem:()=>{throw Error('unexpected device write')}};
    const window={localStorage};const document={addEventListener:()=>{},getElementById:()=>null};
    const esc=s=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
    const isoLocal=d=>[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
    function todayShape(c){return {gentle:c==='low-energy'}}
    function reviewCount(){return DATA.covered_recall?.total??DATA.study_engine.due_count}
    function studioTask(id){return DATA.tasks.find(t=>t.id===id)}
    const records={};function readStudioRecord(k){return records[k]||null}
    function render(){};function toast(){};function setTab(tab){state.tab=tab;}
    const posts=[];function apiPost(path,payload){posts.push([path,payload]);return new Promise(()=>{});}
    '''
    source = (prefix + captureui.CAPTURE_JS + weeklyui.WEEKLY_JS + projectfocusui.PROJECT_FOCUS_JS
              + drillui.DRILL_JS + priorityui.PRIORITY_JS)
    result = subprocess.run([NODE, '-'], input=source + script, capture_output=True, text=True, encoding='utf-8')
    assert result.returncode == 0, result.stderr[-2500:]
    return json.loads(result.stdout)


def test_today_neutral_without_work_and_rest_never_hides_dates():
    result = run('''const c=todayContext(now);console.log(JSON.stringify([c.chosen,todayMain(c)]));''')
    assert result[0] is None
    assert 'Nothing needs deciding' in result[1]
    assert 'id="today-main-action"' not in result[1]
    result = run('''let c=todayContext(now);state.todayOverride={date:c.localDate,rest:true,skipped:[]};c=todayContext(now);
      console.log(JSON.stringify([c.chosen,upcomingCard(c.entries,c)]));''',
                 tasks=[{'id': 'a', 'goal': 'Submit example', 'due': DAY, 'status': 'doing'}])
    assert result[0] is None
    assert 'Submit example' in result[1] and DAY in result[1]


def test_active_weekly_and_study_return_have_one_primary_and_dates_remain():
    result = run('''state.weeklyFocus={id:'w',week:'2030-01-01',ends:Date.now()+60000};state.timerRunning=true;
      let c=todayContext(now);const first=[c.chosen.kind,todayMain(c),upcomingCard(c.entries,c)];
      state.weeklyFocus.ends=Date.now()-1;c=todayContext(now);
      console.log(JSON.stringify([first,c.chosen.kind,todayMain(c)]));''',
                 tasks=[{'id': 'a', 'goal': 'Submit example', 'due': DAY, 'status': 'doing'}],
                 weekly_hub={'week': '2030-01-01', 'weeks': {'2030-01-01': [
                     {'id': 'w', 'title': 'Work', 'outcome': 'One result', 'status': 'open', 'minutes': 15}]}})
    first, second_kind, second_html = result
    assert first[0] == 'weekly-active' and second_kind == 'study-active'
    assert first[1].count('id="today-main-action"') == second_html.count('id="today-main-action"') == 1
    assert 'Submit example' in first[2]
    assert 'Record weekly proof' in second_html


def test_booked_exam_uses_details_and_small_day_does_not_infer_health():
    result = run('''let c=todayContext(now);const normal=c.chosen;state.checkin='low-energy';c=todayContext(now);
      console.log(JSON.stringify([normal,c.chosen,upcomingCard(c.entries,c)]));''',
                 exam_radar=[{'topic': 'Booked exam', 'date': DAY, 'kind': 'written-exam', 'status': 'booked'},
                             {'topic': 'Planning idea', 'date': DAY, 'kind': 'written-exam', 'status': 'target'}],
                 tasks=[{'id': 'a', 'goal': 'Submit example', 'due': DAY, 'status': 'doing'}],
                 week={'health': {'sleep_avg': 1, 'energy_avg': 1}})
    assert result[0]['kind'] == result[1]['kind'] == 'exam-today'
    assert result[0]['action'] == result[1]['action'] == 'exam'
    assert 'Confirmed assessment' in result[2] and 'Assessment target' in result[2]
    small = run('''state.checkin='low-energy';const c=todayContext(now);console.log(JSON.stringify(c.chosen));''',
                weekly_hub={'week': '2030-01-01', 'weeks': {'2030-01-01': [
                    {'id': 'w', 'title': 'Work', 'outcome': 'Proof', 'status': 'open', 'minutes': 90}]}})
    assert small is None


def test_swap_prunes_removed_candidates_and_rest_resets_next_day():
    result = run('''let c=todayContext(now);const initial=c.chosen.key;
      state.todayOverride={date:c.localDate,rest:false,skipped:[initial]}; c=todayContext(now);
      const swapped=c.chosen.key;DATA.tasks.shift();c=todayContext(now);const skipped=c.overrides.skipped;
      state.todayOverride.rest=true;c=todayContext(now);const rest=c.chosen;
      DATA.as_of_date='2030-01-03';c=todayContext(new Date(2030,0,3,12));
      console.log(JSON.stringify([initial,swapped,skipped,rest,c.chosen?.key,c.overrides.rest]));''',
                 tasks=[{'id': 'a', 'goal': 'One', 'due': DAY, 'status': 'doing'},
                        {'id': 'b', 'goal': 'Two', 'due': '2030-01-03', 'status': 'doing'}])
    assert result[0] != result[1] and result[2] == []
    assert result[3] is None and result[4] and result[5] is False


def test_date_mismatch_is_visible_and_blocks_new_dated_suggestions():
    result = run('''const c=todayContext(now);console.log(JSON.stringify([c.chosen,upcomingCard(c.entries,c)]));''',
                 as_of_date='2030-01-01', tasks=[{'id': 'a', 'goal': 'Submit example', 'due': DAY, 'status': 'doing'}])
    assert result[0] is None
    assert '2030-01-01' in result[1] and DAY in result[1] and 'Submit example' in result[1]


def test_selector_is_pure_and_preserves_known_order():
    result = run('''const candidates=[{key:'weekly',rank:60},{key:'exam',rank:10,days:0,tie:0},
      {key:'task',rank:10,days:0,tie:1},{key:'active',rank:0}];const before=JSON.stringify(candidates);
      const chosen=[chooseToday(candidates,{},'2030-01-02').key,
        chooseToday(candidates,{date:'2030-01-02',skipped:['active']},'2030-01-02').key,
        chooseToday(candidates,{date:'2030-01-02',rest:true},'2030-01-02')];
      console.log(JSON.stringify([chosen, JSON.stringify(candidates)===before]));''')
    assert result == [['active', 'exam', None], True]


def test_active_work_does_not_nominate_a_second_weekly_timer():
    result = run("""state.timerRunning=true;const c=todayContext(now);
      console.log(JSON.stringify(c.candidates.map(c=>c.action)));""",
                 weekly_hub={'week': '2030-01-01', 'weeks': {'2030-01-01': [
                    {'id': 'w', 'title': 'Work', 'outcome': 'Proof', 'status': 'open', 'minutes': 15}]}})
    assert result == ['study-return']


def test_booked_exam_action_targets_existing_dated_fact():
    result = run("""const c=todayContext(now);console.log(JSON.stringify([c.chosen.key,upcomingCard(c.entries,c)]));""",
                 exam_radar=[{'topic': 'Written example', 'date': DAY, 'kind': 'written-exam', 'status': 'confirmed'}])
    key, html = result
    assert 'data-date-key="' + key.replace('"', '&quot;') + '"' in html


def test_factual_classes_and_invalid_date_do_not_become_actions():
    result = run("""const c=todayContext(now);console.log(JSON.stringify([c.chosen,upcomingCard(c.entries,c)]));""",
                 tasks=[{'id': 'bad', 'goal': 'Impossible date', 'due': '2030-02-31', 'status': 'doing'}],
                 life={'classes': [{'date': DAY, 'what': 'Synthetic seminar'}]})
    assert result[0] is None
    assert 'Impossible date' not in result[1] and 'Synthetic seminar' in result[1]


def test_actual_exported_script_renders_and_routes_without_browser_storage_writes(tmp_path):
    """Generated entry-point JS executes with fake DOM services; not a visual browser test."""
    import datetime as dt
    import re
    from lifeos import clock, cockpit

    date = clock.today()
    (tmp_path / 'tasks').mkdir()
    for i, title, due in [(1, 'Submit checked example', date), (2, 'Prepare next example', date + dt.timedelta(days=1))]:
        (tmp_path / 'tasks' / f'T-fixture-{i}.md').write_text(
            f'---\nid: T-fixture-{i}\ngoal: {title}\nstatus: doing\nlevel: L2\ndue: {due}\n---\n', encoding='utf-8')
    (tmp_path / 'life').mkdir()
    (tmp_path / 'life' / 'classes.md').write_text(f'- {date} Fri: 10:00 Synthetic seminar\n', encoding='utf-8')
    html = cockpit.render_cockpit_html(tmp_path)
    before, script = html.rsplit('<script>', 1)
    code = script.split('</script>', 1)[0]
    host_ids = re.findall(r'\bid="([^"]+)"', before)
    prefix = 'const hostIds=' + json.dumps(host_ids) + ';const fixtureDate=' + json.dumps(str(date)) + ';\n' + '''
    const RealDate=Date;
    global.Date=class extends RealDate{constructor(...a){super(...(a.length?a:[fixtureDate+'T12:00:00']))}
      static now(){return new RealDate(fixtureDate+'T12:00:00').getTime()}};
    class FakeElement {
      constructor(id=''){this.id=id;this.tagName='DIV';this.innerHTML='';this.textContent='';this.dataset={};this.style={};
        this.className='';this.classList={toggle(){},add(){},remove(){},contains(){return false;}};}
      addEventListener(){} setAttribute(k,v){this[k]=v;} removeAttribute(k){delete this[k];}
      appendChild(){} append(){} remove(){} focus(){} scrollIntoView(){} matches(){return false;}
      querySelectorAll(){return [];} querySelector(){return null;} contains(){return false;}
      insertAdjacentHTML(where,html){this.innerHTML=where==='afterbegin'?html+this.innerHTML:this.innerHTML+html;}
    }
    const nodes=new Map(hostIds.map(id=>[id,new FakeElement(id)]));
    const document={getElementById:id=>nodes.get(id)||null,querySelectorAll:()=>[],querySelector:()=>null,
      body:new FakeElement('body'),head:new FakeElement('head'),documentElement:new FakeElement('html'),
      createElement:()=>new FakeElement(),addEventListener(){},activeElement:null};
    const storage=new Map();const localStorage={getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)};
    const sessionStorage={getItem:()=>null,setItem(){},removeItem(){}};
    const location={hash:'#today',protocol:'file:'};const history={replaceState(){}};
    const window={localStorage,location,matchMedia:()=>({matches:false,addEventListener(){}}),addEventListener(){},scrollTo(){},
      setTimeout,clearTimeout,setInterval:()=>0,clearInterval(){}};
    const addEventListener=()=>{};const requestAnimationFrame=f=>f();
    const fetch=async()=>{throw Error('network blocked in synthetic script smoke')};
    '''
    tail = '''
    const first=renderToday(), c1=todayContext();
    todayAdjust('swap'); const c2=todayContext();
    todayAdjust('rest');const c3=todayContext(), parked=renderToday();
    todayAdjust('undo');todayAdjust('undo');const c4=todayContext();
    todayActivate(c4.chosen.key);
    console.log(JSON.stringify({first:c1.chosen?.title,swapped:c2.chosen?.title,parked:c3.chosen,restored:c4.chosen?.title,
      primary:(first.match(/id="today-main-action"/g)||[]).length,parkedPrimary:(parked.match(/id="today-main-action"/g)||[]).length,
      order:[first.indexOf('aria-label="Next action"'),first.indexOf('aria-label="Upcoming"'),first.indexOf('aria-label="Capture"')],
      factsSurvive:parked.includes('Submit checked example')&&parked.includes('Synthetic seminar'),
      selectedTab:state.tab,route:location.hash,newStorage:Array.from(storage.keys())}));
    '''
    result = subprocess.run([NODE], input=prefix + code + tail, text=True, capture_output=True, encoding='utf-8')
    assert result.returncode == 0, result.stderr[-2500:]
    got = json.loads(result.stdout)
    assert got['first'] == got['restored'] == 'Submit checked example' and got['swapped'] == 'Prepare next example'
    assert got['parked'] is None and got['primary'] == 1 and got['parkedPrimary'] == 0
    assert got['order'] == sorted(got['order']) and got['order'][0] >= 0 and got['factsSurvive']
    assert got['selectedTab'] == 'projects' and 'T-fixture-1' in got['route'] and got['newStorage'] == []


def test_ongoing_choice_and_busy_grade_are_return_only_and_start_next_preserves_them():
    result=run("""state.drill={format:'choose',choice:{questions:[{qid:'q'}]},picks:{q:'B'},cresult:null,busy:false};
      let c=todayContext(now);const first=[c.chosen.kind,c.candidates.map(c=>c.action)];
      todayActivate(c.chosen.key);const returned=state.tab;
      startNext('sql','');const after=[state.drill.picks,state.drill.busy,posts.length];
      state.drill.busy=true;startNext('sql','');const busy=[state.drill.picks,state.drill.busy,posts.length];
      console.log(JSON.stringify([first,returned,after,busy]));""",
      sprint={'topic':'sql','date':'2030-01-03','days_left':1})
    assert result[0][0]=='drill-active' and 'sprint' not in result[0][1]
    assert result[1]=='drill' and result[2]==[{'q':'B'},False,0] and result[3]==[{'q':'B'},True,0]


def test_prepared_mission_exam_mock_and_typed_drill_return_without_starting_new():
    result=run("""state.sessionMission={track:'Example',skill:'Explain'};let c=todayContext(now);const mission=c.chosen.kind;
      startNext('sql','');const missionPosts=posts.length;state.sessionMission=null;
      state.examSession={index:0,questions:[{id:'one'}]};c=todayContext(now);const exam=c.chosen.kind;
      todayActivate(c.chosen.key);const examReturn=state.tab;state.examSession=null;
      state.mock={sheet:{id:'paper'},result:null};c=todayContext(now);const mock=c.chosen.kind;
      todayActivate(c.chosen.key);const mockReturn=state.tab;state.mock=null;
      state.drill={format:'choose',made:{questions:[{id:'t'}]},result:null,choice:null,busy:false};
      c=todayContext(now);const typed=c.chosen.kind;todayActivate(c.chosen.key);
      console.log(JSON.stringify([mission,missionPosts,exam,examReturn,mock,mockReturn,typed,state.drill.format,posts.length]));""",
      sprint={'topic':'sql','date':'2030-01-03','days_left':1})
    assert result==['study-active',0,'exam-active','exam','mock-active','mock','drill-active','type',0]


def test_booked_today_precedes_overdue_ordinary_task_but_preserves_fact():
    result=run("""const c=todayContext(now);console.log(JSON.stringify([c.chosen.kind,upcomingCard(c.entries,c)]));""",
      tasks=[{'id':'late','goal':'Old due item','due':'2029-12-29','status':'doing'}],
      exam_radar=[{'topic':'Written example','date':DAY,'kind':'written-exam','status':'booked'}])
    assert result[0]=='exam-today' and 'Old due item' in result[1]


def test_recall_cta_sets_recall_mode_without_resetting_state():
    result=run("""state.practiceMode='verify';state.recallId='original';const c=todayContext(now);
      todayActivate(c.chosen.key);console.log(JSON.stringify([state.tab,state.practiceMode,state.recallId,posts.length]));""",
      study_engine={'due_count':2})
    assert result==['practice','recall','original',0]


def test_same_date_skipped_recall_stays_skipped_when_queue_temporarily_empty():
    result=run("""let c=todayContext(now);state.todayOverride.skipped.push(c.chosen.key);DATA.study_engine.due_count=0;
      c=todayContext(now);const empty=c.chosen;DATA.study_engine.due_count=4;c=todayContext(now);
      const skipped=c.chosen;todayAdjust('undo');c=todayContext(now);
      console.log(JSON.stringify([empty,skipped,c.chosen.kind]));""",study_engine={'due_count':2})
    assert result==[None,None,'recall']


def test_backend_confirmed_sittings_independent_of_top_ten_practice_radar(tmp_path, monkeypatch):
    import datetime as dt
    from lifeos import clock, cockpit

    monkeypatch.setattr(clock,'today',lambda:dt.date.fromisoformat(DAY))
    (tmp_path/'life').mkdir()
    targets=[f'- {DAY} | target-example-{i} | project | 3 | target' for i in range(10)]
    booked=f'- {DAY} | booked-unlisted-example | written-exam | 1 | booked'
    (tmp_path/'life'/'exams.md').write_text('\n'.join(targets+[booked,booked])+'\n',encoding='utf-8')
    data=cockpit.build_cockpit_data(tmp_path)
    assert len(data['exam_radar'])==10 and data['sprint'] is None
    assert [r['topic'] for r in data['confirmed_sittings']]==['booked-unlisted-example']
    result=run('''const c=todayContext(now);console.log(JSON.stringify([c.chosen.kind,c.chosen.title,upcomingCard(c.entries,c)]));''',
               **data)
    assert result[:2]==['exam-today','booked-unlisted-example'] and 'Confirmed assessment' in result[2]
    recorded=data['confirmed_sittings'][0]
    dedup=run('''const c=todayContext(now);console.log(JSON.stringify(c.entries.filter(r=>r.confirmed).length));''',
              confirmed_sittings=[recorded],exam_radar=[recorded])
    assert dedup==1


def test_chosen_task_does_not_repeat_the_same_open_button_in_dates():
    result=run('''const c=todayContext(now);console.log(JSON.stringify(upcomingCard(c.entries,c)));''',
      tasks=[{'id':'a','goal':'First fact','due':DAY,'status':'doing'},
             {'id':'b','goal':'Other fact','due':'2030-01-03','status':'doing'}])
    assert 'First fact' in result and 'data-task="a"' not in result and 'data-task="b"' in result


def test_day_requests_ignore_older_same_date_and_leaving_today():
    from lifeos import cockpit_page
    page=cockpit_page.COCKPIT_HTML_TEMPLATE
    start=page.index('let todayDayRequest=') if 'let todayDayRequest=' in page else page.index('function reopenTodayWeek(')
    code=page[start:page.index('function dayPanel()',start)]
    tab=page[page.index('function showTab('):page.index('function setTab(')]
    prefix='''const state={tab:'today'};let renders=0, focus=0;const deferred=[];
      function render(){renders++} function bwResetLife(){}
      const window={scrollTo(){}};const document={getElementById:()=>({focus(){focus++}}),querySelector:()=>null};
      const fetch=()=>new Promise(resolve=>deferred.push(resolve));
      function reply(i,date,marker){deferred[i]({ok:true,json:async()=>({date,marker})})}
    '''
    tail='''(async()=>{const a=showDay('2030-01-01'),b=showDay('2030-01-02'),newest=showDay('2030-01-01');
      reply(2,'2030-01-01','newest');await newest;reply(0,'2030-01-01','oldest');await a;
      reply(1,'2030-01-02','middle');await b;const winner=state.day.marker;
      const away=showDay('2030-01-03');showTab('learning');showTab('today');const before=renders;
      reply(3,'2030-01-03','late');await away;console.log(JSON.stringify([winner,renders-before,state.day?.marker??null]));})()'''
    r=subprocess.run([NODE],input=prefix+code+tab+tail,text=True,capture_output=True,encoding='utf-8')
    assert r.returncode==0,r.stderr[-2500:]
    assert json.loads(r.stdout)==['newest',0,None]


def test_refresh_does_not_focus_a_different_primary_action_with_same_dom_id():
    from lifeos import cockpit_page
    page=cockpit_page.COCKPIT_HTML_TEMPLATE; code=page[page.index('function render(){'):page.index('function renderView(){')]
    prefix='''const state={tab:'today'},focused=[];const id='today-main-action';
      const old={id,tagName:'BUTTON',dataset:{key:'task-a'},matches:()=>true};
      const next={id,tagName:'BUTTON',dataset:{key:'task-b'},focus:()=>focused.push('action-b')};
      const heading={focus:()=>focused.push('heading')};let changed=false;
      const document={activeElement:old,querySelectorAll:()=>[changed?next:old],
        getElementById:x=>x===id?next:x==='today-main-heading'?heading:null};
      const draftKey=e=>e.id;function renderView(){changed=true}
    '''
    r=subprocess.run([NODE],input=prefix+code+'\nrender();console.log(JSON.stringify(focused));',text=True,capture_output=True)
    assert r.returncode==0,r.stderr[-2500:]
    assert json.loads(r.stdout)==['heading']
