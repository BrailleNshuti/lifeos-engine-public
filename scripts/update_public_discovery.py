"""Explicit offline writer for an authorized, pre-provisioned public-only feed."""
import argparse
import datetime as dt
import hashlib
import os
from pathlib import Path
import stat
import tempfile

from lifeos import publicfeed


def _read(file):
    if file.is_symlink() or file.resolve() != file.absolute() or not stat.S_ISREG(file.stat().st_mode):
        raise ValueError("Expected regular feed file.")
    with file.open("rb") as stream:
        raw = stream.read(publicfeed.MAX_BYTES + 1)
    if len(raw) > publicfeed.MAX_BYTES:
        raise ValueError("Feed exceeds maximum length.")
    return raw


def update(root, payload, expected, now=None):
    """CAS update of one exact public feed file; all local writers must use this lock."""
    now = now or dt.datetime.now(dt.timezone.utc)
    root = publicfeed.validated_directory(root)
    fresh = publicfeed.parse_feed(payload, now)
    if now - dt.datetime.fromisoformat(fresh["generated_at"]) > dt.timedelta(hours=24):
        raise ValueError("Refuse to publish a stale guide.")
    if any(row["freshness"] == "stale" for row in fresh["items"]):
        raise ValueError("Recheck each current listed source before publication.")
    file = root / publicfeed.FILENAME
    lock = root / ".public-discovery-update.lock"
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(descriptor)
    temp = None
    try:
        try:
            old = _read(file)
        except FileNotFoundError:
            old = None
        actual = hashlib.sha256(old).hexdigest() if old is not None else "absent"
        if actual != expected:
            raise ValueError("Feed revision changed; refresh before retrying.")
        if old is not None:
            previous = publicfeed.parse_feed(old, now)
            if dt.datetime.fromisoformat(fresh["generated_at"]) < dt.datetime.fromisoformat(previous["generated_at"]):
                raise ValueError("Curation timestamp cannot move backwards.")
        with tempfile.NamedTemporaryFile(dir=root, prefix=".public-discovery-update-", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        publicfeed.validated_directory(root)
        # Recheck the exact old bytes before replacement, even under the cooperative lock.
        current = _read(file) if file.exists() else None
        if current != old:
            raise ValueError("Feed changed while preparing the update.")
        os.replace(temp, file)
        temp = None
        result = publicfeed.parse_feed(_read(file), now)
        if result["revision"] != fresh["revision"]:
            raise ValueError("Readback revision mismatch; inspect locally.")
        return result["revision"]
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--payload", type=Path, required=True)
    parser.add_argument("--expect", required=True, help="Exact prior SHA256 or absent")
    args = parser.parse_args()
    with args.payload.open("rb") as stream:
        payload = stream.read(publicfeed.MAX_BYTES + 1)
    print(update(args.directory, payload, args.expect))


if __name__ == "__main__":
    main()
