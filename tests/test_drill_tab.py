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
    for word in ("quiz", "test", "midterm", "exam", "sql", "python", "mixed"):
        assert f">{word}<" in out
    assert out.count("dr-chip on") == 2 and "Create now" in out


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
