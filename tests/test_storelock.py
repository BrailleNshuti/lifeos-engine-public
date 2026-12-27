"""Exercise the extracted lower-level persistent advisory lock module directly."""
import threading
import time
from types import SimpleNamespace

import pytest

from lifeos import storelock


def test_reentrant_lock_identity_and_bounded_other_thread_wait(tmp_path):
    path = tmp_path / "synthetic.lock"
    errors = []

    def competing():
        try:
            with storelock.advisory_lock_file(path, timeout=0.05):
                errors.append("unexpected acquisition")
        except Exception as err:
            errors.append(err)

    with storelock.advisory_lock_file(path):
        inode = path.stat().st_ino
        assert storelock.lock_held(path)
        with storelock.advisory_lock_file(path):
            assert storelock.lock_held(path)
            assert path.stat().st_ino == inode
        assert storelock.lock_held(path)
        started = time.monotonic()
        t = threading.Thread(target=competing, daemon=True)
        t.start()
        t.join(timeout=3)
        assert not t.is_alive(), "thread-level timeout must also be bounded"
        assert time.monotonic() - started < 3
        assert len(errors) == 1 and isinstance(errors[0], TimeoutError)
        assert storelock.lock_held(path)
    assert not storelock.lock_held(path)
    with storelock.advisory_lock_file(path):
        assert path.stat().st_ino == inode
        assert storelock.lock_held(path)


def test_write_all_retries_partial_writes_and_refuses_zero_progress(monkeypatch):
    chunks = []

    def short_write(fd, data):
        assert fd == 7
        chunk = bytes(data[:2])
        chunks.append(chunk)
        return len(chunk)

    monkeypatch.setattr(storelock, "os", SimpleNamespace(write=short_write))
    storelock.write_all(7, b"synthetic")
    assert b"".join(chunks) == b"synthetic"

    monkeypatch.setattr(storelock, "os", SimpleNamespace(write=lambda fd, data: 0))
    with pytest.raises(OSError, match="Short write"):
        storelock.write_all(7, b"x")
