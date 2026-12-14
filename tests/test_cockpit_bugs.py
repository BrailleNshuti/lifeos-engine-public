"""Regression tests for front-end bugs found in the December 2026 audit."""
import re

from lifeos import cockpit, cockpit_page, drillui, lifeui, liveui, mockui


def _laws(tmp_path, body):
    (tmp_path / "rules.md").write_text("# Rules\n## The Code\n" + body + "\n## Routing\nx\n", encoding="utf-8")
    return cockpit._parse_laws(tmp_path)


def test_rules_written_several_to_a_line_are_split_and_keep_their_numbers(tmp_path):
    laws = _laws(tmp_path, "1. Proof or it didn't happen. 2. Numbers decide. 3. Attempt first.\n5. One flagship. 6. Evidence first.")
    assert [x["n"] for x in laws] == [1, 2, 3, 5, 6]
    assert laws[0]["title"] == "Proof or it didn't happen."
    assert laws[1]["title"] == "Numbers decide."


def test_one_rule_per_line_still_works_and_decimals_do_not_split(tmp_path):
    laws = _laws(tmp_path, "1. Keep it at 2.5 hours. Detail here.\n2. Second rule.")
    assert [x["n"] for x in laws] == [1, 2]
    assert laws[0]["title"] == "Keep it at 2.5 hours."


def test_lane_uses_whole_words_not_substrings():
    assert cockpit._classify_lane("T-1", "Ask the supervisor about the task") == "personal"
    assert cockpit._classify_lane("T-2", "Collaborate on the discard pile") == "personal"
    assert cockpit._classify_lane("T-3", "Ship the engine command") == "lab"
    assert cockpit._classify_lane("T-4", "Prepare the cloud exam") == "study"


def test_plan_opens_on_all_lanes():
    assert "lane: 'all'" in cockpit_page.COCKPIT_HTML_TEMPLATE


def test_review_never_prints_raw_json():
    assert "JSON.stringify(k.routing_waste" not in cockpit_page.COCKPIT_HTML_TEMPLATE


def test_heading_focus_has_no_ring():
    assert 'h1[tabindex="-1"]:focus' in cockpit_page.COCKPIT_HTML_TEMPLATE


def test_mock_tab_loads_its_labeled_topic_picker_styles():
    src = open(mockui.__file__, encoding="utf-8").read()
    assert "mockStyle()" in src and ".mk-setup-control" in src and 'for="mock-topic"' in src


def test_idle_live_badge_does_not_reload_the_page():
    src = open(liveui.__file__, encoding="utf-8").read()
    assert "} else location.reload();" not in src


def test_replies_do_not_mention_a_chatgpt_connector():
    assert "ChatGPT connector" not in open(cockpit.__file__, encoding="utf-8").read()


def test_life_says_no_plan_instead_of_rest_when_nothing_is_planned():
    src = open(lifeui.__file__, encoding="utf-8").read()
    assert "No training plan yet" in src
