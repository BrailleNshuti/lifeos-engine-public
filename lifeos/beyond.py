"""One opt-in private weekly Life Beyond Work quest; no network or scoring."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .guard import private_patterns, scan_text
from .store import atomic_write_bytes, store_lock

FILENAME = ".lifeos-private/beyond-work.json"
MODES = ("solo", "with_friend", "optional_shared")
CAPACITY = {"rest": 0, "micro": 30, "normal": 120, "stretch": 240}
STATUSES = ("draft", "planned", "done", "skipped")
REFLECTIONS = ("enjoyed", "adjust", "rested", "not_today")
MANUAL_TITLES = ("Walk", "Museum idea", "Coffee or tea", "Read for pleasure", "Rest this week",
                 "Creative activity", "Music or film", "Cooking", "Visit a public place")
MANUAL_PLACES = ("", "Outdoors", "At home", "Public venue", "Nearby area")
MAX_BYTES = 64_000
TRUSTED_EVENT_HOSTS = frozenset({"bonn.de", "www.bonn.de", "stadt-koeln.de", "www.stadt-koeln.de", "koeln.de", "www.koeln.de"})


def berlin_now(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("An offset-aware clock is required.")
    try:
        return now.astimezone(ZoneInfo("Europe/Berlin"))
    except ZoneInfoNotFoundError:
        raise ValueError("Berlin timezone data is unavailable.") from None


def berlin_week(now):
    day = now.date()
    return (day - dt.timedelta(days=day.weekday())).isoformat()


def _path(home):
    root = Path(home)
    path = root / FILENAME
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Private chamber storage is not available.")
    return path


def is_git_home(home):
    root = Path(home).resolve()
    return any((p / ".git").exists() for p in (root, *root.parents))


def authority_home(home):
    root = Path(home)
    if not is_git_home(root):
        return root
    # Explicit, locally provisioned non-Git chamber-only authority. Never fall back
    # to the main/telegram-logs checkout, or silently create a configured directory.
    raw = os.environ.get("LIFEOS_BEYOND_HOME", "")
    if not raw:
        raise ValueError("A separate private chamber authority is not configured.")
    candidate = Path(raw)
    marker = candidate / ".lifeos-beyond-authority"
    if (not candidate.is_absolute() or not candidate.is_dir() or candidate.resolve() != candidate.absolute()
            or is_git_home(candidate) or not marker.is_file() or marker.is_symlink()):
        raise ValueError("A separate private chamber authority is not available.")
    return candidate

def _writable(home):
    # Never create tracked data or silently choose a competing Git checkout.
    if is_git_home(home):
        raise ValueError("Use a separate authoritative private home. Git-home sync is not configured.")


def _blank(week, revision=0, enabled=False, receipts=None, generation=None, sync_receipts=None):
    return {"schema": 1, "week": week, "revision": revision, "enabled": enabled, "generation": generation or secrets.token_hex(8),
            "quest": None, "cards": [], "receipts": receipts or [], "sync_receipts": sync_receipts or []}


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate mapping key.")
        result[key] = value
    return result


def read_authority_record(home, now):
    """Validated private record for local protocol internals only; never export or send it."""
    path = _path(home)
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    except FileNotFoundError:
        return _blank(berlin_week(now))
    try:
        if len(raw) > MAX_BYTES:
            raise ValueError()
        d = json.loads(raw, object_pairs_hook=unique_pairs)
        if (set(d) != {"schema", "week", "revision", "enabled", "quest", "cards", "receipts", "generation", "sync_receipts"}
                or d["schema"] != 1 or type(d["revision"]) is not int or d["revision"] < 0
                or not isinstance(d["generation"], str) or not re.fullmatch(r"[a-f0-9]{16}", d["generation"])
                or type(d["enabled"]) is not bool or not isinstance(d["cards"], list)
                or len(d["cards"]) > 3 or not isinstance(d["receipts"], list) or len(d["receipts"]) > 16
                or not isinstance(d["sync_receipts"], list) or len(d["sync_receipts"]) > 256
                or dt.date.fromisoformat(d["week"]).weekday()):
            raise ValueError()
        if d["quest"] is not None:
            _validate_quest(d["quest"], d["week"])
        for card in d["cards"]:
            _validate_card(card, now, check_fresh=False)
        if any(set(row) != {"op", "digest"} or not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", row["op"])
               or not re.fullmatch(r"[a-f0-9]{64}", row["digest"]) for row in d["receipts"] + d["sync_receipts"]):
            raise ValueError()
        return d
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError, RecursionError):
        raise ValueError("Private chamber storage could not be read; nothing was changed.") from None


def _text(value, label, limit, optional=False):
    if not isinstance(value, str):
        raise ValueError(f"Enter {label} as text.")
    value = " ".join(value.split())
    if (not optional and not value) or len(value) > limit:
        raise ValueError(f"Enter {label} in at most {limit} characters.")
    if value and scan_text(value, private_patterns(), allow_mark=False):
        raise ValueError(f"Remove private details from {label}.")
    return value


def _time(value):
    try:
        stamp = dt.datetime.fromisoformat(value)
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError()
        return stamp.astimezone(dt.timezone.utc)
    except (ValueError, TypeError):
        raise ValueError("Use a date and time with a UTC offset.") from None


def _money(amount):
    if type(amount) is not int or not 0 <= amount <= 100_000:
        raise ValueError("Budget must be a nonnegative EUR amount in cents.")
    return amount


def _url(value):
    error = "Use a canonical HTTPS listing on a trusted event origin, without parameters."
    if (not isinstance(value, str) or len(value) > 400 or not value.isascii()
            or not re.fullmatch(r"https://[a-z0-9.-]+(?:/[A-Za-z0-9._~!$&'()*+,;=:@/-]*)?", value)
            or "\\" in value or "%" in value):
        raise ValueError(error)
    try:
        u = urlsplit(value)
        if (u.scheme != "https" or u.hostname not in TRUSTED_EVENT_HOSTS or u.netloc != u.hostname
                or u.query or u.fragment or "//" in u.path or any(p in (".", "..") for p in u.path.split("/"))
                or scan_text(value, private_patterns(), allow_mark=False)):
            raise ValueError(error)
        return value
    except ValueError:
        raise ValueError(error) from None


def _occurrence(card):
    fields = [card["title"].casefold(), card["venue"].casefold(), _time(card["starts_at"]).isoformat(), card["source_url"]]
    return hashlib.sha256(json.dumps(fields, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()[:32]

def _validate_quest(q, week):
    keys = {"status", "title", "mode", "capacity", "minutes", "budget_minor", "place",
            "scheduled_at", "reflection", "event_id", "next_step"}
    if not isinstance(q, dict) or set(q) != keys:
        raise ValueError("Invalid quest record.")
    if q["status"] not in STATUSES or q["mode"] not in MODES or q["capacity"] not in CAPACITY:
        raise ValueError("Choose a valid status, activity mode and capacity.")
    q["title"] = _text(q["title"], "activity", 80)
    q["place"] = _text(q["place"], "place", 80, True)
    if not q["event_id"] and (q["title"] not in MANUAL_TITLES or q["place"] not in MANUAL_PLACES):
        raise ValueError("Choose a generic manual activity and place category.")
    _money(q["budget_minor"])
    if type(q["minutes"]) is not int or not 0 <= q["minutes"] <= CAPACITY[q["capacity"]]:
        raise ValueError("Choose a duration within your capacity.")
    if q["capacity"] in ("micro", "rest") and q["budget_minor"] != 0:
        raise ValueError("Micro or rest activities must be free.")
    if not isinstance(q["scheduled_at"], str) or not isinstance(q["reflection"], str) or not isinstance(q["next_step"], str):
        raise ValueError("Invalid quest field type.")
    if q["scheduled_at"]:
        if berlin_week(berlin_now(_time(q["scheduled_at"]))) != week:
            raise ValueError("Choose a time within this Berlin week.")
    if q["status"] == "planned" and (not q["scheduled_at"] or not q["minutes"] or q["capacity"] == "rest"):
        raise ValueError("Choose a time and duration, or leave this as a draft.")
    if not isinstance(q["event_id"], str) or (q["event_id"] and not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", q["event_id"])):
        raise ValueError("Invalid event reference.")
    if q["next_step"] not in ("choose_time", "check_source", "prepare", "go", "rest"):
        raise ValueError("Choose one small next action.")
    if q["reflection"] not in ("", *REFLECTIONS):
        raise ValueError("Choose a private reflection option.")


def _validate_card(card, now, check_fresh=True):
    keys = {"id", "title", "venue", "starts_at", "source_url", "price_kind", "price_minor", "checked_at", "availability"}
    if not isinstance(card, dict) or set(card) != keys or not isinstance(card["id"], str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", card["id"]):
        raise ValueError("Invalid event card.")
    card["title"] = _text(card["title"], "event", 100); card["venue"] = _text(card["venue"], "venue", 100)
    _url(card["source_url"])
    if card["id"] != _occurrence(card):
        raise ValueError("Invalid event occurrence identity.")
    start, checked = _time(card["starts_at"]), _time(card["checked_at"])
    if checked > now or (check_fresh and start <= now):
        raise ValueError("Choose a future event and a check time no later than now.")
    if card["price_kind"] not in ("free", "fixed", "from", "unknown") or card["availability"] not in ("listed", "cancelled", "sold_out", "unknown"):
        raise ValueError("Choose explicit price and availability states.")
    if card["price_kind"] in ("free", "fixed", "from"):
        amount = _money(card["price_minor"])
        if (card["price_kind"] == "free") != (amount == 0):
            raise ValueError("Use the free label only for a zero price.")
    elif card["price_minor"] is not None:
        raise ValueError("Unknown price must remain unknown.")


def _visible(d, now):
    retained = d["week"] != berlin_week(now) and bool(d["quest"] or d["cards"])
    if d["week"] != berlin_week(now):
        d = _blank(berlin_week(now), d["revision"], d["enabled"], d["receipts"], d["generation"], d["sync_receipts"])
    cards = []
    for c in d["cards"]:
        state = ("expired" if _time(c["starts_at"]) <= now else c["availability"] if c["availability"] != "listed"
                 else "stale" if now - _time(c["checked_at"]) > dt.timedelta(hours=24)
                 else "unknown_price" if c["price_kind"] == "unknown" else "minimum_price" if c["price_kind"] == "from" else "reviewed")
        cards.append({**c, "state": state})
    event_id = (d["quest"] or {}).get("event_id")
    event_state = next((c["state"] for c in cards if c["id"] == event_id), "missing") if event_id else ""
    return {"week": d["week"], "revision": d["revision"], "enabled": d["enabled"], "generation": d["generation"],
            "quest": d["quest"], "cards": cards, "event_state": event_state,
            "sync": "single_private_home", "writable": True, "retained_prior_week": retained}


def snapshot(home, now=None):
    """Live-only read; never embed in ordinary export or shared state payload."""
    try:
        now = berlin_now(now)
        home = authority_home(home)
        out = _visible(read_authority_record(home, now), now)
    except (ValueError, OSError):
        return {"unavailable": True, "sync": "single_private_home", "writable": False}
    if is_git_home(home):
        out["writable"] = False
    return out


class SyncConflict(ValueError):
    """A conclusively stale or unauthorized generic intent, not an I/O failure."""


def projection_facts(d, now):
    state = _visible(d, now)
    q = state["quest"] or {}
    actions = []
    if state["enabled"] and q.get("status") not in ("done", "skipped"):
        actions = ["done", "skipped"] if q.get("status") == "planned" else ["skipped"]
    facts = {"schema": 1, "generation": state["generation"], "week": state["week"],
             "revision": state["revision"], "actions": actions}
    binding = hashlib.sha256(json.dumps(facts, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()[:24]
    return {**facts, "binding": binding}


def _apply_action(d, body, now):
    """Validate and mutate only in memory; caller holds authority lock and commits once."""
    action = body.get("action")
    base = {"action", "week", "revision", "op"}
    allowed = {"enable": {"enabled"}, "plan": {"quest"}, "finish": {"status", "reflection"}, "delete": set(),
               "card_add": {"card"}, "card_remove": {"id"}}
    if not isinstance(action, str) or action not in allowed or set(body) != base | allowed[action]:
        raise ValueError("Invalid chamber action.")
    if action == "enable":
        if type(body["enabled"]) is not bool:
            raise ValueError("Choose on or off.")
        d["enabled"] = body["enabled"]
    elif action == "delete":
        d["quest"] = None; d["cards"] = []; d["receipts"] = []
    elif not d["enabled"]:
        raise ValueError("Turn on this chamber first.")
    elif action == "plan":
        q = body["quest"]
        if not isinstance(q, dict) or q.get("status") not in ("draft", "planned") or q.get("reflection") != "":
            raise ValueError("Save a draft or planned activity.")
        if d["quest"] and d["quest"]["status"] in ("done", "skipped"):
            raise ValueError("This week is closed; delete the private record to start over.")
        q = dict(q)
        if q.get("event_id"):
            source = next((c for c in d["cards"] if c["id"] == q["event_id"]), None)
            if not source:
                raise ValueError("Choose a current curated event, or a generic activity.")
            q["title"], q["place"] = source["title"], source["venue"]
        _validate_quest(q, d["week"])
        if q["status"] == "planned" and _time(q["scheduled_at"]) <= now:
            raise ValueError("Choose a future time.")
        if q["status"] == "planned" and q["event_id"]:
            card = next((c for c in _visible(d, now)["cards"] if c["id"] == q["event_id"]), None)
            if not card or card["state"] != "reviewed" or card["price_minor"] > q["budget_minor"] or _time(q["scheduled_at"]) != _time(card["starts_at"]):
                raise ValueError("Review event time and exact price within budget before planning.")
        d["quest"] = q
    elif action == "finish":
        status, reflection = body["status"], body["reflection"]
        q = d["quest"]
        if q is None and status == "skipped" and reflection in ("", *REFLECTIONS):
            q = {"status": "draft", "title": "Rest this week", "mode": "solo", "capacity": "rest", "minutes": 0,
                 "budget_minor": 0, "place": "", "scheduled_at": "", "reflection": "", "event_id": "", "next_step": "rest"}
            d["quest"] = q
        if not q or q["status"] not in ("draft", "planned") or status not in ("done", "skipped") or reflection not in ("", *REFLECTIONS):
            raise ValueError("Choose an open quest and a valid outcome.")
        if status == "done" and q["status"] != "planned":
            raise ValueError("Plan the activity before marking it done.")
        q.update(status=status, reflection=reflection)
    elif action == "card_add":
        card = body["card"]
        keys = {"title", "venue", "starts_at", "source_url", "price_kind", "price_minor", "checked_at", "availability"}
        if not isinstance(card, dict) or set(card) != keys or len(d["cards"]) >= 3:
            raise ValueError("Keep at most three distinct event cards.")
        card = dict(card)
        card["title"] = _text(card["title"], "event", 100)
        card["venue"] = _text(card["venue"], "venue", 100)
        _url(card["source_url"])
        card["id"] = _occurrence(card)
        if any(c["id"] == card["id"] for c in d["cards"]):
            raise ValueError("This event occurrence already exists.")
        _validate_card(card, now)
        d["cards"].append(card)
    elif action == "card_remove":
        if not isinstance(body["id"], str) or not any(c["id"] == body["id"] for c in d["cards"]):
            raise ValueError("That event occurrence was not found.")
        d["cards"] = [c for c in d["cards"] if c["id"] != body["id"]]


def apply(home, body, now=None, *, sync_projection=None):
    """Shared mutation entry point. Exact revision + operation ID, atomic private write."""
    now = berlin_now(now); home = authority_home(home); _writable(home)
    if not isinstance(body, dict) or type(body.get("revision")) is not int or (sync_projection is None and body.get("week") != berlin_week(now)):
        if sync_projection is not None:
            raise SyncConflict("Expired generic intent.")
        raise ValueError("Refresh the current week before changing it.")
    op = body.get("op")
    if not isinstance(op, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", op):
        raise ValueError("A valid operation ID is required.")
    if sync_projection is None and op.startswith("bw_"):
        raise ValueError("Reserved synchronization operation ID.")
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    with store_lock(home):
        d = read_authority_record(home, now)
        if sync_projection is not None:
            if sync_projection.get("generation") != d["generation"]:
                raise SyncConflict("Authority generation changed.")
            if body.get("action") != "finish" or not op.startswith("bw_"):
                raise SyncConflict("Invalid generic intent action.")
            found = next((r for r in d["sync_receipts"] if r["op"] == op), None)
            if found:
                if found["digest"] != digest:
                    raise SyncConflict("Operation binding changed.")
                return {"revision": d["revision"], "duplicate": True}
            if projection_facts(d, now) != sync_projection or body.get("status") not in sync_projection["actions"]:
                raise SyncConflict("Projection changed or choice was not authorized.")
            if len(d["sync_receipts"]) >= 256:
                raise ValueError("Local sync receipt ledger full; maintenance required.")
        seen = next((r for r in d["receipts"] if r["op"] == op), None)
        if seen:
            if seen["digest"] != digest:
                raise ValueError("Operation ID already used; refresh first.")
            return {"revision": d["revision"], "duplicate": True}
        if body["revision"] != d["revision"]:
            raise ValueError("The quest changed; refresh before saving.")
        if d["week"] != berlin_week(now):
            d = _blank(berlin_week(now), d["revision"], d["enabled"], d["receipts"], d["generation"], d["sync_receipts"])
        _apply_action(d, body, now)
        d["revision"] += 1
        d["receipts"] = (d["receipts"] + [{"op": op, "digest": digest}])[-16:]
        if sync_projection is not None:
            d["sync_receipts"].append({"op": op, "digest": digest})
        path = _path(home); path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(path, (json.dumps(d, ensure_ascii=False, indent=2) + "\n").encode())
        return {"revision": d["revision"], "duplicate": False}
