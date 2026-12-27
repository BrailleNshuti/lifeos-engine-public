"""Owner-initiated generic Beyond Work Telegram commands; no invitations or private text."""
import datetime as dt
import hashlib
import re

from . import beyond

TAP = r"bw:\d{4}-\d{2}-\d{2}:\d{1,12}:(?:done|skipped)"


def handle(home, api, text, update_id=None, now=None):
    word = str(text or "").strip().lower()
    if word != "/beyond" and not word.startswith("/bw:"):
        return False
    now = now or dt.datetime.now(dt.timezone.utc)
    if beyond._git_home(home):
        api.send("Life Beyond Work uses the private local Cockpit. Remote choices are disabled until safe sync is configured.")
        return True
    try:
        d = beyond.snapshot(home, now)
        if d.get("unavailable") or not d.get("writable"):
            api.send("Private chamber is unavailable here. No cross-device sync is configured.")
            return True
        if not d["enabled"]:
            api.send("Life Beyond Work is off. You can turn it on in your live private Cockpit.")
            return True
        q = d["quest"] or {}
        if word == "/beyond":
            if q.get("status") in ("draft", "planned"):
                stem = f"bw:{d['week']}:{d['revision']}:"
                buttons = [("Done", stem+"done")] if q["status"] == "planned" else []
                buttons.append(("Skip / rest", stem+"skipped"))
                api.send("A private weekly activity is open. Details stay in Cockpit. Choose a status if you want.", buttons)
            else:
                if not q:
                    api.send("No open weekly activity. Rest is a valid choice. See the private Cockpit if you want to plan.", [("Skip / rest", f"bw:{d['week']}:{d['revision']}:skipped")])
                else:
                    api.send("This week is closed. No more action is needed.")
            return True
        if not re.fullmatch("/"+TAP, word):
            api.send("That button is not available. Send /beyond to refresh.")
            return True
        _, week, rev, status = word.split(":")
        # Same callback payload has the same operation ID, even after a send failure.
        op = "tg_" + hashlib.sha256(word.encode()).hexdigest()[:32]
        beyond.apply(home, {"action": "finish", "week": week, "revision": int(rev), "op": op,
                            "status": status, "reflection": ""}, now)
        api.send("Private weekly choice saved. No other person was contacted. Cockpit visibility depends on the same home.")
        return True
    except (ValueError, OSError):
        api.send("No change confirmed. Send /beyond to refresh or use the private Cockpit.")
        return True
