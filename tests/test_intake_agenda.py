import json
import shutil
import subprocess

import pytest

from lifeos import applications, buildui, weeklyui


def js(source):
    if not shutil.which("node"):
        pytest.skip("Node is needed for Cockpit interactions.")
    return subprocess.check_output(["node", "-e", source], text=True)


def test_comparison_does_not_infer_completion_date_or_transcript_acceptance():
    targets = applications.intake_targets([
        dict(intake="2028-04", goal="Spring", math_gap="6 ECTS", application_item="Alpha programme", ur="Pending"),
        dict(intake="2028-10", goal="Fall", proof_deadline="2028-09-10", proof_source="Programme letter"),
    ])
    data = {"profile": {"masters_intakes": targets}, "applications": {"rows": [
        {"item": "Alpha programme", "kind": "masters", "date": "2027-12-01", "status": "todo"},
        {"item": "Other", "kind": "masters", "date": "2028-06-02", "status": "todo"},
    ]}}
    source = buildui.BUILD_JS.split("function mastersDesk(){",1)[1].split("function renderProjectChamber",1)[0]
    html = js("const esc=String, DATA="+json.dumps(data)+";function mastersDesk(){"+source+"console.log(mastersDesk())")
    assert "2027-12-01" in html and "2028-06-02" not in html
    assert "6 ECTS" in html and "Unverified" in html and "UR transcript" in html and "WIT transcript" not in html
    assert "2028-09-10" in html and "Completion proof deadline" in html
    assert '<th scope="row">Math gap</th>' in html
    assert 'aria-label="Compare target intakes" tabindex="0"' in html
    assert applications.intake_targets(None) == []


def test_agenda_filter_survives_view_state_reset():
    source = weeklyui.WEEKLY_JS.split("const AGENDA_FILTERS=",1)[1].split("function weeklyReview(){",1)[0]
    script = """
let state={}, record=null;
const render=()=>{}, writeStudioRecord=(key,row)=>record=row, readStudioRecord=()=>record,
weekRow=(row)=>'<li>'+row.id+'</li>';
"""
    script += "const AGENDA_FILTERS="+source+"""
setAgendaFilter('carried');
state={};
console.log(weeklyAgenda([{status:'open',id:'open-unique'},{status:'carried',id:'carried-unique'}], '2027-01-04'));
"""
    html = js(script)
    assert 'id="week-agenda-carried" type="button" class="chip" aria-pressed="true"' in html
    assert "carried-unique" in html and "open-unique" not in html
