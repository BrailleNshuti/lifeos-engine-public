"""lifeos radar: four dated radars (masters, jobs, projects, ideas) kept as rows in `logs/radar.csv`.

One row = one observation with a date and a link (rule 1: proof). The newest row per item is its current state;
an item not re-checked for 30 days is stale. The file only grows; private-looking text is refused before saving."""
import csv
import datetime as dt
from pathlib import Path

from .guard import private_patterns, scan_text

KINDS = ("masters", "jobs", "projects", "ideas")
COLUMNS = ["date", "radar", "item", "detail", "link"]
STALE_DAYS = 30


def _path(home):
    return Path(home) / "logs" / "radar.csv"


def load(home):
    path = _path(home)
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return [row for row in csv.DictReader(handle) if row.get("radar") in KINDS and row.get("item")]


def add(home, kind, item, detail, link, today):
    item, detail, link = (" ".join(str(x or "").split()) for x in (item, detail, link))
    if kind not in KINDS:
        raise ValueError(f"radar must be one of: {', '.join(KINDS)}")
    if not item:
        raise ValueError("item is required")
    if not link.startswith(("http://", "https://")):
        raise ValueError("a link starting with http:// or https:// is required (rule 1: proof)")
    if scan_text(" ".join((item, detail, link)), private_patterns(), allow_mark=False):
        raise ValueError("that looks private; nothing was saved (rule 9)")
    row = {"date": today.isoformat(), "radar": kind, "item": item, "detail": detail, "link": link}
    path = _path(home)
    fresh = not path.is_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        if fresh:
            writer.writeheader()
        writer.writerow(row)
    return row


def summary(home, today):
    """Per radar: count of distinct items, newest date, the latest row of each item, and the stale ones."""
    groups = {kind: {"count": 0, "newest": "", "items": [], "stale": []} for kind in KINDS}
    latest = {}
    for row in load(home):
        key = (row["radar"], row["item"])
        if key not in latest or row["date"] >= latest[key]["date"]:
            latest[key] = row
    for (kind, _), row in sorted(latest.items()):
        group = groups[kind]
        group["count"] += 1
        group["newest"] = max(group["newest"], row["date"])
        group["items"].append(row)
        try:
            age = (today - dt.date.fromisoformat(row["date"])).days
        except ValueError:
            age = STALE_DAYS + 1
        if age > STALE_DAYS:
            group["stale"].append(row)
    return groups


def render(groups, kind=None, detail=False):
    lines = []
    for name, group in groups.items():
        if kind and name != kind:
            continue
        newest = f", newest {group['newest']}" if group["newest"] else ""
        lines.append(f"{name}: {group['count']} item(s){newest}, {len(group['stale'])} stale")
        for row in (group["items"] if detail else group["stale"]):
            tag = "" if detail and row not in group["stale"] else "  [stale] "
            lines.append(f"  {tag}{row['date']} {row['item']}: {row['detail'][:90]}")
    return "\n".join(lines)
