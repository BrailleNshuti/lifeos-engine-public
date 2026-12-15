"""T16b: STATE.md only names things that exist: pull requests that are merged on this repo's own history, files and commands."""
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STATE = (ROOT / "STATE.md").read_text(encoding="utf-8")


def _is_shallow(root):
    """True in a shallow clone: its merge history is cut off, so a merged pull request can look missing."""
    out = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=root, capture_output=True, text=True)
    return out.returncode == 0 and out.stdout.strip() == "true"


def test_every_file_path_in_backticks_exists():
    missing = []
    for path in set(re.findall(r"`((?:docs|lifeos|tests|scripts|examples)/[A-Za-z0-9_./-]+\.[a-z]+)`", STATE)):
        if not (ROOT / path).exists():
            missing.append(path)
    assert not missing, f"STATE.md names files that do not exist: {missing}"


def test_every_pull_request_number_it_names_was_merged_into_this_history():
    numbers = {int(n) for n in re.findall(r"\bPRs? (\d{2,3})\b", STATE)}
    if not numbers:
        pytest.skip("STATE.md names no pull request")
    if _is_shallow(ROOT):
        pytest.skip("shallow clone: older merges are not in this history")
    log = subprocess.run(["git", "log", "--merges", "--format=%s"], cwd=ROOT, capture_output=True, text=True)
    if log.returncode != 0 or not log.stdout:
        pytest.skip("no git history here (shallow or no repository)")
    merged = {int(n) for n in re.findall(r"Merge pull request #(\d+)", log.stdout)}
    if len(merged) < 20:
        pytest.skip("shallow history: too few merge commits to judge")
    missing = sorted(n for n in numbers if n not in merged)
    assert not missing, f"STATE.md names pull requests that are not merged here: {missing}"


def test_a_shallow_clone_is_recognised(tmp_path):
    def git(*args, cwd):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test", *args],
                       cwd=cwd, check=True, capture_output=True)
    full = tmp_path / "full"
    full.mkdir()
    git("init", "-q", cwd=full)
    for i in range(2):
        (full / "f.txt").write_text(str(i), encoding="utf-8")
        git("add", "f.txt", cwd=full)
        git("commit", "-q", "-m", f"c{i}", cwd=full)
    git("clone", "-q", "--depth", "1", full.resolve().as_uri(), str(tmp_path / "thin"), cwd=tmp_path)
    assert _is_shallow(tmp_path / "thin") and not _is_shallow(full)
