"""Regression tests for the owner-facing focus flow."""
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit, navui, weeklyui


def js(value):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    return json.loads(subprocess.run([node, "-e", value], check=True, capture_output=True, text=True).stdout)


def test_study_timer_restores_elapsed_and_paused_time():
    body = navui.NAV_JS.split("function readStudioRecord", 1)
    assert len(body) == 2, "studio session needs a durable device-local clock"
    script = "function readStudioRecord" + body[1].split("function studioUpdateClock", 1)[0]
    result = js(script + """
      console.log(JSON.stringify([
        studioRemaining({ends:5000,seconds:99},1000),
        studioRemaining({ends:1000,seconds:99},10000),
        studioRemaining({ends:null,seconds:21},10000),
        studioRemaining({ends:null,seconds:-2},10000)
      ]));
    """)
    assert result == [4, 0, 21, 0]


def test_weekly_focus_neither_dragged_into_next_week_nor_resumed_after_proof():
    script = """
    const DateNow=Date.now();
    const DATA={weekly_hub:{week:'2026-03-16',weeks:{'2026-03-16':[
      {id:'open-fixture',status:'open'}, {id:'saved-fixture',status:'proved'}
    ]}}};
    console.log(JSON.stringify([
      !!validWeeklyFocus({id:'open-fixture',week:'2026-03-16',ends:DateNow+60000}),
      !!validWeeklyFocus({id:'saved-fixture',week:'2026-03-16',ends:DateNow+60000}),
      !!validWeeklyFocus({id:'open-fixture',week:'2026-03-09',ends:DateNow+60000})
    ]));
    """
    assert js(weeklyui.WEEKLY_JS + script) == [True, False, False]


def test_focus_strip_and_stable_recall_draft_are_wired(demo):
    page = cockpit.render_cockpit_html(demo)
    assert "studioFocusBar()" in page
    assert 'id="studio-exit"' in page
    assert 'id="recall-draft-${esc(question.id)}"' in page
    assert 'return f.dataset?.draftKey || f.id;' in page
    assert 'acknowledgeDraft(field,original)' in page
    assert "restoreStudio()" in page



def test_route_keeps_encoded_source_and_rejects_cross_view_metadata():
    source = navui.NAV_JS.split("function studioRoute", 1)[1].split("function loadStudioRoute", 1)[0]
    assert js("function studioRoute" + source + "console.log(JSON.stringify([studioRoute('#study?source=learning%2Fa+b.md'),studioRoute('#today?task=elsewhere')]))") == [
        {"tab": "study", "task": "", "source": "learning/a b.md"},
        {"tab": "today", "task": "", "source": ""},
    ]


def test_weekly_telegram_without_attempts_not_a_score():
    script = '''
    const DATA={telegram_week:{from:'2026-03-16',answered:0,right:0}};
    const empty=telegramWeeklyNote('2026-03-16');
    DATA.telegram_week.answered=4; DATA.telegram_week.right=3;
    console.log(JSON.stringify([empty,telegramWeeklyNote('2026-03-16'),telegramWeeklyNote('2026-03-09')]));
    '''
    empty, actual, other=js(weeklyui.WEEKLY_JS + script)
    assert "No recorded answers" in empty and "0%" not in empty
    assert "4 answered, 3 correct" in actual and not other



def test_weekly_review_uses_only_the_selected_weeks_telegram_tally():
    script = '''
    const DATA={weekly_hub:{week:'2026-03-16',weeks:{'2026-03-16':[], '2026-03-09':[]}},
      telegram_week:{from:'2026-03-16',answered:4,right:3}};
    const state={};
    const esc=x=>String(x);
    const current=weeklyReview();
    state.reviewWeek='2026-03-09';
    console.log(JSON.stringify([current,weeklyReview()]));
    '''
    current, history=js(weeklyui.WEEKLY_JS+script)
    assert "4 answered, 3 correct" in current
    assert "Telegram practice" not in history
