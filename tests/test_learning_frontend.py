"""Learning home: one career mission, honest progress, proof receipt, and resume."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from lifeos import cockpit_page, learnui, navui


pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def page_functions(start, end, module=cockpit_page):
    source = Path(module.__file__).read_text(encoding="utf-8")
    return source[source.index(start):source.index(end)]


def run(js):
    result = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stderr
    return result.stdout


def sample_data():
    return {
        "learning": {"focus_tasks": [], "mastery_pct": 38, "study_hours": 2.5, "german_hours": 1},
        "study_engine": {"source_count": 47, "due_count": 4, "attempt_count": 31,
                         "trust_counts": {"verified": 7, "trusted": 2, "grounded": 6},
                         "streak": {"current": 3, "longest": 8, "active_days_7": 4,
                                    "nudge": "One recall keeps today active."}},
        "career_direction": {"weakest_track": "AI Engineering", "tracks": [
            {"title": "Data Engineering", "evidence_pct": 68, "proved": 3, "total": 5,
             "next_skill": "SQL", "next_proof": "Tune one measured query"},
            {"title": "ML Engineering", "evidence_pct": 52, "proved": 2, "total": 5,
             "next_skill": "Statistics", "next_proof": "Explain confidence intervals"},
            {"title": "AI Engineering", "evidence_pct": 34, "proved": 1, "total": 5,
             "next_skill": "Model evaluation", "next_proof": "Build a golden evaluation set"},
        ]},
    }


def test_covered_code_handoff_reads_shared_progress_without_a_write():
    courses = [{"code": "itm", "name": "IT Project Management", "kind": "Session", "official": "MOD404",
                "status": "slides only; questions not mapped", "units": [
                    {"number": "1", "covered": True, "command": "itm 1"},
                    {"number": "2", "covered": False, "command": "itm 2"},
                ]}]
    result = json.loads(run(f"""
const esc=String; const courses={json.dumps(courses)};
const view={{elements:{{command:{{value:'itm 2'}},result:{{}}}}}};
const copied=[]; const navigator={{clipboard:{{writeText:async cmd=>{{copied.push(cmd);}}}}}};
{learnui.LEARN_JS}
copyCoverageCode(view).then(()=>console.log(JSON.stringify({{html:coverageCodes(courses),copied,result:view.elements.result.textContent}})));
"""))
    assert 'Covered: 1' in result["html"]
    assert 'value="itm 1"' not in result["html"]
    assert 'ITM · Session 2 (slides)' in result["html"]
    assert result["copied"] == ["itm 2"]
    assert result["result"] == "Copied itm 2. Send it in Telegram to record the unit."


def test_coverage_distinguishes_known_zero_from_unavailable():
    courses = [
        {"code": "db", "name": "Database", "kind": "Unit", "status": "recall eligible",
         "units": [], "progress": {"done": 0, "total": 7, "percent": 0}},
        {"code": "itm", "name": "Project Management", "kind": "Session", "status": "slides only",
         "units": [], "progress": {"done": 1, "total": 6, "percent": 17}},
        {"code": "cv", "name": "Computer Vision", "kind": "Unit", "status": "questions not mapped",
         "units": [], "progress": None},
    ]
    html = run(f"const esc=String; {learnui.LEARN_JS}\nconsole.log(coverageCodes({json.dumps(courses)}));")
    assert "0/7 mapped textbook units · 0%" in html
    assert "1/6 slide sessions · 17%" in html
    assert "Coverage unavailable" in html
    assert html.count("<progress ") == 2
    assert "not exam readiness" in html


def test_checkpoint_panel_separates_studied_from_quiz_eligible():
    data = {"state": "repair then retry", "best": 80, "threshold": 90, "unit2_covered": True, "unit2_eligible": False}
    html = run(f"const esc=String; {learnui.LEARN_JS}\nconsole.log(coverageCheckpoint({json.dumps(data)}));")
    assert "Best 80/100" in html and "90/100 required" in html
    assert "Unit 2: studied. Recall is locked." in html
    assert "/checkpoint" in html


def render_learning(data=None, state=None):
    functions = page_functions("function renderLearning(", "function renderPractice()")
    state = state or {"timerSec": 1500, "plannedMin": 25, "timerRunning": False, "checkin": "",
                      "sessionReceipt": None, "sessionTopic": ""}
    return run(f"""
const DATA={json.dumps(data or sample_data())};const state={json.dumps(state)};
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;').replace(/'/g,'&#39;');
const studioTask=()=>null;const clip=(s,n)=>s.slice(0,n);const examRadar=()=>"";const areaOptions=()=>'';const document={{getElementById:()=>null}};const setTab=()=>{{}};const setSessionLength=()=>{{}};
{learnui.LEARN_JS}
recallDesk=()=>"<div>Recall desk</div>";
{functions}
console.log(renderLearning());
""")


def test_learning_home_leads_with_recall_and_keeps_career_mission_disclosed():
    html = render_learning()
    assert "Today’s career mission" in html
    assert "AI Engineering" in html and "Model evaluation" in html
    assert "Build a golden evaluation set" in html
    assert "Start 25-minute proof sprint" in html and "startCareerMission()" in html
    assert html.index("Recall desk") < html.index("Career practice") < html.index("Today’s career mission")


def test_low_energy_days_offer_a_smaller_contract_without_changing_the_goal():
    html = render_learning(state={"timerSec": 600, "plannedMin": 10, "timerRunning": False,
                                  "checkin": "low-energy", "sessionReceipt": None, "sessionTopic": ""})
    assert "Start 10-minute gentle proof" in html
    assert "Build a golden evaluation set" in html


def test_learning_home_shows_track_progress_and_the_evidence_pipeline():
    html = render_learning()
    for label, value in (("Data Engineering", 68), ("ML Engineering", 52), ("AI Engineering", 34)):
        assert label in html and f'aria-label="{label} evidence {value}%"' in html and f'value="{value}"' in html
    for value, label in ((47, "Sources"), (9, "Verified"), (31, "Attempts"), (4, "Due now")):
        assert f">{value}<" in html and label in html


def test_learning_home_escapes_career_data_and_has_an_empty_state():
    data = sample_data()
    data["career_direction"]["tracks"][2].update(title="<img src=x onerror=alert(1)>",
                                                    next_proof="Ship <script>alert(1)</script>")
    data["career_direction"]["weakest_track"] = data["career_direction"]["tracks"][2]["title"]
    html = render_learning(data)
    assert "<img" not in html and "<script" not in html and "&lt;img" in html and "&lt;script" in html
    data["career_direction"] = {"tracks": [], "weakest_track": ""}
    empty = render_learning(data)
    assert "Choose your next proof" in empty and "Open the knowledge map" in empty


def test_finishing_a_sprint_creates_a_receipt_and_can_queue_the_next_move():
    career = learnui.LEARN_JS
    actions = page_functions("async function finishStudySession(", "function markRecall(")
    output = run(f"""
const DATA={json.dumps(sample_data())};const state={{timerSec:600,plannedMin:25,timerRunning:true,sessionReceipt:null,sessionMission:{{track:"AI Engineering",skill:"Model evaluation"}},drafts:{{}}}};
const fields={{'session-topic':{{value:'Model evaluation'}},'session-proof':{{value:'Built a golden set'}},'receipt-next':{{value:'Measure false positives on 20 examples'}}}};
const document={{getElementById:id=>fields[id]||null}};const window={{_timerInt:1}};const clearInterval=()=>{{}};
const draftKey=el=>el.id;const clearDraft=()=>{{}};const render=()=>{{}};const toast=()=>{{}};const refreshState=async()=>true;
const studioTick=()=>{{}};const studioSave=()=>{{}};const studioUpdateClock=()=>{{}};const writeStudioRecord=()=>{{}};
const calls=[];const apiPost=async(path,payload)=>{{calls.push([path,payload]);return {{ok:true,line:'saved',path:'tasks/demo.md'}};}};
{career}{actions}
(async()=>{{await finishStudySession();await queueTomorrowMove();console.log(JSON.stringify({{receipt:state.sessionReceipt,calls}}));}})();
""")
    saved = json.loads(output)
    assert saved["receipt"] == {"minutes": 15, "proof": "Built a golden set", "topic": "Model evaluation",
                                 "track": "AI Engineering", "skill": "Model evaluation",
                                 "next_move": "Measure false positives on 20 examples", "task_path": "tasks/demo.md"}
    assert saved["calls"][0][0] == "/api/log" and saved["calls"][1][0] == "/api/task"


def test_a_sprint_cannot_claim_completion_without_a_named_proof():
    actions = page_functions("async function finishStudySession(", "function markRecall(")
    output = run(f"""
const state={{timerSec:600,plannedMin:25,timerRunning:true,sessionMission:{{track:"AI Engineering",skill:"Model evaluation"}}}};let focused=false;const studioTick=()=>{{}};
const proof={{value:'',focus:()=>focused=true}};const document={{getElementById:id=>id==='session-proof'?proof:{{value:'Model evaluation'}}}};
const toast=value=>globalThis.message=value;const apiPost=async()=>globalThis.called=true;
{actions}
(async()=>{{await finishStudySession();console.log(JSON.stringify({{called:!!globalThis.called,focused,message:globalThis.message}}));}})();
""")
    assert json.loads(output) == {"called": False, "focused": True,
                                  "message": "Name the proof you produced before finishing."}


def test_interrupted_block_restores_paused_with_its_remaining_time_and_topic():
    session = page_functions("function restoreStudio(", "function studioHandrailView(", navui)
    stored = {"minutes": 25, "seconds": 1200, "ends": 1_700_000_900_000, "updated": 1_700_000_000_000,
              "topic": "Model evaluation", "mission": {"track": "AI Engineering", "skill": "Model evaluation"}}
    output = run(f"""
const state={{timerSec:2100,plannedMin:35,timerRunning:false,sessionTopic:''}};
const readStudioRecord=()=>({json.dumps(stored)});const studioTask=()=>null;
const studioRemaining=r=>Math.ceil((r.ends-Date.now())/1000);const studioSave=()=>{{}};
Date.now=()=>1700000000000;
{session}
restoreStudio();console.log(JSON.stringify(state));
""")
    restored = json.loads(output)
    assert restored["plannedMin"] == 25 and restored["timerSec"] == 900
    assert restored["timerRunning"] is False and restored["sessionInterrupted"] is True
    assert restored["sessionTopic"] == "Model evaluation"
    assert "Resume your 25-minute block" in render_learning(state={**restored, "checkin": "", "sessionReceipt": None})

def test_starting_a_career_mission_preserves_an_existing_study_block():
    output = run(f"""
const DATA={json.dumps(sample_data())};
const state={{timerSec:900,plannedMin:25,timerRunning:false,sessionTopic:'Earlier topic',checkin:'low-energy'}};
let opened=0, started=0;
const toggleTimer=()=>started++;
{learnui.LEARN_JS}
openStudyTimer=()=>opened++;
startCareerMission();
const existing={{...state}};
state.timerSec=1500;
startCareerMission();
console.log(JSON.stringify({{existing,state,opened,started}}));
""")
    result = json.loads(output)
    assert result["existing"]["timerSec"] == 900
    assert result["existing"]["sessionTopic"] == "Earlier topic"
    assert result["state"]["timerSec"] == 600
    assert result["state"]["sessionTopic"] == "Model evaluation"
    assert (result["opened"], result["started"]) == (2, 1)
