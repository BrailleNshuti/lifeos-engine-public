"""Scan the whole git history for class C data, not just today's files.

A secret that was committed once and deleted later is still public if the repo is public. This walks every commit on
every branch, checks added text lines, authored merge changes, messages and textual patch destination paths.
Reports use masked excerpts and mask recognised sensitive filenames. It is not a binary/object/ref scanner.
"""
import ast
import hashlib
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


_HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")


def _path(raw, prefix=False):
    """Decode Git's quoted path without ever including bad raw paths in errors."""
    raw = raw.rstrip("\t")
    if raw.startswith('"'):
        try:
            raw = ast.literal_eval("b" + raw).decode("utf-8", "replace")
        except (ValueError, SyntaxError, AttributeError):
            raise ValueError("History scan could not decode a Git path.") from None
    return raw.removeprefix("b/") if prefix else raw


def _patch_files(patch):
    """Yield destination path and added lines; hunk counts distinguish headers from content."""
    name, added, old, new = "", [], 0, 0
    for raw in patch.split("\n"):
        if old or new:
            if raw.startswith("+") and new:
                added.append(raw[1:])
                new -= 1
            elif raw.startswith("-") and old:
                old -= 1
            elif raw.startswith(" ") and old and new:
                old -= 1
                new -= 1
            elif not raw.startswith("\\ No newline at end of file"):
                raise ValueError("History scan encountered an invalid patch hunk.")
            continue
        if raw.startswith("diff --git "):
            if name:
                yield name, added
            name, added = "", []
        elif raw.startswith(("rename to ", "copy to ")):
            name = _path(raw.split(" ", 2)[2])
        elif raw.startswith("+++ "):
            destination = _path(raw[4:], prefix=True)
            name = "" if destination == "/dev/null" else destination
        elif match := _HUNK.match(raw):
            old, new = (int(value) if value is not None else 1 for value in match.groups())
    if old or new:
        raise ValueError("History scan encountered a truncated patch hunk.")
    if name:
        yield name, added


def _masked_path(name, private):
    if guard.scan_text(name, private, allow_mark=False) or not name.isprintable():
        ident = hashlib.sha256(name.encode("utf-8", "replace")).hexdigest()[:12]
        return f"<masked-path:{ident}>"
    return name


def _records(raw):
    """NUL framing isolates commit messages from diff headers and line parsing."""
    if not raw:
        return
    parts = raw.split(b"\0")
    if parts[0] or (len(parts) - 1) % 3:
        raise ValueError("History scan could not parse Git commit framing.")
    for i in range(1, len(parts), 3):
        sha, message, patch = (part.decode("utf-8", "replace") for part in parts[i:i+3])
        if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", sha):
            raise ValueError("History scan could not parse a Git commit identity.")
        yield sha, message, patch


def _commit_findings(sha, message, patch, private):
    paths_seen = set()
    for line, sev, kind, excerpt in guard.scan_text(message, private, allow_mark=False):
        if sev == "BLOCK":
            yield (sha, "<commit-message>", line, kind), "message", excerpt
    for name, added in _patch_files(patch):
        if name not in paths_seen:
            paths_seen.add(name)
            for line, sev, kind, excerpt in guard.scan_text(name, private, allow_mark=False):
                if sev == "BLOCK":
                    yield (sha, name, line, "Path: " + kind), "path", excerpt
        if added:
            for line, sev, kind, excerpt in guard.scan_text("\n".join(added), private):
                if sev == "BLOCK":
                    yield (sha, name, line, kind), "content", excerpt


def scan(repo=".", max_commits=None):
    cmd = ["git", "-c", "core.quotePath=true", "log", "--all", "-p", "--no-color", "--no-ext-diff",
           "--no-textconv", "-U0", "--diff-merges=remerge", "--format=%x00%H%x00%B%x00"]
    if max_commits:
        cmd.append(f"-{int(max_commits)}")
    try:
        proc = subprocess.run(cmd, cwd=repo, capture_output=True, check=True)
    except subprocess.CalledProcessError:
        # Never expose Git stderr (it may contain sensitive filenames).
        raise ValueError("History scan needs a readable Git repository and Git 2.36+ with remerge support.") from None
    private = guard.private_patterns()
    commits, findings = 0, []
    for sha, message, patch in _records(proc.stdout):
        commits += 1
        findings.extend(_commit_findings(sha, message, patch, private))
    legacy, scoped = _allowed(repo)
    counts = Counter(key for key, _, _ in findings)
    result = []
    for key, source, excerpt in findings:
        sha, name, _, kind = key
        if source == "content" and (sha[:12], name) in legacy:
            continue
        if key in scoped and counts[key] == 1:
            continue
        result.append({"commit": sha[:12], "file": _masked_path(name, private), "kind": kind, "excerpt": excerpt})
    return {"commits": commits, "findings": result}
