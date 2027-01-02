"""Today shows one card that starts a quiz on the topic most in need, in one click."""
from lifeos import cockpit_page, drillui


def _page():
    return cockpit_page.build_html() if hasattr(cockpit_page, "build_html") else cockpit_page.PAGE


def test_drill_script_has_start_next():
    assert "function startNext(" in drillui.DRILL_JS
    body = drillui.DRILL_JS.split("function startNext(", 1)[1].split("\nfunction ", 1)[0]
    assert "newChoice()" in body and "setTab('drill')" in body


def test_today_renders_next_card_from_exam_radar():
    src = open(cockpit_page.__file__, encoding="utf-8").read()
    from lifeos.priorityui import PRIORITY_JS
    assert "todayMain(ctx)" in src and "todaySprintCandidate" in PRIORITY_JS
    assert "startNext(c.topic,'')" in PRIORITY_JS and "c.days" in PRIORITY_JS
