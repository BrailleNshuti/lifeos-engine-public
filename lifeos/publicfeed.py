"""Opt-in, local, read-only public listings; no fetching or private-authority access."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from urllib.parse import urlsplit

from . import beyond
from .guard import scan_text, private_patterns

MAX_BYTES = 64_000
MAX_ITEMS = 12
FILENAME = "public-discovery.json"
MARKER = ".lifeos-public-discovery"
HOSTS = beyond.TRUSTED_EVENT_HOSTS | frozenset({
    "kunstmuseum-bonn.de", "www.kunstmuseum-bonn.de",
    "brettspielecafekoeln.de", "www.brettspielecafekoeln.de",
})


def validated_directory(root):
    """Validate an explicit owner-provisioned standalone directory."""
    root = Path(root)
    if (not root.is_absolute() or not root.is_dir() or root.resolve() != root.absolute()
            or beyond.is_git_home(root)):
        raise ValueError("Invalid public discovery directory.")
    for ancestor in (root, *root.parents):
        try:
            (ancestor / ".lifeos-beyond-authority").lstat()
        except FileNotFoundError:
            continue
        raise ValueError("Public discovery cannot be inside a private authority.")
    marker = root / MARKER
    if marker.is_symlink() or not stat.S_ISREG(marker.stat().st_mode):
        raise ValueError("Missing discovery marker.")
    with marker.open("rb") as stream:
        if stream.read(40) != b"public-discovery-v1\n":
            raise ValueError("Invalid discovery marker.")
    return root


def _feed_path():
    value = os.environ.get("LIFEOS_DISCOVERY_FEED_DIR", "")
    if not value:
        return None
    root = validated_directory(value)
    file = root / FILENAME
    if file.is_symlink() or file.resolve() != file.absolute() or not stat.S_ISREG(file.stat().st_mode):
        raise ValueError("Invalid discovery file.")
    return file


def _text(value, maximum):
    if (not isinstance(value, str) or not value.strip() or len(value) > maximum
            or any(ord(char) < 32 or ord(char) == 127 for char in value)
            or "<" in value or ">" in value or scan_text(value, private_patterns(), allow_mark=False)):
        raise ValueError("Invalid public listing text.")
    return " ".join(value.split())


def _url(value):
    if (not isinstance(value, str) or len(value) > 400 or not value.isascii()
            or not re.fullmatch(r"https://[a-z0-9.-]+(?:/[A-Za-z0-9._~!$&'()*+,;=:@/-]*)?", value)
            or "\\" in value or "%" in value):
        raise ValueError("Invalid discovery source.")
    u = urlsplit(value)
    if (u.scheme != "https" or u.hostname not in HOSTS or u.netloc != u.hostname
            or u.query or u.fragment or "//" in u.path or any(p in (".", "..") for p in u.path.split("/"))
            or scan_text(value, private_patterns(), allow_mark=False)):
        raise ValueError("Invalid discovery source.")
    return value


def _stamp(value):
    if not isinstance(value, str) or len(value) > 40:
        raise ValueError("Invalid timestamp.")
    stamp = dt.datetime.fromisoformat(value[:-1] + '+00:00' if value.endswith('Z') else value)
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("Offset-aware timestamp required.")
    return stamp.astimezone(dt.timezone.utc)


def _windows(value, timing):
    if not isinstance(value, list) or not 1 <= len(value) <= 14 or (timing == "fixed" and len(value) != 1):
        raise ValueError("Invalid date windows.")
    out = []
    previous_end = None
    for row in value:
        if not isinstance(row, dict) or set(row) != {"starts_at", "ends_at"}:
            raise ValueError("Invalid window.")
        start, end = _stamp(row["starts_at"]), _stamp(row["ends_at"])
        if not start < end <= start + dt.timedelta(days=1) or (previous_end is not None and start < previous_end):
            raise ValueError("Invalid or overlapping windows.")
        out.append({"starts_at": start.isoformat(), "ends_at": end.isoformat()})
        previous_end = end
    return out


def _price(row):
    kind, amount = row["price_kind"], row["price_minor"]
    if kind == "unknown":
        if amount is not None:
            raise ValueError("Unknown price cannot have an amount.")
    elif (kind not in ("free", "fixed", "from") or type(amount) is not int
            or not 0 <= amount <= 100_000 or (kind == "free") != (amount == 0)):
        raise ValueError("Invalid public price.")


def _row(raw, generated):
    keys = {"title", "venue", "hook", "timing", "windows", "price_kind", "price_minor",
            "availability", "checked_at", "source_url", "caveat"}
    if not isinstance(raw, dict) or set(raw) != keys:
        raise ValueError("Invalid public listing fields.")
    row = dict(raw)
    for field, limit in (("title", 100), ("venue", 100), ("hook", 160), ("caveat", 320)):
        row[field] = _text(row[field], limit)
    if row["timing"] not in ("fixed", "opening_window") or row["availability"] not in ("listed", "unknown", "cancelled", "sold_out"):
        raise ValueError("Invalid public listing status.")
    row["source_url"] = _url(row["source_url"])
    row["windows"] = _windows(row["windows"], row["timing"])
    checked = _stamp(row["checked_at"])
    if checked > generated:
        raise ValueError("Checked time exceeds curation time.")
    row["checked_at"] = checked.isoformat()
    _price(row)
    identity = [row["title"].casefold(), row["venue"].casefold(), row["source_url"],
                row["timing"], [window["starts_at"] for window in row["windows"]]]
    row["id"] = hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:32]
    return row


def _visible(row, now):
    if row["timing"] == "fixed":
        future = [window for window in row["windows"] if _stamp(window["starts_at"]) > now]
    else:
        future = [window for window in row["windows"] if _stamp(window["ends_at"]) > now]
    if not future:
        return None
    freshness = "stale" if now - _stamp(row["checked_at"]) > dt.timedelta(hours=24) else "fresh"
    state = "stale" if row["availability"] == "listed" and freshness == "stale" else row["availability"]
    row = {**row, "windows": future, "state": state, "freshness": freshness, "save_card": None}
    start = _stamp(future[0]["starts_at"])
    if (state == "listed" and row["timing"] == "fixed" and row["price_kind"] in ("free", "fixed")
            and urlsplit(row["source_url"]).hostname in beyond.TRUSTED_EVENT_HOSTS
            and len(row["title"]) <= 80 and len(row["venue"]) <= 80
            and beyond.berlin_week(beyond.berlin_now(start)) == beyond.berlin_week(beyond.berlin_now(now))):
        row["save_card"] = {key: row[key] for key in ("title", "venue", "source_url",
                            "checked_at", "price_kind", "price_minor", "availability")}
        row["save_card"]["starts_at"] = future[0]["starts_at"]
    return row


def parse_feed(raw, now=None, *, include_evidence=False):
    """Validate whole dated public-only payload, then compute freshness/visible windows."""
    now = beyond.berlin_now(now)
    if len(raw) > MAX_BYTES:
        raise ValueError("Public discovery file too large.")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=beyond.unique_pairs)
    if (not isinstance(data, dict) or set(data) != {"schema", "generated_at", "items"}
            or type(data["schema"]) is not int or data["schema"] != 1
            or not isinstance(data["items"], list) or len(data["items"]) > MAX_ITEMS):
        raise ValueError("Invalid public discovery schema.")
    generated = _stamp(data["generated_at"])
    if generated > now:
        raise ValueError("Future curation timestamp.")
    rows = [_row(row, generated) for row in data["items"]]
    occurrences = [(row["title"].casefold(), row["venue"].casefold(), row["source_url"], w["starts_at"])
                   for row in rows for w in row["windows"]]
    if len(set(occurrences)) != len(occurrences):
        raise ValueError("Duplicate public listing occurrence.")
    visible = [item for row in rows if (item := _visible(row, now)) is not None]
    result = {"status": "ready" if visible else "empty", "generated_at": generated.isoformat(),
              "revision": hashlib.sha256(raw).hexdigest(), "items": visible}
    if include_evidence:
        # Keep expired source facts for conflict detection only, never render them.
        result["evidence"] = rows
    return result


def snapshot(now=None, *, include_evidence=False):
    """No feed by default; malformed, missing or unavailable feed never blocks the quest."""
    try:
        file = _feed_path()
        if file is None:
            return {"status": "off", "items": []}
        with file.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        return parse_feed(raw, now, include_evidence=include_evidence)
    except (OSError, ValueError, UnicodeError, TypeError, RecursionError, OverflowError):
        return {"status": "unavailable", "items": []}


def _identity(card):
    return card["title"].casefold(), card["venue"].casefold(), card["source_url"]


def _same_day(left, right):
    return beyond.berlin_now(left).date() == beyond.berlin_now(right).date()


def _saved_context(card, rows):
    """Compare only matching public identity/occurrence, not unrelated listings."""
    start = _stamp(card["starts_at"])
    same = [row for row in rows if _identity(row) == _identity(card)]
    exact = [row for row in same if any(_stamp(w["starts_at"]) == start for w in row["windows"])]
    # A different same-day time on the same listing might be a revised event or
    # another session. Treat as uncertain, not as proof the organizer moved it.
    related = [row for row in same if any(_same_day(_stamp(w["starts_at"]), start) for w in row["windows"])]
    checked = _stamp(card["checked_at"])
    newer = [row for row in exact if _stamp(row["checked_at"]) > checked]
    if not exact and any(_stamp(row["checked_at"]) > checked for row in related):
        return {"source_conflict": "A newer listing shows a different time. Recheck before planning."}
    if any(row["availability"] != "listed" or row["timing"] != "fixed"
           or row["price_kind"] != card["price_kind"] or row["price_minor"] != card["price_minor"] for row in newer):
        return {"source_conflict": "Newer listing details differ. Recheck time, price and availability before planning."}
    if not exact:
        return {}
    latest = max(exact, key=lambda row: _stamp(row["checked_at"]))
    if _stamp(latest["checked_at"]) < checked:
        return {}
    context = {"source_caveat": latest["caveat"]}
    if latest["timing"] == "fixed":
        end = _stamp(latest["windows"][0]["ends_at"])
        minutes = (end - start).total_seconds() / 60
        context["quick_minutes"] = int(minutes) if minutes.is_integer() and 0 < minutes <= 240 else None
    return context


def display_state(state, guide):
    """Advisory overlay on the authenticated response, no persisted or automatic edits."""
    rows = guide.get("evidence", guide.get("items", []))
    visible_guide = {key: value for key, value in guide.items() if key != "evidence"}
    result = {**state, "discovery": visible_guide}
    cards = []
    for card in state.get("cards", []):
        merged = {**card, **_saved_context(card, rows)}
        if merged.get("source_conflict"):
            merged["state"] = "source_changed"
        cards.append(merged)
    if "cards" in state:
        result["cards"] = cards
    linked = (state.get("quest") or {}).get("event_id")
    if linked and any(card["id"] == linked and card["state"] == "source_changed" for card in cards):
        result["event_state"] = "source_changed"
    return result
