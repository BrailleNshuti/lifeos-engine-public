"""Learning home: one career mission, honest progress, proof receipt, and resume."""
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit_page


pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def page_functions(start, end):
    source = open(cockpit_page.__file__, encoding="utf-8").read()
    return source[source.index(start):source.index(end)]


def run(js):
    result = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8")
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


def render_learning(data=None, state=None):
    functions = page_functions("function careerMission(", "function renderPractice()")
    state = state or {"timerSec": 1500, "plannedMin": 25, "timerRunning": False, "checkin": "",
                      "sessionReceipt": None, "sessionTopic": ""}
    return run(f"""
const DATA={json.dumps(data or sample_data())};const state={json.dumps(state)};
const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;').replace(/'/g,'&#39;');
const areaOptions=()=>'';const document={{getElementById:()=>null}};const setTab=()=>{{}};const setSessionLength=()=>{{}};
{functions}
console.log(renderLearning());
""")


def test_learning_home_leads_with_one_executable_career_mission():
    html = render_learning()
    assert "Today’s career mission" in html
    assert "AI Engineering" in html and "Model evaluation" in html
    assert "Build a golden evaluation set" in html
    assert "Start 25-minute proof sprint" in html and "startCareerMission()" in html
    assert html.index("Today’s career mission") < html.index("Today’s choices")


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
    career = page_functions("function careerMission(", "function startCareerMission(")
    actions = page_functions("async function finishStudySession(", "function markRecall(")
    output = run(f"""
const DATA={json.dumps(sample_data())};const state={{timerSec:600,plannedMin:25,timerRunning:true,sessionReceipt:null}};
const fields={{'session-topic':{{value:'Model evaluation'}},'session-proof':{{value:'Built a golden set'}},'receipt-next':{{value:'Measure false positives on 20 examples'}}}};
const document={{getElementById:id=>fields[id]||null}};const window={{_timerInt:1}};const clearInterval=()=>{{}};
const clearDraft=()=>{{}};const clearStudySession=()=>{{}};const render=()=>{{}};const toast=()=>{{}};const refreshState=async()=>true;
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
const state={{timerSec:600,plannedMin:25,timerRunning:true}};let focused=false;
const proof={{value:'',focus:()=>focused=true}};const document={{getElementById:id=>id==='session-proof'?proof:{{value:'Model evaluation'}}}};
const toast=value=>globalThis.message=value;const apiPost=async()=>globalThis.called=true;
{actions}
(async()=>{{await finishStudySession();console.log(JSON.stringify({{called:!!globalThis.called,focused,message:globalThis.message}}));}})();
""")
    assert json.loads(output) == {"called": False, "focused": True,
                                  "message": "Name the proof you produced before finishing."}


def test_interrupted_block_restores_paused_with_its_remaining_time_and_topic():
    session = page_functions("function studySessionKey(", "function careerMission(")
    stored = {"plannedMin": 25, "timerSec": 1200, "running": True, "endsAt": 1_700_000_900_000,
              "topic": "Model evaluation"}
    output = run(f"""
const state={{timerSec:2100,plannedMin:35,timerRunning:false,sessionTopic:''}};
const sessionStorage={{getItem:()=>{json.dumps(json.dumps(stored))},setItem(){{}},removeItem(){{}}}};
Date.now=()=>1700000000000;
{session}
restoreStudySession();console.log(JSON.stringify(state));
""")
    restored = json.loads(output)
    assert restored["plannedMin"] == 25 and restored["timerSec"] == 900
    assert restored["timerRunning"] is False and restored["sessionInterrupted"] is True
    assert restored["sessionTopic"] == "Model evaluation"
    assert "Resume your 25-minute block" in render_learning(state={**restored, "checkin": "", "sessionReceipt": None})
