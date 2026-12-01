"""One clock for the cockpit paths: the machine's local time, or the zone in LIFEOS_TZ (e.g. Europe/Berlin).

A bad or unknown zone name falls back to local time, so a typo never breaks the cockpit."""
import datetime as dt
import os


def _utc_now():
    return dt.datetime.now(dt.timezone.utc)


def now():
    name = os.environ.get("LIFEOS_TZ", "").strip()
    if name:
        try:
            from zoneinfo import ZoneInfo
            return _utc_now().astimezone(ZoneInfo(name)).replace(tzinfo=None)
        except Exception:
            pass
    return dt.datetime.now()


def today():
    return now().date()
