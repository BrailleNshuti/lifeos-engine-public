"""Cross-candidate privacy/restore tests on a disposable demo home."""
import json
import shutil
import subprocess
import sys
import threading
import time

import pytest

from lifeos import ask, backup, debate, delegate, panel, store
from lifeos.cli import main


def restore_cli(home, folder):
    return subprocess.run([sys.executable, "-m", "lifeos", "--home", str(home),
                           "backup", "--restore", str(folder)],
                          capture_output=True, text=True, timeout=30)


@pytest.mark.parametrize("entry", ["ask-api", "review-api", "delegate-api", "panel-api", "debate-api", "same-process",
                                   "review-cli", "panel-cli", "sensitive-failover-cli"])
def test_active_real_command_provider_blocks_restore_and_retains_result(tmp_path, demo, monkeypatch, entry):
    home = tmp_path / "home"
    shutil.copytree(demo, home)
    task = next((home / "tasks").glob("T-261116*.md"))
    task.write_text("---\ngoal: test CLI routing\n---\n## Context\nnone\n## Task\nImplement a Python function.\n",
                    encoding="utf-8")
    phrase = "My health condition is entirely fictional: invented symptom A."
    if entry == "sensitive-failover-cli":
        notes = home / "notes"
        notes.mkdir(exist_ok=True)
        (notes / "example.md").write_text(phrase, encoding="utf-8")
        task.write_text(task.read_text(encoding="utf-8").replace("none", "- notes/example.md"), encoding="utf-8")
    folder = backup.make(home, tmp_path / "out")
    initial = backup.check(folder)
    assert initial["ok"]
    before_ids = {row["run_id"] for row in store.read_run_records(home)}
    did = debate.start(home, "Should the fictional tool use SQLite or JSON?", ["codex", "claude"], seed="fake")["id"] if entry == "debate-api" else None
    monkeypatch.setattr(ask, "private_patterns", lambda: [])
    entered, release = threading.Event(), threading.Event()
    calls, result, errors = [], [], []

    def make_adapter(model):
        def fake(prompt):
            calls.append((model, phrase in prompt))
            entered.set()
            assert release.wait(30), "test must release the fake provider"
            return "Next step: test."
        return fake

    adapters = {m: make_adapter(m) for m in ("codex", "claude", "qwen", "ollama")}
    monkeypatch.setattr(ask, "ADAPTERS", adapters)
    monkeypatch.setattr(delegate, "ADAPTERS", adapters)

    def invoke():
        try:
            if entry in ("ask-api", "same-process"):
                ask.run_ask(home, "codex", "T-261116", adapters=adapters)
                result.append(0)
            elif entry == "review-api":
                ask.run_review(home, "T-261116", reviewers=["codex"], adapters=adapters)
                result.append(0)
            elif entry == "delegate-api":
                delegate.run_delegate(home, "T-261116", adapters=adapters)
                result.append(0)
            elif entry == "panel-api":
                panel.run_panel(home, ["codex", "claude"], "T-261116", adapters=adapters)
                result.append(0)
            elif entry == "debate-api":
                debate.run(home, did, execute=True, adapters=adapters, rounds=1)
                result.append(0)
            else:
                commands = {
                    "review-cli": ["review", "T-261116", "--reviewers", "codex"],
                    "panel-cli": ["panel", "T-261116", "--models", "codex,claude"],
                    "sensitive-failover-cli": ["ask", "codex", "T-261116", "--failover"],
                }
                result.append(main(["--home", str(home), *commands[entry]]))
        except BaseException as err:
            errors.append(err)

    worker = threading.Thread(target=invoke, daemon=True)
    worker.start()
    try:
        assert entered.wait(15), f"provider not reached: {errors!r}"
        if entry == "same-process":
            started = time.monotonic()
            with pytest.raises(ValueError, match="still active"):
                backup.restore(home, folder)
            assert time.monotonic() - started < 5
        else:
            blocked = restore_cli(home, folder)
            assert blocked.returncode != 0 and "still active" in blocked.stderr
        assert not list(home.glob("logs.before-restore-*"))
        assert not (home / "logs" / store.RESTORE_MARKER).exists()
    finally:
        release.set()
        worker.join(timeout=30)
    assert not worker.is_alive() and not errors and result == [0]
    assert calls
    if entry == "sensitive-failover-cli":
        assert all(m in ("qwen","ollama") and seen for m, seen in calls)
    else:
        assert all(m in ("codex","claude") and not seen for m, seen in calls)
    completed = {row["run_id"] for row in store.read_run_records(home)} - before_ids
    assert completed
    assert not list((home / "logs").glob(".activity.*.lock"))
    restored = restore_cli(home, folder)
    assert restored.returncode == 0, restored.stderr
    aside = next(home.glob("logs.before-restore-*"))
    retained = {json.loads(line)["run_id"] for line in (aside / "runs.jsonl").read_text(encoding="utf-8").splitlines()}
    assert completed <= retained
    assert not completed & {row["run_id"] for row in store.read_run_records(home)}
    assert not (home / "logs" / store.RESTORE_MARKER).exists()
@pytest.mark.parametrize("entry", ["delegate", "panel"])
def test_direct_operation_gap_keeps_restore_refused(synthetic_home, monkeypatch, entry):
    home, folder = synthetic_home
    entered, release = threading.Event(), threading.Event()
    calls, errors, result = [], [], []
    real_ask = ask.run_ask
    monkeypatch.setattr(ask, "private_patterns", lambda: [])

    def fake_codex(prompt):
        calls.append("codex")
        if entry == "delegate":
            raise ask.ToolMissing("synthetic missing")
        return "Next step: test."

    def fake_claude(prompt):
        calls.append("claude")
        return "Next step: test."

    def gap(*args, **kwargs):
        first = not calls
        try:
            return real_ask(*args, **kwargs)
        finally:
            # Nested run_lock has already released; the outer operation must remain leased.
            if first:
                entered.set()
                assert release.wait(30)

    if entry == "delegate":
        monkeypatch.setattr(delegate, "run_ask", gap)
    else:
        monkeypatch.setattr(ask, "run_ask", gap)

    def invoke():
        try:
            adapters = {"codex": fake_codex, "claude": fake_claude}
            if entry == "delegate":
                result.append(delegate.run_delegate(home, "T-261116", adapters=adapters))
            else:
                result.append(panel.run_panel(home, ["codex","claude"], "T-261116", adapters=adapters))
        except BaseException as err:
            errors.append(err)

    t = threading.Thread(target=invoke, daemon=True)
    t.start()
    try:
        assert entered.wait(15), f"operation gap not reached: {errors!r}"
        blocked = restore_cli(home, folder)
        assert blocked.returncode != 0 and "still active" in blocked.stderr
        assert not list(home.glob("logs.before-restore-*"))
    finally:
        release.set()
        t.join(timeout=30)
    assert not t.is_alive() and not errors and len(result) == 1
    assert calls == ["codex", "claude"]
    assert restore_cli(home, folder).returncode == 0


@pytest.fixture
def synthetic_home(tmp_path, demo):
    home = tmp_path / "home"
    shutil.copytree(demo, home)
    task = next((home / "tasks").glob("T-261116*.md"))
    task.write_text("---\ngoal: test CLI routing\n---\n## Context\nnone\n## Task\nImplement a Python function.\n",
                    encoding="utf-8")
    return home, backup.make(home, tmp_path / "out")
