"""Phone layout, live badge placement, contrast, toast, quote-safe handlers, folds that open. Made-up data."""
import re

from lifeos import cockpit, liveui, navui

HTML = None


def page(demo):
    global HTML
    HTML = HTML or cockpit.render_cockpit_html(demo)
    return HTML


def fn(html, name):
    m = re.search(r"(async )?function " + name + r"\(.*?\n}\n|(async )?function " + name + r"\([^\n]*", html, re.S)
    return m.group(0)


def test_grid_children_may_shrink_so_cards_never_run_off_the_right_edge():
    css = navui.NAV_CSS
    assert ".compass>*" in css and "min-width:0" in css and ".dots{" in css and "flex-wrap:wrap" in css
    assert "overflow-x:hidden" in css


def test_live_badge_sits_top_right_on_phones_and_is_styled_by_class():
    assert "top:calc(env(safe-area-inset-top" in navui.NAV_CSS and "#live-badge.hot" in navui.NAV_CSS
    assert "#fff" not in liveui.LIVE_JS and "className" in liveui.LIVE_JS


def test_phone_has_theme_and_focus_buttons(demo):
    html = page(demo)
    assert 'class="phone-tools"' in html and "toggleTheme()" in html
    assert "theme-toggle2" in html


def test_dark_mode_contrast_overrides_exist():
    css = navui.NAV_CSS
    assert "body.night .subnav .chip.on" in css and "body.night .dot.done" in css


def test_toast_is_a_live_region_and_timers_do_not_pile_up(demo):
    html = page(demo)
    assert 'id="toast" role="status" aria-live="polite"' in html and "clearTimeout" in fn(html, "toast")


def test_submitted_pulse_draft_is_cleared_and_loops_text_is_escaped(demo):
    html = page(demo)
    assert "false,['p-answer']" in fn(html, "submitPulse")
    assert "draftsSent(receipt)" in fn(html, "apiPost")
    loops = fn(html, "renderLoops")
    assert "${k.top_change}" not in loops and "${esc(plainCmd(k.top_change))}" in loops and "7A4A1E" not in loops


def test_handlers_pass_data_as_json_strings_not_hand_quoted(demo):
    html = page(demo)
    for needle in ("openJourneyStep(${esc(JSON.stringify(", "toggleShipped(${esc(JSON.stringify("):
        assert needle in html


def test_open_full_plan_opens_the_catalogue_fold(demo):
    html = page(demo)
    assert "state.catOpen" in html and "state.recOpen" in html
    assert "function projectFold(title, body, open" in html


def test_every_button_like_control_has_a_44px_touch_target(demo):
    html = page(demo)
    rule = html.split("@media (pointer:coarse),(max-width:759px){", 1)[1].split("}}", 1)[0]
    for sel in (".dr-chip", ".rd-tab", ".pj-fold>summary", ".km-row a", ".card a.link", "summary"):
        assert sel in rule, sel
    assert "min-height:44px" in rule
