import datetime as dt
import json

from lifeos import bothealth

NOW = dt.datetime(2026, 12, 13, 12, 0)


def _write(home, rows):
    (home / "logs").mkdir(parents=True, exist_ok=True)
    (home / "logs" / "hourly.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_no_log_means_unknown(tmp_path):
    assert bothealth.summary(tmp_path, NOW)["state"] == "unknown"


def test_stale_when_last_ask_is_old_and_errors_counted(tmp_path):
    _write(tmp_path, [{"t": "asked", "at": "2026-12-12T10:00", "qid": "a", "topic": "sql"},
                      {"t": "error", "at": "2026-12-11T10:00", "kind": "x"}, {"t": "error", "at": "2026-12-12T10:05", "kind": "y"},
                      {"t": "error", "at": "2026-11-01T10:00", "kind": "old"}])
    s = bothealth.summary(tmp_path, NOW)
    assert s["state"] == "stale" and s["errors_7d"] == 2 and s["hours_since_ask"] == 26


def test_ok_when_recent(tmp_path):
    _write(tmp_path, [{"t": "asked", "at": "2026-12-13T11:00", "qid": "a", "topic": "sql"}])
    assert bothealth.summary(tmp_path, NOW)["state"] == "ok"


def test_cockpit_data_has_bot_state(tmp_path):
    from lifeos import cockpit
    assert cockpit.build_cockpit_data(tmp_path)["bot"]["state"] == "unknown"


def test_a_pause_is_not_a_stale_bot_and_future_errors_do_not_count(tmp_path):
    import datetime as dt
    import json
    (tmp_path / "logs").mkdir()
    rows = [{"t": "asked", "at": "2026-12-12T08:00"}, {"t": "pause", "at": "2026-12-12T09:00", "until": "2026-12-13T12:00"},
            {"t": "error", "at": "2026-12-14T08:00"}]
    (tmp_path / "logs" / "hourly.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    s = bothealth.summary(tmp_path, dt.datetime(2026, 12, 13, 10, 0))
    assert s["state"] == "paused" and s["errors_7d"] == 0
    s = bothealth.summary(tmp_path, dt.datetime(2026, 12, 13, 13, 0))
    assert s["state"] == "stale"
