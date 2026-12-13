"""The why strip, capture box and wins on Today. Runs the page script in node with made-up data."""
import json
import re
import shutil
import subprocess

import pytest

from lifeos import captureui, cockpit

NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
ESC = "const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');"
GOALS = [
    {"title": "Learn German", "why": "To work here freely.", "target": "2027-12-31", "area": "german", "status": "active", "days_left": 383, "week_hours": 2.5, "milestones": [], "done": 0, "total": 0},
    {"title": "Finish the degree", "why": "A strong grade opens doors.", "target": "2028-03", "area": "study", "status": "active", "days_left": 474, "week_hours": 0, "milestones": [], "done": 0, "total": 0},
    {"title": "Suggested", "why": "Not mine yet.", "target": "", "area": "", "status": "proposed", "days_left": None, "week_hours": None, "milestones": [], "done": 0, "total": 0},
]


def run(data, js):
    pre = (ESC + f"const DATA={json.dumps(data)};const state={{}};const posts=[];const toasts=[];const toast=m=>toasts.push(m);const refreshState=()=>{{}};"
           "const apiPost=async(p,b)=>{posts.push([p,b]);return {ok:true}};"
           "const isoLocal=d=>d.toISOString().slice(0,10);const document={addEventListener(){},getElementById(){return null}};const emptyState=(l,f)=>`<div class=\"empty-state\">${l}${f||''}</div>`;")
    p = subprocess.run(["node", "-e", pre + captureui.CAPTURE_JS + js], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr[:500]
    return p.stdout


def data(**kw):
    d = {"goals": GOALS, "week": {"health": {"sleep_avg": 7.5, "energy_avg": 4}}, "capture": {"inbox": [{"date": "2026-12-13", "text": "Try a demo"}], "wins": [{"date": "2026-12-12", "text": "Explained my code"}]}}
    d.update(kw)
    return d


@NODE
def test_the_strip_quotes_the_owners_own_why_and_only_for_active_goals():
    seen = {run(data(), f"console.log(whyStrip({d}))").split("<blockquote>")[1].split("</blockquote>")[0] for d in range(1, 15)}
    assert seen == {"To work here freely.", "A strong grade opens doors."}


@NODE
def test_every_number_in_the_strip_comes_from_the_data():
    out = run(data(), "console.log(whyStrip())")
    text = re.sub(r"<[^>]+>", " ", out)
    allowed = set(re.findall(r"\d+(?:\.\d+)?", json.dumps(data())))
    assert set(re.findall(r"\d+(?:\.\d+)?", text)) <= allowed


@NODE
def test_a_low_sleep_or_energy_day_gets_the_gentle_line_without_targets():
    out = run(data(week={"health": {"sleep_avg": 5.2, "energy_avg": 4}}), "console.log(whyStrip())")
    assert "Lighter day" in out and "days" not in out


@NODE
def test_no_pep_talk_words_and_nothing_without_goals():
    banned = ["amazing", "crushing", "unstoppable", "you got this", "!"]
    out = run(data(), "console.log(whyStrip())").lower()
    assert not [b for b in banned if b in out]
    assert run(data(goals=[]), "console.log(JSON.stringify(whyStrip()))").strip() == '""'


@NODE
def test_capture_card_lists_open_items_wins_and_escapes_text():
    d = data(capture={"inbox": [{"date": "2026-12-13", "text": "<b>x</b>"}], "wins": [{"date": "2026-12-12", "text": "Won"}]})
    out = run(d, "console.log(captureCard())")
    assert "&lt;b&gt;" in out and "<b>x" not in out and "Won" in out and "Make task" in out


@NODE
def test_saving_an_idea_and_logging_a_win_post_to_the_capture_endpoint():
    out = run(data(), "capSend('idea','Look into evals');capSend('win','Merged it');setTimeout(()=>console.log(JSON.stringify(posts)),10)")
    assert json.loads(out) == [["/api/capture", {"action": "add", "kind": "idea", "text": "Look into evals"}], ["/api/capture", {"action": "add", "kind": "win", "text": "Merged it"}]]


@NODE
def test_page_places_the_strip_and_card_on_today(tmp_path):
    html = cockpit.render_cockpit_html(tmp_path)
    assert "${whyStrip()}" in html and "${captureCard()}" in html


def upcoming_data():
    g = [dict(GOALS[0], milestones=[{"text": "Speak ten minutes", "done": False, "date": "2099-03-01"}, {"text": "Done thing", "done": True, "date": "2099-01-01"}])]
    return data(goals=g, capture={"inbox": [], "wins": [], "reminders": [{"date": "2000-01-01", "text": "Old one"}, {"date": "2099-02-01", "text": "Future one"}]},
                exam_radar=[{"topic": "Statistics", "days_left": 12, "kind": "exam"}, {"topic": "Past", "days_left": -3, "kind": "exam"}])


@NODE
def test_upcoming_merges_reminders_open_milestones_and_exams_soonest_first():
    out = run(upcoming_data(), "console.log(JSON.stringify(upcomingItems().map(i=>i.text)))")
    assert json.loads(out) == ["Old one", "Statistics (exam)", "Future one", "Speak ten minutes"]


@NODE
def test_overdue_reminder_is_marked_and_can_be_done_and_the_card_escapes_text():
    d = upcoming_data()
    d["capture"]["reminders"][0]["text"] = "<i>x</i>"
    out = run(d, "console.log(upcomingCard())")
    assert "overdue" in out and "&lt;i&gt;" in out and "<i>x" not in out and "remindDone(0)" in out


@NODE
def test_adding_a_reminder_posts_date_and_text():
    out = run(data(), "remindSend('2026-12-18','Permit proof');setTimeout(()=>console.log(JSON.stringify(posts)),10)")
    assert json.loads(out) == [["/api/capture", {"action": "remind", "date": "2026-12-18", "text": "Permit proof"}]]


@NODE
def test_page_places_the_upcoming_card_on_today(tmp_path):
    assert "${upcomingCard()}" in cockpit.render_cockpit_html(tmp_path)


def learn_data():
    return data(hourly_learning={"today": 3, "last": {"title": "Process vs thread", "track": "class", "at": "2026-12-14T10:07"},
                          "tracks": [{"track": "class", "accuracy": 82, "answers": 20}, {"track": "career", "accuracy": 41, "answers": 12}, {"track": "german", "accuracy": 50, "answers": 0}]})


@NODE
def test_learning_card_shows_today_count_last_lesson_and_flags_the_weakest_track():
    out = run(learn_data(), "console.log(learningCard())")
    assert "3 lessons today" in out and "Process vs thread" in out and "career" in out and "41%" in out and "weakest" in out


@NODE
def test_learning_card_is_quiet_without_lessons_and_escapes_text():
    d = learn_data()
    d["hourly_learning"]["last"]["title"] = "<b>x</b>"
    assert "&lt;b&gt;" in run(d, "console.log(learningCard())")
    assert run(data(), "console.log(learningCard()==='')").strip() == "true"


@NODE
def test_page_places_the_learning_card_on_today(tmp_path):
    assert "${learningCard()}" in cockpit.render_cockpit_html(tmp_path)
