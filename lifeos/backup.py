"""Local backups and recoverable log publication. Trusted local storage only.

Runtime locks are neither backed up nor restored. The live logs directory and
its lock identities never move. Restore requires quiescent cooperating clients.
"""
import datetime as dt
import hashlib
import json
import os
import re
import stat
import shutil
import tempfile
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
        raise BackupError(f"Refused linked backup path: {path.name}")
    if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
        raise BackupError(f"Refused non-regular backup path: {path.name}")
    return info


def _files(root):
    base = Path(root) / "logs"
    try:
        info = _safe_stat(base)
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
            mode = _safe_stat(path).st_mode
            if stat.S_ISDIR(mode) and path.parent == base and _runtime("logs/" + path.name):
                raise BackupError("Refused noncanonical runtime lock or journal path.")
            if stat.S_ISREG(mode):
                files.append(path)
    return sorted(files)


def _runtime(rel):
    parts = tuple(p.casefold() for p in PurePosixPath(rel).parts)
    return len(parts) == 2 and parts[0] == "logs" and (
        parts[1] in (".store.lock", store.RESTORE_MARKER, ".store.journal.json") or
        (parts[1].startswith((".run.", ".activity.")) and parts[1].endswith(".lock"))
    )


def _canonical_runtime(rel):
    name = PurePosixPath(rel).parts[1]
    return (name in (".store.lock", store.RESTORE_MARKER, ".store.journal.json") or
            (name.startswith((".run.", ".activity.")) and name.endswith(".lock")))


def _inventory(root, runtime=False):
    result = {}
    for p in _files(root):
        rel = p.relative_to(root).as_posix()
        first = "/".join(PurePosixPath(rel).parts[:2])
        if _runtime(first):
            if rel != first or not _canonical_runtime(rel):
                raise BackupError("Refused noncanonical runtime lock or journal path.")
            if not runtime:
                continue
        result[rel] = _sha(p)
    return result


def _canonical(rel):
    if not isinstance(rel, str):
        return False
    parts = PurePosixPath(rel)
    if len(parts.parts) < 2 or parts.parts[0] != "logs" or parts.as_posix() != rel or _runtime("/".join(parts.parts[:2])):
        return False
    return all(p not in (".", "..") and not p.endswith((".", " ")) and
               not re.search(r'[\\:<>"|?*\x00-\x1f]', p) and
               not re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", p, re.I)
               for p in parts.parts)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate manifest key")
        result[key] = value
    return result


def _read_manifest(folder):
    path = folder / MANIFEST
    _safe_stat(path)
    man = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_pairs)
    if not isinstance(man, dict) or not isinstance(man.get("files"), dict) or not man["files"]:
        raise BackupError("manifest must contain a nonempty files object")
    seen = set()
    for rel, digest in man["files"].items():
        if not _canonical(rel) or rel.casefold() in seen:
            raise BackupError(f"{rel}: unsafe path or duplicate path in manifest")
        if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise BackupError("manifest has invalid digest")
        seen.add(rel.casefold())
    if not isinstance(man.get("head"), str) or not re.fullmatch(r"[a-f0-9]{64}", man["head"]):
        raise BackupError("manifest has invalid ledger head")
    return man


def _verify_generation(folder, man, anchor=None):
    wanted, actual = man["files"], _inventory(folder, runtime=True)
    errors = [f"{rel}: missing" for rel in wanted.keys() - actual.keys()]
    errors += [f"{rel}: not in the manifest" for rel in actual.keys() - wanted.keys()]
    errors += [f"{rel}: changed since the backup" for rel in wanted.keys() & actual.keys() if wanted[rel] != actual[rel]]
    if not errors:
        chain = verify.verify_snapshot_chain(folder, anchor=anchor)
        if not chain["ok"] or man["head"] != chain["head"]:
            errors.append("Run ledger does not match the manifest head or its chain is damaged")
    if errors:
        raise BackupError("; ".join(errors))
    return chain


def _sync(path):
    # Staging is private; normalize copied read-only files before flushing.
    os.chmod(path, 0o600)
    with path.open("rb+") as f:
        os.fsync(f.fileno())
    store.fsync_parent_dir(path)


def _copy_verified(srcroot, destroot, hashes):
    for rel, digest in hashes.items():
        src = srcroot / Path(rel)
        dest = destroot / Path(rel)
        _safe_stat(src)
        dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        # Compare with the initial checked snapshot, not mutable source bytes.
        if _sha(dest) != digest:
            raise BackupError(f"{rel}: copied bytes differ from checked snapshot")
        _sync(dest)
    _sync_tree(destroot)


def _sync_tree(root):
    # Flush every directory entry on POSIX; Windows cannot fsync directories.
    for current, dirs, names in os.walk(root, topdown=False):
        for name in dirs:
            store.fsync_parent_dir(Path(current) / name / ".sync")
        store.fsync_parent_dir(Path(current) / ".sync")
    store.fsync_parent_dir(root)


def _write_manifest(folder, manifest):
    store.atomic_write_bytes(folder / MANIFEST, json.dumps(manifest, indent=1, sort_keys=True).encode("utf-8"))


def _journal_pending(home):
    if os.path.lexists(home / "logs" / ".store.journal.json"):
        raise BackupError("A store journal is pending; recover it before backup or restore.")


def make(home, out, today=None):
    home, out = Path(home).resolve(), Path(out).resolve()
    if out == home or home in out.parents:
        raise BackupError("Write the backup outside your home (not inside it).")
    today = today or dt.date.today()
    folder = out / f"lifeos-backup-{today:%Y%m%d}"
    if os.path.lexists(folder):
        raise BackupError(f"{folder} exists: a backup is never overwritten. Pick another --out.")
    # No directory/lock traversal before validation.
    if not _files(home):
        raise BackupError("No logs to back up.")
    with store.store_lock(home):
        _journal_pending(home)
        hashes = _inventory(home)
        if not hashes:
            raise BackupError("No logs to back up.")
        if any(not _canonical(rel) for rel in hashes) or len({p.casefold() for p in hashes}) != len(hashes):
            raise BackupError("Noncanonical source path")
        out.mkdir(mode=0o700, parents=True, exist_ok=True)
        stage = Path(tempfile.mkdtemp(prefix=".backup-incomplete-", dir=out))
        try:
            _copy_verified(home, stage, hashes)
            chain = verify.verify_snapshot_chain(stage)
            if not chain["ok"]:
                raise BackupError("Copied run ledger is damaged; no completed manifest was written.")
            manifest = {"date": today.isoformat(), "head": chain["head"], "files": hashes}
            _write_manifest(stage, manifest)
            _verify_generation(stage, manifest)
            # Unique stage, permanent publication lock outside the output folder.
            # Cooperating writers to the same target cannot replace one another.
            lockname = ".lifeos-backup-" + hashlib.sha256(str(folder).casefold().encode()).hexdigest()[:16] + ".lock"
            publish_lock = out.parent / lockname
            if os.path.lexists(publish_lock):
                _safe_stat(publish_lock)
            with store.publication_lock(publish_lock):
                if os.path.lexists(folder):
                    raise BackupError(f"{folder} exists: a backup is never overwritten.")
                stage.rename(folder)
                store.fsync_parent_dir(folder)
        finally:
            if stage.exists():
                shutil.rmtree(stage, ignore_errors=True)
    try:
        (home / STAMP).write_text(today.isoformat() + "\n", encoding="utf-8")
    except OSError:
        pass
    return folder


def age_days(home, today=None):
    try:
        last = dt.date.fromisoformat((Path(home) / STAMP).read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    return ((today or dt.date.today()) - last).days


def check(folder, anchor=None):
    """Read-only backup verification, with an optional external ledger anchor."""
    folder = Path(folder).absolute()
    man = {}
    try:
        _safe_stat(folder)
        man = _read_manifest(folder)
        chain = _verify_generation(folder, man, anchor=anchor)
    except (BackupError, OSError, ValueError) as err:
        return {"ok": False, "files": len(man.get("files", {})), "errors": [f"manifest: {err}"]}
    result = {"ok": True, "files": len(man["files"]), "head": man["head"], "errors": []}
    if anchor is not None:
        result["anchor_found"] = chain["anchor_found"]
        if not chain["anchor_found"]:
            result["ok"] = False
            result["errors"] = ["Ledger anchor not found"]
    return result


def _private_write(path, data, temp_dir):
    # Keep a narrow publication failpoint for transaction acceptance tests.
    store.private_atomic_write(path, data, temp_dir)


def _make_replaceable(path):
    """Only Windows regular data files may need their read-only bit cleared."""
    if os.name != "nt" or not os.path.lexists(path):
        return
    info = _safe_stat(path)
    if stat.S_ISREG(info.st_mode) and not info.st_mode & stat.S_IWRITE:
        os.chmod(path, stat.S_IREAD | stat.S_IWRITE)


def _validate_old_files(files):
    if not isinstance(files, dict):
        raise BackupError("Invalid old generation inventory; preserve recovery marker.")
    seen = set()
    for rel, digest in files.items():
        if not _canonical(rel) or rel.casefold() in seen:
            raise BackupError("Invalid or ambiguous retained path; preserve recovery marker.")
        if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise BackupError("Invalid retained digest; preserve recovery marker.")
        seen.add(rel.casefold())


def _retained_inventory(root):
    if not stat.S_ISDIR(_safe_stat(root).st_mode):
        raise BackupError("Retained generation is not a directory.")
    files = {}
    def fail(error):
        raise error
    for current, dirs, names in os.walk(root, followlinks=False, onerror=fail):
        for name in dirs + names:
            path = Path(current) / name
            if stat.S_ISREG(_safe_stat(path).st_mode):
                files["logs/" + path.relative_to(root).as_posix()] = _sha(path)
    return files


def _validate_retained(home, payload):
    if not isinstance(payload, dict) or set(payload) != {"stage", "aside", "manifest", "old_files"}:
        raise BackupError("Invalid recovery marker object or fields; preserve all recovery artifacts.")
    name, aside, old = payload["stage"], payload["aside"], payload["old_files"]
    if not isinstance(name, str) or not re.fullmatch(r"\.restore-generation-[a-zA-Z0-9_-]+", name):
        raise BackupError("Invalid recovery source; preserve marker and seek help.")
    if not isinstance(payload["manifest"], dict):
        raise BackupError("Invalid staged manifest in marker.")
    _validate_old_files(old)
    if aside is None:
        if old:
            raise BackupError("Old files recorded without a retained generation.")
        return None
    if not isinstance(aside, str) or not re.fullmatch(r"logs\.before-restore-\d{8}-\d{6}", aside):
        raise BackupError("Invalid previous generation name; preserve marker.")
    root = home / aside
    stamp = aside.removeprefix("logs.before-restore-")
    old_manifest = home / f".restore-retained-manifest-{stamp}.json"
    _safe_stat(old_manifest)
    data = json.loads(old_manifest.read_text(encoding="utf-8"), object_pairs_hook=_pairs)
    if data != {"aside": aside, "files": old}:
        raise BackupError("Retained generation manifest differs from recovery marker.")
    if _retained_inventory(root) != old:
        raise BackupError("Retained generation bytes differ from recovery marker.")
    return root


def _publish(home, stage, man):
    # Caller holds publication lock and has already persisted recovery marker.
    wanted = man["files"]
    _verify_generation(stage, man)
    # Remove former data files first (the retained copy is verified). This
    # accommodates directory-to-file and file-to-directory transitions.
    for rel in sorted(_inventory(home).keys() - wanted.keys()):
        path = home / Path(rel)
        _make_replaceable(path)
        path.unlink()
        store.fsync_parent_dir(path)
    # Empty directories are not backed-up data. Remove stale empty paths to
    # avoid Windows case aliases and file/directory conflicts on publication.
    for current, dirs, names in os.walk(home / "logs", topdown=False):
        path = Path(current)
        if path != home / "logs" and not any(path.iterdir()):
            path.rmdir()
            store.fsync_parent_dir(path)
    for rel in sorted(wanted):
        data = (stage / Path(rel)).read_bytes()
        if hashlib.sha256(data).hexdigest() != wanted[rel]:
            raise BackupError("Verified restore source changed")
        target = home / Path(rel)
        if target.is_dir():
            for current, dirs, names in os.walk(target, topdown=False):
                # Any residue which isn't an empty directory blocks safely.
                Path(current).rmdir()
        _make_replaceable(target)
        _private_write(target, data, stage)
    _sync_tree(home / "logs")
    if _inventory(home) != wanted:
        raise BackupError("Live generation does not match checked restore source.")
    chain = verify.verify_locked_chain(home)
    if not chain["ok"] or chain["head"] != man["head"]:
        raise BackupError("Live run ledger does not match checked restore source.")
    marker = home / "logs" / store.RESTORE_MARKER
    marker.unlink()
    store.fsync_parent_dir(marker)
    # Once marker removal succeeds, the active generation is verified. Stage
    # cleanup is best effort; never remove a preserved generation.
    shutil.rmtree(stage, ignore_errors=True)


def restore(home, folder, now=None):
    home, folder = Path(home).resolve(), Path(folder).absolute()
    if folder.resolve() == home or home in folder.resolve().parents:
        raise BackupError("The backup folder must be outside your home.")
    # Validate selected manifest exactly once. Stage will be checked against it.
    try:
        _safe_stat(folder)
        man = _read_manifest(folder)
        _verify_generation(folder, man)
    except (BackupError, OSError, ValueError) as err:
        raise BackupError("The backup does not match its manifest, so nothing was restored: " + str(err)) from err
    existed = os.path.lexists(home / "logs")
    _files(home)
    with store.store_lock(home):
        store.require_quiescent(home)
        _journal_pending(home)
        stage = Path(tempfile.mkdtemp(prefix=".restore-generation-", dir=home))
        aside = None
        old_stage = None
        marker = home / "logs" / store.RESTORE_MARKER
        try:
            _copy_verified(folder, stage, man["files"])
            _write_manifest(stage, man)
            _verify_generation(stage, man)
            old = _inventory(home)
            _validate_old_files(old)
            if existed or old:
                stamp = (now or dt.datetime.now()).strftime("%Y%m%d-%H%M%S")
                aside = home / f"logs.before-restore-{stamp}"
                if os.path.lexists(aside):
                    raise BackupError("Retained generation already exists; retry after a second.")
                old_stage = Path(tempfile.mkdtemp(prefix=".restore-old-incomplete-", dir=home))
                # Preserve exact old bytes, including logs which might be damaged;
                # no ledger validity claim for an already damaged generation.
                for rel, digest in old.items():
                    dest = old_stage / Path(*PurePosixPath(rel).parts[1:])
                    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                    shutil.copy2(home / Path(rel), dest)
                    if _sha(dest) != digest:
                        raise BackupError("Old generation copy mismatch")
                    _sync(dest)
                if _inventory(home) != old:
                    raise BackupError("Old generation changed during preservation.")
                copied = {("logs/" + p.relative_to(old_stage).as_posix()): _sha(p)
                          for p in old_stage.rglob("*") if p.is_file()}
                if copied != old:
                    raise BackupError("Preserved generation inventory mismatch.")
                _sync_tree(old_stage)
                old_stage.rename(aside)
                store.fsync_parent_dir(aside)
                # Retain hashes after marker removal; names and digests only.
                # This is not a chain-validity claim for previously damaged logs.
                old_manifest = home / f".restore-retained-manifest-{stamp}.json"
                if os.path.lexists(old_manifest):
                    raise BackupError("Retained manifest name already exists.")
                store.atomic_write_bytes(old_manifest, json.dumps({"aside": aside.name, "files": old},
                                                                   sort_keys=True).encode("utf-8"))
            # The complete checked new generation and exact preserved old
            # generation survive any process interruption from this point.
            payload = {"stage": stage.name, "aside": aside.name if aside else None, "manifest": man,
                       "old_files": old}
            _validate_retained(home, payload)
            _private_write(marker, json.dumps(payload, sort_keys=True).encode("utf-8"), stage)
            _publish(home, stage, man)
        finally:
            # Never remove the recovery source while a partial publication exists.
            if not os.path.lexists(marker) and stage.exists():
                shutil.rmtree(stage, ignore_errors=True)
            if old_stage is not None and old_stage.exists():
                shutil.rmtree(old_stage, ignore_errors=True)
    return aside


def recover(home):
    home = Path(home).resolve()
    with store.store_lock(home, allow_restore=True):
        store.require_quiescent(home)
        _journal_pending(home)
        marker = home / "logs" / store.RESTORE_MARKER
        if not os.path.lexists(marker):
            raise BackupError("No interrupted restore is pending.")
        _safe_stat(marker)
        payload = json.loads(marker.read_text(encoding="utf-8"), object_pairs_hook=_pairs)
        aside = _validate_retained(home, payload)
        stage = home / payload["stage"]
        _safe_stat(stage)
        man = _read_manifest(stage)
        if man != payload["manifest"]:
            raise BackupError("Staged manifest no longer matches recovery marker.")
        _publish(home, stage, man)
        return aside
