"""Scan the whole git history for class C data, not just today's files.

A secret that was committed once and deleted later is still public if the repo is public. This walks every commit on
every branch, checks only the lines each commit added, and reports commit, file and a masked excerpt (never the value).
"""
import re
import subprocess
from collections import Counter
from pathlib import Path

from . import guard


ALLOW_FILE = ".lifeos-history-allow"


def _allowed(repo):
    """Legacy commit/path exceptions plus exact, single-finding exceptions.

    New entries: full commit, path, one-based added-line ordinal, then | kind.
    Legacy entries are retained for existing reviewed history only.
    """
    path = Path(repo) / ALLOW_FILE
    legacy, scoped = set(), set()
    if not path.is_file():
        return legacy, scoped
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = line.split("#", 1)[0].strip()
        left, separator, kind = entry.partition("|")
        parts = left.split()
        if separator:
            if (len(parts) == 3 and re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", parts[0])
                    and re.fullmatch(r"[1-9][0-9]{0,8}", parts[2]) and kind.strip()):
                scoped.add((parts[0], parts[1], int(parts[2]), kind.strip()))
        elif len(parts) == 2:
            legacy.add((parts[0][:12], parts[1]))
    return legacy, scoped


def scan(repo=".", max_commits=None):
    cmd = ["git", "log", "--all", "-p", "--no-color", "--no-ext-diff", "-U0", "--format=commit %H"]
    if max_commits:
        cmd.append(f"-{int(max_commits)}")
    proc = subprocess.run(cmd, cwd=repo, capture_output=True, check=True)
    private = guard.private_patterns()
    commits, findings, sha, name, added = 0, [], "", "", []

    def flush():
        if sha and name and added:
            for line, sev, kind, excerpt in guard.scan_text("\n".join(added), private):
                if sev == "BLOCK":
                    findings.append(((sha, name, line, kind),
                                     {"commit": sha[:12], "file": name, "kind": kind, "excerpt": excerpt}))

    for raw in proc.stdout.decode("utf-8", "replace").splitlines():
        if raw.startswith("commit ") and len(raw) == 47:
            flush()
            commits, sha, name, added = commits + 1, raw[7:], "", []
        elif raw.startswith("+++ "):
            flush()
            name, added = raw[4:].removeprefix("b/"), []
        elif raw.startswith("+") and not raw.startswith("+++"):
            added.append(raw[1:])
    flush()
    legacy, scoped = _allowed(repo)
    counts = Counter(key for key, _ in findings)
    # Never let one scoped exception silently suppress multiple findings on the same added line.
    return {"commits": commits, "findings": [f for key, f in findings
            if (f["commit"], f["file"]) not in legacy and not (key in scoped and counts[key] == 1)]}
