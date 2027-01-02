"""The cockpit Life tab: a calm "today" view first, the full week and the long lists folded away. Made-up data."""
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit, lifeui

LIFE = {
    "gym": {"Mon": "Legs (1.5 h)", "Tue": "Back and biceps (1.5 h)", "Wed": "Chest and triceps (1.5 h)"},
    "schedule": [{"time": "05:00", "what": "Wake, water, gym bag"}, {"time": "05:45", "what": "Gym, 1.5 h"},
                 {"time": "20:00", "what": "German, 15 minutes"}],
    "meals": [
        {"name": "Phase 1 (to Thu 17 Dec, your choice)", "detail": "about 1,500 kcal and 130 to 150 g protein a day"},
        {"name": "Breakfast (about 420 kcal, 31 g protein)", "detail": "50 g oats, 200 g Skyr, 1 banana"},
        {"name": "Snack (about 205 kcal, 23 g protein)", "detail": "200 g Skyr and 1 apple"},
        {"name": "Mon lunch (about 495 kcal, 42 g protein)", "detail": "chicken, rice"},
        {"name": "Tue lunch (about 480 kcal, 30 g protein)", "detail": "lentils, eggs"},
        {"name": "Tue dinner (about 400 kcal, 38 g protein)", "detail": "chicken stir-fry"},
        {"name": "Sun", "detail": "cook rice and lentils, boil 8 eggs"},
    ],
    "groceries": [{"item": "Oats 500 g", "done": True}, {"item": "Eggs 20", "done": False}, {"item": "Rice 1 kg", "done": False},
                  {"item": "Budget: about 40 EUR a week (estimate)", "done": False},
                  {"item": "Main shop: Saturday 08:00 to 09:00", "done": False}],
    "classes": [{"date": "2026-12-04", "what": "Neural Nets"}],
}


def run_life(life=LIFE, local_storage="{}"):
    code = ("const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\"/g,'&quot;');"
            f"const store={local_storage};const localStorage={{getItem:k=>k in store?store[k]:null,setItem:(k,v)=>{{store[k]=v}}}};"
            f"const state={{}};function render(){{}};const DATA={{life:{json.dumps(life)}}};{lifeui.LIFE_JS}"
            "console.log(renderLife(new Date(2026,11,1,14,0)));")  # Tuesday 1 Dec 2026, 14:00
    return subprocess.run(["node", "-"], input=code, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def test_page_wires_the_life_script_once(demo):
    html = cockpit.render_cockpit_html(demo)
    assert html.count("function renderLife(") == 1 and html.count("function renderLifeOverview(") == 1 and "state.tab === 'life'" in html


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_today_comes_first_with_training_and_meal_totals():
    out = run_life()
    assert "Back and biceps" in out                       # Tuesday's training, large
    assert "1505 kcal" in out and "122 g protein" in out  # breakfast 420 + snack 205 + Tue lunch 480 + Tue dinner 400
    assert out.index("Back and biceps") < out.index("Whole week")


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_only_todays_meals_are_open_and_the_week_is_folded():
    out = run_life()
    today_part = out.split("Whole week")[0]
    assert "chicken stir-fry" in today_part and "lentils, eggs" in today_part and "chicken, rice" not in today_part
    assert "<details" in out and "chicken, rice" in out   # Monday's lunch is still there, folded away


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_groceries_show_progress_and_keep_notes_out_of_the_checklist():
    out = run_life()
    assert "1 of 3" in out                                 # oats done; eggs, rice open; two notes are not items
    assert out.count('type="checkbox"') == 3
    assert "Budget: about 40 EUR" in out and "Shopping plan" in out


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_past_slots_are_dimmed_and_the_next_one_is_marked():
    out = run_life()
    assert 'class="slot past"' in out and 'class="slot next"' in out and out.index("German", out.index("Your day")) > out.index("Gym, 1.5 h")


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_empty_life_folder_shows_how_to_start_and_does_not_crash():
    out = run_life({"gym": {}, "schedule": [], "meals": [], "groceries": [], "classes": []})
    assert "No plan for today yet" in out and "No meals planned yet" in out and "Your shopping list is empty" in out


def test_script_escapes_text():
    assert "esc(" in lifeui.LIFE_JS and "innerHTML" not in lifeui.LIFE_JS


def test_rail_has_six_plain_groups_and_every_old_tab_is_a_mode(demo):
    html = cockpit.render_cockpit_html(demo)
    rail = html[html.index("<aside"):html.index("</aside>")]
    visible = rail[:rail.index('class="legacy-nav"')]
    assert visible.count("gnav\"") == 6
    for g in ("today", "plan", "learn", "life", "direction", "review"):
        assert f'data-group="{g}"' in visible
    assert "More tools" not in visible and "#build" not in rail and "Forge" not in rail
    for tab in ("study", "practice", "drill", "exam", "mastery", "projects", "reflection", "communications", "system", "radar", "build"):
        assert f"['{tab}'," in html


def test_polish_css_is_in_the_page_once(demo):
    html = cockpit.render_cockpit_html(demo)
    assert html.count("/* polish */") == 1 and "__LIFEOS" not in html


def test_system_audit_trail_is_folded(demo):
    html = cockpit.render_cockpit_html(demo)
    i = html.index("Immutable Execution Kernel Audit")
    assert "<details" in html[i - 200:i + 200]


def test_polish_module_is_valid_css_text():
    from lifeos import polishui
    assert polishui.POLISH_CSS.count("{") == polishui.POLISH_CSS.count("}") and ":focus-visible" in polishui.POLISH_CSS
