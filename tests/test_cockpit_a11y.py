"""Landmark names and heading order in the cockpit page (found by an axe audit)."""
import re
from pathlib import Path

LIFEOS = Path(__file__).resolve().parent.parent / "lifeos"


def _sources():
    return [(p.name, p.read_text(encoding="utf-8")) for p in sorted(LIFEOS.glob("*.py"))]


def test_every_aside_has_an_accessible_name():
    bare = []
    for name, text in _sources():
        for m in re.finditer(r"<aside\b([^>]*)>", text):
            if "aria-label" not in m.group(1):
                bare.append(name)
    assert bare == []


def test_aside_names_are_distinct_by_role():
    text = (LIFEOS / "cockpit_page.py").read_text(encoding="utf-8")
    labels = set(re.findall(r'<aside class="(rail|syllabus|evidence-margin)"[^>]*aria-label="([^"]+)"', text))
    by_class = {}
    for cls, label in labels:
        by_class.setdefault(cls, set()).add(label)
    assert all(len(v) == 1 for v in by_class.values())
    names = [next(iter(v)) for v in by_class.values()]
    assert len(names) == len(set(names)) == 3


def test_sections_do_not_skip_from_h1_to_h3():
    page = (LIFEOS / "cockpit_page.py").read_text(encoding="utf-8")
    for needle in ("5-Question Diagnostic", "Synthetic Offline Prompt Cards", "${esc(ch.label)}"):
        assert f"<h3>{needle}" not in page
        assert f'<h2 class="sub">{needle}' in page


def test_topic_chips_say_which_one_is_pressed_and_headings_show_no_mouse_focus_box():
    drill = (LIFEOS / "drillui.py").read_text(encoding="utf-8")
    page = (LIFEOS / "cockpit_page.py").read_text(encoding="utf-8")
    assert 'class="dr-chip ${v === d[field] ? \'on\' : \'\'}" aria-pressed=' in drill
    assert "#view h1:focus:not(:focus-visible){outline:none}" in page


def test_mobile_nav_and_radar_links_have_accessible_dimensions():
    nav = (LIFEOS / "navui.py").read_text(encoding="utf-8")
    radar = (LIFEOS / "radarui.py").read_text(encoding="utf-8")
    assert "overflow-x:auto;flex-wrap:nowrap" in nav
    assert "aria-current" in nav
    assert ".rd-row .m a{display:inline-flex;align-items:center;min-height:44px" in radar


def test_daily_and_study_actions_precede_secondary_content():
    page = (LIFEOS / "cockpit_page.py").read_text(encoding="utf-8")
    today = page.split("function renderToday()", 1)[1].split("function renderTasks()", 1)[0]
    learn = page.split("function renderLearning()", 1)[1].split("function renderPractice()", 1)[0]
    assert today.index("${todayMain(ctx)}") < today.index("${upcomingCard(ctx.entries,ctx)}")
    assert today.index("${upcomingCard(ctx.entries,ctx)}") < today.index("${captureCard()}") < today.index("${todayTools(ctx,active)}")
    priority = (LIFEOS / "priorityui.py").read_text(encoding="utf-8")
    assert 'aria-label="Next action"' in priority
    assert 'botCard()' not in today
    assert learn.index('id="timer-toggle"') < learn.index('aria-label="Queue and sources"')
