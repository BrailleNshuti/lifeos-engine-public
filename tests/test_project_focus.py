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
  projectHref('https://user:pass@example.test/report'),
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
