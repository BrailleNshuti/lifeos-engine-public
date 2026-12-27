"""Locked, crash-recoverable multi-file commits shared by LifeOS commands.

All task results, ledger rows, proof rows and execution run records pass through
this module so exclusive OS advisory file locking, write-ahead crash recovery,
fsynced atomic replacement, run_id idempotency, schema versioning, CSV quoting,
line boundaries and the model-call contract cannot drift between features.
"""
import base64
from contextlib import contextmanager
import csv
import datetime as dt
import io
import hashlib
import json
import os
import stat
import tempfile
import re
import threading
import time
import uuid
from pathlib import Path

from . import diag

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None

try:
    import msvcrt
except ImportError:  # pragma: no cover - POSIX
    msvcrt = None

ASK_NOTE_PREFIX = "asked via lifeos ask"
FLAGS_LABEL = "flags"
LOCK_STALE_SECONDS = 30.0
ALLOWED_JOURNAL_LOGS = {"logs/ledger.csv", "logs/proofs.csv", "logs/health.csv", "logs/hours.csv", "logs/runs.jsonl"}
TASK_REL_RE = re.compile(r"^(?:tasks/)?T-[A-Za-z0-9-]+\.md$")
STUDY_ARTIFACT_RE = re.compile(
    r"^(?:reviews/exam-[a-z0-9-]+\.md|learning/exam-keys/exam-[a-z0-9-]+-key\.md)$"
)
RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
RUN_SCHEMA_VERSION = 2
TERMINAL_RUN_STATUSES = ("ok", "blocked", "failed", "timeout", "tool_missing", "partial")

_LOCK_TLS = threading.local()
_THREAD_LOCKS_GUARD = threading.Lock()
_THREAD_LOCKS = {}


def utc_now_iso():
    """Return current UTC timestamp in ISO-8601 format (YYYY-MM-DDTHH:MM:SSZ)."""
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_all(fd, data):
    """Write every byte from `data` to `fd` via a memoryview loop, raising OSError on a zero-byte write."""
    view = memoryview(data if isinstance(data, (bytes, bytearray, memoryview)) else bytes(data))
    total = 0
    while total < len(view):
        written = os.write(fd, view[total:])
        if written is None or written <= 0:
            raise OSError("Short write returned 0 bytes")
        total += written


_SUPPORTS_DIR_FSYNC = os.name != "nt"


def _fsync_parent_dir(path):
    """Fsync the parent directory on POSIX so rename/unlink directory entries survive sudden power loss.
    On Windows, os.open on a directory raises PermissionError/OSError; NTFS metadata journaling orders renames."""
    if not _SUPPORTS_DIR_FSYNC:
        return
    import errno
    parent = Path(path).resolve().parent
    dfd = os.open(str(parent), os.O_RDONLY)
    try:
        try:
            os.fsync(dfd)
        except OSError as err:
            if err.errno not in (errno.EINVAL, errno.ENOTSUP):
                raise
    finally:
        os.close(dfd)


REPLACE_DELAYS = (0.02, 0.05, 0.1, 0.2, 0.4, 0.6)  # seconds between tries: seven tries, 1.37 s in all, then the error stands
_pause = time.sleep


def _transient(err):
    """A Windows sharing violation (winerror 5 or 32): something else briefly holds the file open. Nothing else qualifies."""
    return os.name == "nt" and getattr(err, "winerror", None) in (5, 32)


def _read_transient(err):
    """On Windows, opening a file for reading while another process replaces it fails with a plain PermissionError (errno 13,
    often with no winerror at all). For a read that is always worth a short wait."""
    return os.name == "nt" and isinstance(err, PermissionError)


def read_bytes_retry(path):
    """The bytes of a file that another process may be replacing right now. On Windows a reader that meets the swap gets a
    sharing violation; it waits a few short pauses and tries again (same delays as `_replace`). Anything else, and a lasting
    lock, raises the original error. Reading only: nothing is written."""
    path = Path(path)
    for attempt in range(len(REPLACE_DELAYS) + 1):
        try:
            return path.read_bytes()
        except PermissionError as err:
            if not _read_transient(err) or attempt == len(REPLACE_DELAYS):
                raise
            _pause(REPLACE_DELAYS[attempt])


def read_text_retry(path, encoding="utf-8", errors="strict"):
    """`Path.read_text` for a file another process may be replacing: it waits out a Windows sharing violation (see
    `read_bytes_retry`) and, like `read_text`, turns CRLF and CR into LF."""
    text = read_bytes_retry(path).decode(encoding, errors)
    return text.replace(chr(13) + chr(10), chr(10)).replace(chr(13), chr(10))


def _replace(tmp, path):
    """os.replace, tried again a few times only when Windows reports a sharing violation. A scanner or reader that takes a
    fresh file for a few milliseconds must not fail a ledger write; a lasting lock still raises the original error, after
    `diag` has said who holds the file. Measured cause: see STATE.md."""
    attempts, last = 0, None
    while True:
        attempts += 1
        try:
            os.replace(tmp, path)
        except PermissionError as err:
            if not _transient(err) or attempts > len(REPLACE_DELAYS):
                diag.report(err, tmp, path, attempts)
                raise
            last = err
            _pause(REPLACE_DELAYS[attempts - 1])
        else:
            if last is not None:
                diag.recovered(last, tmp, path, attempts)
            return


def _keep_mode(path, tmp):
    """A rewrite keeps the permission bits of the file it replaces (a 0600 ledger must not become 0644). Best effort."""
    try:
        os.chmod(str(tmp), stat.S_IMODE(os.stat(str(path)).st_mode))
    except OSError:
        pass


def atomic_write_bytes(path, data):
    """Write bytes to a sibling temp file via _write_all, fsync file, atomically replace target, and fsync parent dir."""
    path = Path(path)
    # Keep the sibling name short. Windows sandbox/workspace prefixes can already be near MAX_PATH;
    # repeating a descriptive target name here made os.replace lose an otherwise valid temp file.
    tmp = path.with_name(f".{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(str(tmp), flags, 0o666)  # the umask trims this to the usual 0644; the default 0o777 made new files executable
        try:
            _write_all(fd, data)
            os.fsync(fd)
        finally:
            os.close(fd)
        _keep_mode(path, tmp)
        _replace(tmp, path)
        _fsync_parent_dir(path)
    finally:
        try:  # best effort: a scanner holding the temp file must not hide the error that is already on its way
            if tmp.exists():
                tmp.unlink(missing_ok=True)
        except OSError:
            pass


def fsync_parent_dir(path):
    """Flush containing directory metadata where the OS supports it."""
    _fsync_parent_dir(path)


def private_atomic_write(path, data, temp_dir):
    """Publish flushed 0600 bytes from trusted same-filesystem staging.
    On Windows ACLs are inherited; this is not an ACL-hardening operation.
    """
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, filename = tempfile.mkstemp(prefix=".restore-write-", dir=temp_dir)
    tmp = Path(filename)
    try:
        try:
            _write_all(fd, data)
            os.fsync(fd)
        finally:
            os.close(fd)
        _replace(tmp, path)
        _fsync_parent_dir(path)
    finally:
        tmp.unlink(missing_ok=True)


_atomic_write_bytes = atomic_write_bytes


def _get_thread_lock(lock_path):
    with _THREAD_LOCKS_GUARD:
        tlock = _THREAD_LOCKS.get(lock_path)
        if tlock is None:
            tlock = threading.Lock()
            _THREAD_LOCKS[lock_path] = tlock
        return tlock


def _try_os_lock(fd):
    """Attempt a non-blocking exclusive OS advisory lock on `fd` (byte 0 on Windows, flock on POSIX)."""
    if msvcrt is not None:
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            return False
    if fcntl is not None:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False
    return True


def _os_unlock(fd):
    """Release the OS advisory lock on `fd` before closing it."""
    if msvcrt is not None:
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
    elif fcntl is not None:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass


@contextmanager
def _advisory_lock_file(lock_path, timeout=10.0):
    """Acquire an exclusive cross-process (OS advisory lock) and cross-thread lock on `lock_path`,
    holding the file descriptor on a persistent inode for the context lifetime. Pass `timeout=None` to wait indefinitely."""
    lock_path = Path(lock_path).resolve()
    held = getattr(_LOCK_TLS, "held", None)
    if held is None:
        held = {}
        _LOCK_TLS.held = held
    if held.get(lock_path, 0) > 0:
        held[lock_path] += 1
        try:
            yield
        finally:
            held[lock_path] -= 1
        return

    owner_token = f"{os.getpid()}:{uuid.uuid4().hex}"
    deadline = None if timeout is None else (time.monotonic() + timeout)
    tlock = _get_thread_lock(lock_path)

    while True:
        if deadline is None:
            if tlock.acquire(timeout=0.05):
                break
        else:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"Timed out waiting for store lock: {lock_path}")
            if tlock.acquire(timeout=min(remaining, 0.05)):
                break

    fd = None
    try:
        open_flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_BINARY", 0)
        while True:
            try:
                fd = os.open(str(lock_path), open_flags)
            except OSError:
                fd = None
            if fd is not None and _try_os_lock(fd):
                try:
                    os.lseek(fd, 0, os.SEEK_SET)
                    payload = f"{owner_token}\n{os.getpid()}\n{time.time()}\n".encode("ascii")
                    _write_all(fd, payload)
                    os.ftruncate(fd, len(payload))
                except OSError:
                    pass
                break
            if fd is not None:
                os.close(fd)
                fd = None
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out waiting for store lock: {lock_path}")
            time.sleep(0.01)

        held[lock_path] = 1
        try:
            yield
        finally:
            held.pop(lock_path, None)
    finally:
        # Never unlink the lockfile: keeping a single persistent inode prevents two processes on POSIX from
        # locking old and new inodes concurrently during lock handoff.
        if fd is not None:
            _os_unlock(fd)
            os.close(fd)
        tlock.release()


RESTORE_MARKER = ".restore-pending.json"


def _regular_path(path, directory=False):
    st = Path(path).lstat()
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if not expected(st.st_mode) or getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
        raise ValueError(f"Refused linked or non-regular store path: {Path(path).name}")


def assert_no_restore(home):
    if home is not None and os.path.lexists(Path(home) / "logs" / RESTORE_MARKER):
        raise ValueError("Restore recovery required: run lifeos backup --recover before using this home.")


@contextmanager
def store_lock(home, timeout=10.0, *, allow_restore=False):
    """Hold the persistent lock even when the logs directory did not yet exist."""
    if home is None:
        yield
        return
    logs = Path(home) / "logs"
    # mkdir is atomic for competing first-use processes; restore never renames logs.
    try:
        logs.mkdir(mode=0o700, exist_ok=True)
    except FileExistsError:
        pass
    _regular_path(logs, directory=True)
    lock = logs / ".store.lock"
    if os.path.lexists(lock):
        _regular_path(lock)
    with _advisory_lock_file(lock, timeout=timeout):
        if not allow_restore:
            assert_no_restore(home)
        yield



def lock_held(home):
    """True only while this thread owns the effective live store lock."""
    if home is None:
        return False
    path = (Path(home) / "logs" / ".store.lock").resolve()
    return bool(getattr(_LOCK_TLS, "held", {}).get(path))


@contextmanager
def publication_lock(path, timeout=10.0):
    """Stable advisory lock for a separate, cooperating backup destination."""
    path = Path(path)
    if os.path.lexists(path):
        _regular_path(path)
    with _advisory_lock_file(path, timeout=timeout):
        yield


@contextmanager
def activity(home):
    """Register a live command/provider until it completes. Restore scans leases
    under the same store lock; a live server or provider forces explicit refusal.
    Lease paths are unique; no store/run lock is ever removed.
    """
    if home is None:
        yield
        return
    logs = Path(home) / "logs"
    lease = logs / f".activity.{uuid.uuid4().hex}.lock"
    with store_lock(home):
        ctx = _advisory_lock_file(lease, timeout=10)
        ctx.__enter__()
    try:
        yield
    finally:
        ctx.__exit__(None, None, None)
        try:
            with store_lock(home, allow_restore=True):
                lease.unlink(missing_ok=True)
        except (OSError, ValueError):
            pass  # a dead lease is safe residue, not a failed completed command


def require_quiescent(home):
    """Call only inside store_lock. Dead leases may remain, but can't block restore."""
    for lease in (Path(home) / "logs").glob(".activity.*.lock"):
        _regular_path(lease)
        if getattr(_LOCK_TLS, "held", {}).get(lease.resolve()):
            raise ValueError("Restore refused: this operation is still active.")
        try:
            with _advisory_lock_file(lease, timeout=0.05):
                pass
        except TimeoutError as err:
            raise ValueError("Restore refused: a LifeOS command, server or provider is still active; stop it and retry.") from err


@contextmanager
def run_lock(home, run_id, timeout=None):
    """Serialize same-ID executions and register a lease through terminal commit."""
    if not run_id or home is None:
        yield
        return
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", str(run_id))[:64]
    with activity(home):
        path = Path(home) / "logs" / f".run.{safe}.lock"
        if os.path.lexists(path):
            _regular_path(path)
        with _advisory_lock_file(path, timeout=timeout):
            yield


def _journal_path(home):
    if home is None:
        return None
    logs = Path(home) / "logs"
    return logs / ".store.journal.json" if logs.is_dir() else None


def _validate_journal_target(home, rel_or_abs_path):
    """Validate that a journal target resolves strictly inside `home` and matches the write allowlist."""
    if home is None:
        raise ValueError("Cannot validate journal target without a LifeOS home.")
    home_root = Path(home).resolve()
    candidate = Path(rel_or_abs_path)
    target = (home_root / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
    try:
        rel = target.relative_to(home_root).as_posix()
    except ValueError as err:
        raise ValueError(f"Refused journal target outside LifeOS home: {rel_or_abs_path}") from err
    if rel not in ALLOWED_JOURNAL_LOGS and not TASK_REL_RE.fullmatch(rel) and not STUDY_ARTIFACT_RE.fullmatch(rel):
        raise ValueError(f"Refused journal target outside store allowlist: {rel}")
    return target, rel


def _quarantine_journal(jpath):
    """Preserve a corrupted or unsafe journal under logs/.store.journal.corrupt.<pid>.<id>.json for investigation."""
    if jpath is None or not jpath.exists():
        return None
    corrupt_path = jpath.with_name(f".store.journal.corrupt.{os.getpid()}.{uuid.uuid4().hex[:6]}.json")
    try:
        os.replace(jpath, corrupt_path)
        _fsync_parent_dir(jpath)
        return corrupt_path
    except OSError:
        jpath.unlink(missing_ok=True)
        _fsync_parent_dir(jpath)
        return None


def recover_journal(home):
    """Replay any uncommitted multi-file commit left by an interrupted process after validating every target."""
    with store_lock(home):
        return _recover_journal_locked(home)


def _recover_journal_locked(home):
    jpath = _journal_path(home)
    if jpath is None or not jpath.exists():
        return False
    try:
        payload = json.loads(jpath.read_text(encoding="utf-8"))
        entries = payload["operations"]
        if not isinstance(entries, list) or not entries:
            raise ValueError("Malformed journal operations list")
        validated = []
        for entry in entries:
            target, _ = _validate_journal_target(home, entry["path"])
            data = base64.b64decode(entry["b64"], validate=True)
            validated.append((target, data))
    except Exception as err:
        _quarantine_journal(jpath)
        raise ValueError(f"Refused unsafe or corrupted store journal: {err}") from err
    for target, data in validated:
        atomic_write_bytes(target, data)
    jpath.unlink(missing_ok=True)
    _fsync_parent_dir(jpath)
    return True


def commit_transaction(home, operations):
    """Commit one or more (path, bytes) updates as a locked, crash-recoverable multi-file commit."""
    with store_lock(home):
        return _commit_transaction_locked(home, operations)


def _commit_transaction_locked(home, operations):
    jpath = _journal_path(home)
    if jpath is not None and len(operations) > 1:
        journal_ops = []
        for p, data in operations:
            _, rel = _validate_journal_target(home, p)
            journal_ops.append({"path": rel, "b64": base64.b64encode(data).decode("ascii")})
        journal_bytes = json.dumps({"operations": journal_ops}, sort_keys=True).encode("utf-8")
        atomic_write_bytes(jpath, journal_bytes)
    for target, data in operations:
        atomic_write_bytes(Path(target), data)
    if jpath is not None and jpath.exists():
        jpath.unlink(missing_ok=True)
        _fsync_parent_dir(jpath)


def validate_run_id(run_id):
    """Validate an explicit run_id string (1..128 safe ASCII characters, no path separators or whitespace)."""
    if not isinstance(run_id, str) or not RUN_ID_RE.fullmatch(run_id):
        raise ValueError(
            "run_id must be a 1-128 character string using only ASCII letters, digits, '.', '_', or '-'."
        )
    return run_id


def new_run_id(today=None):
    """Return a unique, sortable run identifier (R-YYMMDD-xxxxxxxx)."""
    day = today or dt.date.today()
    return f"R-{day:%y%m%d}-{uuid.uuid4().hex[:8]}"


def model_call_note(flag_count):
    """Return the stable ledger note for one model call."""
    return f"{ASK_NOTE_PREFIX}; {FLAGS_LABEL}: {int(flag_count)}"


def model_call_flags(note):
    """Return the recorded flag count, or zero for old/malformed rows."""
    if not (note or "").strip().startswith(ASK_NOTE_PREFIX):
        return 0
    found = re.search(rf"{re.escape(FLAGS_LABEL)}:\s*(\d+)", note)
    return int(found.group(1)) if found else 0


def normalize_run_record(record):
    """Upgrade a v1 or v2 run record dict in memory with explicit schema_version, UTC timestamps, and terminal semantics.
    Any historical record lacking `schema_version` is classified as schema_version=1 regardless of digest length."""
    out = dict(record)
    digest = str(out.get("context_sha256") or "")
    out["schema_version"] = int(out["schema_version"]) if "schema_version" in out else 1
    if "hash_format" not in out:
        out["hash_format"] = "sha256_64" if len(digest) == 64 else ("sha256_prefix_12" if len(digest) == 12 else "none")
    fallback_ts = f"{out.get('date', '1970-01-01')}T00:00:00Z"
    out.setdefault("started_at", fallback_ts)
    out.setdefault("finished_at", out["started_at"])
    out["terminal"] = out.get("status") in TERMINAL_RUN_STATUSES
    ms = out.get("duration_ms")
    if "duration_s" not in out and isinstance(ms, (int, float)) and not isinstance(ms, bool):
        out["duration_s"] = round(ms / 1000, 3)
    amount = out.get("tokens")
    if "context_tokens" not in out and isinstance(amount, int) and not isinstance(amount, bool):
        out["context_tokens"] = amount
    return out


_HEX_CHARS = frozenset("0123456789abcdefABCDEF")


def is_valid_git_oid(val):
    """Return True if val is a full 40-char (SHA-1) or 64-char (SHA-256) hexadecimal Git object ID."""
    return isinstance(val, str) and len(val) in (40, 64) and all(c in _HEX_CHARS for c in val)


def _stamp_v2_run_record(record):
    """Ensure a newly written run record carries v2 schema fields (forced schema_version=2), mandatory identity fields,
    and a valid terminal status."""
    rec = dict(record)
    status = rec.get("status")
    if status not in TERMINAL_RUN_STATUSES:
        raise ValueError(f"Invalid non-terminal run status '{status}'. Allowed: {', '.join(TERMINAL_RUN_STATUSES)}")
    cmd = rec.get("command")
    if cmd == "ask":
        if any(k not in rec for k in ("budget", "full", "parent_run_id")):
            raise ValueError("v2 ask run record is missing mandatory identity fields (budget, full, parent_run_id).")
        if (
            isinstance(rec["budget"], bool)
            or not isinstance(rec["budget"], int)
            or not (1 <= rec["budget"] <= 50000)
            or not isinstance(rec["full"], bool)
        ):
            raise ValueError("v2 ask run record requires integer budget (1..50000) and boolean full.")
    elif cmd in ("review", "review_group"):
        req_keys = ("budget", "diff_sha256", "requested_commit", "repo", "commit_sha")
        if any(k not in rec for k in req_keys):
            raise ValueError(
                f"v2 {cmd} run record is missing mandatory identity fields ({', '.join(req_keys)})."
            )
        if isinstance(rec["budget"], bool) or not isinstance(rec["budget"], int) or not (1 <= rec["budget"] <= 50000):
            raise ValueError(f"v2 {cmd} run record requires integer budget (1..50000).")
        rec_repo = rec["repo"]
        rec_req = rec["requested_commit"]
        rec_sha = rec["commit_sha"]
        if rec_repo is None:
            if rec_req is not None or rec_sha is not None:
                raise ValueError(
                    f"v2 {cmd} run record without repo requires repo=None, requested_commit=None, and commit_sha=None."
                )
        else:
            if not isinstance(rec_repo, str) or not rec_repo.strip():
                raise ValueError(f"v2 {cmd} run record requires non-empty string repo or None.")
            if not isinstance(rec_req, str) or not rec_req.strip():
                raise ValueError(f"v2 {cmd} run record with repo requires non-empty string requested_commit.")
            allow_null_sha = cmd == "review_group" and status == "failed"
            if rec_sha is None:
                if not allow_null_sha:
                    raise ValueError(f"v2 {cmd} run record with repo requires a 40- or 64-hex commit_sha.")
            elif not is_valid_git_oid(rec_sha):
                raise ValueError(f"v2 {cmd} run record requires a 40- or 64-hex commit_sha (got {rec_sha!r}).")
        if cmd == "review" and any(k not in rec for k in ("parent_run_id", "context_sha256", "repo", "commit_sha")):
            raise ValueError("v2 review child record is missing mandatory child identity fields.")
    now_iso = utc_now_iso()
    rec["schema_version"] = RUN_SCHEMA_VERSION
    rec.setdefault("started_at", now_iso)
    rec.setdefault("finished_at", now_iso)
    rec["terminal"] = True
    return rec


def read_run_records(home, normalize=True):
    """Read all run records from logs/runs.jsonl under the store lock, optionally normalizing v1/v2 schema fields."""
    if home is None:
        return []
    runs = Path(home) / "logs" / "runs.jsonl"
    with store_lock(home):
        recover_journal(home)
        if not runs.exists():
            return []
        rows = []
        for line in runs.read_text(encoding="utf-8", errors="replace").splitlines():  # bytes that are not UTF-8 must not stop every report
            try:  # a torn or damaged line must not take every reader down; `lifeos verify` reports it
                row = json.loads(line) if line.strip() else None
            except ValueError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return [normalize_run_record(r) for r in rows] if normalize else rows


def get_run_record(home, run_id, normalize=True):
    """Return a single persisted run record by run_id under the store lock, or None."""
    if not run_id or home is None:
        return None
    for rec in read_run_records(home, normalize=normalize):
        if rec.get("run_id") == run_id:
            return rec
    return None


def _prepare_task_result_bytes(path, model, text, today):
    path = Path(path)
    block = f"\n## Result · {model} · {today:%Y-%m-%d}\n{text}\n"
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    return (existing + block).encode("utf-8")


def _prepare_csv_row_bytes(path, values):
    path = Path(path)
    raw = path.read_bytes()
    if raw and raw[-1:] not in (b"\n", b"\r"):
        raw += b"\n"
    if raw.count(b'"') % 2:  # a quote that was never closed would swallow the new row: close it first
        raw += b'"\n'
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerow(values)
    return raw + buf.getvalue().encode("utf-8")


def _prepare_run_record_bytes(runs_path, record):
    runs_path = Path(runs_path)
    stamped = _stamp_v2_run_record(record)
    raw = runs_path.read_bytes() if runs_path.exists() else b""
    if raw and raw[-1:] not in (b"\n", b"\r"):
        raw += b"\n"
    existing = [ln for ln in raw.split(b"\n") if ln.strip()]
    stamped["prev_hash"] = hashlib.sha256(existing[-1].rstrip(b"\r")).hexdigest() if existing else "0" * 64
    line = (json.dumps(stamped, sort_keys=True) + "\n").encode("utf-8")
    return raw + line


def append_task_note(home, path, heading, body):
    """Append an operational note to a task file. Not a model result and not a ledger row."""
    path = Path(path)
    heading = " ".join(str(heading or "").split())
    if not heading.startswith("## "):
        raise ValueError("A task note heading must start with '## '.")
    text = str(body or "").strip()
    if not text:
        raise ValueError("A task note needs a body.")
    with store_lock(home):
        if home is not None:
            recover_journal(home)
        existing = path.read_text(encoding="utf-8") if path.exists() else ""
        block = f"\n{heading}\n{text}\n"
        commit_transaction(home, [(path, (existing.rstrip() + block).encode("utf-8"))])
    return path


def _managed_log_home(path):
    """Infer a managed logs parent without relying on Windows name spelling."""
    parent = Path(path).parent
    if parent.name == "logs":
        return parent.parent
    if os.name == "nt" and os.path.normcase(parent.name) == "logs":
        canonical = parent.parent / "logs"
        try:
            if parent.samefile(canonical):
                return parent.parent
        except FileNotFoundError:
            # First-use creation in a normally case-insensitive directory.
            if not parent.exists() and not canonical.exists():
                return parent.parent
    return None


def append_csv_row(path, values):
    """Atomically append one valid CSV row, repairing a missing final newline first."""
    path = Path(path)
    home = _managed_log_home(path)  # the store lock lives in <home>/logs
    with store_lock(home):  # read, add the row and replace as one step: two processes must not overwrite each other
        if not path.exists():
            return False
        atomic_write_bytes(path, _prepare_csv_row_bytes(path, values))
    return True


def append_csv_row_creating(path, header, values):
    """Append one row; if the file does not exist yet, create it with its header first. The check, the creation and the
    append are one step under the store lock, so two writers meeting at a new file cannot lose a row or write the header twice."""
    path = Path(path)
    home = _managed_log_home(path)
    with store_lock(home):
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write_bytes(path, (",".join(header) + "\n").encode("utf-8"))
        return append_csv_row(path, values)


def append_ledger_row(ledger, today, task_id, model, note):
    """Atomically append one valid CSV row, repairing a missing final newline first."""
    append_csv_row(ledger, [today.isoformat(), task_id, model, "", note])


def append_proof_row(proofs, date_str, area, proof, link, dedupe_token=None, home=None):
    """Under the store lock, deduplicate and append one row to logs/proofs.csv."""
    proofs = Path(proofs)
    effective_home = Path(home) if home is not None else _managed_log_home(proofs)
    with store_lock(effective_home):
        recover_journal(effective_home)
        if not proofs.exists():
            return False
        if dedupe_token and dedupe_token in proofs.read_text(encoding="utf-8"):
            return False
        data = _prepare_csv_row_bytes(proofs, [str(date_str), area, proof, str(link)])
        if effective_home is not None:
            commit_transaction(effective_home, [(proofs, data)])
        else:
            atomic_write_bytes(proofs, data)
        return True


def _has_run_id_unlocked(home, run_id):
    if not run_id or home is None:
        return False
    runs = Path(home) / "logs" / "runs.jsonl"
    if not runs.exists():
        return False
    for line in runs.read_text(encoding="utf-8").splitlines():
        if line.strip() and json.loads(line).get("run_id") == run_id:
            return True
    return False


def has_run_id(home, run_id):
    """Return True if a run_id is already recorded in logs/runs.jsonl (after replaying any uncommitted journal)."""
    if not run_id or home is None:
        return False
    with store_lock(home):
        recover_journal(home)
        return _has_run_id_unlocked(home, run_id)


def append_run_record(home, record):
    """Atomically append one immutable JSONL run record to logs/runs.jsonl if logs/ exists."""
    if home is None:
        return None
    logs = Path(home) / "logs"
    had_logs = logs.is_dir()
    with store_lock(home):
        if not had_logs:
            return None  # lock creation is not authorization to create a data log
        recover_journal(home)
        if _has_run_id_unlocked(home, record.get("run_id")):
            return logs / "runs.jsonl"
        runs = logs / "runs.jsonl"
        commit_transaction(home, [(runs, _prepare_run_record_bytes(runs, record))])
        return runs


def record_result(home, path, model, text, today, note="written via lifeos mcp", run_id=None, run_record=None):
    """Commit task result, ledger row and optional run record as one locked, crash-recoverable multi-file commit."""
    path = Path(path)
    effective_id = run_id or (run_record.get("run_id") if isinstance(run_record, dict) else None)
    with store_lock(home):
        recover_journal(home)
        if _has_run_id_unlocked(home, effective_id):
            return False
        ops = [(path, _prepare_task_result_bytes(path, model, text, today))]
        if home is not None:
            ledger = Path(home) / "logs" / "ledger.csv"
            if ledger.exists():
                ops.append((ledger, _prepare_csv_row_bytes(ledger, [today.isoformat(), path.stem, model, "", note])))
            logs = Path(home) / "logs"
            if isinstance(run_record, dict) and logs.is_dir():
                runs = logs / "runs.jsonl"
                ops.append((runs, _prepare_run_record_bytes(runs, run_record)))
        commit_transaction(home, ops)
        return True


def read_csv_rows(path, required=()):
    """Rows of a CSV log as dicts; never raises on a damaged file.

    A missing file is no rows. Rows that are short, have extra columns or lack a required field are skipped, and bytes
    that are not UTF-8 are replaced, so one bad line cannot take a whole command down.
    """
    p = Path(path)
    home = _managed_log_home(p)
    with store_lock(home):
        return _read_csv_rows_unlocked(p, required)


def _read_csv_rows_unlocked(p, required):
    if not p.exists():
        return []
    rows = []
    try:
        text = read_bytes_retry(p).decode("utf-8-sig", errors="replace")
        for row in csv.DictReader(line.replace("\0", "") for line in io.StringIO(text, newline="")):
            if None in row or any(row.get(k) in (None, "") for k in required):
                continue
            rows.append({k: ("" if v is None else v) for k, v in row.items()})
    except (OSError, csv.Error):
        pass
    return rows
