"""Handle Telegram commands while recall is limited to confirmed textbook units."""
from . import coveredrecall


def handle(home, api, now, word, *, read_events, pending_question, open_drill, start_round, hint, resume, append):
    command = word.split(" ", 1)[0]
    events = read_events(home)
    pending = pending_question(events)
    eligible = coveredrecall.permits(home, now.date(), events, pending)
    if word in ("/codes", "/covered"):
        api.send(coveredrecall.codes(home, now.date()))
    elif command == "/covered" or coveredrecall.parse(home, word):
        event, message = coveredrecall.completion(home, now.date(), events, word)
        if event:
            append(home, event)
        api.send(message)
    elif command in ("/sql", "/write", "/calc", "/keep"):
        api.send("Covered-unit mode uses /round for practice. Full paper and drill banks are not part of this queue.")
    elif command == "/coverage":
        count = len(coveredrecall.questions(home, now.date(), events))
        api.send(f"Covered-unit queue: {count} questions. " + coveredrecall.status(home, now.date()))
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
