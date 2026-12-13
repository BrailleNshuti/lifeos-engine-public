"""The Telegram event log as raw lines, wherever it lives.

The hourly job writes `logs/hourly.jsonl` on the `telegram-logs` branch, so a checkout of `main` has no such file. Readers use this
module: the local file when it exists, otherwise the file on `origin/telegram-logs` (read with git, cached for a minute). Read-only."""
import json
import subprocess
import time
from pathlib import Path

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


def lines(home):
    return [raw for raw in _lines(home) if _live(raw)]


def _lines(home):
    local = Path(home) / "logs" / "hourly.jsonl"
    if local.is_file():
        return local.read_text(encoding="utf-8").splitlines()
    key = str(home)
    hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < TTL:
        return hit[1]
    out = []
    try:
        r = subprocess.run(["git", "-C", str(home), "show", "origin/telegram-logs:logs/hourly.jsonl"],
                           capture_output=True, text=True, timeout=5, encoding="utf-8")
        if r.returncode == 0:
            out = r.stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        pass
    _CACHE[key] = (time.time(), out)
    return out
