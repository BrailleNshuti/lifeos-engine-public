"""The Telegram event log as raw lines, wherever it lives.

The hourly job writes `logs/hourly.jsonl` on the `telegram-logs` branch. Writers keep local-first semantics; display readers can
prefer a fetched continuation of the local history without merging it or mutating either source. Read-only."""
import datetime as dt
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


def confirmed_coverage_events(home):
    """Strict read-only evidence for disabling a mock action, not the permissive display reader.

    None means completeness cannot be confirmed. In a Git home require a readable pinned log ref;
    if a local stream also exists it must be readable and an exact prefix/continuation.
    """
    path = Path(home) / "logs" / "hourly.jsonl"
    try:
        try:
            local = path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            local = None
        raw = local
        if (Path(home) / ".git").exists():
            revision = fetched_revision(home)
            if not revision:
                return None
            r = subprocess.run(["git", "-C", str(home), "show", f"{revision}:logs/hourly.jsonl"],
                               capture_output=True, text=True, timeout=5, encoding="utf-8")
            if r.returncode != 0:
                return None
            fetched = r.stdout.splitlines()
            if local is not None and fetched[:len(local)] != local and local[:len(fetched)] != fetched:
                return None
            raw = local if local is not None and len(local) > len(fetched) else fetched
        if raw is None:
            return None
        hit = restart.read(home)
        events = []
        for line in raw:
            if not line.strip():
                continue
            event = json.loads(line)
            if not isinstance(event, dict):
                return None
            if event.get("t") == "covered_unit":
                dt.date.fromisoformat(str(event.get("at", ""))[:10])
                if not str(event.get("course") or "") or not str(event.get("unit") or ""):
                    return None
            if _live(line) and _counts(hit, line):
                events.append(event)
        return events
    except (OSError, ValueError, UnicodeDecodeError, subprocess.SubprocessError):
        return None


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


JOB_LEDGER = "logs/job-applications.jsonl"


def job_ledger(home, display=False):
    """Return the canonical job ledger without fetching or merging Git data."""
    path = Path(home) / JOB_LEDGER
    try:
        local = path.read_text(encoding="utf-8").splitlines() if path.is_file() else None
    except (OSError, UnicodeDecodeError):
        return {"status": "unavailable", "source": "local", "lines": [], "revision": ""}
    result = {"status": "ready" if local is not None else "missing", "source": "local",
              "lines": local or [], "revision": ""}
    if not display:
        return result
    revision = fetched_revision(home)
    if not revision:
        if (Path(home) / ".git").exists() and local is None:
            result["status"] = "unavailable"
        return result
    try:
        cmd = ["git", "-C", str(home), "show", f"{revision}:{JOB_LEDGER}"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=5, encoding="utf-8")
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError):
        return {"status": "unavailable", "source": "fetched", "lines": [], "revision": revision}
    if r.returncode != 0:
        if local is None and ("does not exist in" in r.stderr or "exists on disk, but not in" in r.stderr):
            return {"status": "missing", "source": "fetched", "lines": [], "revision": revision}
        return {"status": "unavailable", "source": "fetched", "lines": [], "revision": revision}
    fetched = r.stdout.splitlines()
    if local is not None and fetched[:len(local)] != local and local[:len(fetched)] != fetched:
        return {"status": "divergent", "source": "none", "lines": [], "revision": revision}
    if local is not None and len(local) > len(fetched):
        return result  # exact local continuation, not a joined stream
    return {"status": "ready", "source": "fetched", "lines": fetched, "revision": revision}


def require_job_branch(home):
    """Writers in a Git home must use the private telegram-logs checkout, not main or detached HEAD."""
    if not (Path(home) / ".git").exists():
        return  # standalone home / synthetic tests
    result = subprocess.run(["git", "-C", str(home), "branch", "--show-current"], capture_output=True,
                            text=True, timeout=5, encoding="utf-8")
    if result.returncode or result.stdout.strip() != "telegram-logs":
        raise ValueError("Job ledger writes require the private telegram-logs checkout")
