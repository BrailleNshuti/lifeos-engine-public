"""What the Cockpit may write into the owner's private home, and the private data it reads back for the page."""
import datetime as dt

from . import captures, goals, hourlesson, life


def _life_add(home, body):
    return life.add_line(home, body.get("kind", ""), body.get("text", ""))


WRITES = {"/api/goals/edit": goals.apply, "/api/life/add": _life_add, "/api/capture": captures.apply}


def private_state(home, today):
    return {"goals": goals.load_goals(home, today), "capture": captures.load(home), "learning": hourlesson.summary(home, today if isinstance(today, dt.date) else dt.date.today())}
