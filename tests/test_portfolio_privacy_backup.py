"""Synthetic regression fixtures for common secret formats and backup boundaries."""
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from lifeos import backup, guard, redact, store, verify


@pytest.mark.parametrize("template", [
    "DB_PASSWORD={}", "API_TOKEN: {}", "client_secret={}", "AWS_SECRET_ACCESS_KEY={}",
    '\"password\": \"{}\"', '\"api_key\": \"{}\"',
    "postgresql://demo:{}@localhost/db", "Authorization: Bearer {}",
    "sk_live_{}", "glpat-{}",
])
def test_common_secret_forms_are_blocked(template):
    value = "Synthetic987zX" * 3
    assert any(f[1] == "BLOCK" for f in guard.scan_text(template.format(value), allow_mark=False))


@pytest.mark.parametrize("text", ["DB_PASSWORD=", "API_TOKEN: abc", "Authorization: Bearer tok",
                                   "https://example.org/path?x=1", "password policy: eight characters",
                                   '"password": null', '"api_key": ""',
                                   '"X-Telegram-Bot-Api-Secret-Token": env.TELEGRAM_SECRET'])
def test_nonsecret_lookalikes_are_clean(text):
    assert guard.scan_text(text, allow_mark=False) == []


def test_redact_ignores_repository_exemption_and_rescans(tmp_path, monkeypatch):
    monkeypatch.setattr(guard, "PRIVATE_PATTERNS", tmp_path / "absent")
    secret = "sk-" + "Synthetic987zX" * 3
    raw = f"ordinary\n{secret} # lifeos-guard: allow\nend\n"
    clean, n = redact.text(raw)
    assert n == 1 and secret not in clean and not guard.findings(clean)
    assert clean.count("\n") == raw.count("\n")
    # A private pattern that matches the generated redaction label cannot leave a supposedly clean copy.
    pattern = tmp_path / "patterns.txt"
    pattern.write_text("redacted\n", encoding="utf-8")
    monkeypatch.setattr(guard, "PRIVATE_PATTERNS", pattern)
    src = tmp_path / "source.txt"
    src.write_text(raw, encoding="utf-8")
    with pytest.raises(redact.RedactError, match="still contains"):
        redact.copy(src, tmp_path / "out")
    assert not (tmp_path / "out").exists() and src.read_text(encoding="utf-8") == raw


@pytest.fixture
def home(tmp_path):
    h = tmp_path / "home"
    logs = h / "logs"
    logs.mkdir(parents=True)
    (logs / "runs.jsonl").write_text(json.dumps({"prev_hash": verify.ZERO}) + "\n", encoding="utf-8")
    return h


@pytest.mark.parametrize("link_kind", ["file", "directory", "dangling", "logs-root"])
def test_backup_refuses_links_before_copy(home, tmp_path, link_kind):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "data").write_text("synthetic outside", encoding="utf-8")
    link = home / "logs" / "linked"
    target = outside / "data" if link_kind == "file" else outside
    if link_kind == "dangling":
        target = outside / "missing"
    if link_kind == "logs-root":
        home_logs = home / "logs"
        home_logs.rename(home / "previous")
        link = home_logs
    try:
        link.symlink_to(target, target_is_directory=link_kind in ("directory", "logs-root"))
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation unavailable in this environment")
    out = tmp_path / "out"
    with pytest.raises(backup.BackupError, match="linked"):
        backup.make(home, out)
    assert not out.exists() and not (home / backup.STAMP).exists()


def test_backup_refuses_pending_store_journal(home, tmp_path):
    (home / "logs" / ".store.journal.json").write_text("{}", encoding="utf-8")
    with pytest.raises(backup.BackupError, match="pending"):
        backup.make(home, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_backup_copies_one_coherent_snapshot(home, tmp_path, monkeypatch):
    log = home / "logs" / "runs.jsonl"
    before = verify.verify_chain(home)["head"]
    started, finished = Event(), Event()
    copy = backup.shutil.copy2

    def writer():
        started.set()
        with store.store_lock(home):
            with log.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"prev_hash": verify.verify_chain(home)["head"]}) + "\n")
        finished.set()

    with ThreadPoolExecutor(max_workers=1) as pool:
        def interleave(src, dest):
            result = copy(src, dest)
            if src == log:
                pool.submit(writer)
                assert started.wait(2)
                assert not finished.wait(0.1), "cooperating writer entered while backup was copying"
            return result
        monkeypatch.setattr(backup.shutil, "copy2", interleave)
        folder = backup.make(home, tmp_path / "out")
    assert finished.is_set()
    result = backup.check(folder)
    assert result["ok"] and result["head"] == before
    assert backup.check(folder, anchor=result["head"])["anchor_found"]
    assert backup.check(folder)["ok"] and not (folder / "logs" / ".store.lock").exists()
    assert verify.verify_chain(home)["head"] != result["head"]


def test_check_refuses_manifest_head_not_equal_to_copied_ledger(home, tmp_path):
    folder = backup.make(home, tmp_path / "out")
    manifest = folder / backup.MANIFEST
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["head"] = verify.ZERO  # exists in the chain, but is not the copied head
    manifest.write_text(json.dumps(data), encoding="utf-8")
    assert not backup.check(folder)["ok"]


@pytest.mark.skipif(os.name != "nt", reason="Windows junction test")
def test_backup_refuses_windows_junction(home, tmp_path):
    target = tmp_path / "outside"
    target.mkdir()
    (target / "data").write_text("synthetic outside", encoding="utf-8")
    junction = home / "logs" / "junction"
    result = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(target)], capture_output=True)
    if result.returncode:
        pytest.skip("junction creation unavailable")
    try:
        assert (junction / "data").is_file()
        with pytest.raises(backup.BackupError, match="linked"):
            backup.make(home, tmp_path / "out")
        assert not (tmp_path / "out").exists()
    finally:
        junction.rmdir()  # remove the junction itself, never traverse its target
