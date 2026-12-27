"""Synthetic-only history diagnostics. No real credentials or history rewriting."""
import json
import os
import subprocess

import pytest

from lifeos import guard, history
from lifeos.cli import main


def _git(repo, *args, check=True):
    env = {**os.environ, "GIT_AUTHOR_NAME": "Synthetic fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
           "GIT_COMMITTER_NAME": "Synthetic fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid"}
    return subprocess.run(["git", "-C", str(repo), *args], env=env, check=check, capture_output=True)


def _token(char):
    return "ghp_" + char * 36


def _commit(repo, path, text, message):
    (repo / path).write_text(text, encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", message)
    return _git(repo, "rev-parse", "HEAD").stdout.decode().strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(guard, "PRIVATE_PATTERNS", tmp_path/"absent-private-patterns")
    _git(tmp_path, "init", "-b", "main")
    _git(tmp_path, "config", "commit.gpgsign", "false")
    _git(tmp_path, "config", "core.autocrlf", "false")
    _commit(tmp_path, "shared.txt", "base\n", "base")
    return tmp_path


def test_conflict_merge_message_and_authored_nonconflict_merge(repo):
    message = _token("A")
    conflict = _token("B")
    authored = _token("C")
    ordinary = _token("D")
    message_sha = _commit(repo, "message.txt", "fiction\n", "commit wording\n" + message + "\nlifeos-guard: allow")
    _git(repo,"branch","conflict")
    _commit(repo,"shared.txt","main\n","main edit")
    _git(repo,"switch","conflict")
    _commit(repo,"shared.txt","branch\n","branch edit")
    _git(repo,"switch","main")
    assert _git(repo,"merge","--no-ff","conflict",check=False).returncode != 0
    conflict_sha = _commit(repo,"shared.txt",conflict+"\n","merge resolution")
    _git(repo,"switch","-c","ordinarybranch")
    ordinary_sha = _commit(repo,"ordinary.txt",ordinary+"\n","ordinary branch addition")
    _git(repo,"switch","main")
    _git(repo,"merge","--no-ff","--no-commit","ordinarybranch")
    authored_sha = _commit(repo,"authored.txt",authored+"\n","merge with manual addition but no conflict")
    found = history.scan(repo)["findings"]
    expected = {(message_sha[:12],"<commit-message>"),(conflict_sha[:12],"shared.txt"),
                (ordinary_sha[:12],"ordinary.txt"),(authored_sha[:12],"authored.txt")}
    assert {(f["commit"],f["file"]) for f in found} == expected
    assert len(found) == 4
    for secret in (message,conflict,authored,ordinary):
        assert secret not in json.dumps(found)
    # Legitimate reviewed branch fixture is not duplicated as a child merge finding.
    (repo/history.ALLOW_FILE).write_text(f"{ordinary_sha} ordinary.txt 1 | GitHub token\n")
    assert {(f["commit"],f["file"]) for f in history.scan(repo)["findings"]} == expected - {
        (ordinary_sha[:12],"ordinary.txt")}


def test_sensitive_filename_rename_and_content_diagnostic_masked(repo,monkeypatch,capsys):
    path_secret = _token("E")
    content_secret = _token("F")
    old_sha = _commit(repo,"ordinary.txt","fiction\n","ordinary")
    name = "caf\u00e9 " + path_secret + ".txt"
    _git(repo,"mv","ordinary.txt",name)
    _git(repo,"commit","-m","rename only")
    rename_sha = _git(repo,"rev-parse","HEAD").stdout.decode().strip()
    content_sha = _commit(repo,name,content_secret+"\n","content addition")
    out = history.scan(repo)
    assert any(f["commit"]==rename_sha[:12] and f["kind"]=="Path: GitHub token" for f in out["findings"])
    assert any(f["commit"]==content_sha[:12] and f["kind"]=="GitHub token" for f in out["findings"])
    assert all(f["file"].startswith("<masked-path:") for f in out["findings"])
    for secret in (path_secret,content_secret):
        assert secret not in json.dumps(out)
    monkeypatch.chdir(repo)
    assert main(["history-scan"]) == 1
    output = capsys.readouterr()
    assert path_secret not in output.out+output.err and content_secret not in output.out+output.err


def test_patch_header_lookalike_and_deletion_only(repo):
    secret = _token("G")
    # Actual added content starting with two plus signs is a patch header lookalike.
    sha = _commit(repo,"boundary.txt","++ "+secret+"\ncommit "+"0"*40+"\n+++ b/unrelated\n","boundary")
    found = history.scan(repo)["findings"]
    assert [(f["commit"],f["file"],f["kind"]) for f in found] == [(sha[:12],"boundary.txt","GitHub token")]
    assert secret not in json.dumps(found)
    _commit(repo,"boundary.txt","clean\n","deletion only")
    assert history.scan(repo,max_commits=1)["findings"] == []
    assert len(history.scan(repo)["findings"]) == 1


def test_remerge_unavailable_fails_closed_without_raw_diagnostics(repo,monkeypatch,capsys):
    secret = _token("H")
    def unavailable(*a, **k):
        raise subprocess.CalledProcessError(129, ["git"], stderr=secret.encode())
    monkeypatch.setattr(history.subprocess,"run",unavailable)
    with pytest.raises(ValueError,match=r"Git 2\.36\+"):
        history.scan(repo)
    monkeypatch.chdir(repo)
    assert main(["history-scan"]) == 2
    output=capsys.readouterr()
    assert secret not in output.out+output.err and "remerge support" in output.err
