"""Actual emitted Study and Exam entrypoint, with synthetic fixtures only."""
import re

from test_stage4a_storage import run_page


BASE = r"""
DATA.learning={focus_tasks:[],mastery_pct:38,study_hours:2,german_hours:0};
DATA.career_direction={tracks:[{title:'Synthetic career',next_skill:'SQL',next_proof:'Measure a query'}]};
DATA.study_engine={due_count:1,due:[{id:'q1',prompt:'Synthetic question'}],source_count:1,
  sources:[{subject:'Database'}],trust_counts:{verified:9,trusted:1,grounded:2},
  exams:[{title:'Synthetic paper',path:'exams/synthetic.md'}]};
DATA.confirmed_sittings=[{topic:'Synthetic later exam',date:'2030-02-01'},
  {topic:'Synthetic earlier exam',date:'2030-01-16'}];
delete DATA.covered_recall; state.examSession=null;state.drill={};state.mock={};state.revealedAnswer=null;
state.committedResponse='';state.recallBusy=false;state.sessionMission=null;state.sessionInterrupted=false;
state.timerRunning=false;state.timerSec=1500;state.plannedMin=25;state.studioTask='';state.drafts={};
"""


def test_study_desk_prioritises_due_or_open_practice_and_keeps_confirmed_dates_separate(demo):
    r = run_page(demo, BASE + """
state.tab='learning';const learning=renderLearning(), before=state.recallId;
state.examSession={run:'x',index:0,questions:[{id:'exam-q',prompt:'Resume me'}]};
const exam=renderLearning();const examId=state.examSession.questions[0].id;
state.timerRunning=true;state.timerSec=900;const timer=renderLearning();
console.log(JSON.stringify({learning,exam,timer,before,examId,remaining:state.timerSec,writes,posts}));
""", storage_mode="ok")
    html = r["learning"]
    assert html.index("Synthetic question") < html.index("Confirmed assessment dates")
    assert html.index("2030-01-16") < html.index("2030-02-01")
    assert html.index("Synthetic question") < html.index("Career practice")
    assert re.search(r'<details class="week-sheet"\s*><summary>Career practice', html)
    assert "Return to exam" in r["exam"] and "Synthetic question" not in r["exam"]
    assert 'aria-label="Study session"' in r["timer"] and "Other open practice" in r["timer"]
    assert (r["before"], r["examId"], r["remaining"], r["writes"], r["posts"]) == ("q1", "exam-q", 900, 0, 0)


def test_covered_recall_uses_one_entry_action_and_retains_codes_in_practice(demo):
    r = run_page(demo, BASE + """
DATA.covered_recall={total:40,status:'Covered',items:[{topic:'sample',prompt:'Example covered prompt',answer:'Example answer',source:'source'}]};
const html=renderLearning();console.log(JSON.stringify({html,practice:coveredRecallDesk(DATA.covered_recall),posts,writes}));
""", storage_mode="ok")
    assert r["html"].count("Open covered-unit recall") == 1
    assert "Example covered prompt" not in r["html"] and "Example covered prompt" in r["practice"]
    assert r["posts"] == r["writes"] == 0


def test_exam_blueprint_precedes_factual_dates_and_folded_evidence_active_attempt_stays_bound(demo):
    r = run_page(demo, BASE + """
const blueprint=renderExam();
const questions=[{id:'one',prompt:'Question one'},{id:'two',prompt:'Question two'}];
state.examSession={run:'fixture',index:1,questions,busy:true};state.examResults=[{}];
const live=renderExam();const dataKey=quickExamDraftKey(state.examSession,questions[1]);
DATA.study_engine.trust_counts={verified:0,trusted:0};state.examSession=null;const empty=renderExam();
console.log(JSON.stringify({blueprint,live,dataKey,empty,results:state.examResults.length,writes,posts}));
""", storage_mode="ok")
    html = r["blueprint"]
    assert html.index("Exam Blueprint") < html.index("Confirmed assessment dates") < html.index("Question trust and subject coverage")
    assert '<details class="week-sheet"><summary>Frozen exam papers' in html
    assert 'Synthetic paper' in html and '10 verified questions' in html
    assert 'for="exam-subject"' in html and 'for="exam-count"' in html
    assert "Question two" in r["live"] and "Question one" not in r["live"]
    assert r["dataKey"] in r["live"] and 'readonly' in r["live"] and 'id="exam-submit"' in r["live"]
    assert 'onclick="startQuickExam()" disabled' in r["empty"] and '0 verified questions' in r["empty"]
    assert r["writes"] == r["posts"] == 0 and r["results"] == 1


def test_new_receipt_and_queued_next_move_visible_without_unfolding_career_history(demo):
    r = run_page(demo, BASE + """
state.sessionReceipt=null;const absent=renderLearning();
state.sessionReceipt={proof:'Verified example',minutes:25,track:'Synthetic career',skill:'SQL'};
const created=renderLearning();state.drafts['receipt-next']='Tomorrow draft';const draft=renderLearning();
delete state.drafts['receipt-next'];state.sessionReceipt.next_move='Tomorrow confirmed';
const queued=renderLearning();console.log(JSON.stringify({absent,created,draft,queued,writes,posts}));
""", storage_mode="ok")
    assert '<summary>Proof receipt</summary>' not in r["absent"]
    for key in ("created", "draft", "queued"):
        assert '<details class="week-sheet" open><summary>Proof receipt' in r[key]
        assert '<details class="week-sheet"><summary>Career practice' in r[key]
    assert 'Verified example' in r["created"] and 'Tomorrow confirmed' in r["queued"]
    assert r["writes"] == r["posts"] == 0
