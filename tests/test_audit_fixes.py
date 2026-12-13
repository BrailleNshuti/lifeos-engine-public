"""Fixes from the whole-system audit. Made-up data only."""
import json
import shutil
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

import pytest

from lifeos import cockpit


@pytest.fixture
def home(tmp_path, demo):
    target = tmp_path / "home"
    shutil.copytree(demo, target)
    return target


def _get(server, path, headers):
    req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}", headers=headers)
    try:
        return urllib.request.urlopen(req).status
    except urllib.error.HTTPError as err:
        return err.code


def test_a_local_host_header_with_proxy_headers_is_treated_as_remote(home):
    handler = cockpit.make_cockpit_handler(home, owner="owner@example.com")
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        assert _get(server, "/", {}) == 200
        assert _get(server, "/", {"X-Forwarded-For": "100.64.0.9"}) == 403
        assert _get(server, "/", {"Tailscale-User-Login": "someone@example.com"}) == 403
        assert _get(server, "/", {"Tailscale-User-Login": "owner@example.com"}) in (200, 403)
    finally:
        server.shutdown()


def test_a_failed_reply_is_not_marked_seen_and_can_be_resent(tmp_path, monkeypatch):
    import datetime as dt
    from lifeos import telegram

    sent = []

    class Api:
        def send(self, text, buttons=None):
            if not sent:
                sent.append("boom")
                raise RuntimeError("network")
            sent.append(text)

    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "hourly.md").write_text("- sql | Q? | a | w | b; c; d\n", encoding="utf-8")
    now = dt.datetime(2026, 12, 1, 9, 5)
    telegram.reply(tmp_path, Api(), "/score", now, update_id=7)
    events = [json.loads(x) for x in (tmp_path / "logs" / "hourly.jsonl").read_text().splitlines()]
    assert not any(e["t"] == "seen" for e in events) and any(e["t"] == "error" for e in events)
    telegram.reply(tmp_path, Api(), "/score", now, update_id=7)
    events = [json.loads(x) for x in (tmp_path / "logs" / "hourly.jsonl").read_text().splitlines()]
    assert any(e["t"] == "seen" and e["id"] == 7 for e in events)


def test_the_right_answer_has_no_fixed_size_rank():
    import random
    import re
    from collections import Counter
    from lifeos import genq
    for name in ("rob_dof", "rob_power", "alg_bsearch", "se_closure", "nn_params"):
        gen = getattr(genq, name)
        ranks = Counter()
        for seed in range(400):
            q = gen(random.Random(seed))
            if not q:
                continue
            nums = []
            for o in [q["answer"]] + q["wrong"]:
                m = re.search(r"-?\d+(?:\.\d+)?", o)
                if m:
                    nums.append(float(m.group(0)))
            if len(nums) == 4:
                ranks[sorted(nums).index(nums[0])] += 1
        assert ranks and max(ranks.values()) / sum(ranks.values()) <= 0.4, (name, ranks)


def test_readers_fall_back_to_the_telegram_logs_branch(tmp_path):
    import subprocess
    from lifeos import eventlog, focus
    eventlog._CACHE.clear()
    run = lambda *a: subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)
    run("init", "-q", "-b", "telegram-logs")
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "hourly.jsonl").write_text(json.dumps({"t": "answered", "at": "2026-12-01T09:00", "topic": "sql", "ok": True}) + "\n")
    run("add", ".")
    run("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "log")
    run("update-ref", "refs/remotes/origin/telegram-logs", "HEAD")
    run("checkout", "-q", "-b", "main")
    run("rm", "-q", "-r", "logs")
    run("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "main without the log")
    assert not (tmp_path / "logs" / "hourly.jsonl").exists()
    assert focus._answers(tmp_path) == {"sql": [("2026-12-01", True)]}
