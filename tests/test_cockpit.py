"""Tests for lifeos/cockpit.py (LifeOS visual command centre export and localhost API)."""
from http.server import HTTPServer
import json
import urllib.error
import shutil
import threading
import urllib.request

import pytest

from lifeos import cockpit, cockpit_page
from lifeos.cli import main


def test_cockpit_separates_intake_targets_from_application_dates(tmp_path):
    profile = {"masters_intakes": [
        {"intake": "2028-04", "goal": "Example University", "next": "Collect a transcript"},
        {"intake": "2028-31", "goal": "Impossible date"},
    ]}
    (tmp_path / "cockpit.json").write_text(json.dumps(profile), encoding="utf-8")
    data = cockpit.build_cockpit_data(tmp_path)
    assert data["profile"]["masters_intakes"] == [
        {"intake": "2028-04", "goal": "Example University", "next": "Collect a transcript"},
    ]
    assert data["applications"]["rows"] == []


@pytest.fixture
def home(tmp_path, demo):
    target = tmp_path / "home"
    shutil.copytree(demo, target)
    chamber = target / "learning" / "career-mastery" / "project-building-chamber.json"
    chamber.parent.mkdir(parents=True, exist_ok=True)
    chamber.write_text(json.dumps({
        "schema_version": 1,
        "updated": "2026-11-14",
        "region": "Germany / EU",
        "market_signals": [{"name": "Production Python", "why": "Employers need reliable services."}],
        "build_method": [{"stage": "Frame", "done_when": "A measurable problem is written."}],
        "projects": [{
            "id": "F01", "title": "Reliable Python service", "track": "Core", "stage": "Foundation",
            "why": "Proves software fundamentals.", "outcome": "A tested API.", "skills": ["Python"],
            "procedure": ["Define the contract", "Write tests"], "proofs": ["Green CI"],
            "metrics": ["All tests pass"], "interview_questions": ["Why this architecture?"],
        }],
        "interview_rubric": ["Problem", "Ownership", "Metric", "Trade-off", "Learning"],
        "sources": [{"label": "Example careers page", "url": "https://example.com/jobs"}],
    }), encoding="utf-8")
    (target / "cockpit.json").write_text(json.dumps({
        "targets": [{"title": "Example Cloud Practitioner (made up)", "when": "Spring 2030", "detail": "Invented notes"}],
    }), encoding="utf-8")
    return target


def test_cockpit_without_config_shows_neutral_defaults(home):
    (home / "cockpit.json").unlink()
    profile = cockpit.build_cockpit_data(home)["profile"]
    assert profile["targets"] == [] and profile["courses"] == [] and profile["owner"] == "" and profile["horizon"] == ""
    assert [a["id"] for a in profile["areas"]] == ["german", "study", "lab", "work"]


def test_cockpit_reads_targets_and_labels_from_the_data_home(home):
    (home / "cockpit.json").write_text(json.dumps({
        "owner": "Sam", "focus": "Made-up focus line", "horizon": "Demo milestone (2030-01-01)",
        "targets": [{"title": "Example Cloud Practitioner (made up)", "when": "Spring 2030", "detail": "Invented notes"}],
        "courses": [{"code": "DEMO-101", "title": "Example Algorithms", "focus": "Graphs and trees"}],
        "career_tracks": [{"title": "Example data role", "skills": ["Python engineering", "SQL"]}],
        "areas": [{"id": "study", "label": "made-up study"}],
    }), encoding="utf-8")
    data = cockpit.build_cockpit_data(home)
    assert data["profile"]["targets"][0]["title"] == "Example Cloud Practitioner (made up)"
    assert data["profile"]["courses"] == [{"code": "DEMO-101", "title": "Example Algorithms", "focus": "Graphs and trees"}]
    assert data["profile"]["career_tracks"] == [
        {"title": "Example data role", "skills": ["Python engineering", "SQL"]}
    ]
    assert data["profile"]["areas"] == [{"id": "study", "label": "made-up study"}]
    assert "Example Cloud Practitioner (made up)" in cockpit.render_cockpit_html(home)


def test_cockpit_career_direction_finds_each_tracks_weakest_evidence(home):
    (home / "cockpit.json").write_text(json.dumps({"career_tracks": [
        {"title": "Data Engineering", "skills": ["Python engineering", "SQL"]},
        {"title": "ML Engineering", "skills": ["Python engineering", "Statistics"]},
        {"title": "AI Engineering", "skills": ["Python engineering", "Model evaluation"]},
    ]}), encoding="utf-8")
    logs = home / "logs"
    logs.mkdir(exist_ok=True)
    (logs / "skills.md").write_text(
        "| skill | level 1-5 | target | proof | last deliberate practice | next small proof | last exam % |\n"
        "|---|---:|---:|---|---|---|---:|\n"
        "| Python engineering | 4 | 4 | shipped service | 2026-12-01 | harder service | 86% |\n"
        "| SQL | 2 | 4 | query kata | 2026-12-01 | tune a real query | 70% |\n"
        "| Model evaluation | 1 | 4 | baseline | 2026-12-01 | build a golden set | 55% |\n",
        encoding="utf-8",
    )

    direction = cockpit.build_cockpit_data(home)["career_direction"]

    assert [(row["title"], row["evidence_pct"]) for row in direction["tracks"]] == [
        ("Data Engineering", 75), ("ML Engineering", 50), ("AI Engineering", 63)
    ]
    assert direction["weakest_track"] == "ML Engineering"
    assert direction["tracks"][0]["next_skill"] == "SQL"
    assert direction["tracks"][0]["next_proof"] == "tune a real query"
    assert direction["tracks"][1]["next_skill"] == "Statistics"
    assert direction["tracks"][1]["next_proof"].startswith("Add this skill")


def test_cockpit_broken_config_falls_back_to_defaults(home):
    (home / "cockpit.json").write_text("{not json", encoding="utf-8")
    assert cockpit.build_cockpit_data(home)["profile"]["targets"] == []
    (home / "cockpit.json").write_text(json.dumps({
        "targets": "nope", "courses": [1, {"code": "missing title"}],
        "career_tracks": [1, {"title": "No skills"}, {"skills": ["SQL"]}],
        "areas": [1, {"label": "no id"}],
    }), encoding="utf-8")
    profile = cockpit.build_cockpit_data(home)["profile"]
    assert profile["targets"] == [] and profile["courses"] == []
    assert profile["career_tracks"] == []
    assert [a["id"] for a in profile["areas"]] == ["german", "study", "lab", "work"]


def test_cockpit_areas_are_limited_to_loggable_ids(home):
    from lifeos.log import VALID_HOURS_AREAS
    (home / "cockpit.json").write_text(json.dumps({"areas": [
        {"id": "Exercise", "label": "Exercise"}, {"id": " LAB ", "label": "side project"}, {"id": "work"}]}), encoding="utf-8")
    areas = cockpit.build_cockpit_data(home)["profile"]["areas"]
    assert areas == [{"id": "lab", "label": "side project"}, {"id": "work", "label": "work"}]
    assert all(a["id"] in VALID_HOURS_AREAS for a in areas)
    (home / "cockpit.json").write_text(json.dumps({"areas": [{"id": "exercise"}]}), encoding="utf-8")
    assert [a["id"] for a in cockpit.build_cockpit_data(home)["profile"]["areas"]] == ["german", "study", "lab", "work"]


def test_cockpit_areas_drop_duplicates_and_blank_labels(home):
    (home / "cockpit.json").write_text(json.dumps({"areas": [
        {"id": "study", "label": "A"}, {"id": "STUDY", "label": "B"}, {"id": "german", "label": "   "},
        {"id": "lab", "label": True}]}), encoding="utf-8")
    assert cockpit.build_cockpit_data(home)["profile"]["areas"] == [
        {"id": "study", "label": "A"}, {"id": "german", "label": "german"}, {"id": "lab", "label": "lab"}]


def test_cockpit_config_text_cannot_break_out_of_the_page(home):
    evil = '</script><script>alert(1)</script><img src=x onerror=alert(2)>" and \'quote\''
    (home / "cockpit.json").write_text(json.dumps({
        "owner": evil, "focus": evil, "horizon": evil,
        "targets": [{"title": evil, "when": evil, "detail": evil}],
        "courses": [{"code": evil, "title": evil, "focus": evil}],
        "areas": [{"id": "study", "label": evil}]}), encoding="utf-8")
    html = cockpit.render_cockpit_html(home)
    assert "</script><script>alert(1)" not in html
    data_block = html.split("const DATA =", 1)[1].split("const WRITE_NONCE", 1)[0]
    assert "</" not in data_block.replace(r"<\/", "")  # every closing sequence in the data is escaped
    template = cockpit_page.COCKPIT_HTML_TEMPLATE
    for field in ("esc(pf.owner)", "esc(pf.focus ||", "esc(pf.horizon)", "esc(t.title)", "esc(t.when)", "esc(t.detail)",
                  "esc(course.code)", "esc(course.title)", "esc(course.focus)",
                  "esc(a.label)", "esc(a.id)"):
        assert field in template, field
    assert "${esc(x)}</span><span class=\"pill clay\">Deadline" in template
    from lifeos.priorityui import PRIORITY_JS
    assert "${esc(title)}" in PRIORITY_JS and "${esc(c.detail)}" in PRIORITY_JS
    assert "${esc(c.key)}" in PRIORITY_JS


def test_cockpit_export_creates_self_contained_html_and_passes_guard(home, capsys):
    assert main(["--home", str(home), "cockpit"]) == 0
    out_rel = capsys.readouterr().out.strip().replace("\\", "/")
    assert out_rel == "cockpit/index.html"
    html_path = home / "cockpit" / "index.html"
    assert html_path.exists()
    html = html_path.read_text(encoding="utf-8")
    assert "LifeOS · cockpit" in html
    assert "LifeOS" in html
    assert 'data-tab="today" data-group="today"' in html
    assert "location.hash.replace('#','') || 'today'" in html
    assert "<h1>Today</h1>" in html
    assert "Next action" in html
    assert "Known dates" in html and "Optional check-in" in html and "Your week" in html
    assert 'data-tab="life"' in html and "More tools" in html
    assert 'data-tab="learning"' in html and 'data-tab="study"' in html
    assert 'data-tab="practice"' in html and 'data-tab="exam"' in html and 'data-tab="mastery"' in html
    assert all(f'data-tab="{t}"' in html for t in ("projects", "reflection", "system", "build", "communications"))
    assert "Build what you can defend" in html or "function renderProjectChamber" in html and "Communication Hub" in html
    assert "explicit confirmation" in html and "lifeos_reply_draft_v1" in html
    assert "Open quiet reader" in html and "Evidence streak" in html
    assert "/api/study/submit" in html and "/api/study/refresh" in html
    assert "How to study" in html and "Start study session" in html
    assert "fonts.googleapis.com" not in html and "fonts.gstatic.com" not in html
    assert "T-261116-demo-cli" in html
    assert "Example Cloud Practitioner (made up)" in html
    data = cockpit.build_cockpit_data(home)
    assert "learning" in data
    assert {"focus_tasks", "due_skills", "mastery_pct", "pack_groups"} <= set(data["learning"])
    assert {"sources", "banks", "trust_counts", "due"} <= set(data["study_engine"])
    assert {"curricula", "gaps", "streak"} <= set(data["study_engine"])
    assert data["project_chamber"]["projects"][0]["id"] == "F01"
    assert data["communications"]["policy"]["send"] == "explicit_confirmation"
    assert {channel["id"] for channel in data["communications"]["channels"]} == {"gmail", "outlook", "whatsapp"}


def test_cockpit_dark_theme_has_explicit_readable_foregrounds():
    """Protect the actual aliases consumed by components, not only the palette tokens."""
    html = cockpit.COCKPIT_HTML_TEMPLATE
    from lifeos import tokens as tk
    css = cockpit.render_cockpit_html.__globals__["TOKENS_CSS"]
    night = css.split("body.night{", 1)[1].split("}", 1)[0]
    for value in (tk.DARK["ink"], tk.DARK["muted"], tk.DARK["surface"], tk.DARK["bg"], tk.DARK["line"]):
        assert value in night
    assert "--text:var(--ink)" in css
    assert ".input::placeholder{color:var(--faint)" in html
    assert ".nav.on{border-left:0;border-bottom-color:var(--blue)}" in html


def test_cockpit_localhost_http_handler_reads_and_logs(home):
    handler = cockpit.make_cockpit_handler(home)
    server = HTTPServer(("127.0.0.1", 0), handler)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        # GET /
        html = urllib.request.urlopen(f"http://127.0.0.1:{port}/").read().decode("utf-8")
        assert "LifeOS · cockpit" in html

        # GET /api/state
        state = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state").read().decode("utf-8"))
        assert "week" in state and "tasks" in state

        # POST /api/log (hours)
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/log",
            data=json.dumps({"action": "hours", "area": "study", "hours": 1.5, "note": "Cockpit test"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce},
            method="POST",
        )
        res = json.loads(urllib.request.urlopen(req).read().decode("utf-8"))
        assert res["ok"] is True and "1.5" in res["line"]

        # POST /api/task
        req_task = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/task",
            data=json.dumps({"sentence": "Review cockpit study tab", "level": "L2"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce},
            method="POST",
        )
        res_task = json.loads(urllib.request.urlopen(req_task).read().decode("utf-8"))
        assert res_task["ok"] is True and "review-cockpit-study-tab" in res_task["path"]

        # Source-grounded study pipeline: note -> bank -> verify -> answer -> attempt -> exam.
        req_note = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/study/note",
            data=json.dumps({
                "title": "Python Functions", "subject": "Python",
                "content": "## Return values\nA return statement sends a value back to the caller.",
            }).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce}, method="POST",
        )
        note = json.loads(urllib.request.urlopen(req_note).read().decode("utf-8"))
        assert note["path"].startswith("learning/sources/")
        req_bank = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/study/bank",
            data=json.dumps({"source": note["path"]}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce}, method="POST",
        )
        bank_result = json.loads(urllib.request.urlopen(req_bank).read().decode("utf-8"))
        state = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state").read().decode("utf-8"))
        question = next(b for b in state["study_engine"]["banks"] if b["path"] == bank_result["path"])["questions"][0]
        assert "answer" not in question
        req_review = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/study/review-answer",
            data=json.dumps({"question_id": question["id"]}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce}, method="POST",
        )
        assert "sends a value" in json.loads(urllib.request.urlopen(req_review).read().decode("utf-8"))["answer"]
        req_verify = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/study/trust",
            data=json.dumps({"bank": bank_result["path"], "question_id": question["id"], "trust": "verified"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce}, method="POST",
        )
        assert json.loads(urllib.request.urlopen(req_verify).read().decode("utf-8"))["trust"] == "verified"
        req_answer = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/study/answer",
            data=json.dumps({"question_id": question["id"]}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce}, method="POST",
        )
        assert "sends a value" in json.loads(urllib.request.urlopen(req_answer).read().decode("utf-8"))["answer"]
        req_attempt = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/study/attempt",
            data=json.dumps({"question_id": question["id"], "rating": "good", "elapsed_seconds": 25}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce}, method="POST",
        )
        assert json.loads(urllib.request.urlopen(req_attempt).read().decode("utf-8"))["interval_days"] == 4
        req_exam = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/study/exam",
            data=json.dumps({"title": "Python Check", "subject": "python", "count": 1, "minutes": 10}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce}, method="POST",
        )
        assert json.loads(urllib.request.urlopen(req_exam).read().decode("utf-8"))["exam_path"].startswith("reviews/exam-")

        unauth = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/log",
            data=b'{"action":"hours","area":"study","hours":1}',
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(unauth)
        assert caught.value.code == 403
    finally:
        server.shutdown()
        server.server_close()


def _get_with_host(port, host):
    """Fetch the page first (it sets the session cookie a tailnet client needs), then read the state."""
    cookie = ""
    try:
        cookie = urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/", headers={"Host": host})).headers.get("Set-Cookie", "").split(";")[0]
    except urllib.error.HTTPError as err:
        return err.code
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/state", headers={"Host": host, "Cookie": cookie})
    try:
        return urllib.request.urlopen(req).status
    except urllib.error.HTTPError as err:
        return err.code


def test_cockpit_allow_host_admits_only_named_tailnet_host(home):
    server = HTTPServer(("127.0.0.1", 0), cockpit.make_cockpit_handler(home, allow_hosts=["Laptop.tail1234.ts.net"]))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        assert _get_with_host(server.server_port, "laptop.tail1234.ts.net") == 200
        assert _get_with_host(server.server_port, "other.tail1234.ts.net") == 403
        assert _get_with_host(server.server_port, "evil.example.com") == 403
    finally:
        server.shutdown()
        server.server_close()


def test_cockpit_default_still_rejects_foreign_host(home):
    server = HTTPServer(("127.0.0.1", 0), cockpit.make_cockpit_handler(home))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        assert _get_with_host(server.server_port, "laptop.tail1234.ts.net") == 403
    finally:
        server.shutdown()
        server.server_close()


def test_allow_host_validation_accepts_only_ts_net_names():
    assert cockpit.clean_allow_host("Laptop.Tail1234.ts.net") == "laptop.tail1234.ts.net"
    for bad in ("example.com", "ts.net", "a b.ts.net", "x.ts.net.evil.com", "*.ts.net", "", "1.2.3.4"):
        with pytest.raises(ValueError):
            cockpit.clean_allow_host(bad)
