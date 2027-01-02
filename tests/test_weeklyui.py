import json
import shutil
import subprocess

import pytest

from lifeos import weeklyui


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_budget_chooses_fit_and_smaller_step_without_marking_progress():
    script = """
    const big={title:'Build harness',small:'Run fixture',outcome:'Repeatable pass',minutes:90,status:'open'};
    const small={title:'Draft rationale',minutes:15,status:'open'};
    const proved={title:'Already done',minutes:15,status:'proved'};
    console.log(JSON.stringify([
      chooseWeeklyStep([proved,big,small],15).title,
      chooseWeeklyStep([proved,big],15).title,
      chooseWeeklyStep([proved,big,small],90).title,
      weeklyProgress([proved,big,small])
    ]));
    """
    result = subprocess.run(["node", "-e", weeklyui.WEEKLY_JS + script],
                            capture_output=True, text=True, encoding="utf-8", check=True)
    assert json.loads(result.stdout) == ["Draft rationale", "Run fixture", "Build harness", 1]


def test_both_entry_points_use_the_shared_ledger(tmp_path):
    from lifeos import cockpit

    page = cockpit.render_cockpit_html(tmp_path)
    assert "${todayMain(ctx)}" in page and "${weeklySummary()}" in page
    assert "chooseWeeklyStep(weeklyItems()" in page and "startWeeklyFocus(c.id,c.minutes)" in page
    assert "${weeklyReview()}" in page
    assert "Save proof" in page
