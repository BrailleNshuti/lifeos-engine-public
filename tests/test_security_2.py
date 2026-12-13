"""Security round 2: owner required, no remote code grading, task validation, privacy guard on APIs. Made-up data."""
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from lifeos import cli, cockpit, tasks

HOST = "box.tail1234.ts.net"
OWNER = {"Tailscale-User-Login": "me@example.com"}


@pytest.fixture
def server(tmp_path):
    (tmp_path / "now.md").write_text("# Now\n", encoding="utf-8")
    handler = cockpit.make_cockpit_handler(tmp_path, allow_hosts=(HOST,), owner="me@example.com")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1], tmp_path, handler.lifeos_write_nonce
    srv.shutdown()


def call(port, path, host=HOST, data=None, headers=None, cookie=None):
    h = {"Host": host, **(headers or {})}
    if cookie:
        h["Cookie"] = cookie
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method="POST" if data is not None else "GET", headers=h)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def session(port):
    _, _, hdr = call(port, "/", headers=OWNER)
    return hdr["Set-Cookie"].split(";")[0]


def test_allow_host_without_owner_is_refused(capsys, tmp_path):
    (tmp_path / "now.md").write_text("# Now\n", encoding="utf-8")
    args = cli.build_parser().parse_args(["--home", str(tmp_path), "cockpit", "--serve", "--allow-host", HOST])
    assert cli.cmd_cockpit(args) == 2
    assert "--owner" in capsys.readouterr().err


def test_ipv6_loopback_host_is_trusted(server):
    port = server[0]
    assert call(port, "/api/version", host="[::1]:8765")[0] == 200


def test_bad_host_header_is_refused(server):
    port = server[0]
    assert call(port, "/api/version", host="evil.example.com")[0] == 403
    assert call(port, "/api/version", host="[::1")[0] == 403


def test_task_level_and_newlines_are_validated(tmp_path):
    with pytest.raises(ValueError):
        tasks.new_task(tmp_path, "do a thing", level="L9")
    with pytest.raises(ValueError):
        tasks.new_task(tmp_path, "do a thing", level="L2\nowner: me")
    with pytest.raises(ValueError):
        tasks.new_task(tmp_path, "do a thing\nlevel: L0")
    assert tasks.new_task(tmp_path, "do a thing", level="L1").exists()


def test_state_api_is_scanned_by_privacy_guard(server, monkeypatch):
    port = server[0]
    cookie = session(port)
    monkeypatch.setattr(cockpit, "build_cockpit_data", lambda home, **k: {"x": "ping me at someone@real-mail.org or IBAN " + "DE89" + "3704" + "0044" + "0532" + "0130" + "00"})
    status, body, _ = call(port, "/api/state", headers=OWNER, cookie=cookie)
    assert status == 503 and b"real-mail" not in body


def test_front_page_guard_hit_is_503_not_a_crash(server, monkeypatch):
    port = server[0]
    def boom(*a, **k):
        raise ValueError("Cockpit export refused by privacy guard (iban).")
    monkeypatch.setattr(cockpit, "render_cockpit_html", boom)
    status, body, _ = call(port, "/", headers=OWNER)
    assert status == 503 and b"<h1>Cockpit unavailable</h1>" in body
    assert b"iban" not in body


def test_python_grading_is_local_only(server):
    port = server[0]
    cookie = session(port)
    status, body, _ = call(port, "/api/drill/grade", data=b"{}", headers={**OWNER, "Content-Type": "application/json", "X-LifeOS-Nonce": server[2]}, cookie=cookie)
    assert status == 403 and b"laptop" in body


def test_non_utf8_post_body_is_a_400(server):
    port = server[0]
    # loopback request, valid nonce read from the handler class
    handler = cockpit.make_cockpit_handler(server[1])
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        p = srv.server_address[1]
        status, _, _ = call(p, "/api/log", host="127.0.0.1", data=b"\xff\xfe{", headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce})
        assert status == 400
    finally:
        srv.shutdown()
