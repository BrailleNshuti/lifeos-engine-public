"""Use the real Cockpit routes with only disposable data and local Git references."""
import contextlib
import datetime as dt
import json
import re
import subprocess
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from lifeos import captures, clock, cockpit


@contextlib.contextmanager
def served(home):
    handler = cockpit.make_cockpit_handler(home)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        uri = "http://127.0.0.1:" + str(server.server_address[1])
        try:
            yield uri
        finally:
            server.shutdown()
            thread.join(timeout=3)


def request(base, path, body=None, nonce=""):
    headers = {"Content-Type": "application/json", "X-LifeOS-Nonce": nonce}
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            data = response.read().decode()
            return response.status, json.loads(data) if path.startswith("/api/") else data
    except urllib.error.HTTPError as err:
        with err:
            return err.code, json.loads(err.read())


def state_with(base, key):
    """GET /api/state and fail with the real status and body when `key` is missing, so a CI failure is diagnosable."""
    status, body = request(base, "/api/state")
    assert status == 200 and isinstance(body, dict) and key in body, f"/api/state -> {status}: {json.dumps(body)[:2000]}"
    return body


def token(base):
    status, html = request(base, "/")
    assert status == 200
    return json.loads(re.search(r"const WRITE_NONCE = (.*?);", html).group(1))


def test_capture_retry_after_http_failure_and_restart_opens_one_exact_task(tmp_path, monkeypatch):
    subject = "Review the synthetic data model"
    with served(tmp_path) as base:
        nonce = token(base)
        assert request(base, "/api/capture", {"action": "add", "kind": "idea", "text": subject}, nonce)[0] == 200
        code, state = request(base, "/api/state")
        assert code == 200
        cid = state["capture"]["inbox"][0]["id"]
        payload = {"action": "convert", "id": cid}
        atom = captures.atomic_write_bytes

        def fail_capture_write(path, data):
            if path.name == "captures.md":
                raise OSError("Temporary failure")
            return atom(path, data)

        with monkeypatch.context() as broken:
            broken.setattr(captures, "atomic_write_bytes", fail_capture_write)
            assert request(base, "/api/capture", payload, nonce)[0] == 400
        assert request(base, "/api/state")[1]["capture"]["inbox"][0]["id"] == cid

    with served(tmp_path) as base:
        nonce = token(base)
        status, reply = request(base, "/api/capture", payload, nonce)
        assert status == 200
        assert request(base, "/api/capture", payload, nonce) == (200, reply)
        state = request(base, "/api/state")[1]
        assert state["capture"]["inbox"] == []
        recent, = state["capture"]["recent"]
        assert recent["id"] == cid and recent["task"] == reply["result"]
        assert [(t["id"], t["goal"]) for t in state["tasks"]] == [(reply["result"], subject)]


def test_fetched_telegram_receipt_changes_live_version_and_appears_without_a_restart(tmp_path, monkeypatch):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], text=True).strip()

    def commit():
        git("add", "logs/hourly.jsonl")
        git("-c", "user.name=Test", "-c", "user.email=ci@example.invalid", "commit", "-qm", "Synthetic log")
        head = git("rev-parse", "HEAD")
        git("update-ref", "refs/remotes/origin/telegram-logs", head)

    monkeypatch.setattr(clock, "today", lambda: dt.date(2026, 3, 16))
    git("init", "-q")
    log = tmp_path / "logs" / "hourly.jsonl"
    log.parent.mkdir()
    prefix = json.dumps({"t": "answered", "at": "2026-03-16T08:00", "topic": "sql", "ok": True}) + "\n"
    log.write_text(prefix, encoding="utf-8")
    commit()
    ref = "tg-" + "7a" * 10
    answer = {"t": "answered", "at": "2026-03-16T09:00", "topic": "sql", "ok": True, "attempt_ref": ref}
    with served(tmp_path) as base:
        assert request(base, "/api/state")[1]["telegram_receipts"] == []
        # Publish newer evidence, then leave the running local copy unchanged.
        log.write_text(prefix + json.dumps(answer) + "\n", encoding="utf-8")
        commit()
        log.write_text(prefix, encoding="utf-8")
        first = request(base, "/api/version")[1]["data"]
        # Change only the fetched ref to the earlier commit, not a local file.
        git("update-ref", "refs/remotes/origin/telegram-logs", "HEAD~1")
        older = request(base, "/api/version")[1]["data"]
        assert older != first
        assert request(base, "/api/state")[1]["telegram_receipts"] == []
        git("update-ref", "refs/remotes/origin/telegram-logs", "HEAD")
        assert request(base, "/api/version")[1]["data"] == first
        state = request(base, "/api/state")[1]
        assert state["telegram_week"]["answered"] == 2
        assert [row["ref"] for row in state["telegram_receipts"]] == [ref]
        assert log.read_text(encoding="utf-8") == prefix


def test_capture_save_replays_a_lost_response_without_adding_a_second_idea(tmp_path):
    payload = {"action": "add", "kind": "idea", "text": "Test the orders mart", "request_id": "ab" * 16}
    with served(tmp_path) as base:
        nonce = token(base)
        first = request(base, "/api/capture", payload, nonce)
        assert first[0] == 200
        assert request(base, "/api/capture", payload, nonce) == first
        assert request(base, "/api/capture", {**payload, "text": "A different idea"}, nonce)[0] == 400
        rows = state_with(base, "capture")["capture"]["inbox"]
        assert [x["text"] for x in rows] == [payload["text"]]
        cid = rows[0]["id"]
        assert request(base, "/api/capture", {"action": "convert", "id": cid}, nonce)[0] == 200

    with served(tmp_path) as base:
        nonce = token(base)
        assert request(base, "/api/capture", payload, nonce)[0] == 200
        current = state_with(base, "capture")["capture"]
        assert current["inbox"] == [] and [r["text"] for r in current["recent"]] == [payload["text"]]
        assert request(base, "/api/capture", {**payload, "request_id": "cd" * 16}, nonce)[0] == 200
        assert [r["text"] for r in state_with(base, "capture")["capture"]["inbox"]] == [payload["text"]]
