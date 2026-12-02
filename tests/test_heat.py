"""Design PR C: the evidence heatmap counts kinds of evidence per day, and Life has one-tap hours. Made-up data."""
import datetime as dt
import json
import shutil
import subprocess

import pytest

from lifeos import cockpit, heat, lifeui

TODAY = dt.date(2026, 12, 2)  # a Wednesday


def write(home, name, text):
    path = home / "logs" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def day(h, iso):
    return next(d for w in h["weeks"] for d in w["days"] if d["date"] == iso)


def test_empty_home_gives_twelve_monday_weeks_ending_this_week(tmp_path):
    h = heat.heat(tmp_path, TODAY)
    assert len(h["weeks"]) == 12 and all(len(w["days"]) == 7 for w in h["weeks"])
    assert h["weeks"][-1]["start"] == "2026-11-30" and h["weeks"][0]["start"] == "2026-09-14"
    assert (h["active_days"], h["total_days"]) == (0, 80)
    assert day(h, "2026-12-03")["future"] and not day(h, "2026-12-02")["future"]


def test_a_day_counts_kinds_of_evidence_not_rows(tmp_path):
    write(tmp_path, "hours.csv", "date,area,hours,note\n" + "".join(f"2026-12-01,study,0.5,block {i}\n" for i in range(9)))
    h = heat.heat(tmp_path, TODAY)
    assert day(h, "2026-12-01")["kinds"] == ["hours"] and day(h, "2026-12-01")["level"] == 1
    write(tmp_path, "health.csv", "date,sleep_h,gym,energy_1_5,note\n2026-12-01,7,yes,4,\n")
    write(tmp_path, "proofs.csv", "date,area,proof,link\n2026-12-01,lab,tests green,https://example.org/a\n")
    h = heat.heat(tmp_path, TODAY)
    assert day(h, "2026-12-01")["kinds"] == ["check-in", "hours", "proof"] and day(h, "2026-12-01")["level"] == 3


def test_recall_and_drill_logs_count_and_level_is_capped_at_four(tmp_path):
    write(tmp_path, "health.csv", "date,sleep_h,gym,energy_1_5,note\n2026-11-20,7,no,3,\n")
    write(tmp_path, "hours.csv", "date,area,hours,note\n2026-11-20,german,0.5,\n")
    write(tmp_path, "proofs.csv", "date,area,proof,link\n2026-11-20,lab,x,https://example.org\n")
    write(tmp_path, "study-attempts.jsonl", json.dumps({"date": "2026-11-20", "question_id": "q1", "rating": "good"}) + "\n")
    write(tmp_path, "drill.jsonl", json.dumps({"at": "2026-11-20T09:30", "kind": "quiz", "subject": "sql", "score": 3, "total": 5}) + "\n")
    d = day(heat.heat(tmp_path, TODAY), "2026-11-20")
    assert d["kinds"] == ["check-in", "hours", "proof", "recall", "drill"] and d["level"] == 4


def test_bad_lines_dates_outside_the_window_and_future_rows_are_ignored(tmp_path):
    write(tmp_path, "drill.jsonl", "not json\n[1]\n" + json.dumps({"at": "garbage"}) + "\n" + json.dumps({"at": "2026-12-20T10:00"}) + "\n"
          + json.dumps({"at": "2025-01-01T10:00"}) + "\n")
    write(tmp_path, "hours.csv", "date,area,hours,note\n2026-13-45,study,1,\n,study,1,\n2026-12-02,study,0,zero hours\n")
    h = heat.heat(tmp_path, TODAY)
    assert h["active_days"] == 0 and h["kinds"] == {}


def test_totals_and_kind_counts_and_no_private_text_leaves_the_module(tmp_path):
    write(tmp_path, "proofs.csv", "date,area,proof,link\n2026-12-01,lab,SECRET-PROOF-TEXT,https://example.org/secret\n2026-11-30,lab,more,https://example.org\n")
    write(tmp_path, "hours.csv", "date,area,hours,note\n2026-12-01,work,2,PRIVATE NOTE\n")
    h = heat.heat(tmp_path, TODAY)
    assert h["active_days"] == 2 and h["kinds"] == {"proof": 2, "hours": 1}
    text = json.dumps(h)
    assert "SECRET" not in text and "PRIVATE" not in text and "example.org" not in text


def test_state_carries_the_heatmap(demo):
    state = cockpit.build_cockpit_data(demo)
    assert "heat" in state and len(state["heat"]["weeks"]) == 12


# ---------------------------------------------------------------- the Life tab

pytestmark_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
ESC = "const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;').replace(/'/g,'&#39;');"


def run(js, pre=""):
    base = "const state={tab:'life'};const DATA={};" + ESC + "const toast=m=>{toasts.push(m)};const toasts=[];let refreshed=0;const refreshState=()=>{refreshed++};" + pre
    p = subprocess.run(["node", "-e", base + lifeui.LIFE_JS + js], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr[:500]
    return p.stdout


def sample_heat():
    return {"weeks": [{"start": f"2026-11-{3 + 7 * w:02d}", "days": [{"date": f"2026-11-{3 + 7 * w + i:02d}", "level": (i + w) % 5, "kinds": ["hours"] if (i + w) % 5 else [], "future": False} for i in range(7)]} for w in range(3)],
            "active_days": 17, "total_days": 21, "kinds": {"hours": 17}}


@pytestmark_node
def test_heatmap_is_an_image_with_a_summary_a_legend_and_a_text_alternative():
    html = run(f"console.log(renderHeat({json.dumps(sample_heat())}))")
    assert html.count('class="hm ') == 21 and 'role="img"' in html
    assert "17 of 21 days had evidence in the last 3 weeks" in html
    assert "<details" in html and "Week by week" in html and "<table" in html
    assert "ten rows of one kind do not" in html


@pytestmark_node
def test_heatmap_escapes_everything_and_is_empty_without_data():
    h = sample_heat()
    h["weeks"][0]["days"][0]["kinds"] = ["<img src=x onerror=alert(1)>"]
    html = run(f"console.log(renderHeat({json.dumps(h)}))")
    assert "<img" not in html and "&lt;img" in html
    assert run("console.log(JSON.stringify(renderHeat(null)))").strip() == '""'


@pytestmark_node
def test_one_tap_logs_thirty_minutes_once_and_ignores_a_second_tap():
    out = run("""
const calls = [];
globalThis.apiPost = async (path, body) => { calls.push([path, body]); return {ok:true}; };
(async () => { await Promise.all([quickLog('german'), quickLog('german')]); console.log(JSON.stringify({calls, toasts, refreshed})); })();
""")
    got = json.loads(out)
    assert got["calls"] == [["/api/log", {"action": "hours", "area": "german", "hours": "0.5"}]]
    assert got["refreshed"] == 1 and "30 min" in got["toasts"][0] and "German" in got["toasts"][0]


@pytestmark_node
def test_one_tap_refuses_unknown_areas_and_stays_quiet_when_the_save_fails():
    out = run("""
const calls = [];
globalThis.apiPost = async (path, body) => { calls.push(body); return null; };
(async () => { await quickLog('work'); await quickLog('lab'); console.log(JSON.stringify({calls, toasts, refreshed})); })();
""")
    got = json.loads(out)
    assert [c["area"] for c in got["calls"]] == ["lab"] and got["toasts"] == [] and got["refreshed"] == 0


@pytestmark_node
def test_life_page_places_the_heatmap_and_the_buttons_and_never_touches_local_storage_for_logs():
    html = run("DATA.life={}; DATA.heat=" + json.dumps(sample_heat()) + "; console.log(renderLife(new Date(2026,11,2,9,0)))")
    assert "Evidence" in html and 'class="hm ' in html
    assert html.count("quickLog(") == 3 and "Log a 30-minute block" in html
    assert "localStorage.setItem" not in lifeui.LIFE_JS.split("function quickLog")[1].split("function ")[0]
