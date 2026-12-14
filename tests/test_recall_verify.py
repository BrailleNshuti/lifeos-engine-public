"""Recall vs Verify: two jobs in the Recall tab, each reachable on its own. Made-up data."""
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit_page, learnui, navui

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

ESC = "const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;').replace(/'/g,'&#39;');"
DOC = "const document={addEventListener(){},getElementById(){return null},querySelector(){return null},querySelectorAll(){return []}};"


def run(js):
    base = ("const state={tab:'practice',drafts:{},practiceMode:''};const DATA={};" + ESC + DOC +
            "const setTab=()=>{};const toast=()=>{};let rendered=0;function render(){rendered++}")
    # The combined script can exceed Windows’ command-line limit; stream the same script to Node.
    p = subprocess.run(["node", "-"], input=base + navui.NAV_JS + js, capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr[:500]
    return p.stdout


def view(due, grounded, want=""):
    s = {"due": [{"id": f"d{i}"} for i in range(due)],
         "banks": [{"path": "b.json", "questions": [{"id": f"g{i}", "trust": "grounded", "prompt": f"P{i}"} for i in range(grounded)]
                    + [{"id": "v", "trust": "verified", "prompt": "done"}]}]}
    return json.loads(run(f"console.log(JSON.stringify(practiceView({json.dumps(s)}, {json.dumps(want)})))"))


def test_auto_mode_recalls_when_something_is_due_and_verifies_when_only_drafts_wait():
    assert view(3, 2)["mode"] == "recall"
    assert view(0, 2)["mode"] == "verify"
    assert view(0, 0)["mode"] == "recall"


def test_counts_only_count_due_questions_and_grounded_drafts():
    v = view(3, 2)
    assert (v["due"], v["verify"]) == (3, 2)


def test_you_can_verify_while_questions_are_due_and_the_choice_is_kept():
    assert view(5, 4, "verify")["mode"] == "verify"
    assert view(0, 0, "verify")["mode"] == "verify"
    assert view(0, 4, "recall")["mode"] == "recall"
    assert view(2, 2, "nonsense")["mode"] == "recall"


def test_switch_marks_the_current_mode_and_names_the_counts():
    html = run("console.log(practiceSwitch({mode:'verify',due:3,verify:2}))")
    assert html.count('aria-pressed="true"') == 1 and html.count('aria-pressed="false"') == 1
    assert "Recall · 3 due" in html and "Verify · 2 to check" in html
    assert "setPracticeMode('recall')" in html and "setPracticeMode('verify')" in html


def test_setting_the_mode_renders_and_keeps_a_half_finished_review_to_come_back_to():
    out = run("state.revealedAnswer={answer:'x'};setPracticeMode('verify');console.log(JSON.stringify([state.practiceMode,rendered,state.revealedAnswer.answer]))")
    assert json.loads(out) == ["verify", 1, "x"]
    assert json.loads(run("setPracticeMode('junk');console.log(JSON.stringify(state.practiceMode))")) == "recall"


def test_verify_desk_lists_drafts_escaped_and_explains_that_only_recall_schedules():
    s = {"due": [], "banks": [{"path": "b<1>.json", "questions": [{"id": "g1", "trust": "grounded", "prompt": "<b>x</b>"}]}]}
    html = run(f"console.log(verifyDesk({json.dumps(s)}, {{mode:'verify',due:0,verify:1}}))")
    assert "&lt;b&gt;x&lt;/b&gt;" in html and "<b>x</b>" not in html
    assert "reviewGrounded(" in html and 'id="grounded-review"' in html
    assert "only verified questions enter" in html.lower()


def test_verify_desk_is_calm_when_nothing_waits_and_offers_the_way_back():
    html = run("console.log(verifyDesk({due:[{id:'d'}],banks:[]}, {mode:'verify',due:1,verify:0}))")
    assert "Nothing waits to be checked" in html and "setPracticeMode('recall')" in html and "1 due" in html


def test_page_uses_the_switch_on_every_practice_screen():
    page = open(cockpit_page.__file__, encoding="utf-8").read()
    assert page.count("practiceSwitch(") >= 2 and "practiceView(" in page and "verifyDesk(" in page


def _render_practice(study, mode=""):
    src = open(cockpit_page.__file__, encoding="utf-8").read()
    start = src.index("function renderPractice(){")
    end = src.index("function renderRecall()")
    js = (f"DATA.study_engine = {json.dumps(study)}; state.practiceMode = {json.dumps(mode)}; state.practiceIndex = 0; state.revealedAnswer = null; state.committedResponse = '';\n"
          + learnui.LEARN_JS + src[start:end] + "console.log(renderPractice());")
    return run(js)


GROUNDED = {"path": "b.json", "questions": [{"id": "g1", "trust": "grounded", "prompt": "What is a gradient?"}]}
DUE = [{"id": "d1", "prompt": "Define bias", "type": "concept", "trust": "verified", "due": "2026-12-02", "source_path": "s.md", "source_sha256": "ab" * 32}]


def test_real_page_shows_recall_when_due_and_lets_you_switch_to_verify():
    study = {"due": DUE, "banks": [GROUNDED]}
    recall = _render_practice(study)
    assert "Define bias" in recall and "Check answer" in recall and "Recall · 1 due" in recall and "Verify · 1 to check" in recall
    verify = _render_practice(study, "verify")
    assert "Check each draft against its source." in verify and "What is a gradient?" in verify and "Check answer" not in verify


def test_real_page_with_nothing_due_offers_verify_and_with_nothing_at_all_says_so():
    quiet = _render_practice({"due": [], "banks": [GROUNDED]})
    assert "Check each draft against its source." in quiet
    back = _render_practice({"due": [], "banks": [GROUNDED]}, "recall")
    assert "No verified question is due" in back and "Verify 1 question" in back
    empty = _render_practice({"due": [], "banks": []})
    assert "No verified question is due" in empty and "Add a source" in empty


def test_feedback_stays_paired_with_its_question_after_queue_refresh():
    js = learnui.LEARN_JS + """
    state.recalledQuestion = {id:'a', prompt:'First question'};
    state.revealedAnswer = {question_id:'a', answer:'A reference answer', citation:'note L1',
      source_excerpt:'A cited passage', evaluation:{graded:true, score:.5, missing_concepts:['Boundary']},
      attempt:{due:'2026-12-15'}};
    console.log(recallDesk({due:[{id:'b', prompt:'Second question'}],
      upcoming_reviews:[{date:'2026-12-15',count:1}]}));
    """
    out = run(js)
    assert "First question" in out and "A cited passage" in out and "Boundary" in out
    assert 'datetime="2026-12-15"' in out and "Next retry" in out
