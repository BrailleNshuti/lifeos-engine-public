"""Navigation chrome and focus behavior shared by all Cockpit views."""
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit, navui


def test_shell_has_separate_workspace_navigation_and_utilities(demo):
    html = cockpit.render_cockpit_html(demo)
    assert '<nav class="workspace-nav" aria-label="Workspace">' in html
    assert '<div class="rail-tools" role="group" aria-label="Workspace tools">' in html
    assert 'class="phone-tools" role="group" aria-label="Workspace tools"' in html
    assert 'scrollActiveSubnav(el)' in html


def test_active_mode_scrolls_only_the_horizontal_strip():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is not installed")
    body = navui.NAV_JS.split("function scrollActiveSubnav", 1)
    assert len(body) == 2
    source = "function scrollActiveSubnav" + body[1].split("function afterRender", 1)[0]
    script = """
    const strip={scrollLeft:10, getBoundingClientRect:()=>({left:20,right:220})};
    let position={left:195,right:265};
    const active={getBoundingClientRect:()=>position};
    const root={querySelector:s=>s==='.subnav'?strip:active};
    scrollActiveSubnav(root); const right=strip.scrollLeft;
    position={left:2,right:80}; scrollActiveSubnav(root); const left=strip.scrollLeft;
    position={left:45,right:90}; scrollActiveSubnav(root);
    console.log(JSON.stringify([right,left,strip.scrollLeft]));
    """
    r = subprocess.run([node, "-e", source+script], check=True, capture_output=True, text=True)
    assert json.loads(r.stdout) == [55,37,37]


def test_today_columns_are_not_start_aligned_when_stacked():
    # Below 1100px .today-cols is a flex column; align-items:start there shrinks every card to its text.
    from lifeos.layoutui import LAYOUT_CSS
    rule = next(line for line in LAYOUT_CSS.splitlines() if "align-items:start" in line)
    assert ".today-cols" not in rule


def test_today_tools_are_closed_by_default_and_capture_placeholder_fits_a_phone():
    from lifeos.cockpit_page import COCKPIT_HTML_TEMPLATE
    from lifeos.captureui import CAPTURE_JS
    assert 'id="today-tools"><summary>More tools' in COCKPIT_HTML_TEMPLATE
    assert "${hour < 18 ? 'open' : ''}" not in COCKPIT_HTML_TEMPLATE
    assert 'placeholder="Idea or win"' in CAPTURE_JS


def test_today_design_pass_hooks_exist():
    from lifeos.captureui import CAPTURE_JS
    from lifeos.cockpit_page import COCKPIT_HTML_TEMPLATE
    from lifeos.layoutui import LAYOUT_CSS
    assert "data-due=" in CAPTURE_JS and 'title="${esc(item.text)}"' in CAPTURE_JS
    assert '.week-budget .btn[aria-pressed="true"]' in LAYOUT_CSS and ".quiet-details>summary::before" in LAYOUT_CSS
    assert "todayMain(ctx)" in COCKPIT_HTML_TEMPLATE and "energy_avg ? h.energy_avg + '/5'" not in COCKPIT_HTML_TEMPLATE
    assert '<div class="slot next"><span class="t">Class' not in COCKPIT_HTML_TEMPLATE
