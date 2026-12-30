"""Applications and deadlines: one dated row per application, job or document in `life/applications.md`.

Line format: `- 2027-01-15 | kind | item | status | next step` (kind: masters, job, document, exam).
Open rows (status not done, rejected, offer, withdrawn) that fall due within 14 days, or are overdue, are listed first.
A row that holds a secret (password, ID number, token) is dropped, never shown; a row whose next step looks like contact details keeps its date and item and hides the step."""
import datetime as dt
import json
import re
from pathlib import Path

from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import eventlog, store
from .guard import private_patterns, scan_text

CLOSED = {"done", "rejected", "offer", "withdrawn"}
SOON_DAYS = 14
LINE = re.compile(r"^\s*[-*]\s*(\d{4}-\d{2}-\d{2})\s*\|([^|]*)\|([^|]*)\|([^|]*)(?:\|(.*))?$")


def _rows(home, today):
    path = Path(home) / "life" / "applications.md"
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = LINE.match(line)
        if not m:
            continue
        found = scan_text(line, allow_mark=False)
        if any(f[1] == "BLOCK" for f in found):
            continue  # a secret or ID number: never shown
        try:
            date = dt.date.fromisoformat(m.group(1))
        except ValueError:
            continue
        kind, item, status, nxt = (" ".join((g or "").split()) for g in m.groups()[1:])
        out.append({"date": date.isoformat(), "kind": kind.lower(), "item": item, "status": status.lower() or "todo",
                    "next": "(hidden: looks like contact details)" if found else nxt, "days_left": (date - today).days})
    return sorted(out, key=lambda r: (r["date"], r["item"]))


def rows(home, today):
    """All dated rows, soonest first."""
    return _rows(home, today)


def intake_targets(value):
    """Read planned intake months separately from the dated application register."""
    if not isinstance(value, list):
        return []
    targets = []
    for row in value:
        if not isinstance(row, dict) or not str(row.get("goal") or "").strip():
            continue
        if not re.fullmatch(r"[1-9]\d{3}-(?:0[1-9]|1[0-2])", str(row.get("intake", ""))):
            continue
        target = {key: str(row.get(key) or "").strip()[:240] for key in ("intake", "goal", "next")}
        for key in ("application_item", "math_gap", "math_source", "proof_deadline", "proof_source", "ur", "wit"):
            val = row.get(key)
            if isinstance(val, str) and val.strip() and not scan_text(val, allow_mark=False):
                target[key] = " ".join(val.split())[:240]
        if "proof_deadline" in target:
            try:
                target["proof_deadline"] = dt.date.fromisoformat(target["proof_deadline"]).isoformat()
            except ValueError:
                del target["proof_deadline"]
        targets.append(target)
        if len(targets) == 6:
            break
    return targets


def summary(home, today):
    rows = _rows(home, today)
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    due = [r for r in rows if r["status"] not in CLOSED and r["days_left"] <= SOON_DAYS]
    return {"rows": rows, "counts": counts, "due": due}


# One private append-only ledger. This is separate from application deadlines.
JOB_KINDS = {"pending", "submitted", "feedback", "interview", "interview_cancelled", "followup", "followup_sent",
             "offer", "rejected", "withdrawn"}
JOB_TERMINAL = {"offer", "rejected", "withdrawn"}
JOB_EVIDENCE = JOB_KINDS - {"pending", "followup"}
JOB_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}\Z")
JOB_REF = re.compile(r"[A-Za-z][A-Za-z0-9._:-]{1,119}\Z")


def _berlin_time(value):
    # The writer records Berlin wall time with the correct +01:00/+02:00 offset.
    # Both fall-back occurrences belong to the same overnight window.
    if not isinstance(value, str):
        raise ValueError("Berlin time must be text")
    parsed = dt.datetime.fromisoformat(value)
    if parsed.utcoffset() not in (dt.timedelta(hours=1), dt.timedelta(hours=2)):
        raise ValueError("Berlin time needs a +01:00 or +02:00 offset")
    try:
        berlin = parsed.astimezone(ZoneInfo("Europe/Berlin"))
        if berlin.replace(tzinfo=None) != parsed.replace(tzinfo=None) or berlin.utcoffset() != parsed.utcoffset():
            raise ValueError("Timestamp is not a valid Berlin wall time")
    except ZoneInfoNotFoundError:
        pass  # Some Windows installations lack timezone data; the explicit offset still orders events.
    return parsed


def _safe_job_text(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or any(ord(c) < 32 for c in value):
        raise ValueError("Invalid job text")
    if scan_text(value, private_patterns(), allow_mark=False):
        raise ValueError("Job text failed privacy guard")
    return value.strip()


def _evidence(value):
    text = _safe_job_text(value, 240)
    if JOB_REF.fullmatch(text):
        return text
    parsed = urlsplit(text)
    if (parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password
            and not parsed.query and not parsed.fragment and not any(c.isspace() for c in text)):
        return text
    raise ValueError("Evidence must be an opaque reference or scrubbed HTTPS URL")


def _job_event(row):
    if not isinstance(row, dict) or row.get("kind") not in JOB_KINDS:
        raise ValueError("Unknown job event")
    event = {"kind": row["kind"], "at": _berlin_time(row.get("at")).isoformat(timespec="seconds")}
    for key in ("event_id", "application_id"):
        val = row.get(key)
        if not isinstance(val, str) or not JOB_ID.fullmatch(val) or scan_text(val, private_patterns(), allow_mark=False):
            raise ValueError("Invalid application/event ID")
        event[key] = val
    for key, limit in (("company", 100), ("role", 140), ("note", 180)):
        if key in row:
            event[key] = _safe_job_text(row[key], limit)
    if "stage" in row:
        if row["kind"] != "feedback" or row["stage"] != "screening":
            raise ValueError("Invalid feedback stage")
        event["stage"] = "screening"
    if "evidence" in row:
        event["evidence"] = _evidence(row["evidence"])
    if row["kind"] in JOB_EVIDENCE and "evidence" not in event:
        raise ValueError("Evidence reference required")
    if "occurred_at" in row or "occurred_at_source" in row:
        if row["kind"] != "submitted" or "occurred_at" not in row or "occurred_at_source" not in row:
            raise ValueError("Occurrence time and source pair allowed only for submitted events")
        source = row["occurred_at_source"]
        if not isinstance(source, str) or source not in {"dispatch", "portal", "receipt"}:
            raise ValueError("Invalid submission occurrence source")
        occurred = _berlin_time(row["occurred_at"])
        if occurred > _berlin_time(row["at"]):
            raise ValueError("Submission occurrence follows recording time")
        event["occurred_at"] = occurred.isoformat(timespec="seconds")
        event["occurred_at_source"] = source
    if row["kind"] in {"interview", "followup"}:
        event["when"] = _berlin_time(row.get("when")).isoformat(timespec="seconds")
    return event


def _events(lines):
    rows, seen, bad_ids, invalid = [], {}, set(), 0
    for line in lines:
        if not line.strip():
            continue
        try:
            row = _job_event(json.loads(line))
            old = seen.get(row["event_id"])
            if old is not None:
                if old != row:
                    invalid += 1
                    bad_ids.add(row["event_id"])
                continue
            seen[row["event_id"]] = row
            rows.append(row)
        except (ValueError, TypeError):
            invalid += 1
    return [row for row in rows if row["event_id"] not in bad_ids], invalid


def append_job_event(home, event):
    """Write on the checked-out private canonical branch; duplicate event IDs are idempotent."""
    eventlog.require_job_branch(home)
    path = Path(home) / eventlog.JOB_LEDGER
    clean = _job_event(event)
    with store.run_lock(home, "job-applications", timeout=10):
        raw = path.read_bytes() if path.is_file() else b""
        old, invalid = _events(raw.decode("utf-8").splitlines())
        if invalid:
            raise ValueError("Ledger contains invalid events; review before writing")
        existing = next((row for row in old if row["event_id"] == clean["event_id"]), None)
        if existing == clean:
            return False
        if existing:
            raise ValueError("Conflicting event ID")
        if not any(row["application_id"] == clean["application_id"] for row in old):
            if not all(key in clean for key in ("company", "role")):
                raise ValueError("First event requires company and role")
        path.parent.mkdir(parents=True, exist_ok=True)
        if raw and not raw.endswith(b"\n"):
            raw += b"\n"
        store.atomic_write_bytes(path, raw + (json.dumps(clean, ensure_ascii=False) + "\n").encode("utf-8"))
        return True


def _apply_job_event(app, event):
    kind = event["kind"]
    app["events"].append(event)
    app["updated_at"] = event["at"]
    if kind == "submitted":
        app.update(confirmed=True, submitted_at=event["at"], submission_evidence=event["evidence"], status=kind)
    elif kind == "interview":
        app.update(status=kind, interview_at=event["when"], interview_evidence=event["evidence"])
    elif kind == "interview_cancelled":
        app.update(status="feedback", interview_at="", interview_evidence="")
    elif kind == "followup":
        app["followup_at"] = event["when"]
    elif kind == "followup_sent":
        app["followup_at"] = ""
    elif kind in JOB_TERMINAL:
        app.update(status=kind, interview_at="", interview_evidence="", followup_at="")
    elif kind == "feedback" and not app["interview_at"]:
        app["status"] = kind


def _first_job_delivery(app, *, use_occurrence=True):
    first = None
    for event in app["events"]:
        if event["kind"] == "pending" and event["event_id"].startswith("bounce-"):
            first = None  # A failed dispatch is not a successful application.
        elif event["kind"] == "submitted" and first is None:
            first = _berlin_time(event.get("occurred_at", event["at"]) if use_occurrence else event["at"]).date()
    return first


def _job_campaign(home):
    """Optional private goal settings; invalid settings never imply a quota."""
    path = Path(home) / "life" / "job-application-goals.json"
    try:
        if not path.exists():
            return None
        with path.open("rb") as source:
            raw = source.read(2049)
        if len(raw) > 2048:
            raise ValueError("config too large")
        pairs = json.loads(raw.decode("utf-8"), object_pairs_hook=list)
        if not isinstance(pairs, list) or len(pairs) != 3:
            raise ValueError("config shape")
        if not all(isinstance(pair, tuple) and len(pair) == 2 for pair in pairs):
            raise ValueError("config shape")
        cfg = dict(pairs)
        if set(cfg) != {"start", "end", "daily_target"}:
            raise ValueError("config keys")
        start, end = (dt.date.fromisoformat(cfg[k]) for k in ("start", "end"))
        if any(cfg[k] != d.isoformat() for k, d in (("start", start), ("end", end))):
            raise ValueError("config dates")
        daily = cfg["daily_target"]
        if type(daily) is not int or not 1 <= daily <= 1000 or end < start:
            raise ValueError("config bounds")
        return (start, end, daily)
    except (OSError, UnicodeError, ValueError, TypeError):
        return ()


def _campaign_counts(submitted, today, monday, campaign):
    if not campaign or not campaign[0] <= today <= campaign[1]:
        return {"daily_target": 0, "weekly_target": 0,
                "campaign_status": "inactive" if campaign else "unavailable"}
    start, end, daily = campaign
    first = max(start, monday)
    last = min(end, monday + dt.timedelta(days=6))
    return {"daily_target": daily, "weekly_target": daily * ((last - first).days + 1),
            "campaign_week": sum(first <= d <= today for d in submitted), "campaign_status": "active"}


def _job_goal_counts(rows, now, *, use_occurrence=True, campaign=None):
    """Use Berlin wall-clock dates and first evidenced delivery after the latest known bounce."""
    today = now.date()
    monday = today - dt.timedelta(days=today.weekday())
    submitted = []
    for app in rows:
        first = _first_job_delivery(app, use_occurrence=use_occurrence)
        app["goal_verified"] = first is not None  # display-only; digest projection is unchanged
        if first is not None:
            submitted.append(first)
    counts = {"today": sum(d == today for d in submitted), "week": sum(monday <= d <= today for d in submitted),
              "verified": len(submitted), "date": today.isoformat(), "week_start": monday.isoformat()}
    if campaign is not None:
        counts.update(_campaign_counts(submitted, today, monday, campaign))
    return counts


def job_snapshot(home, now, display=False):
    """Project validated events onto one row per application. Never infer confirmation from a pending event."""
    data = eventlog.job_ledger(home, display)
    events, invalid = _events(data.pop("lines"))
    rows = {}
    for event in sorted(events, key=lambda e: _berlin_time(e["at"])):
        if _berlin_time(event["at"]).replace(tzinfo=None) > now.replace(tzinfo=None):
            continue
        aid = event["application_id"]
        if aid not in rows:
            if not all(key in event for key in ("company", "role")):
                invalid += 1
                continue
            rows[aid] = {"application_id": aid, "company": event["company"], "role": event["role"], "status": "pending",
                         "confirmed": False, "submitted_at": "", "submission_evidence": "", "events": [],
                         "interview_at": "", "interview_evidence": "", "followup_at": "", "updated_at": ""}
        if rows[aid]["status"] in JOB_TERMINAL:
            invalid += 1
            continue
        _apply_job_event(rows[aid], event)
    listing = sorted(rows.values(), key=lambda r: _berlin_time(r["updated_at"]), reverse=True)
    campaign = _job_campaign(home)
    data.update(rows=listing, invalid=invalid, confirmed=sum(r["confirmed"] for r in listing),
                pending=sum(not r["confirmed"] for r in listing), goals=_job_goal_counts(listing, now, campaign=campaign),
                recorded_goals=_job_goal_counts(listing, now, use_occurrence=False))
    return data


def _job_changes(rows, start, end):
    """List the first evidenced submission per application before all other status events."""
    submissions, important, other = [], [], []
    for app in rows:
        first = next((e["event_id"] for e in app["events"] if e["kind"] == "submitted"), None)
        position = f"{app['company']} - {app['role']}"
        for event in app["events"]:
            if not start <= _berlin_time(event["at"]).replace(tzinfo=None) < end:
                continue
            kind = event["kind"]
            if kind == "submitted" and event["event_id"] == first:
                sent = re.match(r"gmail(?:-sent)?:", event.get("evidence", ""), re.I)
                suffix = " [email]" if sent else ""
                submissions.append((f"• {position}{suffix}", f"• {app['company']}{suffix}"))
                continue
            label = {"submitted": "Submission evidence updated", "pending": "pending (not confirmed)",
                     "rejected": "🔴 Rejected", "offer": "🟡 Offer", "interview": "🟢 Interview"}.get(
                kind, kind.replace("_", " ").capitalize())
            if _job_screening(event):
                label = "🟢 Screening"
            text = f"• {label}: {position}" + (f" | {event['note']}" if event.get("note") else "")
            if _job_screening(event) or kind in {"rejected", "offer", "interview", "interview_cancelled", "withdrawn", "followup_sent"}:
                important.append(text)
            elif kind == "pending" and event["event_id"].startswith("bounce-"):
                important.append(text)
            else:
                other.append(text)
    return submissions, important, other


def _job_next_actions(rows, end):
    actions = []
    for app in rows:
        for key, label in (("interview_at", "Interview"), ("followup_at", "Follow-up")):
            if not app[key]:
                continue
            when = _berlin_time(app[key]).replace(tzinfo=None)
            if key == "interview_at" and when < end:
                continue
            if when <= end + dt.timedelta(days=7):
                actions.append((when, f"• {label}: {app['company']} | {when:%d %b %H:%M}" + (" (overdue)" if when < end else "")))
    return [line for _, line in sorted(actions)]


def _job_fits(lines, limit=3200):
    # Count UTF-16 code units (Telegram limit), including astral symbols such as emoji.
    return len("\n".join(lines).encode("utf-16-le")) // 2 <= limit


def _job_omitted(counts):
    return (f"Omitted: {counts[0]} new submission(s), {counts[1]} other event(s), {counts[2]} next action(s). "
            "See Cockpit for complete history and actions.")


def _bounded_job_brief(lines, groups):
    """Keep whole rows and exact overflow counts in one UTF-16-bounded Telegram message."""
    counts = [len(rows) for _, rows in groups]
    complete = lines + [line for title, rows in groups for line in (["", title] + rows if rows else [])]
    if _job_fits(complete):
        return "\n".join(complete)
    for i, (title, rows) in enumerate(groups):
        heading = ["", title]
        for row in rows:
            remaining = counts.copy()
            remaining[i] -= 1
            addition = heading + [row]
            # Display order: actions, important updates, submissions, other events.
            if _job_fits(lines + addition + [_job_omitted([remaining[2], remaining[1] + remaining[3], remaining[0]])]):
                lines += addition
                counts = remaining
                heading = []
    lines += ["", _job_omitted([counts[2], counts[1] + counts[3], counts[0]])]
    # The extra blank line is optional; do not exceed the hard message budget.
    if not _job_fits(lines):
        lines.pop(-2)
    return "\n".join(lines)


def _job_screening(event):
    return event["kind"] == "feedback" and event.get("evidence") and (
        event.get("stage") == "screening" or re.match(
            r"^(Screening requested\b|Employer requests (?:start date|availability|work authorization)\b)",
            event.get("note", ""), re.I
        )
    )


def _job_proceeding(app):
    """Match the Cockpit: generic receipt acknowledgments do not imply progress."""
    if app["status"] in JOB_TERMINAL:
        return False
    if app["status"] == "interview":
        return True
    for event in reversed(app["events"]):
        if event["kind"] == "interview_cancelled":
            break
        if _job_screening(event):
            return True
    return False


def _job_goal_line(label, count, target):
    if not target:
        return f"{label}  {count} (no active quota)"
    filled = min(10, count * 10 // target)
    bar = "█" * filled + "░" * (10 - filled)
    return f"{label}  {count}/{target} · {count / target:.0%}  {bar}"


def _job_digest_summary(data, submitted, other):
    rows = data["rows"]
    configured = "campaign_status" in data["goals"]
    goals = data["goals"] if configured else data.get("recorded_goals", data["goals"])
    rejected = sum(app["status"] == "rejected" for app in rows)
    proceeding = sum(_job_proceeding(app) for app in rows)
    offers = sum(app["status"] == "offer" for app in rows)
    neutral = len(rows) - rejected - proceeding - offers
    lines = [
        f"✅ New verified submissions: {len(submitted)}",
        f"All time: {data['confirmed']} verified submissions; {data['pending']} unverified.",
        f"Other recorded events: {len(other)}",
        "",
        "🎯 APPLICATION GOALS (" + ("evidence time)" if configured else "recorded time)"),
        _job_goal_line("Today", goals["today"], goals.get("daily_target", 150)),
        _job_goal_line("Week", goals.get("campaign_week", goals["week"]), goals.get("weekly_target", 1000)),
        "",
        "📊 APPLICATION STATUS",
        f"🟢 Proceeding {proceeding}  ·  🔴 Rejected {rejected}",
        f"🟡 Offers {offers}  ·  ⚪ Other {neutral}",
    ]
    if data["invalid"]:
        lines.append(f"⚠ {data['invalid']} invalid/conflicting event(s) excluded; review ledger.")
    return lines


def job_brief(home, now):
    """Fixed Berlin windows [previous 22:00, 06:00) and [06:00, 22:00), regardless of delayed ticks."""
    end = now.replace(hour=6 if now.hour == 6 else 22, minute=0, second=0, microsecond=0, tzinfo=None)
    start = end - dt.timedelta(hours=8 if end.hour == 6 else 16)
    data = job_snapshot(home, end - dt.timedelta(microseconds=1))
    period = "Morning" if end.hour == 6 else "Evening"
    lines = [f"💼 Job applications · {period} report", f"{start:%d %b %H:%M} → {end:%d %b %H:%M} · Berlin",
             "━━━━━━━━━━━━━━━━━━━━"]
    if data["status"] != "ready":
        return "\n".join(lines + ["Ledger not available; no verified totals."])
    submitted, important, other = _job_changes(data["rows"], start, end)
    lines += _job_digest_summary(data, submitted, important + other)
    actions = _job_next_actions(data["rows"], end)
    if not actions:
        lines += ["", "📅 NEXT ACTIONS", "No recorded interview or follow-up due in the next 7 days."]
    if not submitted and not important and not other:
        lines.append("No new recorded events in this window.")
    # Keep every named submission when possible. On high-volume days, use compact
    # company rows rather than crowding out the overview; full roles stay in Cockpit.
    heading = "📨 NEW SUBMISSIONS"
    if any(detail.endswith(" [email]") for detail, _ in submitted):
        lines += ["", "[email] = sent email record; employer acknowledgment not established by that record."]
    detailed = [detail for detail, _ in submitted]
    action_title = "📅 NEXT ACTIONS"
    updates_title = "🔔 KEY UPDATES"
    if not _job_fits(lines + [action_title] + actions + [updates_title] + important + [heading] + detailed
                     + [_job_omitted([0, len(other), 0])]):
        detailed = [compact for _, compact in submitted]
        heading += " · companies (full roles in Cockpit)"
    groups = [(action_title, actions), (updates_title, important), (heading, detailed), ("📬 OTHER RECORDED EVENTS", other)]
    return _bounded_job_brief(lines, groups)
