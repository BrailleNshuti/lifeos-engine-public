"""One clock for the cockpit: local time by default, LIFEOS_TZ when set. Made-up data."""
import datetime as dt

from lifeos import clock


def test_default_is_local_time(monkeypatch):
    monkeypatch.delenv("LIFEOS_TZ", raising=False)
    assert abs((clock.now() - dt.datetime.now()).total_seconds()) < 5
    assert clock.today() == clock.now().date()


def test_lifeos_tz_moves_the_day(monkeypatch):
    try:
        from zoneinfo import ZoneInfo
        ZoneInfo("Pacific/Kiritimati")
    except Exception:  # Windows Python has no tz database unless `tzdata` is installed
        import pytest
        pytest.skip("no tz database on this machine")
    monkeypatch.setenv("LIFEOS_TZ", "Pacific/Kiritimati")  # UTC+14
    monkeypatch.setattr(clock, "_utc_now", lambda: dt.datetime(2026, 12, 1, 23, 30, tzinfo=dt.timezone.utc))
    assert clock.today() == dt.date(2026, 12, 2) and clock.now().hour == 13


def test_bad_zone_falls_back_to_local(monkeypatch):
    monkeypatch.setenv("LIFEOS_TZ", "Not/AZone")
    assert abs((clock.now() - dt.datetime.now()).total_seconds()) < 5


def test_cockpit_paths_use_the_clock():
    import inspect
    from lifeos import cockpit, log, pulse, week
    for mod in (cockpit, log, pulse, week):
        assert "clock." in inspect.getsource(mod), mod.__name__
