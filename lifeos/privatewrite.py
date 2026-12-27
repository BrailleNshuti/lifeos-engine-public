"""What the Cockpit may write into the owner's private home, and the private data it reads back for the page."""
from . import beyond, captures, goals, life, weeklyhub
from .store import store_lock


def _locked(fn):
    """Serialise read-modify-write on the private files so two quick taps cannot overwrite each other."""
    def run(home, body):
        with store_lock(home):
            return fn(home, body)
    return run


def _life_add(home, body):
    return life.add_line(home, body.get("kind", ""), body.get("text", ""))


WRITES = {"/api/goals/edit": _locked(goals.apply), "/api/life/add": _locked(_life_add), "/api/capture": _locked(captures.apply),
          "/api/weekly": weeklyhub.apply, "/api/beyond": beyond.apply}


def private_state(home, today):
    return {"goals": goals.load_goals(home, today), "capture": captures.load(home),
            "weekly_hub": weeklyhub.snapshot(home, today)}
