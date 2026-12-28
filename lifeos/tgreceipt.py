"""Private quiz attempt persistence and acknowledgment stages, without network dependencies."""
import hashlib
import json
import re
import sys
from pathlib import Path

from . import store


def _path(home):
    return Path(home) / "logs" / "hourly.jsonl"


def _append(path, event, raw=None):
    if raw is None:
        raw = path.read_bytes() if path.is_file() else b""
    if raw and not raw.endswith(b"\n"):
        raw += b"\n"
    store.atomic_write_bytes(path, raw + (json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8"))


def append(home, event):
    """Serialize all local event writers with quiz-score writes."""
    path = _path(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    with store.run_lock(home, "telegram-log", timeout=10):
        _append(path, event)


def once(home, events, now, kind, make, api):
    iso = now.date().isoformat()
    if any(e["t"] == "brief" and e["day"] == iso and e["kind"] == kind for e in events):
        return
    api.send(make(home, now))
    append(home, {"t": "brief", "day": iso, "kind": kind})



def persist(home, pending, row, update_id):
    """Persist the grade and exact attempt identity together before sending feedback."""
    path = _path(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    ask = pending.get("ask_id", pending["at"])
    ref = "tg-" + hashlib.sha256(f"{pending['qid']}\x00{ask}".encode()).hexdigest()[:20]
    with store.run_lock(home, "telegram-log", timeout=10):
        raw = path.read_bytes() if path.is_file() else b""
        for line in raw.splitlines():
            if b'"attempt_ref"' not in line:
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict) and entry.get("t") == "answered" and (
                entry.get("attempt_ref") == ref or update_id is not None and entry.get("update_id") == update_id
            ):
                return entry["attempt_ref"], False
        _append(path, {**row, "ask_id": ask, "attempt_ref": ref, "update_id": update_id}, raw)
    return ref, True


def _answer_for(events, update_id):
    return next((e for e in events if e.get("t") == "answered" and e.get("update_id") == update_id
                 and e.get("attempt_ref")), None) if update_id is not None else None


def _accepted(events, ref):
    return any(e.get("t") == "answer_ack" and e.get("attempt_ref") == ref for e in events)


def _notify_saved(home, api, now, saved):
    ref = saved["attempt_ref"]
    api.send(f"Answer saved · {ref}. Feedback may have been interrupted. Send /next to resume.")
    append(home, {"t": "answer_ack", "at": now.isoformat(timespec="minutes"), "attempt_ref": ref,
                  "kind": "receipt"})


def reply(home, api, text, now, update_id, read, handle):
    """Return whether the update was handled; a committed answer never grades again."""
    events = read(home) if update_id is not None else ()
    saved = _answer_for(events, update_id)
    try:
        if saved:
            if not _accepted(events, saved["attempt_ref"]):
                _notify_saved(home, api, now, saved)
            return True
        if update_id is not None and any(e.get("t") == "seen" and e.get("id") == update_id for e in events):
            return True
        handle(home, api, text, now, update_id)
        if update_id is not None:
            append(home, {"t": "seen", "id": update_id})
        return True
    except Exception as err:  # noqa: BLE001  (an unavailable send never invalidates committed evidence)
        try:
            events = read(home)
            saved = _answer_for(events, update_id)
            append(home, {"t": "error", "at": now.isoformat(timespec="minutes"), "update": update_id,
                          "kind": type(err).__name__})
            if saved:
                if not _accepted(events, saved["attempt_ref"]):
                    _notify_saved(home, api, now, saved)
            else:
                api.send("Could not confirm that message was processed. Retry or send /receipt.")
        except Exception as inner:  # noqa: BLE001  (storage or transport is still unavailable: say so on stderr)
            print(f"telegram: update {update_id} failed ({type(err).__name__}) and the error could not be recorded"
                  f" ({type(inner).__name__})", file=sys.stderr)
        return bool(saved)


def status(events):
    """Give the saved grade reference without claiming it has appeared in Cockpit."""
    saved = next((e for e in reversed(events) if e.get("t") == "answered" and e.get("attempt_ref")), None)
    if not saved:
        return "No saved quiz receipt yet."
    ref = saved["attempt_ref"]
    feedback = "accepted by Telegram" if _accepted(events, ref) else "not confirmed"
    return f"Answer saved · {ref}\nFeedback {feedback}. Cockpit visibility has not been verified by the bot."


def _beyond_owner(chat, sender, chat_id):
    return (type(chat_id) is int and chat_id > 0 and chat.get("id") == chat_id
            and chat.get("type") == "private" and sender.get("id") == chat_id)


def poll_updates(updates, offset, chat_id, tap_text, handle):
    """Continue safe commands after an error, but retain the earliest retry cursor."""
    retry = None
    cursor = offset
    for update in sorted(updates, key=lambda row: row["update_id"]):
        uid = update["update_id"]
        if uid < offset:
            continue
        cursor = max(cursor, uid + 1)
        msg, tap = update.get("message") or {}, update.get("callback_query") or {}
        data = str(tap.get("data"))
        text = None
        if (msg.get("chat") or {}).get("id") == chat_id:
            text = msg.get("text")
            word = str(text or "").strip().lower()
            if (word == "/beyond" or word.startswith("/bw:")) and not _beyond_owner(msg.get("chat") or {}, msg.get("from") or {}, chat_id):
                text = None
        tap_chat = (tap.get("message") or {}).get("chat") or {}
        tap_pattern = r"pick:(?:[\w.:-]{1,60}:)?\d|hint|skip|bw:\d{4}-\d{2}-\d{2}:\d{1,12}:(?:done|skipped)"
        if tap_chat.get("id") == chat_id and re.fullmatch(tap_pattern, data):
            if not data.startswith("bw:") or _beyond_owner(tap_chat, tap.get("from") or {}, chat_id):
                text = tap_text(data)
        if text is not None and (retry is None or text.strip().lower() in ("/help", "/receipt", "/score")):
            try:
                handled = handle(text, uid)
            except Exception:
                handled = False
            if handled is False:
                retry = uid if retry is None else min(retry, uid)
    return (retry, True) if retry is not None else (cursor, False)
