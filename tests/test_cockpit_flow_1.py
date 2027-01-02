"""Flow fixes from the student reviews: no pre-ticked 'moved today', Back button, German in the hours form, laws read from rules.md. Made-up data."""
import json
import re
import shutil
import subprocess

import pytest

from lifeos import cockpit

HTML = None


def page(demo):
    global HTML
    HTML = HTML or cockpit.render_cockpit_html(demo)
    return HTML


def fn(html, name):
    m = re.search(r"(async )?function " + name + r"\(.*?\n}\n|(async )?function " + name + r"\([^\n]*", html, re.S)
    return m.group(0)


def test_moved_today_is_not_pre_ticked(demo):
    html = page(demo)
    assert "gym:'yes'" not in html
    body = fn(html, "submitCheckin")
    assert "Pick yes or no for moving today" in body and body.index("Pick yes or no") < body.index("apiPost")


def test_back_button_and_new_tabs_start_at_the_top(demo):
    html = page(demo)
    assert "hashchange" in html and "scrollTo(0" in html
    assert "function showTab" in html


def test_hours_form_offers_german_by_default(tmp_path):
    (tmp_path / "now.md").write_text("# Now\n", encoding="utf-8")
    ids = [a["id"] for a in cockpit.build_cockpit_data(tmp_path)["profile"]["areas"]]
    assert ids == ["german", "study", "lab", "work"]


def test_laws_are_read_from_the_owners_rules_file(tmp_path):
    (tmp_path / "now.md").write_text("# Now\n", encoding="utf-8")
    (tmp_path / "rules.md").write_text("# Rules\n## The Code\n1. Made-up first law. Detail.\n2. Made-up second law.\n## Routing\n- x\n", encoding="utf-8")
    laws = cockpit.build_cockpit_data(tmp_path)["laws"]
    assert [l["title"] for l in laws] == ["Made-up first law.", "Made-up second law."]
    assert laws[0]["detail"] == "Detail."


def test_laws_fall_back_to_empty_and_page_shows_the_owners_rules_only(tmp_path, demo):
    (tmp_path / "now.md").write_text("# Now\n", encoding="utf-8")
    assert cockpit.build_cockpit_data(tmp_path)["laws"] == []
    body = fn(page(demo), "renderLoops")
    assert "DATA.laws" in body and "Twelve Laws" not in body and "Core under 2,000 tokens" not in body


def test_today_leads_with_one_action_without_a_daily_scorecard(demo):
    html = page(demo)
    body = fn(html, "renderToday")
    assert body.index("${todayMain(ctx)}") < body.index("${upcomingCard(ctx.entries,ctx)}")
    assert "scoreCard(" not in body and "scoreLine(" not in body and "rescueCard(" not in body
    assert "Optional check-in" in fn(html, "todayTools")


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_due_recall_is_optional_and_empty_day_has_no_fallback_task():
    from lifeos.priorityui import PRIORITY_JS
    script = PRIORITY_JS + """
      let due=0;function reviewCount(){return due;}
      console.log(JSON.stringify([todayRecallCandidate(false),(due=2,todayRecallCandidate(true))]));
    """
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    empty, recall = json.loads(result.stdout)
    assert empty is None and recall["action"] == "recall" and recall["label"] == "Open recall"


def test_project_catalogue_is_folded_so_one_next_proof_leads(demo):
    html = page(demo)
    body = fn(html, "renderProjectChamber")
    assert body.count("projectFold('Project catalogue") == 1
    assert body.index("${nextCard}") < body.index("projectFold('Project catalogue")
