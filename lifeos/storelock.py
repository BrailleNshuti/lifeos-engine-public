"""Low-level persistent advisory locks shared by the crash-recoverable store.

This layer owns the process/thread lock identity and never deletes lock files.
The store owns higher-level generation checks, activity leases and journaling.
"""
from contextlib import contextmanager
import os
import threading
import time
import uuid
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None

try:
    import msvcrt
except ImportError:  # pragma: no cover - POSIX
    msvcrt = None

_LOCK_TLS = threading.local()
_THREAD_LOCKS_GUARD = threading.Lock()
_THREAD_LOCKS = {}


def write_all(fd, data):
    """Write every byte from `data` to `fd` via a memoryview loop, raising OSError on a zero-byte write."""
    view = memoryview(data if isinstance(data, (bytes, bytearray, memoryview)) else bytes(data))
    total = 0
    while total < len(view):
        written = os.write(fd, view[total:])
        if written is None or written <= 0:
            raise OSError("Short write returned 0 bytes")
        total += written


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
def advisory_lock_file(lock_path, timeout=10.0):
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
                    write_all(fd, payload)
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


def lock_held(path):
    """Whether this thread currently owns the resolved advisory lock."""
    return bool(getattr(_LOCK_TLS, "held", {}).get(Path(path).resolve()))
