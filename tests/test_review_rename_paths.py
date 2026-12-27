import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from lifeos import ask, context
from test_context_egress import synthetic  # same isolated home and fake provider setup


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), "-c", "user.name=Fictional Fixture",
         "-c", "user.email=fixture@example.invalid", *args],
        text=True, encoding="utf-8", stderr=subprocess.PIPE,
    )


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "synthetic-project"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "diff.renames", "true")
    git(root, "config", "core.quotePath", "true")
    return root


def commit(repo):
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "Synthetic change")


@pytest.mark.parametrize("old_path", ["notes/credentials.txt", "notes/é credentials sample.txt"])
def test_real_rename_elevates_old_path(synthetic, repo, old_path):
    home, task, adapters, calls = synthetic
    old = repo / old_path
    old.parent.mkdir()
    old.write_text("Ordinary synthetic placeholder.\n", encoding="utf-8")
    commit(repo)
    new = repo / "src" / "clean.py"
    new.parent.mkdir()
    old.rename(new)
    commit(repo)
    info = context.inspect_repo_commit(repo)
    assert "rename from " in info["diff_text"]
    assert "\n--- " not in info["diff_text"]
    assert old_path not in info["tracked_paths"]
    assert {old_path, "src/clean.py"} <= set(info["changed_paths"])
    with pytest.raises(ask.Blocked):
        ask.run_review(home, "T-261116", reviewers=["codex"], adapters=adapters, repo=repo)
    assert not calls


def test_real_binary_delete_elevates_old_path(synthetic, repo):
    home, task, adapters, calls = synthetic
    secret = repo / "credentials.bin"
    secret.write_bytes(b"\0fictional binary content")
    commit(repo)
    secret.unlink()
    commit(repo)
    info = context.inspect_repo_commit(repo)
    assert "Binary files " in info["diff_text"] and "credentials.bin" not in info["tracked_paths"]
    assert "credentials.bin" in info["changed_paths"]
    with pytest.raises(ask.Blocked):
        ask.run_review(home, "T-261116", reviewers=["codex"], adapters=adapters, repo=repo)
    assert not calls


def test_real_copy_remains_blocked_by_tracked_source(synthetic, repo):
    home, task, adapters, calls = synthetic
    old = repo / "credentials.txt"
    old.write_text("Ordinary synthetic placeholder.\n", encoding="utf-8")
    commit(repo)
    shutil.copyfile(old, repo / "clean.py")
    commit(repo)
    with pytest.raises(ask.Blocked):
        ask.run_review(home, "T-261116", reviewers=["codex"], adapters=adapters, repo=repo)
    assert not calls


@pytest.mark.parametrize("diff", [
    "similarity index 100%\nrename from notes/credentials.txt\nrename to src/clean.py",
    "similarity index 100%\ncopy from notes/credentials.txt\ncopy to src/clean.py",
    r'rename from "notes/\143redentials.txt"' + "\nrename to src/clean.py",
    r'--- "a/notes/\143redentials.txt"' + "\n+++ /dev/null",
    "diff --git a/credentials.bin b/credentials.bin\ndeleted file mode 100644\nBinary files a/credentials.bin and /dev/null differ",
])
def test_explicit_diff_paths_elevate(synthetic, diff):
    home, task, adapters, calls = synthetic
    with pytest.raises(ask.Blocked):
        ask.run_review(home, "T-261116", reviewers=["codex"], adapters=adapters, diff_text=diff)
    assert not calls


@pytest.mark.parametrize("old_name", ["test_no_secret_in_output.py", "é test_no_secret_in_output.py"])
def test_public_rename_still_allowed_and_child_can_read_worktree(synthetic, repo, old_name):
    home, task, adapters, calls = synthetic
    old = repo / "tests" / old_name
    old.parent.mkdir()
    old.write_text("assert True\n", encoding="utf-8")
    (repo / "unchanged.py").write_text("SYNTHETIC_UNCHANGED_FILE\n", encoding="utf-8")
    commit(repo)
    old.rename(old.with_name("test_policy_output.py"))
    commit(repo)
    def fake_child(prompt):
        # The real CLI launcher is exercised, but launches ordinary Python rather than any provider.
        assert "SYNTHETIC_UNCHANGED_FILE" not in prompt
        cwd = ask.current_review_cwd()
        assert cwd and cwd != repo
        outcome = ask._run_cli([sys.executable, "-c",
                                "from pathlib import Path; print(Path('unchanged.py').read_text())"], prompt)
        calls.append(("fake-child", outcome))
        return "Next step: test."
    ask.run_review(home, "T-261116", reviewers=["codex"], adapters={"codex": fake_child}, repo=repo)
    assert calls == [("fake-child", "SYNTHETIC_UNCHANGED_FILE")]

def test_real_copy_only_diff_header_elevates(synthetic, repo):
    home, task, adapters, calls = synthetic
    old = repo / "credentials-example.txt"
    old.write_text("Ordinary synthetic placeholder.\n", encoding="utf-8")
    commit(repo)
    shutil.copyfile(old, repo / "clean.py")
    commit(repo)
    diff = git(repo, "diff", "-C", "--find-copies-harder", "HEAD^", "HEAD")
    assert "copy from credentials-example.txt" in diff and "\n--- " not in diff
    with pytest.raises(ask.Blocked):
        ask.run_review(home, "T-261116", reviewers=["codex"], adapters=adapters, diff_text=diff)
    assert not calls


def test_escaped_public_rename_header_does_not_false_block(synthetic):
    home, task, adapters, calls = synthetic
    diff = (r'diff --git "a/tests/\303\251 test_no_secret_in_output.py" b/tests/test_output.py'
            + "\nsimilarity index 100%\n"
            + r'rename from "tests/\303\251 test_no_secret_in_output.py"'
            + "\nrename to tests/test_output.py")
    ask.run_review(home, "T-261116", reviewers=["codex"], adapters=adapters, diff_text=diff)
    assert len(calls) == 1


@pytest.mark.parametrize("header", [
    'rename from "notes/unfinished.txt',
    'rename from "notes/ordinary.txt" # credentials.txt',
    'rename from "notes/ordinary.txt" "notes/credentials.txt"',
    r'rename from "notes/\q.txt"',
    'rename from "notes/ordinary.txt"\tnotes/credentials.txt',
    "rename from",
])
def test_malformed_quoted_path_fails_closed(synthetic, header):
    home, task, adapters, calls = synthetic
    with pytest.raises(ask.Blocked):
        ask.run_review(home, "T-261116", reviewers=["codex"], adapters=adapters,
                       diff_text=header+"\nrename to src/clean.py")
    assert not calls
