"""`lifeos backup --out DIR`: copy logs/ to a dated folder with a MANIFEST of SHA-256 hashes; `--check DIR` verifies it.

Logs are the part of your home that cannot be rebuilt (runs, ratings, predictions, proofs). The copy stays on disk where
you point it: nothing is uploaded. Cooperating store writers are excluded during copying; lock files are not backup
data. Links and pending journals are refused. The copied ledger must match its manifest head, which you can pass to
`lifeos verify --anchor`. A backup is never overwritten and never written inside the home.
"""
import datetime as dt
import hashlib
import json
import os
import stat
import shutil
from pathlib import Path, PurePosixPath

from . import store, verify

MANIFEST = "MANIFEST.json"
STAMP = ".last-backup"


class BackupError(Exception):
    pass


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _safe_stat(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        # Windows directory junctions are reparse points, not necessarily is_symlink().
        raise BackupError(f"Refused linked backup path: {path.name}")
    if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
        raise BackupError(f"Refused non-regular backup path: {path.name}")
    return info


def _files(root):
    base = Path(root) / "logs"
    try:
        info = _safe_stat(base)  # includes dangling links, before exists() can hide them
    except FileNotFoundError:
        return []
    if not stat.S_ISDIR(info.st_mode):
        raise BackupError("logs must be a directory")
    files = []
    def fail(error):
        raise error
    for current, dirs, names in os.walk(base, followlinks=False, onerror=fail):
        for name in dirs + names:
            path = Path(current) / name
            if stat.S_ISREG(_safe_stat(path).st_mode):
                files.append(path)
    return sorted(files)


def _lock_file(home, path):
    return path.parent == home / "logs" and (path.name == ".store.lock" or
        (path.name.startswith(".run.") and path.name.endswith(".lock")))


def make(home, out, today=None):
    home, out = Path(home).resolve(), Path(out).resolve()
    if out == home or home in out.parents:
        raise BackupError("Write the backup outside your home (not inside it).")
    today = today or dt.date.today()
    folder = out / f"lifeos-backup-{today:%Y%m%d}"
    if folder.exists():
        raise BackupError(f"{folder} exists: a backup is never overwritten. Pick another --out.")
    # Preflight before acquiring the store lock: never follow a linked logs directory or lock file.
    if not _files(home):
        raise BackupError("No logs to back up.")
    with store.store_lock(home):
        files = [p for p in _files(home) if not _lock_file(home, p)]
        if not files:
            raise BackupError("No logs to back up.")
        if (home / "logs" / ".store.journal.json").exists():
            raise BackupError("A store journal is pending; recover it before making a backup.")
        # Cooperating store writers cannot interleave their multi-file writes with this copy.
        # Derive the manifest head from the copied bytes, not a second read of live logs.
        folder.mkdir(parents=True, exist_ok=False)
        hashes = {}
        for src in files:
            rel = src.relative_to(home).as_posix()
            dest = folder / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            hashes[rel] = _sha(dest)
        chain = verify.verify_chain(folder)
        if not chain["ok"]:
            raise BackupError("Copied run ledger is damaged; no completed manifest was written.")
        manifest = {"date": today.isoformat(), "head": chain["head"], "files": hashes}
        (folder / MANIFEST).write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8")
    try:  # remember the day, so `today` can say when a backup is overdue; never fails the backup
        (home / STAMP).write_text(today.isoformat() + chr(10), encoding="utf-8")
    except OSError:
        pass
    return folder


def age_days(home, today=None):
    """Days since the last `backup --out` made from this home, or None when none was ever made. Never raises."""
    try:
        last = dt.date.fromisoformat((Path(home) / STAMP).read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    return ((today or dt.date.today()) - last).days


def check(folder):
    folder = Path(folder).resolve()
    path = folder / MANIFEST
    try:
        _safe_stat(path)
    except FileNotFoundError:
        return {"ok": False, "files": 0, "errors": [f"no {MANIFEST} in {folder}"]}
    except (BackupError, OSError) as err:
        return {"ok": False, "files": 0, "errors": [str(err)]}
    try:
        man = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        return {"ok": False, "files": 0, "errors": [f"manifest cannot be read: {err}"]}
    files = man.get("files") if isinstance(man, dict) else None
    if not isinstance(files, dict):
        return {"ok": False, "files": 0, "errors": ["manifest must contain a files object"]}
    errors = []
    try:
        present = _files(folder)
    except (BackupError, OSError) as err:
        return {"ok": False, "files": len(files), "errors": [str(err)]}
    known = set()
    for rel, digest in files.items():
        parts = PurePosixPath(rel.replace("\\", "/")) if isinstance(rel, str) else PurePosixPath()
        f = (folder / Path(*parts.parts)).resolve()
        if (not parts.parts or parts.is_absolute() or parts.parts[0] != "logs" or ".." in parts.parts
                or folder not in f.parents):
            errors.append(f"{rel}: unsafe path in manifest")
            continue
        known.add(parts.as_posix())
        if not f.is_file():
            errors.append(f"{rel}: missing")
        else:
            try:
                if _sha(f) != digest:
                    errors.append(f"{rel}: changed since the backup")
            except OSError as err:
                errors.append(f"{rel}: cannot be read: {err}")
    errors += [f"{p.relative_to(folder).as_posix()}: not in the manifest" for p in present
               if p.relative_to(folder).as_posix() not in known]
    if not errors:
        chain = verify.verify_chain(folder)
        if not chain["ok"] or man.get("head") != chain["head"]:
            errors.append("Run ledger does not match the manifest head or its chain is damaged")
    return {"ok": not errors, "files": len(files), "head": man.get("head"), "errors": errors}


def restore(home, folder, now=None):
    """Put a checked backup's logs/ back into the home. The backup must pass `check` first; the logs/ it replaces are moved to
    `logs.before-restore-<time>` inside the home, never deleted, so a restore can itself be undone. Returns the moved folder
    (or None when the home had no logs/)."""
    home, folder = Path(home).resolve(), Path(folder).resolve()
    if folder == home or home in folder.parents:
        raise BackupError("The backup folder must be outside your home.")
    res = check(folder)
    if not res["ok"]:
        raise BackupError("The backup does not match its manifest, so nothing was restored: " + "; ".join(res["errors"][:3]))
    stamp = (now or dt.datetime.now()).strftime("%Y%m%d-%H%M%S")
    aside = None
    live = home / "logs"
    if live.exists():
        aside = home / f"logs.before-restore-{stamp}"
        if aside.exists():
            raise BackupError(f"{aside.name} already exists; try again in a second.")
        live.rename(aside)
    try:
        shutil.copytree(folder / "logs", live)
        copied = {p.relative_to(home).as_posix(): _sha(p) for p in _files(home)}
        wanted = json.loads((folder / MANIFEST).read_text(encoding="utf-8"))["files"]
        if copied != wanted:
            raise BackupError("The restored files do not match the manifest.")
    except Exception:
        shutil.rmtree(live, ignore_errors=True)
        if aside is not None:
            aside.rename(live)
        raise
    return aside
