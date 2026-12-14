"""The Study UI chooses useful next actions without changing grading or storage."""
import json
import shutil
import subprocess

import pytest

from lifeos import learnui, mockui


def js(script):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    return json.loads(subprocess.run([node, "-e", script], check=True, capture_output=True, text=True).stdout)


def test_empty_recall_finds_one_relevant_primary_action():
    script = r"""
    const state={};
    const states=[
      recallInactive({source_count:1,upcoming_reviews:[{date:'2027-01-05',count:1}]},false),
      recallInactive({trust_counts:{grounded:2}},false),
      recallInactive({source_count:1},true),
      recallInactive({source_count:0},false)
    ];
    console.log(JSON.stringify(states.map(s=>[s.includes('btn primary'),s.match(/class="btn primary"[^>]*>([^<]+)/)?.[1]])));
    """
    assert js(learnui.LEARN_JS + script) == [
        [True, "Read a source"], [True, "Verify 2 questions"], [True, "Open study timer"], [True, "Add a source"]]


def test_mock_setup_distinguishes_empty_from_offline_and_can_retry_load():
    script = r"""
    console.log(JSON.stringify([
      mockSetup({topics:null,loading:true},true),
      mockSetup({topics:[],loadError:true},true),
      mockSetup({topics:[]},true),
      mockSetup({topics:[]},false)
    ]));
    """
    output = js("const state={};" + mockui.MOCK_JS + script)
    assert "Loading topics" in output[0]
    assert "Try loading again" in output[1]
    assert "No mock topics are available" in output[2]
    assert "saved copy" in output[3]
    assert all("Build a mock exam" not in row for row in output)
