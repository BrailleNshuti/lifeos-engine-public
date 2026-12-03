"""The cockpit Practice lab view: tap-to-choose kind and subject (no dropdowns), a clear note when the page is only an export."""
import json
import shutil
import subprocess

import pytest

from lifeos import drillui

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def run_drill(state_js="", proto="http:"):
    code = ("const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\"/g,'&quot;');"
            f"const state={{}};const location={{protocol:'{proto}'}};function render(){{}};{drillui.DRILL_JS} {state_js} console.log(renderDrill());")
    return subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def test_kind_and_subject_are_chips_with_the_current_choice_marked():
    out = run_drill("state.drill.kind='exam';state.drill.subject='python';")
    assert "<select" not in out
    for word in ("quiz", "test", "midterm", "exam", "sql", "python", "mixed", "type", "choose"):
        assert f">{word}<" in out
    assert out.count("dr-chip on") == 3 and "Create now" in out  # kind, subject and format (type) are marked


def test_choosing_a_chip_updates_state_without_reading_the_page():
    code = ("const state={};function render(){};" + drillui.DRILL_JS +
            "pickDrill('kind','midterm');pickDrill('subject','mixed');console.log(JSON.stringify([state.drill.kind,state.drill.subject]));")
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert json.loads(out) == ["midterm", "mixed"]


def test_an_exported_file_explains_that_creating_needs_the_live_cockpit():
    assert "lifeos cockpit --serve" in run_drill(proto="file:")
    assert "lifeos cockpit --serve" not in run_drill(proto="http:")


def test_made_questions_show_a_counter_and_hand_in():
    made = {"kind": "quiz", "subject": "sql", "seed": 1, "questions": [
        {"id": "q1", "topic": "join", "type": "sql", "prompt": "Count rows"}, {"id": "q2", "topic": "group", "type": "sql", "prompt": "Group <b>x</b>"}]}
    out = run_drill(f"state.drill.made={json.dumps(made)};")
    assert "2 questions" in out and "Hand in" in out and "&lt;b" in out and "<b>x" not in out


CHOICE = ("state.drill.format='choose';state.drill.choice={questions:[{id:'q1',qid:'b0',topic:'sql',prompt:'Which clause sorts?',"
          "options:['group by','order by','having','limit']}]};")


def test_choose_format_shows_lettered_options_and_marks_the_tapped_one():
    out = run_drill(CHOICE + "state.drill.picks={b0:'order by'};")
    assert "Tap the right one." in out and "A) group by" in out and "D) limit" in out and "Hand in" in out
    assert out.count('aria-checked="true"') == 1 and 'role="radiogroup"' in out


def test_choose_format_shows_the_right_answer_after_hand_in():
    out = run_drill(CHOICE + "state.drill.cresult={score:0,total:1,percent:0,items:[{ok:false,topic:'sql',prompt:'Which clause sorts?',"
                    "your:'having',correction:'order by',why:'ORDER BY sorts.'}]};")
    assert "0/1" in out and "Right answer" in out and "order by" in out and "ORDER BY sorts." in out and "New quiz" in out


def test_choose_format_in_an_export_says_it_needs_the_live_cockpit():
    out = run_drill("state.drill.format='choose';", proto="file:")
    assert "needs the live cockpit" in out
