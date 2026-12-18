"""Opt-in retention for one next-hour Telegram quiz slot."""
import datetime as dt


def round_state(events):
    """The running round: {kind, size, asked, right, at} or None. A round ends when its size is reached or a new one starts."""
    idx = max((i for i, e in enumerate(events) if e["t"] == "round"), default=None)
    if idx is None or any(e["t"] == "roundend" for e in events[idx + 1:]):
        return None
    after = events[idx + 1:]
    r = events[idx]
    return {"kind": r["kind"], "size": r["size"], "prep": bool(r.get("prep")), "hourly": bool(r.get("hourly")),
            "asked": sum(1 for e in after if e["t"] == "asked"),
            "right": sum(1 for e in after if e["t"] == "answered" and e["ok"]),
            "attempted": sum(1 for e in after if e["t"] == "answered"),
            "skipped": sum(1 for e in after if e["t"] == "skipped"),
            "seen": {e["qid"] for e in after if e["t"] == "asked"}, "at": r["at"], "first_ask": next((e.get("ask_id") for e in after if e["t"] == "asked"), None)}


def request(events, now, pending, last, reserved, paused):
    state = round_state(events)
    if not pending or not state or state["kind"] != "mc" or not state["first_ask"]:
        return None, "No quiz round is open to keep. Nothing was started."
    if reserved or paused or now.hour >= last:
        return None, "The next slot can’t be held during a pause, booked exam focus, or outside routine quiz hours."
    key = state["first_ask"]
    if any(e["t"] == "keep" and e["round"] == key for e in events):
        return None, "This round already used its one hold. Use /resume or /round to switch."
    slot = (now + dt.timedelta(hours=1)).isoformat(timespec="hours")
    return {"t": "keep", "round": key, "slot": slot}, (
        f"Kept for {slot[-2:]}:00. Continue with /resume. Send /round to switch. No extra round will be queued."
    )


def held(events, now, pending, priority):
    if priority or not pending:
        return False
    state = round_state(events)
    return bool(state and state["kind"] == "mc" and state["first_ask"] and any(
        e["t"] == "keep" and e["round"] == state["first_ask"] and e["slot"] == now.isoformat(timespec="hours")
        for e in events
    ))


def slot_handled(events, hour_key):
    return any(e["t"] in ("asked", "round", "keep_used") and e["at"].startswith(hour_key) for e in events)
