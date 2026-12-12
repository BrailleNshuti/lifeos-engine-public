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
        assert done["max"] >= 14 * 3 - 1 and 0 <= done["points"] <= done["max"] and done["grade"] >= 1.0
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
    assert "renderMock" in html and "Build 90-point mock" in html and "'mock'" in html


def test_mock_script_has_the_timer_and_the_three_parts():
    from lifeos import mockui
    for word in ("mockBuild", "mockMark", "mk-clock", "Part A", "Part B", "Part C", "/api/exam/mark"):
        assert word in mockui.MOCK_JS
