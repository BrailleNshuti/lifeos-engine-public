"""Tailnet hardening: owner login, session cookie, readable errors, calmer polling. Made-up data."""
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from lifeos import cockpit, liveui

HOST = "box.tail1234.ts.net"


@pytest.fixture
def server(tmp_path):
    (tmp_path / "now.md").write_text("# Now\n", encoding="utf-8")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), cockpit.make_cockpit_handler(tmp_path, allow_hosts=(HOST,), owner="Me@Example.com"))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1]
    srv.shutdown()


def get(port, path, headers):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers={"Host": HOST, **headers})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def test_other_tailnet_people_are_refused(server):
    assert get(server, "/", {})[0] == 403
    assert get(server, "/", {"Tailscale-User-Login": "other@example.com"})[0] == 403
    assert get(server, "/", {"Tailscale-User-Login": "me@example.com"})[0] == 200


def test_tailnet_reads_need_the_cookie_from_the_page(server):
    owner = {"Tailscale-User-Login": "me@example.com"}
    assert get(server, "/api/state", owner)[0] == 403
    status, _, headers = get(server, "/", owner)
    cookie = headers["Set-Cookie"].split(";")[0]
    assert "HttpOnly" in headers["Set-Cookie"] and "SameSite=Strict" in headers["Set-Cookie"]
    assert get(server, "/api/state", {**owner, "Cookie": cookie})[0] == 200


def test_tailnet_writes_without_cookie_are_refused(server):
    req = urllib.request.Request(f"http://127.0.0.1:{server}/api/log", data=b"{}", method="POST",
                                 headers={"Host": HOST, "Content-Type": "application/json", "Tailscale-User-Login": "me@example.com"})
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req)
    assert e.value.code == 403


def test_validation_messages_are_readable_but_paths_are_not_leaked():
    assert cockpit._safe_message(ValueError("Invalid area 'x': choose one of german, study.")).startswith("Invalid area")
    assert cockpit._safe_message(ValueError("/home/me/secret.md not found")) == "Invalid or unsafe request."
    assert cockpit._safe_message(ValueError("x" * 400)) == "Invalid or unsafe request."


def test_polling_pauses_when_hidden_and_is_slower():
    assert "document.hidden" in liveui.LIVE_JS and "setInterval(tick, 10000)" in liveui.LIVE_JS and "visibilitychange" in liveui.LIVE_JS
