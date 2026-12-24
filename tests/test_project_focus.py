import json
import shutil
import subprocess

import pytest

from lifeos.projectfocusui import PROJECT_FOCUS_JS


def run_js(script):
    if not shutil.which("node"):
        pytest.skip("node is required for work card interaction tests")
    return json.loads(subprocess.check_output(
        ["node", "-e", PROJECT_FOCUS_JS + script], text=True,
    ))


def test_project_links_preserve_anchor_and_reject_unsafe_protocols():
    assert run_js("""
console.log(JSON.stringify([
  projectHref('https://example.test/report#evaluation'),
  projectHref('javascript:alert(1)'),
  projectHref('https://user:' + 'pass@example.test/report'),
  projectHref('file:///somewhere')
]));
""") == ["https://example.test/report#evaluation", "", "", ""]


def test_project_stage_requires_prior_evidence():
    assert run_js("""
console.log(JSON.stringify([
  projectValidate({stage:'draft',evidence:{}}),
  projectValidate({stage:'submitted',evidence:{ready:'Checked against brief'}}),
  projectValidate({stage:'graded',evidence:{ready:'Check',submitted:'Receipt',graded:'Feedback'}})
]));
""") == ["", "Add evidence for: submitted. Nothing was changed.", ""]


def test_project_clock_choices_stay_on_same_task():
    assert run_js("""
const rows={'project_focus_pin':{id:'p'}, 'project_focus_p':{
  minutes:12, step12:'Outline', step25:'Draft', step50:'Verify'
}};
function readStudioRecord(key){return rows[key];}
function writeStudioRecord(key,row){rows[key]=row;}
const el={dataset:{project:'p',minutes:'50'},closest:()=>({
  querySelectorAll:()=>[], querySelector:()=>({})
})};
const tasks=[{id:'other',status:'doing'},{id:'p',status:'doing'}];
const first=projectStep(projectRead(projectActive(tasks).id));
projectChoose(el);
console.log(JSON.stringify([first,projectStep(projectRead('p')),projectActive(tasks).id]));
""") == ["Outline", "Verify", "p"]


def test_work_brief_uses_selected_outcome_and_omits_links_and_other_data():
    got = run_js("""
console.log(JSON.stringify(projectBrief(
  {goal:'Evaluate report',done_when:'Check metrics at https://private.test/report',route:'INTERNAL_ROUTE'},
  {minutes:25,step12:'WRONG_SIZE',step25:'Add one evaluation row',step50:'ALSO_WRONG_SIZE',
   artifact:'https://private.test/artifact',brief:'https://private.test/brief',
   checkpoint:'Open at evaluation',evidence:{ready:'PRIVATE_EVIDENCE'}}
)));
""")
    assert "Add one evaluation row" in got and "Open at evaluation" in got
    assert "Check metrics at [link omitted]" in got and "DRAFT" in got
    assert all(term not in got for term in ("private.test", "WRONG_SIZE", "INTERNAL_ROUTE", "PRIVATE_EVIDENCE"))


def test_work_brief_falls_back_to_selected_visible_text():
    got = run_js("""
const DATA={tasks:[{id:'one',goal:'First task'},{id:'two',goal:'Other task'}]};
const navigator={clipboard:{writeText:async()=>{throw Error('denied');}}};
const field={focus(){this.focused=true;},select(){this.selected=true;}};
const details={querySelector:()=>field};
const status={};
const section={querySelector:s=>s==='[data-brief-preview]'?details:status};
function readStudioRecord(){return {step25:'Run check'};}
projectCopyBrief({dataset:{project:'one'},closest:()=>section}).then(()=>{
  console.log(JSON.stringify([details.open,field.selected,field.value,status.textContent]));
});
""")
    assert got[:2] == [True, True]
    assert "First task" in got[2] and "Other task" not in got[2]
    assert "manual copy" in got[3]
