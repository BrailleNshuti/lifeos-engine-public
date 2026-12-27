"""Private projection/intent protocol core. No production transport or network calls.

One local authority writes quest records. Remote owner ingress may append only generic
CAS intents. A transport must verify its repository is private before every operation.
"""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re

from . import beyond
from .store import atomic_write_bytes, store_lock

MAX_INTENTS = 256
CURSOR = ".lifeos-private/beyond-sync-cursor.json"


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _private(transport):
    if transport.verify_private() is not True:
        raise ValueError("A verified private transport is required.")


def projection(home, now=None):
    state = beyond.snapshot(home, now)
    if state.get("unavailable") or not state.get("writable"):
        raise ValueError("Local private chamber unavailable.")
    # No projection until an actual owner mutation establishes a durable generation.
    if state["revision"] == 0:
        raise ValueError("Initialize the local authority before publishing.")
    quest = state["quest"] or {}
    actions = []
    if state["enabled"] and quest.get("status") not in ("done", "skipped"):
        actions = ["done", "skipped"] if quest.get("status") == "planned" else ["skipped"]
    out = {"schema": 1, "generation": state["generation"], "week": state["week"],
           "revision": state["revision"], "actions": actions}
    return {**out, "binding": _digest(out)[:24]}


def _validate_projection(p):
    keys = {"schema", "generation", "week", "revision", "actions", "binding"}
    if (not isinstance(p, dict) or set(p) != keys or type(p["schema"]) is not int or p["schema"] != 1
            or not isinstance(p["generation"], str) or not re.fullmatch(r"[a-f0-9]{16}", p["generation"])
            or type(p["revision"]) is not int or not 1 <= p["revision"] <= 10**12
            or p["actions"] not in ([], ["skipped"], ["done", "skipped"])):
        raise ValueError("Invalid generic projection.")
    try:
        if dt.date.fromisoformat(p["week"]).weekday():
            raise ValueError()
    except (ValueError, TypeError):
        raise ValueError("Invalid projection week.") from None
    if p["binding"] != _digest({k: p[k] for k in keys - {"binding"}})[:24]:
        raise ValueError("Invalid projection binding.")
    return p


def publish(home, transport, now=None):
    _private(transport)
    p = _validate_projection(projection(home, now))
    version, current = transport.read_projection()
    if current is not None:
        _validate_projection(current)
        if current == p:
            return False
        if current["generation"] != p["generation"]:
            raise ValueError("Authority generation changed; separately approve reset before publishing.")
        if current["revision"] > p["revision"]:
            raise ValueError("Remote projection is ahead of local authority; refuse overwrite.")
    _private(transport)
    if transport.cas_projection(version, p) is not True:
        raise ValueError("Projection changed concurrently; retry after reading.")
    return True


def _intent(p, action):
    p = _validate_projection(p)
    if action not in p["actions"]:
        raise ValueError("Choice is not available in this projection.")
    body = {k: p[k] for k in ("schema", "generation", "week", "revision", "binding")}
    body["action"] = action
    return {**body, "op": "bw_" + _digest(body)[:32], "actions": p["actions"]}


def _validate_intent(row):
    keys = {"schema", "generation", "week", "revision", "binding", "action", "op", "actions"}
    if not isinstance(row, dict) or set(row) != keys:
        raise ValueError("Invalid generic intent.")
    p = {k: row[k] for k in keys - {"action", "op"}}
    if row != _intent(p, row["action"]):
        raise ValueError("Invalid intent binding.")
    return row


def queue(transport, expected_binding, action, *, owner_verified=False, now=None):
    """Owner-verified ingress only. A durable queue return is not a saved quest."""
    if owner_verified is not True:
        raise ValueError("Verified private owner required.")
    _private(transport)
    version, p = transport.read_projection()
    p = _validate_projection(p)
    if p["binding"] != expected_binding or p["week"] != beyond._week(beyond._now(now)):
        raise ValueError("Stale or expired projection.")
    row = _intent(p, action)
    journal_version, rows = transport.read_intents()
    _validate_rows(rows)
    if row in rows:
        return {"status": "queued", "op": row["op"]}
    if len(rows) >= MAX_INTENTS:
        raise ValueError("Intent queue full; local maintenance required.")
    _private(transport)
    if transport.cas_append(journal_version, row, expected_projection_version=version) is not True:
        raise ValueError("Projection or journal changed; refresh before queuing.")
    return {"status": "queued", "op": row["op"]}


def _validate_rows(rows):
    if not isinstance(rows, list) or len(rows) > MAX_INTENTS:
        raise ValueError("Invalid intent journal.")
    seen = set()
    for row in rows:
        _validate_intent(row)
        if row["op"] in seen:
            raise ValueError("Duplicate intent journal operation.")
        seen.add(row["op"])


def _cursor(home):
    path = Path(home) / CURSOR
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Private sync cursor unavailable.")
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return {"count": 0, "prefix": _digest([]), "acks": []}
    if len(raw) > 65536:
        raise ValueError("Invalid sync cursor.")
    data = json.loads(raw, object_pairs_hook=beyond._unique_pairs)
    if (not isinstance(data, dict) or set(data) != {"count", "prefix", "acks"}
            or type(data["count"]) is not int or not 0 <= data["count"] <= MAX_INTENTS
            or not isinstance(data["prefix"], str) or not re.fullmatch(r"[a-f0-9]{64}", data["prefix"])
            or not isinstance(data["acks"], list) or len(data["acks"]) != data["count"]
            or any(not isinstance(a, dict) or set(a) != {"op", "status"}
                   or not isinstance(a["op"], str) or not re.fullmatch(r"bw_[a-f0-9]{32}", a["op"])
                   or a["status"] not in ("applied", "not_applied") for a in data["acks"])):
        raise ValueError("Invalid sync cursor.")
    return data


def _reconcile_locked(home, transport, now=None):
    """Fetch-only read of exact prefix; apply through original local revision CAS.

    This is a standalone protocol core. Caller must serialize reconciliation jobs and
    must not run while a local restore is active. No production transport supplied.
    """
    home = beyond._authority_home(home)
    _private(transport)
    _, rows = transport.read_intents()
    _validate_rows(rows)
    cursor = _cursor(home)
    if len(rows) < cursor["count"] or _digest(rows[:cursor["count"]]) != cursor["prefix"]:
        raise ValueError("Intent journal diverged; no changes made.")
    for row in rows[cursor["count"]:]:
        state = beyond.snapshot(home, now)
        applied = False
        if not state.get("unavailable") and state.get("generation") == row["generation"] and state.get("week") == row["week"]:
            try:
                beyond.apply(home, {"action": "finish", "week": row["week"], "revision": row["revision"],
                                    "op": row["op"], "status": row["action"], "reflection": ""}, now)
                applied = True
            except ValueError:
                pass
        cursor["count"] += 1
        cursor["prefix"] = _digest(rows[:cursor["count"]])
        cursor["acks"].append({"op": row["op"], "status": "applied" if applied else "not_applied"})
        path = Path(home) / CURSOR
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(path, json.dumps(cursor, separators=(",", ":")).encode())
    # Acknowledgment must be published before claiming Cockpit confirmation.
    _private(transport)
    if transport.publish_ack(cursor["prefix"], cursor["acks"]) is not True:
        raise OSError("Acknowledgment was not confirmed; retry reconciliation.")
    publish(home, transport, now)
    return cursor["acks"]


def reconcile(home, transport, now=None):
    home = beyond._authority_home(home)
    lock_home = Path(home) / ".lifeos-private" / "sync-lock"
    if lock_home.is_symlink() or lock_home.parent.is_symlink():
        raise ValueError("Private sync lock unavailable.")
    lock_home.mkdir(parents=True, exist_ok=True)
    with store_lock(lock_home):
        return _reconcile_locked(home, transport, now)