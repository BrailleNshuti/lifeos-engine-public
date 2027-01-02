"""One clock for the cockpit paths: the machine's local time, or the zone in LIFEOS_TZ (e.g. Europe/Berlin).

A bad or unknown zone name falls back to local time, so a typo never breaks the cockpit."""
import datetime as dt
import os


def _utc_now():
    return dt.datetime.now(dt.timezone.utc)


def utc_now():
    """Aware UTC wall time for observed generation timestamps."""
    return _utc_now()


def display_zone():
    """The configured zone only when resolvable; otherwise the server's local civil date."""
    name = os.environ.get("LIFEOS_TZ", "").strip()
    if name:
        try:
            from zoneinfo import ZoneInfo
            return ZoneInfo(name).key
        except Exception:
            pass
    return "server local"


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


def berlin_now():
    """Berlin wall time for job goals, regardless of optional general Cockpit timezone."""
    try:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        return _utc_now().astimezone(ZoneInfo("Europe/Berlin")).replace(tzinfo=None)
    except ZoneInfoNotFoundError:
        return now()  # Windows without tzdata: host must use Berlin local time.
