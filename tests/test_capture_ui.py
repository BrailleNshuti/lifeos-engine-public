"""The why strip, capture box and wins on Today. Runs the page script in node with made-up data."""
import json
import re
import shutil
import subprocess

import pytest

from lifeos import captureui, cockpit, cockpit_page, priorityui

NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
ESC = "const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');"
GOALS = [
    {"title": "Learn German", "why": "To work here freely.", "target": "2027-12-31", "area": "german", "status": "active", "days_left": 383, "week_hours": 2.5, "milestones": [], "done": 0, "total": 0},
    {"title": "Finish the degree", "why": "A strong grade opens doors.", "target": "2028-03", "area": "study", "status": "active", "days_left": 474, "week_hours": 0, "milestones": [], "done": 0, "total": 0},
    {"title": "Suggested", "why": "Not mine yet.", "target": "", "area": "", "status": "proposed", "days_left": None, "week_hours": None, "milestones": [], "done": 0, "total": 0},
]


def run(data, js):
    pre = ("Object.defineProperty(globalThis,'crypto',{value:require('node:crypto').webcrypto,configurable:true});" + ESC + f"const DATA={json.dumps(data)};const state={{}};const posts=[];const toasts=[];const toast=m=>toasts.push(m);const refreshState=()=>{{}};"
           "const apiPost=async(p,b)=>{posts.push([p,b]);return {ok:true}};"
           "const isoLocal=d=>d.toISOString().slice(0,10);const document={addEventListener(){},getElementById(){return null}};const emptyState=(l,f)=>`<div class=\"empty-state\">${l}${f||''}</div>`;")
    p = subprocess.run(["node", "-"], input=pre + captureui.CAPTURE_JS + priorityui.PRIORITY_JS + js, capture_output=True, text=True, encoding="utf-8")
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
def test_only_explicit_gentle_day_gets_the_lighter_line():
    d = data(week={"health": {"sleep_avg": 5.2, "energy_avg": 4}})
    ordinary = run(d, "console.log(whyStrip(1))")
    explicit = run(d, "console.log(whyStrip(1,true))")
    assert "Lighter day" not in ordinary
    assert "Lighter day" in explicit and "days" not in explicit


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
    out = run(data(), """
      (async()=>{await capSend('idea','Look into evals'); await capSend('win','Merged it');
        console.log(JSON.stringify(posts));})()
    """)
    got = json.loads(out)
    assert [(path, body["action"], body["kind"], body["text"]) for path, body in got] == [
        ("/api/capture", "add", "idea", "Look into evals"), ("/api/capture", "add", "win", "Merged it"),
    ]
    assert all(re.fullmatch(r"[a-f0-9]{32}", body["request_id"]) for _, body in got)
    assert got[0][1]["request_id"] != got[1][1]["request_id"]


@NODE
def test_capture_request_reference_survives_reload_until_acknowledged():
    out = run(data(), """
      const saved=new Map(), readStudioRecord=k=>saved.get(k), writeStudioRecord=(k,v)=>saved.set(k,v);
      (async()=>{const text='My synthetic capture draft';
        const first=await captureIntent('idea',text);
        capturePending.clear();
        const second=await captureIntent('idea',text);
        const row=saved.get('capture_request_idea');
        captureIntentDone('idea',second);
        const third=await captureIntent('idea',text);
        console.log(JSON.stringify([first.id,second.id,third.id,JSON.stringify(row)]));})()
    """)
    first, second, third, stored = json.loads(out)
    assert first == second and third != second
    assert "My synthetic capture draft" not in stored



@NODE
def test_page_places_the_strip_and_card_on_today(tmp_path):
    html = cockpit.render_cockpit_html(tmp_path)
    assert "${whyStrip(undefined,ctx.gentle)}" in html and "${captureCard()}" in html


def upcoming_data():
    g = [dict(GOALS[0], milestones=[{"text": "Speak ten minutes", "done": False, "date": "2099-03-01"}, {"text": "Done thing", "done": True, "date": "2099-01-01"}])]
    return data(goals=g, capture={"inbox": [], "wins": [], "reminders": [{"date": "2000-01-01", "text": "Old one", "id": "old"}, {"date": "2099-02-01", "text": "Future one", "id": "future"}]},
                exam_radar=[{"topic": "Statistics", "date": "2026-12-25", "days_left": 12, "kind": "exam"}, {"topic": "Past", "date": "2026-12-10", "days_left": -3, "kind": "exam"}])


@NODE
def test_upcoming_merges_reminders_open_milestones_and_exams_soonest_first():
    out = run(upcoming_data(), "console.log(JSON.stringify(upcomingItems('2026-12-13').map(i=>i.text)))")
    assert json.loads(out) == ["Old one", "Statistics", "Future one", "Speak ten minutes"]


@NODE
def test_overdue_reminder_is_marked_and_can_be_done_and_the_card_escapes_text():
    d = upcoming_data()
    d["capture"]["reminders"][0]["text"] = "<i>x</i>"
    out = run(d, "console.log(upcomingCard())")
    assert "overdue" in out and "&lt;i&gt;" in out and "<i>x" not in out and 'data-id="old"' in out


@NODE
def test_adding_a_reminder_posts_date_and_text():
    out = run(data(), "remindSend('2026-12-18','Permit proof');setTimeout(()=>console.log(JSON.stringify(posts)),10)")
    assert json.loads(out) == [["/api/capture", {"action": "remind", "date": "2026-12-18", "text": "Permit proof"}]]


@NODE
def test_capture_controls_send_item_ids_and_conversion_uses_one_request():
    d = data(capture={"inbox": [{"date": "2000-01-01", "text": "Test", "id": "idea-id"}], "wins": [],
                      "reminders": [{"date": "2000-01-01", "text": "Reminder", "id": "reminder-id"}]})
    out = run(d, """
      (async () => {
        console.log(JSON.stringify([captureCard(), upcomingCard()]));
        await Promise.all([capTask('idea-id'), capTask('idea-id')]);
        await capClear('idea-id');
        await remindDone('reminder-id');
        console.log(JSON.stringify(posts));
      })();
    """).splitlines()
    capture, upcoming = json.loads(out[0])
    assert 'data-id="idea-id"' in capture and 'data-id="reminder-id"' in upcoming
    assert json.loads(out[-1]) == [
        ["/api/capture", {"action": "convert", "id": "idea-id"}],
        ["/api/capture", {"action": "clear", "id": "idea-id"}],
        ["/api/capture", {"action": "remind_done", "id": "reminder-id"}],
    ]


@NODE
def test_page_places_the_upcoming_card_on_today(tmp_path):
    assert "${upcomingCard(ctx.entries,ctx)}" in cockpit.render_cockpit_html(tmp_path)


@NODE
def test_capture_clears_only_the_acknowledged_draft():
    script = """
      const input = {value: 'Keep this draft'};
      let finish;
      const pending = new Promise(resolve => {finish = resolve});
      (async () => {
        const save = saveDraft(input, () => pending);
        const whileSaving = input.value;
        input.value = 'Typed while saving';
        finish({ok: true});
        await save;
        const afterSuccess = input.value;
        await saveDraft(input, async () => null);
        const afterFailure = input.value;
        await saveDraft(input, async () => ({ok: true}));
        console.log(JSON.stringify([whileSaving, afterSuccess, afterFailure, input.value]));
      })();
    """
    assert json.loads(run(data(), script)) == [
        "Keep this draft", "Typed while saving", "Typed while saving", "",
    ]


@NODE
def test_hard_deadline_beats_study_and_is_visible_in_upcoming():
    d = data(tasks=[
        {"id": "T-open", "goal": "Submit signed document", "due": "2026-12-15", "lane": "personal", "status": "doing"},
        {"id": "T-done", "goal": "Old document", "due": "2026-12-12", "status": "done"},
    ], exam_radar=[{"topic": "Statistics", "date": "2026-12-23", "days_left": 10, "kind": "exam"}])
    out = run(d, """
      const day = '2026-12-13';
      console.log(JSON.stringify([urgentCommitment(day), upcomingItems(day)]));
    """)
    urgent, entries = json.loads(out)
    assert urgent["text"] == "Submit signed document"
    assert urgent["days"] == 2
    assert [entry["text"] for entry in entries] == ["Submit signed document", "Statistics"]


@NODE
def test_application_deadlines_keep_the_next_step_and_exclude_closed_items():
    d = data(applications={"due": [
        {"item": "Programme application", "days_left": 1, "kind": "application", "status": "waiting", "next": "Collect signature"},
        {"item": "Sent application", "days_left": 0, "kind": "application", "status": "submitted"},
    ]})
    result = json.loads(run(d, "console.log(JSON.stringify(urgentCommitment('2026-12-13')))"))
    assert result["text"] == "Programme application"
    assert result["detail"] == "Collect signature"


@NODE
def test_weekly_plan_dates_only_lead_today_when_explicitly_marked_as_deadlines(tmp_path):
    (tmp_path / "now.md").write_text(
        "## Deadlines\n- Dec 2026: Unspecific window\n- 13 Dec 2026: Check the notes\n"
        "- 18 Dec 2026: Submit records · deadline\n",
        encoding="utf-8",
    )
    state = cockpit.build_cockpit_data(tmp_path)
    items = state["plan_deadlines"]
    out = run(data(plan_deadlines=items), """
      const day = '2026-12-13';
      console.log(JSON.stringify([urgentCommitment(day), upcomingItems(day)]));
    """)
    urgent, entries = json.loads(out)
    assert urgent["text"] == "Submit records"
    assert [entry["text"] for entry in entries] == ["Unspecific window", "Check the notes", "Submit records"]
    assert [entry["hard"] for entry in entries] == [False, False, True]


@NODE
def test_overdue_reminders_stay_visible_without_displacing_a_real_deadline():
    d = data(tasks=[
        {"id": "stale", "goal": "Old task", "due": "2026-10-01", "status": "inbox"},
        {"id": "today", "goal": "Due today", "due": "2026-12-14", "status": "doing"},
    ], capture={"reminders": [{"id": "reminder", "text": "Overdue reminder", "date": "2026-12-13"}]})
    result = json.loads(run(d, """
      const today='2026-12-14', items=upcomingItems(today);
      console.log(JSON.stringify([urgentCommitment(today).task, deadlineRail(items)]));
    """))
    assert result[0] == "today"
    assert "Overdue" in result[1] and "Overdue reminder" in result[1]


@NODE
def test_exam_result_does_not_count_an_ungraded_answer_as_weak():
    match = re.search(r"function quickExamReport\(.*?\n}\n", cockpit_page.COCKPIT_HTML_TEMPLATE, re.S)
    assert match
    out = run(data(), match.group() + """
      console.log(quickExamReport([{evaluation: {graded: true, score: .88}}, {evaluation: {graded: false}}]));
      console.log(quickExamReport([{evaluation: {graded: false}}]));
    """)
    assert "88% rubric coverage" in out
    assert "0 scored answers need review" in out
    assert "1 awaiting review" in out
    assert "No graded answers yet" in out


def learn_data():
    return data(hourly_learning={"today": 3, "last": {"title": "Process vs thread", "track": "class", "at": "2026-12-14T10:07"},
                          "tracks": [{"track": "class", "accuracy": 80, "answers": 20, "right": 16}, {"track": "career", "accuracy": 42, "answers": 12, "right": 5}, {"track": "german", "accuracy": 0, "answers": 0, "right": 0}]})


@NODE
def test_learning_card_shows_today_count_last_lesson_and_flags_the_weakest_track():
    out = run(learn_data(), "console.log(learningCard())")
    assert "3 lessons today" in out and "Process vs thread" in out and "career" in out and "5 of 12 correct" in out and "weakest" in out


@NODE
def test_learning_card_is_quiet_without_lessons_and_escapes_text():
    d = learn_data()
    d["hourly_learning"]["last"]["title"] = "<b>x</b>"
    assert "&lt;b&gt;" in run(d, "console.log(learningCard())")
    assert run(data(), "console.log(learningCard()==='')").strip() == "true"


@NODE
def test_learning_card_reports_actual_correct_answers():
    d = learn_data()
    d["hourly_learning"]["tracks"] = [{"track": "career", "accuracy": 33, "answers": 1, "right": 0}]
    out = run(d, "console.log(learningCard())")
    assert "0 of 1 correct" in out and "33%" not in out


@NODE
def test_page_places_the_learning_card_on_today(tmp_path):
    assert "${learningCard()}" in cockpit.render_cockpit_html(tmp_path)


@NODE
def test_deadline_rail_never_counts_down_targets_or_windows():
    state = data(tasks=[{"id": "T-open", "goal": "Finish CV draft", "due": "2026-12-16", "status": "doing"}],
                 plan_deadlines=[{"date":"2026-12-10","end":"2026-12-19","approx":True,"text":"Project window"}],
                 exam_radar=[{"topic":"Tentative exam","date":"2026-12-14","status":"target"},
                             {"topic":"Confirmed exam","date":"2027-01-03","status":"confirmed"}])
    got = run(state, """
    const rows = upcomingItems('2026-12-14');
    console.log(JSON.stringify([urgentCommitment('2026-12-14').text, deadlineRail(rows), rows]));
    """)
    urgent, html, rows = json.loads(got)
    assert urgent == "Finish CV draft"
    assert "Next 7 days" in html and "Extend to 30 days · 1 more" in html
    assert "2026-12-10 to 2026-12-19" in html and "In 20 days" in html
    assert "overdue" not in html
    assert next(row for row in rows if row["text"] == "Tentative exam")["when"] == "2026-12-14"


@NODE
def test_reason_comes_from_the_selected_candidate_and_deferrals_do_not_hide_facts():
    got = run(data(), """
      const candidates=[{key:'s',rank:10,days:1,tie:0,title:'Exam practice',reason:'Confirmed sitting'},
        {key:'d',rank:10,days:1,tie:1,title:'Finish CV draft',reason:'Dated task'}];
      const selected=chooseToday(candidates,{},'2030-01-02');
      const other=chooseToday(candidates,{date:'2030-01-02',skipped:['s']},'2030-01-02');
      console.log(JSON.stringify([selected.reason,other.reason,candidates.length]));
    """)
    assert json.loads(got) == ['Confirmed sitting','Dated task',2]
