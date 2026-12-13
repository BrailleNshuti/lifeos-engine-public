import gzip
import threading
import urllib.request
from http.server import ThreadingHTTPServer

from lifeos import cockpit


def _get(tmp_path, headers):
    (tmp_path / "now.md").write_text("# Now\n", encoding="utf-8")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), cockpit.make_cockpit_handler(tmp_path))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/", headers=headers)
        with urllib.request.urlopen(req) as r:
            return r.read(), r.headers
    finally:
        srv.shutdown()


def test_page_is_gzipped_when_the_browser_accepts_it(tmp_path):
    body, h = _get(tmp_path, {"Accept-Encoding": "gzip"})
    assert h["Content-Encoding"] == "gzip" and b"LifeOS" in gzip.decompress(body)


def test_page_is_plain_without_accept_encoding(tmp_path):
    body, h = _get(tmp_path, {"Accept-Encoding": "identity"})
    assert h.get("Content-Encoding") is None and b"LifeOS" in body


def test_gzip_opt_out_is_respected(tmp_path):
    body, headers = _get(tmp_path, {"Accept-Encoding": "gzip;q=0, identity;q=1"})
    assert headers.get("Content-Encoding") is None and b"LifeOS" in body
