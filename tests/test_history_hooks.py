import os
import subprocess

import pytest

from lifeos import history, hooks
from lifeos.cli import main

FAKE = "sk-ant-api03-" + "a1B2c3D4" * 5


def git(repo, *args):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, env=env)


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "a.txt").write_text("hello\n")
    git(tmp_path, "add", "."); git(tmp_path, "commit", "-qm", "one")
    return tmp_path


def test_clean_history_has_no_findings(repo):
    out = history.scan(repo)
    assert out["commits"] == 1 and out["findings"] == []


def test_a_secret_removed_later_is_still_found_and_masked(repo):
    (repo / "a.txt").write_text(f"key = {FAKE}\n")
    git(repo, "commit", "-qam", "oops")
    (repo / "a.txt").write_text("clean\n")
    git(repo, "commit", "-qam", "removed")
    out = history.scan(repo)
    assert len(out["findings"]) == 1
    f = out["findings"][0]
    assert f["file"] == "a.txt" and len(f["commit"]) == 12 and FAKE not in str(out)


def test_cli_history_exit_codes(repo, monkeypatch, capsys):
    monkeypatch.chdir(repo)
    assert main(["history-scan"]) == 0
    (repo / "b.txt").write_text(f"{FAKE}\n")
    git(repo, "add", "."); git(repo, "commit", "-qm", "x")
    assert main(["history-scan"]) == 1
    assert FAKE not in capsys.readouterr().out


def test_hook_install_and_no_silent_overwrite(repo):
    path = hooks.install(repo)
    assert path.name == "pre-commit" and "lifeos guard --staged" in path.read_text()
    assert hooks.install(repo) == path  # reinstalling our own hook is harmless
    path.write_text("#!/bin/sh\necho mine\n")
    with pytest.raises(hooks.HookError):
        hooks.install(repo)
    hooks.install(repo, force=True)
    assert "lifeos guard --staged" in path.read_text()


def test_hook_needs_a_git_repo(tmp_path):
    with pytest.raises(hooks.HookError):
        hooks.install(tmp_path)


def test_reviewed_exception_is_honoured_only_for_that_commit_and_file(repo):
    (repo / "b.txt").write_text(f"{FAKE}\n")
    git(repo, "add", "."); git(repo, "commit", "-qm", "fake key on purpose")
    found = history.scan(repo)["findings"][0]
    (repo / ".lifeos-history-allow").write_text(f"{found['commit']} b.txt  # made-up key, reviewed\n# comment\n\n")
    assert history.scan(repo)["findings"] == []
    (repo / ".lifeos-history-allow").write_text(f"{found['commit']} other.txt\n")
    assert len(history.scan(repo)["findings"]) == 1
    (repo / ".lifeos-history-allow").write_text("deadbeef0000 b.txt\n")
    assert len(history.scan(repo)["findings"]) == 1


def _scoped_fixture(repo, lines):
    (repo / "b.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    git(repo, "add", "."); git(repo, "commit", "-qm", "synthetic fixtures")
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()


def _synthetic_url(suffix):
    # Construct at runtime: no credential-shaped URL is stored in this source.
    return "https://example:" + "placeholder" + "@example.invalid/" + suffix


def test_scoped_exception_only_suppresses_one_kind_on_one_added_line(repo):
    sha = _scoped_fixture(repo, [_synthetic_url("one") + " " + FAKE, "", _synthetic_url("two"), "", "end"])
    allow = repo / ".lifeos-history-allow"
    allow.write_text(f"{sha} b.txt 1 | URL credentials  # synthetic fixture\n", encoding="utf-8")
    kinds = [f["kind"] for f in history.scan(repo)["findings"]]
    assert sorted(kinds) == ["API key (sk-)", "URL credentials"]
    for wrong in [f"{sha[:12]} b.txt 1 | URL credentials", f"{sha} a.txt 1 | URL credentials",
                  f"{sha} b.txt 5 | URL credentials", f"{sha} b.txt 1 | wrong kind"]:
        allow.write_text(wrong + "\n", encoding="utf-8")
        assert len(history.scan(repo)["findings"]) == 3


def test_scoped_exception_refuses_ambiguous_same_line_kind(repo):
    sha = _scoped_fixture(repo, [_synthetic_url("one") + " " + _synthetic_url("two")])
    (repo / ".lifeos-history-allow").write_text(f"{sha} b.txt 1 | URL credentials\n", encoding="utf-8")
    assert len(history.scan(repo)["findings"]) == 2
