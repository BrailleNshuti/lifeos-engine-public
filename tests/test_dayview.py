"""Clickable days: one plain-data view of what happened (or is planned) on a date. Made-up data only."""
import json
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

import pytest

from lifeos import appicon, cockpit, dayview


@pytest.fixture
def home(tmp_path):
    (tmp_path / "logs").mkdir()
    (tmp_path / "life").mkdir()
    (tmp_path / "tasks").mkdir()
    (tmp_path / "logs" / "health.csv").write_text("date,sleep_h,gym,energy_1_5,note\n2026-12-01,7.5,yes,4,good day\n", encoding="utf-8")
    (tmp_path / "logs" / "hours.csv").write_text("date,area,hours,note\n2026-12-01,study,2,algorithms\n2026-12-02,lab,1,x\n", encoding="utf-8")
    (tmp_path / "logs" / "pulse.md").write_text("# Pulse answers\n\n- 2026-12-01 09:05 | Focus block started? | yes, graphs\n- 2026-12-02 10:00 | Water? | no\n", encoding="utf-8")
    (tmp_path / "life" / "gym.md").write_text("- Tue: Back and biceps\n- Wed: Chest and triceps\n", encoding="utf-8")
    (tmp_path / "life" / "classes.md").write_text("- 2026-12-01 Tue: 09:00-12:15 Algorithms\n", encoding="utf-8")
    (tmp_path / "tasks" / "T-261201-a.md").write_text("---\nid: T-261201-a\ngoal: Send the permit proof\nstatus: open\ndue: 2026-12-01\n---\n", encoding="utf-8")
    return tmp_path


def test_a_past_day_collects_every_source(home):
    d = dayview.day_view(home, "2026-12-01")
    assert d["weekday"] == "Tue" and d["gym_plan"] == "Back and biceps"
    assert d["classes"] == ["09:00-12:15 Algorithms"]
    assert d["health"]["sleep_h"] == "7.5" and d["health"]["gym"] == "yes"
    assert d["hours"] == [{"area": "study", "hours": "2", "note": "algorithms"}]
    assert d["pulse"] == [{"time": "09:05", "question": "Focus block started?", "answer": "yes, graphs"}]
    assert d["tasks"] == [{"id": "T-261201-a", "goal": "Send the permit proof", "status": "open"}]


def test_an_empty_day_is_empty_not_an_error(home):
    d = dayview.day_view(home, "2026-12-05")
    assert d["health"] is None and d["hours"] == [] and d["pulse"] == [] and d["classes"] == [] and d["tasks"] == []


def test_a_bad_date_is_refused(home):
    for bad in ("", "tomorrow", "2026-13-40", "../etc"):
        with pytest.raises(ValueError):
            dayview.day_view(home, bad)


def test_the_live_cockpit_serves_a_day(home):
    server = HTTPServer(("127.0.0.1", 0), cockpit.make_cockpit_handler(home))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/api/day?date=2026-12-01"
        assert json.loads(urllib.request.urlopen(url).read())["gym_plan"] == "Back and biceps"
        bad = urllib.request.Request(f"http://127.0.0.1:{server.server_port}/api/day?date=nope")
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(bad)
        assert err.value.code == 400
    finally:
        server.shutdown()
        server.server_close()


def test_the_cockpit_is_an_installable_app(home):
    import struct
    server = HTTPServer(("127.0.0.1", 0), cockpit.make_cockpit_handler(home))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        manifest = json.loads(urllib.request.urlopen(base + "/manifest.webmanifest").read())
        assert manifest["display"] == "standalone" and manifest["start_url"] == "/" and manifest["short_name"] == "LifeOS"
        for size in (180, 192, 512):
            png = urllib.request.urlopen(f"{base}/icon-{size}.png").read()
            assert png[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", png[16:24]) == (size, size)
        html = urllib.request.urlopen(base + "/").read().decode("utf-8")
        for needle in ("apple-mobile-web-app-capable", 'rel="apple-touch-icon"', 'rel="manifest"', "overflow-x:clip", "showDay("):
            assert needle in html
    finally:
        server.shutdown()
        server.server_close()


def test_icon_and_manifest_are_plain_data():
    assert appicon.icon_png(32)[:4] == b"\x89PNG"
    assert json.loads(appicon.manifest_json())["display"] == "standalone"


def test_side_rail_stays_full_height_and_sticky(home):
    """Regression: overflow-x:hidden on body broke the sticky rail, so it ended half way down the page."""
    from lifeos import cockpit_page
    html = cockpit_page.__dict__.get("HTML") or "".join(v for v in vars(cockpit_page).values() if isinstance(v, str) and "rail-in" in v)
    assert "rail-in" in html and ".rail-in{position:sticky" in html
    assert "overflow-x:hidden" not in html.split(".rail-in")[0][-400:]
    assert "html,body{max-width:100%;overflow-x:clip" in html
