"""Offline flow across the real Worker, CLI, Bot API encoder, logs and Cockpit."""
import datetime as dt
import io
import json
from pathlib import Path
import shutil
import subprocess
import types
import uuid
from urllib.parse import parse_qs

import pytest

from lifeos import cli, clock, cockpit, guard, quizbank, telegram, tgreceipt


NODE = shutil.which("node")
FIXTURE = Path(__file__).resolve().parents[1] / "integrations" / "telegram-worker-fixture.mjs"
NOW = dt.datetime(2026, 12, 14, 11, 12)


def worker(update, github="accepted"):
    process = subprocess.run([NODE, str(FIXTURE)],
                             input=json.dumps({"update": update, "github": github}),
                             text=True, capture_output=True, check=True, timeout=10)
    return json.loads(process.stdout)


def typed(uid, text):
    return {"update_id": uid, "message": {"chat": {"id": 42}, "text": text}}


def tap(uid, data):
    return {"update_id": uid, "callback_query": {"id": f"fixture-{uid}",
            "message": {"chat": {"id": 42}}, "data": data}}


@pytest.mark.skipif(NODE is None, reason="Node.js 18+ needed for the Worker integration fixture")
@pytest.mark.parametrize("seed, findings, stale_reply", [
    pytest.param(0, [], "That question is already closed. Send next for a new one.", id="normal-closed"),
    pytest.param(2884, ["Card number"], "Not saved: that looks too long or private. Send a short answer.", id="privacy-closed"),
])
def test_scoped_answer_round_trip(tmp_path, monkeypatch, seed, findings, stale_reply):
    (tmp_path / "life").mkdir()
    (tmp_path / "life" / "hourly.md").write_text(
        "- sql | Which clause sorts? | order by | ORDER BY sorts. | group by; having; limit\n"
        "- sql | Which clause filters? | where | WHERE filters. | group by; having; limit\n",
        encoding="utf-8")
    monkeypatch.setattr(quizbank, "BANK", ())
    # Fixed fictional UUIDs exercise both real raw-guard outcomes, not a random privacy-shaped hash.
    ids = iter([seed, *range(1, 100)])
    monkeypatch.setattr(telegram, "uuid", types.SimpleNamespace(uuid4=lambda: uuid.UUID(int=next(ids), version=4)))
    monkeypatch.setattr(guard, "PRIVATE_PATTERNS", tmp_path / "synthetic-patterns.txt")
    monkeypatch.setattr(clock, "now", lambda: NOW)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "synthetic")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "42")
    sent = []
    reject_telegram = False

    def fake_bot_transport(request, timeout):
        assert request.full_url == "https://api.telegram.org/botsynthetic/sendMessage"
        assert timeout == 20
        if not reject_telegram:
            sent.append({k: v[0] for k, v in parse_qs(request.data.decode()).items()})
        return io.BytesIO(json.dumps({"ok": not reject_telegram}).encode())

    def consume(body):
        assert body["event_type"] == "telegram-update"
        payload = body["client_payload"]
        monkeypatch.setenv("TELEGRAM_TEXT", payload["text"])
        monkeypatch.setenv("TELEGRAM_UPDATE_ID", str(payload["update_id"]))
        return cli.main(["--home", str(tmp_path), "telegram", "reply", "--at", NOW.isoformat()])

    monkeypatch.setattr(telegram.urllib.request, "urlopen", fake_bot_transport)
    opening = worker(typed(101, "/round"))
    assert opening["status"] == 200 and consume(opening["dispatches"][0]) == 0
    pending = telegram._pending(telegram.read_events(tmp_path))
    variants = json.loads(sent[-1]["reply_markup"])["inline_keyboard"]
    answer = telegram.find_question(tmp_path, pending["qid"])["answers"][0]
    letter = next(line[0] for line in sent[-1]["text"].splitlines() if line[1:] == f") {answer}")
    button = next(v["callback_data"] for v in variants[0] if v["text"] == letter)
    raw = telegram._tap_text(button)
    assert [f[2] for f in guard.scan_text(raw, ())] == findings

    resume = worker(typed(104, "/resume"))
    assert consume(resume["dispatches"][0]) == 0
    assert "Still open" in sent[-1]["text"]
    assert json.loads(sent[-1]["reply_markup"])["inline_keyboard"] == variants
    assert telegram._pending(telegram.read_events(tmp_path)) == pending
    assert not cockpit.build_cockpit_data(tmp_path)["telegram_receipts"]

    update = tap(102, button)
    for result in ("network", "rejected"):
        assert worker(update, github=result) == {"status": 502, "dispatches": [], "spinnerAcks": []}
    forwarded = worker(update)
    assert forwarded["status"] == 200 and forwarded["spinnerAcks"] == [{"callback_query_id": "fixture-102"}]
    assert cockpit.build_cockpit_data(tmp_path)["telegram_receipts"] == []

    real_persist = tgreceipt.persist
    def unavailable(*_args):
        raise OSError("synthetic pre-save interruption")

    with monkeypatch.context() as temporary:
        temporary.setattr(tgreceipt, "persist", unavailable)
        assert consume(forwarded["dispatches"][0]) == 1
    assert cockpit.build_cockpit_data(tmp_path)["telegram_receipts"] == []
    assert tgreceipt.persist is real_persist

    reject_telegram = True  # score is durable but neither normal feedback nor replacement receipt was accepted
    assert consume(worker(update)["dispatches"][0]) == 0
    data = cockpit.build_cockpit_data(tmp_path)
    [receipt] = data["telegram_receipts"]
    assert sorted(receipt) == ["at", "correct", "feedback_sent", "ref", "topic"]
    assert receipt["correct"] and not receipt["feedback_sent"]
    assert data["telegram_week"]["answered"] == 1
    reject_telegram = False
    assert consume(worker(update)["dispatches"][0]) == 0
    assert receipt["ref"] in sent[-1]["text"] and "Feedback may have been interrupted" in sent[-1]["text"]
    before = telegram.read_events(tmp_path)
    assert consume(worker(tap(103, button))["dispatches"][0]) == 0
    assert sent[-1]["text"] == stale_reply and "reply_markup" not in sent[-1]
    assert raw not in sent[-1]["text"] and button not in sent[-1]["text"]
    after = telegram.read_events(tmp_path)
    assert after == before + [{"t": "seen", "id": 103}]
    assert raw not in json.dumps(after) and button not in json.dumps(after)
    data = cockpit.build_cockpit_data(tmp_path)
    assert data["telegram_week"]["answered"] == 1 == data["telegram_week"]["right"]
    assert data["telegram_receipts"] == [{**receipt, "feedback_sent": True}]
