"""The Cockpit's mock exam: build a sheet without its key, mark it, send misses to Recall. Made-up data only."""
import json
import shutil
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

import pytest

from lifeos import cockpit, fullexam


@pytest.fixture
def home(tmp_path, demo):
    target = tmp_path / "home"
    shutil.copytree(demo, target)
    return target


def _server(home):
    handler = cockpit.make_cockpit_handler(home)
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, handler


def _post(server, handler, path, body):
    req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce}, method="POST")
    try:
        return json.loads(urllib.request.urlopen(req).read())
    except urllib.error.HTTPError as err:
        return {"status": err.code, **json.loads(err.read())}


def test_mock_exam_build_hides_the_key_and_marks_and_feeds_recall(home):
    server, handler = _server(home)
    try:
        assert "robotics" in _post(server, handler, "/api/exam/topics", {})["topics"]
        sheet = _post(server, handler, "/api/exam/new", {"topic": "robotics"})
        assert sheet["id"].startswith("exam-robotics-") and sheet["items"] and sheet["minutes"] > 0
        assert "answer" not in json.dumps(sheet["items"]).lower().replace("answered", "")
        wrong = {str(i["n"]): "A" for i in sheet["items"] if i["kind"] == "mc"}
        done = _post(server, handler, "/api/exam/mark", {"id": sheet["id"], "answers": wrong})
        assert done["max"] >= 14 * 3 - 1 and 0 <= done["points"] <= done["max"] and done["grade"] is None
        assert (home / "logs" / "mocks.jsonl").exists() and (home / "logs" / "skillruns.jsonl").exists()
        assert done["to_recall"] >= 1 and "robotics |" in (home / "life" / "hourly.md").read_text(encoding="utf-8")
        again = _post(server, handler, "/api/exam/mark", {"id": sheet["id"], "answers": wrong})
        assert again["to_recall"] == 0  # the same missed questions are not added twice
    finally:
        server.shutdown()


def test_mock_exam_refuses_unknown_topics_and_path_tricks(home):
    server, handler = _server(home)
    try:
        assert _post(server, handler, "/api/exam/new", {"topic": "../../etc"})["status"] == 400
        assert _post(server, handler, "/api/exam/mark", {"id": "../../logs/mocks", "answers": {}})["status"] == 400
    finally:
        server.shutdown()


def test_grade_scale_and_sheet_names():
    assert fullexam.grade_for(96) == 1.0 and fullexam.grade_for(10) == 5.0
    assert fullexam.SHEET_NAME.match("exam-database-2026-12-13-s42") and not fullexam.SHEET_NAME.match("exam-x/../y")


def test_mock_tab_is_in_the_page(home):
    html = cockpit.render_cockpit_html(home)
    assert "renderMock" in html and "Build a mock exam" in html and "'mock'" in html


def test_mock_script_has_the_timer_and_the_three_parts():
    from lifeos import mockui
    for word in ("mockBuild", "mockMark", "mk-clock", "Part A", "Part B", "Part C", "/api/exam/mark"):
        assert word in mockui.MOCK_JS


def test_marked_database_paper_exposes_one_safe_repair_and_follow_up(home):
    from datetime import date, timedelta

    from lifeos import clock, sqldrill

    today = clock.today()
    task = sqldrill.left_join(__import__("random").Random(5))
    sheet = home / "reviews" / f"exam-database-{today.isoformat()}.md"
    sheet.parent.mkdir(exist_ok=True)
    sheet.with_suffix(".key.json").write_text(json.dumps({
        "topic": "database", "mc": [], "sql": [task], "written": [],
        "total": task["points"], "minutes": 2,
    }), encoding="utf-8")
    initial = fullexam.public(home, sheet.stem)
    assert "sql_repairs" not in initial and "timing" not in json.dumps(initial).lower()

    server, handler = _server(home)
    try:
        # Valid SQL for the synthetic task, with the wrong join; no real records.
        done = _post(server, handler, "/api/exam/mark", {"id": sheet.stem, "answers": {
            "1": "SELECT surname, COUNT(pet.petID) FROM owner JOIN pet USING(ownerID) GROUP BY owner.ownerID;"
        }, "elapsed": 125})
        assert done["time_review"]["recorded"] and done["time_review"]["overtime_seconds"] == 5
        assert done["time_review"]["steps"][0]["part"] == "B SQL"
        repair, = done["sql_repairs"]
        assert repair["skill"] == "Unmatched rows" and repair["question"] == 1
        assert date.fromisoformat(repair["rebuild_on"]) == today + timedelta(days=2)
        assert "projects/tasks" in repair["rebuild"] and "payments" in repair["setup"]
        repeated = _post(server, handler, "/api/exam/mark", {"id": sheet.stem, "answers": {}})
        assert repeated["again"] and repeated["sql_repairs"] == done["sql_repairs"]
    finally:
        server.shutdown()


def test_mock_without_elapsed_time_does_not_claim_it_was_within_time(home):
    from lifeos import clock

    today = clock.today()
    sheet, _ = fullexam.build(home, "robotics", 71, today.isoformat())
    result = fullexam.finish(home, sheet, {}, today, recall=False)
    assert result["time_review"]["recorded"] is False
    assert result["time_review"]["elapsed_seconds"] is None
    assert result["time_review"]["overtime_seconds"] is None
    assert result["sql_repairs"] == []


def test_reconstruction_keeps_due_practice_but_not_the_old_solution():
    import json
    import shutil
    import subprocess

    import pytest
    from lifeos.mockui import MOCK_JS

    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    run = "const state = {};\n" + MOCK_JS + """
    const saved={};
    const readStudioRecord=k=>saved[k];
    const writeStudioRecord=(k,v)=>{saved[k]=JSON.parse(JSON.stringify(v));};
    const esc=x=>String(x);
    let date='2026-03-16';
    const isoLocal=()=>date;
    const render=()=>{};
    state.mock.result={topic:'sql',sql_repairs:[{
      question:1, skill:'Row grain', rebuild_on:'2026-03-18',
      rebuild:'Build a fresh synthetic fixture', setup:'OLD FIXTURE', check:'OLD SOLUTION'
    }]};
    const note={}, button={dataset:{rebuildQuestion:'1'}, parentElement:{querySelector:()=>note}};
    mockSaveRebuild(button);
    mockSaveRebuild(button);
    const earlier=mockRebuildShelf();
    state.mock.result=null;
    date='2026-03-18';
    const due=mockRebuildShelf();
    global.FormData=class {get(){return 'Predicted two rows and checked them';}};
    mockFinishRebuild({dataset:{rebuildIndex:'0'}});
    console.log(JSON.stringify({stored:saved.sql_rebuilds, earlier,due, complete:mockRebuildShelf()}));
    """
    result = json.loads(subprocess.run([node, "-e", run], capture_output=True, text=True, check=True).stdout)
    assert len(result["stored"]["rows"]) == 1
    assert "Build a fresh synthetic fixture" not in result["earlier"]
    assert "Build a fresh synthetic fixture" in result["due"]
    assert "OLD SOLUTION" not in json.dumps(result)
    assert "Predicted two rows" in result["complete"]
