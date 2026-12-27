"""Cross-candidate privacy/restore tests on a disposable demo home."""
import json
import shutil
import subprocess
import sys
import threading

import pytest

from lifeos import ask, backup, delegate, store
from lifeos.cli import main


def restore_cli(home, folder):
    return subprocess.run([sys.executable, "-m", "lifeos", "--home", str(home),
                           "backup", "--restore", str(folder)],
                          capture_output=True, text=True, timeout=30)


@pytest.mark.parametrize("entry", ["ask-api", "review-cli", "panel-cli", "sensitive-failover-cli"])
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
            if entry == "ask-api":
                ask.run_ask(home, "codex", "T-261116", adapters=adapters)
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
