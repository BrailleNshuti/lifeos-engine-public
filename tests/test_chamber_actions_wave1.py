"""Synthetic action-first Applications and Direction-to-Plan regression tests."""
import json
import re
import shutil
import subprocess

import pytest
from lifeos import cockpit, radarui, buildui, navui

NODE = pytest.mark.skipif(shutil.which('node') is None, reason='Node required')
ESC = """const esc=value=>String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));"""


def run(script):
    p = subprocess.run(['node', '-'], input=script, capture_output=True, encoding='utf-8', timeout=20)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def ledger():
    rows = [dict(application_id=f'fictional-{i}', company=f'Fictional employer {i:03d}', role='Data intern',
                 status='offer' if i == 159 else 'submitted', confirmed=True, goal_verified=True,
                 submitted_at='2030-01-02T09:00:00+01:00', submission_evidence='receipt:fictional',
                 events=[dict(kind='submitted', at='2030-01-02T09:00:00+01:00', evidence='receipt:fictional',
                              note='Original evidence <kept>' if i == 159 else '')]) for i in range(160)]
    return dict(status='ready', source='local', rows=rows, confirmed=160,
                goals=dict(verified=160, today=0, week=160, campaign_status='inactive', daily_target=0, weekly_target=0))


def page_script(demo, data, state='{}'):
    page = cockpit.render_cockpit_html(demo)
    assert radarui.RADAR_JS in page
    return (ESC + f'const DATA={json.dumps(data)},state={state};' +
            "function applicationOpen(s){return !['done','rejected','offer','withdrawn','submitted'].includes(s)};"
            'const deadlineLabel=d=>d+" days";' + radarui.RADAR_JS)


@NODE
def test_deadlines_first_initial_history_bounded_and_full_history_filterable(demo):
    data = dict(job_applications=ledger(), applications={'rows': [
        dict(item='Fictional deadline', kind='job', status='in progress', date='2030-01-03', days_left=1, next='Check portal'),
        dict(item='Fictional past deadline', kind='job', status='submitted', date='2029-01-03', days_left=-365)]})
    script = page_script(demo, data) + """
    const first=renderApplications();state.jobQuery='employer 159';const query=renderApplications();
    state.jobQuery='';state.jobStatus='offer';const offer=renderApplications();
    console.log(JSON.stringify([first,query,offer]));
    """
    first, query, offer = run(script)
    assert first.index('Open deadlines') < first.index('Job applications')
    assert first.count('<details class="rd-row') == 12
    assert 'Fictional employer 159' not in first and 'Fictional past deadline' in first
    assert 'Showing 12 of 160' in first and 'Show 12 more' in first
    assert 'Fictional employer 159' in query and 'Fictional employer 000' not in query
    assert 'Original evidence &lt;kept&gt;' in query and 'Original evidence <kept>' not in query
    assert 'Fictional employer 159' in offer and 'Fictional employer 000' not in offer


@NODE
def test_missing_goal_counters_not_invented_and_feedback_typed(demo):
    data = {'job_applications': {'status':'ready','source':'local','rows':[]}}
    out = run(page_script(demo, data) + "console.log(JSON.stringify(renderJobApplications()));")
    assert 'Goal settings unavailable' in out and 'Verified submissions: unavailable' in out
    assert '0 / 150' not in out and '0 / 1000' not in out


@NODE
def test_paging_preserves_selected_history_and_focuses_first_new_result(demo):
    data = {'job_applications': ledger()}
    script = page_script(demo, data) + """
    let active='',openRows=[],html='';const status={textContent:''};
    const body={querySelectorAll:()=>openRows,set innerHTML(value){html=value}};
    const document={getElementById(id){return id==='job-results'?body:id==='job-result-status'?status:{focus(){active=id}}}};
    openRows=[{isConnected:true,open:true,dataset:{jobId:'fictional-0'}}];
    jobMore();const page2=[html,active,status.textContent];
    jobFind('employer 159');const narrowed=html;
    openRows=[];jobFind('');const restored=html;
    const rows=DATA.job_applications.rows;
    rows.push(rows.shift());const reordered=[jobListBody(),jobResultSummary()];
    console.log(JSON.stringify([page2,narrowed,restored,reordered]));
    """
    page2, narrowed, restored, reordered = run(script)
    assert 'Showing 24 of 160' in page2[2] and page2[1] == 'job-summary-fictional-12'
    assert 'Fictional employer 000' not in narrowed and 'Fictional employer 159' in narrowed
    assert re.search(r'data-job-id="fictional-0"\s+open\b', restored)
    # A refreshed ledger can reorder a selected row out of the first page.
    # Keep that explicitly opened detail available without dumping all history.
    assert 'Showing 13 of 160' in reordered[1]
    assert re.search(r'data-job-id="fictional-0"\s+open\b', reordered[0])
    assert reordered[0].count('<details class="rd-row') == 13


@NODE
def test_search_is_not_a_persisted_task_draft(demo):
    page = cockpit.render_cockpit_html(demo)
    assert navui.NAV_JS in page
    draft_ok = re.search(r'function draftOk\(.*?\n.*?}\s*', page, re.S).group(0)
    result = run("const draftKey=f=>f.dataset?.draftKey||f.id;" + draft_ok + """
       console.log(JSON.stringify([draftOk({id:'job-query',dataset:{noDraft:'true'},tagName:'INPUT',type:'search'}),
       draftOk({id:'t-sentence',dataset:{},tagName:'INPUT',type:'text'})]));
    """)
    assert result == [False, True]


@NODE
def test_direction_proof_opens_real_composer_preserves_draft_without_submit(demo):
    page = cockpit.render_cockpit_html(demo)
    assert buildui.BUILD_JS in page
    tasks = re.search(r'function renderTasks\(\).*?\n}\n', page, re.S).group(0)
    script = ESC + """
    const DATA={tasks:[{id:'sample',goal:'Existing task',status:'doing',lane:'study',level:'L1'}]};
    const state={tab:'build',lane:'all',status:'all'}, projectStages=['draft'];
    const projectRead=()=>({stage:'draft'}), projectFocusForm=()=>'';
    let panel,field,saves=[],focus=0,notices=[],submits=0,restored='';
    const toast=msg=>notices.push(msg),draftSave=f=>saves.push(f.value);
    function setTab(t){state.tab=t;const html=renderTasks();panel={open:html.match(/<details class="card quiet-details"[^>]*><summary>New task/)[0].includes('open')};
      field={value:restored,focus(){if(panel.open)focus++},closest(){return panel;}};}
    const document={getElementById(id){return id==='t-sentence'?field:id==='task-composer'?panel:null;}};
    """ + tasks + buildui.BUILD_JS + """
    planEvidence('Proof to draft');const first=[panel.open,field.value,focus,saves.slice()];
    state.tab='build';restored='Existing unsaved draft';planEvidence('Must not replace');
    console.log(JSON.stringify([first,[panel.open,field.value,focus,saves,notices,submits]]));
    """
    first, second = run(script)
    assert first == [True, 'Proof to draft', 1, ['Proof to draft']]
    assert second[:4] == [True, 'Existing unsaved draft', 2, ['Proof to draft']]
    assert second[4] and second[5] == 0
