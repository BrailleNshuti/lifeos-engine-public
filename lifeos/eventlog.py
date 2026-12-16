"""The Telegram event log as raw lines, wherever it lives.

The hourly job writes `logs/hourly.jsonl` on the `telegram-logs` branch. Writers keep local-first semantics; display readers can
prefer a fetched continuation of the local history without merging it or mutating either source. Read-only."""
import json
import subprocess
import time
from pathlib import Path

from . import restart

_CACHE = {}
TTL = 60


def _live(raw):
    """False for the `answered` row a /skip leaves behind: a skip is neither right nor wrong."""
    if "skipped" not in raw:
        return True
    try:
        e = json.loads(raw)
    except ValueError:
        return True
    return not (e.get("t") == "answered" and e.get("skipped"))


def _counts(hit, raw):
    """False for an event older than a restart of its scope (life/study-plan.md); it stays in the file."""
    if not hit:
        return True
    try:
        e = json.loads(raw)
    except ValueError:
        return True
    return restart.keep_event(hit, e)


def lines(home):
    hit = restart.read(home)
    return [raw for raw in _lines(home) if _live(raw) and _counts(hit, raw)]


def display_lines(home):
    """Use newer fetched evidence only if it is an exact continuation; never combine divergent logs."""
    local = Path(home) / "logs" / "hourly.jsonl"
    older = local.read_text(encoding="utf-8").splitlines() if local.is_file() else []
    fetched = _fetched_lines(home)
    raw = fetched if len(fetched) > len(older) and fetched[:len(older)] == older else older
    hit = restart.read(home)
    return [line for line in raw if _live(line) and _counts(hit, line)]


def _lines(home):
    local = Path(home) / "logs" / "hourly.jsonl"
    if local.is_file():
        return local.read_text(encoding="utf-8").splitlines()
    return _fetched_lines(home)


def fetched_revision(home):
    """The fetched log commit, not a network request. Ignore enclosing repositories."""
    home = Path(home)
    if not (home / ".git").exists():
        return ""
    try:
        r = subprocess.run(["git", "-C", str(home), "rev-parse", "--verify", "refs/remotes/origin/telegram-logs"],
                           capture_output=True, text=True, timeout=3, encoding="utf-8", errors="replace")
        oid = r.stdout.strip()
        if r.returncode == 0 and len(oid) in (40, 64) and all(c in "0123456789abcdef" for c in oid):
            return oid
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def _fetched_lines(home):
    key, current = str(home), fetched_revision(home)
    hit = _CACHE.get(key)
    if hit and current == hit[0] and time.monotonic() - hit[1] < TTL:
        return hit[2]
    out = []
    if current:
        try:
            r = subprocess.run(["git", "-C", str(home), "show", f"{current}:logs/hourly.jsonl"],
                               capture_output=True, text=True, timeout=5, encoding="utf-8")
            if r.returncode == 0:
                out = r.stdout.splitlines()
        except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
            pass
    _CACHE[key] = (current, time.monotonic(), out)
    return out
