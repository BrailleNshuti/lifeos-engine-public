"""Residual Codex-challenge regressions, synthetic context/control files only."""
import datetime as dt
import os
from pathlib import Path

import pytest

from lifeos import ask, backup, context
from test_context_egress import synthetic


@pytest.mark.parametrize(("source", "model"), [
    ("me.md", "codex"), ("notes/credentials.txt", "codex"), ("notes/credentials.txt", "qwen")])
def test_core_hardlink_cannot_alias_private_source(synthetic, source, model):
    home, task, adapters, calls = synthetic
    target = home / source
    target.parent.mkdir(exist_ok=True)
    target.write_text("FICTIONAL_UNIQUE_PRIVATE_SOURCE_MARKER", encoding="utf-8")
    alias = home / "rules.md"
    alias.unlink()
    try:
        os.link(target, alias)
    except OSError:
        pytest.skip("hard links unavailable")
    assert alias.stat().st_nlink >= 2
    with pytest.raises((ValueError, ask.Blocked)):
        ask.run_ask(home, model, "T-261116", adapters=adapters)
    assert not calls


def test_attachment_hardlink_cannot_alias_private_source(synthetic):
    home, task, adapters, calls = synthetic
    target = home / "notes" / "credentials.txt"
    target.parent.mkdir(exist_ok=True)
    marker = "FICTIONAL_UNIQUE_PRIVATE_SOURCE_MARKER"
    target.write_text(marker, encoding="utf-8")
    alias = target.with_name("ordinary.md")
    try:
        os.link(target, alias)
    except OSError:
        pytest.skip("hard links unavailable")
    task.write_text(task.read_text(encoding="utf-8").replace("none", "- notes/ordinary.md"), encoding="utf-8")
    ask.run_ask(home, "qwen", "T-261116", adapters=adapters)
    assert calls and all(marker not in prompt for _, prompt in calls)


def test_retained_generation_is_not_an_attachment(synthetic, tmp_path):
    home, task, adapters, calls = synthetic
    folder = backup.make(home, tmp_path / "out")
    marker = "FICTIONAL_RETAINED_GENERATION_MARKER"
    (home / "logs" / "example.md").write_text(marker, encoding="utf-8")
    # Freeze an ordinary timestamp; some wall-clock digit sequences pass the card Luhn guard.
    aside = backup.restore(home, folder, now=dt.datetime(2026, 1, 1))
    assert aside is not None and (aside / "example.md").read_text(encoding="utf-8") == marker
    task.write_text(task.read_text(encoding="utf-8").replace("none", "- " + (aside / "example.md").relative_to(home).as_posix()),
                    encoding="utf-8")
    ask.run_ask(home, "codex", "T-261116", adapters=adapters)
    assert calls and all(marker not in prompt for _, prompt in calls)


@pytest.mark.parametrize("stage", [".restore-generation-fake", ".restore-old-incomplete-fake", ".backup-incomplete-fake"])
def test_abandoned_stage_is_not_an_attachment(synthetic, stage):
    home, task, adapters, calls = synthetic
    path = home / stage / "logs" / "example.md"
    marker = "FICTIONAL_ABANDONED_STAGE_MARKER"
    path.parent.mkdir(parents=True)
    path.write_text(marker, encoding="utf-8")
    task.write_text(task.read_text(encoding="utf-8").replace("none", "- " + path.relative_to(home).as_posix()),
                    encoding="utf-8")
    ask.run_ask(home, "codex", "T-261116", adapters=adapters)
    assert calls and all(marker not in prompt for _, prompt in calls)


SQL_DIFF = ('diff --git a/demo.sql b/demo.sql\n--- a/demo.sql\n+++ b/demo.sql\n'
            '@@ -1 +1 @@\n--- "old" comment\n+SELECT 1;')


def test_public_sql_hunk_is_not_misclassified_as_header(synthetic):
    home, task, adapters, calls = synthetic
    ask.run_review(home, "T-261116", reviewers=["codex"], adapters=adapters, diff_text=SQL_DIFF)
    assert len(calls) == 1


def test_hunk_completion_does_not_hide_following_sensitive_rename(synthetic):
    home, task, adapters, calls = synthetic
    diff = SQL_DIFF + '\ndiff --git a/notes/credentials.txt b/example.py\nrename from notes/credentials.txt\nrename to example.py'
    with pytest.raises(ask.Blocked):
        ask.run_review(home, "T-261116", reviewers=["codex"], adapters=adapters, diff_text=diff)
    assert not calls


def test_empty_caller_changed_paths_does_not_establish_trust(synthetic):
    home, task, adapters, calls = synthetic
    info = {"commit_sha": "a"*40, "meta_text": "Synthetic", "tracked_paths": (), "changed_paths": (),
            "diff_text": r'rename from "notes/\143redentials.txt"' + "\nrename to src/clean.py"}
    _,_,tier = context.build_review_pack(home,"T-261116",repo_info=info,with_tier=True)
    assert tier == "SECRET"


def test_card_like_synthetic_retained_timestamp_remains_blocked(synthetic):
    # This exact fictional date/time happened to pass the raw card-number heuristic
    # during the broad suite. The safety gate must not be weakened to make a test green.
    stamp = "-".join(("20261227", "132739"))
    with pytest.raises(ask.Blocked, match="Card number"):
        ask.check_text(f"logs.before-restore-{stamp}/example.md", "synthetic path", "Nothing was sent.")
