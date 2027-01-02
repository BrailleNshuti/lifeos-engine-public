"""A short version stamp for the live cockpit: changes when a file in the data home or an engine file changes.

It hashes names, sizes, modification times, and the already-fetched Telegram log revision (never file content). The API
returns only the combined stamps. The page applies data updates when safe and offers an explicit reload for a new engine."""
import hashlib
import os
from pathlib import Path

from . import clock
from .eventlog import fetched_revision

SKIP = {".git", "node_modules", "__pycache__", ".venv", ".pytest_cache"}
IGNORED_SUFFIXES = (".lock", ".tmp", ".log", ".pyc")   # the cockpit touches its own lock file every few seconds
LIMIT = 50000


def _stamp(root, hasher, count):
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for name in sorted(files):
            if name.startswith(".") or name.endswith(IGNORED_SUFFIXES):
                continue
            if count[0] >= LIMIT:
                return
            path = Path(base) / name
            try:
                st = path.stat()
            except OSError:
                continue
            hasher.update(f"{path.relative_to(root)}|{st.st_size}|{st.st_mtime_ns}\n".encode("utf-8", "replace"))
            count[0] += 1


_BOOT = {}


def versions(home):
    """Three 12-character stamps: `data` (the data home), `code` (the engine package) and `v` (both, kept for older pages)."""
    data, code, both = hashlib.sha1(), hashlib.sha1(), hashlib.sha1()
    data.update(clock.now().isoformat(timespec="hours").encode("ascii"))
    _stamp(Path(home), data, [0])
    if rev := fetched_revision(home):
        data.update(f"telegram-log|{rev}\n".encode("ascii"))
    _stamp(Path(__file__).resolve().parent, code, [0])
    both.update(data.digest() + code.digest())
    now = code.hexdigest()[:12]
    boot = _BOOT.setdefault("code", now)  # the stamp of the code this process started with
    return {"data": data.hexdigest()[:12], "code": now, "v": both.hexdigest()[:12], "stale": now != boot}


def data_version(home):
    return versions(home)["v"]
