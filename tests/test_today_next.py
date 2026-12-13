"""Today shows one card that starts a quiz on the topic most in need, in one click."""
from lifeos import cockpit_page, drillui


def _page():
    return cockpit_page.build_html() if hasattr(cockpit_page, "build_html") else cockpit_page.PAGE


def test_drill_script_has_start_next():
    assert "function startNext(" in drillui.DRILL_JS
    body = drillui.DRILL_JS.split("function startNext(", 1)[1].split("\nfunction ", 1)[0]
    assert "newChoice()" in body and "setTab('practice')" in body


def test_today_renders_next_card_from_exam_radar():
    src = open(cockpit_page.__file__, encoding="utf-8").read()
    assert "next-card" in src and "startNext(" in src and "DATA.exam_radar" in src
