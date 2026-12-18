"""Handle Telegram commands while recall is limited to confirmed textbook units."""
from . import coveredrecall, mastery


def _pilot_item(qid, tags):
    parts = str(qid).split(":")
    return len(parts) == 3 and "-".join(parts[1].split("-")[2:4]) in tags


def hourly_questions(home, day, events):
    pool, tags = coveredrecall.questions(home, day, events), coveredrecall.pilot_tags(home)
    view = coveredrecall.checkpoint(home, day, events) if tags else None
    if not view or not view["unit2_covered"] or view["state"] == "passed":
        return pool
    other = [q for q in pool if not _pilot_item(q["qid"], tags)]
    if view["state"] == "paper open":
        return other
    seen = {e.get("qid") for e in events if e.get("t") == "asked" and str(e.get("at", ""))[:10] == day.isoformat()}
    pilot = [q for q in pool if _pilot_item(q["qid"], tags) and q["qid"] not in seen]
    return other + mastery.due_only(pilot, coveredrecall.fresh_events(home, events), day)


def hourly_tick(home, api, now, events, start_round, append):
    day = now.date()
    if hourly_questions(home, day, events):
        start_round(home, api, now, "Covered-unit review. Tap an answer or write your own.", hourly=True)
        return
    view = coveredrecall.checkpoint(home, day, events)
    if not view or not view["unit2_covered"] or view["state"] in ("passed", "scheduled"):
        return
    if any(e.get("t") == "db_checkpoint_notice" and str(e.get("at", ""))[:10] == day.isoformat() for e in events):
        return
    message = {
        "study first": "Mark Database Unit 1 studied when ready, then use /checkpoint.",
        "paper open": "Your Unit 1 paper is open. Use /checkpoint to resume when ready.",
        "repair then retry": "Review your Unit 1 repair notes, then use /checkpoint for a fresh form.",
        "fresh form needed": "A new reviewed Unit 1 form is needed. Unit 2 recall stays locked.",
        "ready": "Unit 2 is studied but recall is locked. Use /checkpoint when ready for Unit 1.",
    }[view["state"]]
    append(home, {"t": "db_checkpoint_notice", "at": now.isoformat(timespec="minutes")})
    api.send(message)


def handle(home, api, now, word, *, read_events, pending_question, open_drill, start_round, hint, resume, append):
    command = word.split(" ", 1)[0]
    events = read_events(home)
    pending = pending_question(events)
    eligible = coveredrecall.permits(home, now.date(), events, pending)
    if command in ("/checkpoint", "/checkpoint-submit"):
        event, message = coveredrecall.checkpoint_command(home, now, events, word)
        if event:
            append(home, event)
        api.send(message)
    elif word in ("/codes", "/covered"):
        api.send(coveredrecall.codes(home, now.date()))
    elif command == "/covered" or coveredrecall.parse(home, word):
        event, message = coveredrecall.completion(home, now.date(), events, word)
        if event:
            append(home, event)
        api.send(message)
    elif command in ("/sql", "/write", "/calc", "/keep"):
        api.send("Covered-unit mode uses /round for practice. Full paper and drill banks are not part of this queue.")
    elif command == "/coverage":
        api.send(coveredrecall.coverage_text(home, now.date(), events))
    elif command in ("next", "/next", "/studycard", "/prep") and (not eligible or command in ("/studycard", "/prep")):
        start_round(home, api, now, "Covered-unit review.")
    elif command in ("next", "/next", "/resume", "/hint"):
        if not eligible:
            api.send(coveredrecall.status(home, now.date()))
        elif command == "/hint":
            hint(home, api, now.date())
        else:
            resume(home, api, now, events, pending)
    elif (pending or open_drill(events, pending, now)) and not eligible and (command == "/pick" or not command.startswith("/")):
        api.send("That old prompt is outside your covered-unit queue. Nothing scored. Send /round to start fresh.")
    elif command == "/skip" and pending and not eligible:
        append(home, {"t": "skipped", "at": now.isoformat(timespec="minutes"), "qid": pending["qid"]})
        api.send("Old prompt closed. Send /round to start fresh.")
    else:
        return False
    return True
