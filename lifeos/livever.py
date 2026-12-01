"""A short version stamp for the live cockpit: changes when a file in the data home or an engine file changes.

It hashes only names, sizes and modification times (never file content), so `/api/version` leaks nothing the page does not
already show. The page polls it and reloads when it changes (see liveui.py)."""
import hashlib
import os
from pathlib import Path

SKIP = {".git", "node_modules", "__pycache__", ".venv", ".pytest_cache"}
LIMIT = 50000


def _stamp(root, hasher, count):
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for name in sorted(files):
            if count[0] >= LIMIT:
                return
            path = Path(base) / name
            try:
                st = path.stat()
            except OSError:
                continue
            hasher.update(f"{path.relative_to(root)}|{st.st_size}|{st.st_mtime_ns}\n".encode("utf-8", "replace"))
            count[0] += 1


def data_version(home):
    """12-character stamp of the data home plus the engine package next to this file."""
    hasher, count = hashlib.sha1(), [0]
    _stamp(Path(home), hasher, count)
    _stamp(Path(__file__).resolve().parent, hasher, count)
    return hasher.hexdigest()[:12]
