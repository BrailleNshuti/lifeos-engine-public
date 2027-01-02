"""Design upgrade, batch A: tokens and contrast, one corner scale, a finder that lands on the exact item, calmer phone header.
Made-up data only."""
import json
import re
import shutil
import subprocess

import pytest

from lifeos import cockpit, navui

NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

DATA = {"study_engine": {
    "sources": [{"title": "Notes", "subject": "algorithms", "path": "learning/a.md"},
                {"title": "Notes", "subject": "german", "path": "learning/g.md"},
                {"title": "Loose capture", "subject": "misc", "path": "learning/loose.md"}],
    "curricula": [{"title": "Algorithms", "steps": [{"source_path": "learning/a.md"}]},
                  {"title": "German", "steps": [{"source_path": "learning/g.md"}]}]},
    "tasks": [{"id": "T-1", "goal": "Write the cloud report", "lane": "work", "status": "inbox"}]}


def run(js):
    pre = (f"const log=[];const state={{tab:'today',selectedSource:0,selectedCurriculum:0,soloSource:'',lane:'study',status:'all',highlightTask:''}};"
           f"const DATA={json.dumps(DATA)};const esc=x=>x;const document={{addEventListener(){{}},getElementById(){{return null}},querySelector(){{return null}}}};"
           "const setTab=t=>log.push(t);")
    out = subprocess.run(["node", "-"], input=pre + navui.NAV_JS + js, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return json.loads(out)


@NODE
def test_source_in_a_curriculum_opens_that_curriculum_and_exact_source():
    out = run("findList=findRun('notes');const i=findList.findIndex(r=>r.key==='learning/g.md');findGo(i);"
              "console.log(JSON.stringify([log,state.selectedSource,state.selectedCurriculum,state.soloSource]))")
    assert out == [["study"], 1, 1, ""]


@NODE
def test_two_sources_with_the_same_title_stay_distinct():
    out = run("console.log(JSON.stringify(findRun('notes').filter(r=>r.kind==='source').map(r=>r.key)))")
    assert sorted(out) == ["learning/a.md", "learning/g.md"]


@NODE
def test_source_outside_every_curriculum_is_opened_on_its_own():
    out = run("findList=findRun('loose');findGo(0);console.log(JSON.stringify([log,state.selectedSource,state.soloSource]))")
    assert out == [["study"], 2, "learning/loose.md"]


@NODE
def test_task_result_clears_filters_and_marks_the_task():
    out = run("findList=findRun('cloud');findGo(0);console.log(JSON.stringify([log,state.lane,state.status,state.highlightTask]))")
    assert out == [["projects"], "all", "all", "T-1"]


@NODE
def test_page_script_parses(demo):
    html = cockpit.render_cockpit_html(demo)
    script = re.findall(r"<script>(.*?)</script>", html, re.S)[-1]
    p = subprocess.run(["node", "--check", "-"], input=script.encode("utf-8"), capture_output=True)
    assert p.returncode == 0, p.stderr.decode('utf-8', 'replace')[:400]


# ---------------------------------------------------------------- contrast

def _lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def tokens(html, block):
    css = re.search(r":root\{(.*?)\n\}", html, re.S).group(1) if block == "light" else re.search(r"body\.night\{([^}]*)\}", html).group(1)
    return dict(re.findall(r"--([a-z0-9-]+):(#[0-9A-Fa-f]{6})", css))


@pytest.fixture
def html(demo):
    return cockpit.render_cockpit_html(demo)


def test_light_tokens_meet_aa(html):
    from lifeos import tokens as tk
    t = tk.LIGHT
    pairs = [("ink", "bg"), ("muted", "surface"), ("muted", "raised"), ("faint", "surface"), ("faint", "raised"), ("warn", "surface"),
             ("win", "surface"), ("accent", "surface"), ("ok", "surface"), ("bad", "surface")]
    bad = {f"{a}/{b}": round(ratio(t[a], t[b]), 2) for a, b in pairs if ratio(t[a], t[b]) < 4.5}
    assert not bad, bad
    assert ratio(t["on_accent"], t["accent"]) >= 4.5


def test_dark_tokens_meet_aa_and_dark_ink_on_accent_fills(html):
    from lifeos import tokens as tk
    t = tk.DARK
    pairs = [("ink", "surface"), ("muted", "surface"), ("faint", "surface"), ("warn", "surface"), ("accent", "surface"), ("ok", "surface"), ("bad", "surface")]
    bad = {f"{a}/{b}": round(ratio(t[a], t[b]), 2) for a, b in pairs if ratio(t[a], t[b]) < 4.5}
    assert not bad, bad
    assert ratio("#0A0C12", t["accent"]) >= 7 and ratio("#0A0C12", t["ok"]) >= 7


def test_finder_row_and_active_subnav_count_stay_readable(html):
    assert re.search(r"body\.night \.find-row\.on[^{]*\{[^}]*color:#0A0C12", html)
    assert re.search(r"\.subnav \.chip\.on \.mono\{[^}]*color:inherit", html)


# ---------------------------------------------------------------- one shape language

def test_one_corner_scale_and_no_sharp_chips(html):
    assert "--r-s:6px" in html and "--r:10px" in html and "--r-lg:14px" in html
    assert "border-radius:2px" not in html
    assert re.search(r"\.hero\{[^}]*border-radius:var\(--r-lg\)", html)
    assert re.search(r"\.compass-hero\{[^}]*border-radius:var\(--r-lg\)", html)


def test_numbers_do_not_jitter(html):
    m = re.search(r"([^{}]*)\{font-variant-numeric:tabular-nums\}", html.split("/* polish */")[1])
    assert m, "no tabular-nums rule in the polish layer"
    for sel in (".session-clock", ".ring b", ".stat .n", ".slot .t", "#live-badge"):
        assert sel in m.group(1)


def test_six_nav_buttons_have_an_icon(demo):
    assert navui.NAV_HTML.count('<svg class="nav-ic"') == 6 and "aria-hidden" in navui.NAV_HTML


# ---------------------------------------------------------------- phone and Today

def test_phone_top_bar_has_a_backdrop(html):
    assert re.search(r"@media \(max-width:759px\)\{[^@]*body::before\{[^}]*backdrop-filter", html)


def test_toast_sits_above_the_phone_bar(html):
    assert re.search(r"@media \(max-width:759px\)\{[^@]*\.toast\{[^}]*bottom:calc\(", html)


def test_today_card_is_calm_and_has_one_real_primary_button(html):
    from lifeos.priorityui import PRIORITY_JS
    card = PRIORITY_JS.split("function todayPrimary(", 1)[1].split("function todayTimeOptions(", 1)[0]
    assert 'id="today-main-action"' in card and 'class="btn primary"' in card
    assert 'class="chip"' not in card and 'streak' not in card.lower()


def test_five_step_loop_is_folded_and_skip_link_does_not_route(html):
    assert re.search(r'<details class="quiet-details"><summary>[^<]*</summary>\s*<div class="learning-loop">', html)
    assert 'href="#view"' not in html or "preventDefault" in re.search(r'<a class="skip"[^>]*>', html).group(0)


def test_sidebar_badge_and_proof_placeholder_do_not_clip(html):
    assert "#week-badge{white-space:nowrap" in html
    assert "solved query, derivation, explanation, code or corrected error" not in html


def test_life_week_strip_has_no_inner_scrollbar():
    from lifeos import lifeui
    assert "overflow-x:auto" not in lifeui.LIFE_JS.split(".lf-week{")[1].split("}")[0]
