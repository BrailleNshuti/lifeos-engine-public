"""Synthetic public-only feed tests; no network except the loopback Cockpit."""
import datetime as dt
import json
from http.server import ThreadingHTTPServer
import threading
import urllib.request

import pytest
from lifeos import beyond, cockpit, guard, publicfeed, publicfeedwrite

NOW = dt.datetime(2027, 1, 4, 10, tzinfo=dt.timezone.utc)


def row(**overrides):
    return dict(title="Fictional ceramics workshop", venue="Imaginary hall", hook="Try a little colour",
                timing="fixed", windows=[dict(starts_at="2027-01-05T13:00:00+01:00",
                                              ends_at="2027-01-05T14:00:00+01:00")],
                price_kind="free", price_minor=0, availability="listed", checked_at=NOW.isoformat(),
                source_url="https://www.bonn.de/demo", caveat="Check the published listing before going.") | overrides


def raw(*rows, generated=NOW):
    return json.dumps(dict(schema=1, generated_at=generated.isoformat(), items=list(rows))).encode()


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(guard, "PRIVATE_PATTERNS", tmp_path / "synthetic-patterns.txt")
    monkeypatch.delenv("LIFEOS_DISCOVERY_FEED_DIR", raising=False)


def test_current_exact_card_saved_by_existing_contract_only(tmp_path):
    result = publicfeed.parse_feed(raw(row()), NOW)
    card = result["items"][0]["save_card"]
    assert result["status"] == "ready" and card and card["price_minor"] == 0
    assert not (tmp_path / beyond.FILENAME).exists()
    state = beyond.snapshot(tmp_path, NOW)
    beyond.apply(tmp_path, dict(action="enable", enabled=True, op="feed_on",
                                revision=state["revision"], week=state["week"]), NOW)
    state = beyond.snapshot(tmp_path, NOW)
    beyond.apply(tmp_path, dict(action="card_add", card=card, op="feed_pick",
                                revision=state["revision"], week=state["week"]), NOW)
    saved = beyond.snapshot(tmp_path, NOW)
    assert saved["cards"][0]["title"] == card["title"] and saved["quest"] is None


def test_status_windows_and_expiry():
    result = publicfeed.parse_feed(raw(
        row(title="Fictional free gallery", timing="opening_window",
            windows=[dict(starts_at="2027-01-04T08:00:00Z", ends_at="2027-01-04T18:00:00Z")]),
        row(title="Fictional stale", checked_at=(NOW-dt.timedelta(hours=25)).isoformat()),
        row(title="Fictional unknown price", price_kind="unknown", price_minor=None),
        row(title="Fictional minimum", price_kind="from", price_minor=400),
        row(title="Fictional sold out", availability="sold_out"),
        row(title="Fictional cancelled", availability="cancelled"),
        row(title="Fictional future", windows=[
            dict(starts_at="2027-01-11T13:00:00Z", ends_at="2027-01-11T14:00:00Z")]),
        row(title="Fictional venue source", source_url="https://www.kunstmuseum-bonn.de/demo"),
        row(title="Fictional expired", windows=[
            dict(starts_at="2027-01-04T08:00:00Z", ends_at="2027-01-04T09:00:00Z")])), NOW)
    assert len(result["items"]) == 8
    assert [r["state"] for r in result["items"]][:6] == ["listed", "stale", "listed", "listed", "sold_out", "cancelled"]
    assert all(r["save_card"] is None for r in result["items"])
    assert result["items"][0]["windows"][0]["ends_at"] == "2027-01-04T18:00:00+00:00"


@pytest.mark.parametrize("changes", [
    {"title": "<b>fictional</b>"}, {"hook": "line\nfeed"}, {"price_minor": False},
    {"price_kind": "unknown"}, {"timing": "unstructured"}, {"availability": "maybe"},
    {"checked_at": "2027-01-05T00:00:00Z"}, {"source_url": "https://example.invalid/demo"},
    {"caveat": ""}, {"windows": []},
    {"windows": [dict(starts_at="2027-01-05T13:00:00", ends_at="2027-01-05T14:00:00")]},
])
def test_bad_public_row_rejected(changes):
    with pytest.raises(ValueError):
        publicfeed.parse_feed(raw(row(**changes)), NOW)


def test_duplicate_invalid_encoding_and_size():
    for payload in (raw(row(), row()), b'{"schema":1,"schema":1}', b'\xff', b'x'*(publicfeed.MAX_BYTES+1),
                    raw(*([row()]*13))):
        with pytest.raises((ValueError, UnicodeError)):
            publicfeed.parse_feed(payload, NOW)


def test_opt_in_and_fail_closed_files(tmp_path, monkeypatch):
    assert publicfeed.snapshot(NOW) == {"status": "off", "items": []}
    root = tmp_path / "feed"
    root.mkdir()
    monkeypatch.setenv("LIFEOS_DISCOVERY_FEED_DIR", str(root))
    assert publicfeed.snapshot(NOW)["status"] == "unavailable"
    (root/publicfeed.MARKER).write_bytes(b"public-discovery-v1\n")
    file = root/publicfeed.FILENAME
    file.write_bytes(raw(row()))
    assert publicfeed.snapshot(NOW)["status"] == "ready"
    (root/".lifeos-beyond-authority").touch()
    assert publicfeed.snapshot(NOW)["status"] == "unavailable"
    (root/".lifeos-beyond-authority").unlink()
    (root/".git").mkdir()
    assert publicfeed.snapshot(NOW)["status"] == "unavailable"
    (root/".git").rmdir()
    file.write_bytes(b"not-json")
    assert publicfeed.snapshot(NOW)["status"] == "unavailable"


def test_live_only_guide_excluded_from_shared_and_static(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    (home/"now.md").write_text("# Now", encoding="utf-8")
    root = tmp_path / "feed"
    root.mkdir()
    (root/publicfeed.MARKER).write_bytes(b"public-discovery-v1\n")
    now = dt.datetime.now(dt.timezone.utc)
    listing = row(title="Invented public guide marker", checked_at=now.isoformat(),
                  windows=[dict(starts_at=(now+dt.timedelta(hours=5)).isoformat(),
                                ends_at=(now+dt.timedelta(hours=6)).isoformat())])
    file = root/publicfeed.FILENAME
    file.write_bytes(raw(listing, generated=now))
    original = file.read_bytes()
    monkeypatch.setenv("LIFEOS_DISCOVERY_FEED_DIR", str(root))
    assert listing["title"] not in cockpit.render_cockpit_html(home, write_nonce="synthetic")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), cockpit.make_cockpit_handler(home))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{srv.server_port}"
        live = json.loads(urllib.request.urlopen(base+"/api/beyond").read())
        assert live["discovery"]["items"][0]["title"] == listing["title"]
        assert listing["title"].encode() not in urllib.request.urlopen(base+"/api/state").read()
        assert file.read_bytes() == original and not (home/beyond.FILENAME).exists()
        file.write_bytes(b"broken")
        live = json.loads(urllib.request.urlopen(base+"/api/beyond").read())
        assert live["discovery"]["status"] == "unavailable" and live["writable"]
    finally:
        srv.shutdown()
        srv.server_close()

def test_writer_atomic_cas_and_readback(tmp_path):
    update = publicfeedwrite.update
    root = tmp_path / "feed"
    root.mkdir()
    (root/publicfeed.MARKER).write_bytes(b"public-discovery-v1\n")
    file = root/publicfeed.FILENAME
    first = raw(row())
    rev = update(root, first, "absent", NOW)
    assert file.read_bytes() == first and rev == publicfeed.parse_feed(first, NOW)["revision"]
    second = raw(row(title="Different fictional listing"))
    with pytest.raises(ValueError):
        update(root, second, "absent", NOW)
    assert file.read_bytes() == first
    with pytest.raises(ValueError):
        update(root, b"broken", rev, NOW)
    assert file.read_bytes() == first
    newrev = update(root, second, rev, NOW)
    assert file.read_bytes() == second and newrev != rev
    assert not list(root.glob(".public-discovery-update*"))
    lock = root / ".public-discovery-update.lock"
    lock.touch()
    with pytest.raises(FileExistsError):
        update(root, first, newrev, NOW)
    assert file.read_bytes() == second and lock.exists()

def test_discovery_directory_cannot_be_nested_under_private_authority(tmp_path, monkeypatch):
    authority = tmp_path / "authority"
    authority.mkdir()
    (authority/".lifeos-beyond-authority").touch()
    feed = authority/"nested"/"feed"
    feed.mkdir(parents=True)
    (feed/publicfeed.MARKER).write_bytes(b"public-discovery-v1\n")
    (feed/publicfeed.FILENAME).write_bytes(raw(row()))
    monkeypatch.setenv("LIFEOS_DISCOVERY_FEED_DIR", str(feed))
    assert publicfeed.snapshot(NOW)["status"] == "unavailable"
    with pytest.raises(ValueError):
        publicfeed.validated_directory(feed)


def _saved_view():
    card = publicfeed.parse_feed(raw(row()), NOW)["items"][0]["save_card"]
    card |= {"id": "invented-saved-card", "state": "reviewed"}
    return {"cards": [card], "quest": {"event_id": card["id"]}, "event_state": "reviewed"}


@pytest.mark.parametrize("changes", [
    {"availability": "cancelled"}, {"availability": "sold_out"}, {"availability": "unknown"},
    {"price_kind": "fixed", "price_minor": 500},
    {"windows": [dict(starts_at="2027-01-05T12:00:00+01:00", ends_at="2027-01-05T13:00:00+01:00")]},
])
def test_newer_correction_blocks_matching_pick_without_mutation(changes):
    original = _saved_view()
    newer = NOW+dt.timedelta(minutes=5)
    guide = publicfeed.parse_feed(raw(row(checked_at=newer.isoformat(), **changes), generated=newer),
                                  newer, include_evidence=True)
    result = publicfeed.display_state(original, guide)
    assert result["cards"][0]["state"] == "source_changed"
    assert result["event_state"] == "source_changed"
    assert original["cards"][0]["state"] == "reviewed"
    assert "evidence" not in result["discovery"]


def test_unchanged_unrelated_multiple_sessions_and_rechecked_pick_remain_usable():
    original = _saved_view()
    newer = NOW+dt.timedelta(minutes=5)
    def revised(**kw):
        return row(checked_at=newer.isoformat(), **kw)
    guides = [
        raw(revised(), generated=newer),
        raw(revised(title="Different fictional listing", availability="cancelled"), generated=newer),
        raw(revised(availability="sold_out", windows=[
            dict(starts_at="2027-01-06T13:00:00+01:00", ends_at="2027-01-06T14:00:00+01:00")]), generated=newer),
        raw(revised(), revised(availability="sold_out", windows=[
            dict(starts_at="2027-01-05T16:00:00+01:00", ends_at="2027-01-05T17:00:00+01:00")]), generated=newer),
    ]
    for payload in guides:
        view = publicfeed.display_state(original, publicfeed.parse_feed(payload, newer, include_evidence=True))
        assert view["cards"][0]["state"] == "reviewed"
    result = publicfeed.display_state(original, publicfeed.parse_feed(guides[0], newer, include_evidence=True))
    assert result["cards"][0]["source_caveat"] == row()["caveat"]
    assert result["cards"][0]["quick_minutes"] == 60
    # Owner explicitly rechecked after the older conflicting guide.
    original["cards"][0]["checked_at"] = (newer+dt.timedelta(minutes=1)).isoformat()
    conflict = raw(revised(price_kind="fixed", price_minor=500), generated=newer)
    result = publicfeed.display_state(original, publicfeed.parse_feed(conflict, newer, include_evidence=True))
    assert result["cards"][0]["state"] == "reviewed"


def test_changed_time_already_past_still_reveals_conflict_without_rendering_expired():
    original = _saved_view()
    later = dt.datetime(2027, 1, 5, 11, 30, tzinfo=dt.timezone.utc)
    payload = raw(row(checked_at=later.isoformat(), windows=[
        dict(starts_at="2027-01-05T10:00:00+01:00", ends_at="2027-01-05T11:00:00+01:00")]), generated=later)
    guide = publicfeed.parse_feed(payload, later, include_evidence=True)
    assert guide["items"] == []
    result = publicfeed.display_state(original, guide)
    assert result["cards"][0]["state"] == "source_changed"
    assert result["discovery"]["items"] == [] and "evidence" not in result["discovery"]


def test_live_plan_conflict_refused_before_authority_mutation(tmp_path, monkeypatch):
    import lifeos.publicfeed as feed
    now = dt.datetime.now(dt.timezone.utc)
    home = tmp_path/"home"
    home.mkdir()
    (home/"now.md").write_text("# Now", encoding="utf-8")
    first = row(checked_at=(now-dt.timedelta(minutes=30)).isoformat(),
                windows=[dict(starts_at=(now+dt.timedelta(minutes=10)).isoformat(),
                              ends_at=(now+dt.timedelta(minutes=40)).isoformat())])
    state = beyond.snapshot(home, now)
    beyond.apply(home, dict(action="enable", enabled=True, op="feed_on",
                            revision=state["revision"], week=state["week"]), now)
    card = {k: first[k] for k in ("title", "venue", "checked_at", "price_kind", "price_minor", "source_url", "availability")}
    card["starts_at"] = first["windows"][0]["starts_at"]
    state = beyond.snapshot(home, now)
    beyond.apply(home, dict(action="card_add", card=card, op="feed_pick",
                            revision=state["revision"], week=state["week"]), now)
    state = beyond.snapshot(home, now)
    card_id = state["cards"][0]["id"]
    payload = raw(first | {"checked_at": now.isoformat(), "availability": "cancelled"}, generated=now)
    monkeypatch.setattr(feed, "snapshot", lambda **kw: feed.parse_feed(payload, now, include_evidence=True))
    previous = (home/beyond.FILENAME).read_bytes()
    handler = cockpit.make_cockpit_handler(home)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{srv.server_port}"
        live = json.loads(urllib.request.urlopen(base+"/api/beyond").read())
        assert live["cards"][0]["state"] == "source_changed"
        quest = dict(status="planned", title=card["title"], mode="solo", capacity="normal", minutes=30,
                     budget_minor=0, place=card["venue"], scheduled_at=card["starts_at"], reflection="",
                     event_id=card_id, next_step="check_source")
        request = urllib.request.Request(base+"/api/beyond",
            data=json.dumps(dict(action="plan", week=live["week"], revision=live["revision"], op="try_plan", quest=quest)).encode(),
            headers={"Content-Type": "application/json", "X-LifeOS-Nonce": handler.lifeos_write_nonce})
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(request)
        assert err.value.code == 400
        assert (home/beyond.FILENAME).read_bytes() == previous
    finally:
        srv.shutdown()
        srv.server_close()

def test_timestamp_z_and_explicit_offset_are_equivalent():
    z = row(windows=[dict(starts_at="2027-01-05T12:00:00Z", ends_at="2027-01-05T13:00:00Z")])
    result = publicfeed.parse_feed(raw(z), NOW)["items"][0]
    explicit = publicfeed.parse_feed(raw(row()), NOW)["items"][0]
    assert result["id"] == explicit["id"] and result["windows"] == explicit["windows"]
    assert result["save_card"] == explicit["save_card"]
    with pytest.raises(ValueError):
        publicfeed.parse_feed(raw(row(checked_at="2027-01-04T10:00:00")), NOW)
